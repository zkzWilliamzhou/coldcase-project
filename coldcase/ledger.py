"""Append-only, SHA-256 hash-chained evidence ledger in SQLite.

Scope: this detects accidental or unsophisticated tampering of the local ledger.
A party who can rewrite both the ledger and its head manifest can forge it.
Legal-grade evidence needs an external anchor, which coldcase does not provide.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from .errors import LedgerError
from .util import GENESIS, canonical_json, sha256_text, write_output

_SCHEMA = """CREATE TABLE IF NOT EXISTS entries (
    seq INTEGER PRIMARY KEY,
    prev_hash TEXT NOT NULL,
    canonical_record TEXT NOT NULL,
    record_hash TEXT NOT NULL
)"""
_COLUMNS = ("seq", "prev_hash", "canonical_record", "record_hash")


class Ledger:
    def __init__(self, path: Path, create: bool = False) -> None:
        self.path = Path(path)
        if create:
            if not self.path.parent.is_dir():
                raise LedgerError("ledger parent directory does not exist")
            self.connection = sqlite3.connect(str(self.path))
            self.connection.execute(_SCHEMA)
            self.connection.execute("PRAGMA journal_mode=DELETE")
            self.connection.commit()
        else:
            if not self.path.is_file():
                raise LedgerError("ledger file not found")
            uri = self.path.resolve().as_uri() + "?mode=ro"
            self.connection = sqlite3.connect(uri, uri=True)
        self._validate_schema()
        self.read_only = not create

    def _validate_schema(self) -> None:
        row = self.connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='entries'"
        ).fetchone()
        if row is None:
            raise LedgerError("ledger is missing the entries table")
        columns = [item[1] for item in
                   self.connection.execute("PRAGMA table_info(entries)").fetchall()]
        if tuple(columns) != _COLUMNS:
            raise LedgerError("foreign or unexpected ledger schema")

    def close(self) -> None:
        self.connection.close()

    def append_many(self, records: list[dict[str, Any]]) -> str:
        if self.read_only:
            raise LedgerError("ledger is read-only")
        cursor = self.connection.cursor()
        cursor.execute("BEGIN IMMEDIATE")
        row = cursor.execute(
            "SELECT seq, record_hash FROM entries ORDER BY seq DESC LIMIT 1"
        ).fetchone()
        seq, prev_hash = (int(row[0]), str(row[1])) if row else (0, GENESIS)
        try:
            for record in records:
                canonical = canonical_json(record)
                record_hash = sha256_text(prev_hash + "|" + canonical)
                seq += 1
                cursor.execute(
                    "INSERT INTO entries (seq, prev_hash, canonical_record, record_hash) "
                    "VALUES (?, ?, ?, ?)",
                    (seq, prev_hash, canonical, record_hash),
                )
                prev_hash = record_hash
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise
        return prev_hash

    def rows(self) -> list[tuple[int, str, str, str]]:
        return list(self.connection.execute(
            "SELECT seq, prev_hash, canonical_record, record_hash "
            "FROM entries ORDER BY seq ASC"
        ).fetchall())

    def write_head(self, root: Path, head: str, count: int) -> Path:
        payload = canonical_json({
            "schema": "coldcase-ledger-head/1",
            "head": head,
            "count": count,
        })
        return write_output(root, "evidence.head.json", payload + "\n")

    def all_records(self) -> list[dict[str, Any]]:
        out = []
        for _, _, canonical, _ in self.rows():
            try:
                value = json.loads(canonical)
            except ValueError:
                out.append({"kind": "corrupt"})
                continue
            if isinstance(value, dict):
                out.append(value)
        return out

    def meta(self) -> dict[str, Any]:
        for record in self.all_records():
            if record.get("kind") == "meta":
                return record
        return {}

    def attributions(self) -> list[dict[str, Any]]:
        return [record for record in self.all_records()
                if record.get("kind") == "attribution"]

    def verify(self, head_path: Path | None = None) -> dict[str, Any]:
        issues: list[str] = []
        rows = self.rows()
        expected_prev = GENESIS
        expected_seq = 1
        for seq, prev_hash, canonical, record_hash in rows:
            if seq != expected_seq:
                issues.append("seq-gap-or-reorder-at-%d" % seq)
            if prev_hash != expected_prev:
                issues.append("prev-hash-mismatch-at-%d" % seq)
            recomputed = sha256_text(prev_hash + "|" + canonical)
            if recomputed != record_hash:
                issues.append("record-hash-mismatch-at-%d" % seq)
            expected_prev = record_hash
            expected_seq = seq + 1
        head = expected_prev
        if head_path is not None and head_path.is_file():
            try:
                manifest = json.loads(head_path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                manifest = {}
                issues.append("manifest-unreadable")
            if manifest.get("head") != head:
                issues.append("head-mismatch-with-manifest")
            if manifest.get("count") != len(rows):
                issues.append("count-mismatch-with-manifest (truncation or prefix replay)")
        elif head_path is not None:
            issues.append("manifest-missing")
        return {
            "ok": not issues,
            "count": len(rows),
            "head": head,
            "issues": sorted(set(issues)),
            "scope": "local tamper evidence only; no external anchor",
        }
