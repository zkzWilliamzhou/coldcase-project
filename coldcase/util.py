"""Deterministic hashing, canonical serialization, and filesystem boundaries.

Security property: transcript-declared file paths are treated as opaque labels
and are NEVER opened. Only transcript files discovered under a user-specified
root are read, and every output path is resolved against a chosen output root.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any, Iterator

from .config import Limits
from .errors import FilesystemBoundaryError, StructureLimitError

GENESIS = "0" * 64
_HASH_RE = re.compile(r"^[0-9a-f]{40,64}$")
_ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:[+-]\d{2}:\d{2}|Z)?$")
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def canonical_json(value: Any) -> str:
    """Deterministic JSON: sorted keys, no whitespace, ASCII-only."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest()


def sha256_file(path: Path, limits: Limits) -> str:
    """Hash raw bytes only. Never mix in mtime, ctime, or locale data."""
    digest = hashlib.sha256()
    total = 0
    with open(path, "rb") as handle:
        while True:
            block = handle.read(64 * 1024)
            if not block:
                break
            total += len(block)
            if total > limits.max_file_bytes:
                raise StructureLimitError("file exceeds max_file_bytes")
            digest.update(block)
    return digest.hexdigest()


def normalize_line(text: str) -> str:
    """Normalize a source line for content matching only."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\x00", "")
    return text.rstrip()


def line_hashes(content: str) -> tuple[str, ...]:
    out = []
    for raw in content.split("\n"):
        line = normalize_line(raw)
        if line:
            out.append(sha256_text(line))
    return tuple(out)


def is_commit_hash(value: str) -> bool:
    return bool(_HASH_RE.fullmatch(value or ""))


def parse_iso_epoch(value: str) -> int | None:
    if not value or not _ISO_RE.fullmatch(value):
        return None
    from datetime import datetime, timezone

    try:
        text = value.replace("Z", "+00:00")
        dt = datetime.fromisoformat(text)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return int(dt.timestamp())
    except (ValueError, OverflowError):
        return None


def check_json_shape(obj: Any, limits: Limits) -> None:
    """Iterative depth and key-count check. Recursion is never used."""
    stack = [(obj, 0)]
    keys = 0
    while stack:
        node, depth = stack.pop()
        if depth > limits.max_json_depth:
            raise StructureLimitError("JSON nesting exceeds max_json_depth")
        if isinstance(node, dict):
            keys += len(node)
            if keys > limits.max_json_keys:
                raise StructureLimitError("JSON key count exceeds max_json_keys")
            for value in node.values():
                if isinstance(value, (dict, list)):
                    stack.append((value, depth + 1))
        elif isinstance(node, list):
            if len(node) > limits.max_json_keys:
                raise StructureLimitError("JSON array exceeds max_json_keys")
            for value in node:
                if isinstance(value, (dict, list)):
                    stack.append((value, depth + 1))


def iter_limited_lines(path: Path, limits: Limits) -> Iterator[tuple[int, bytes]]:
    """Stream a file line by line with hard byte caps. Never loads the file."""
    total = 0
    offset = 0
    with open(path, "rb") as handle:
        while True:
            chunk = handle.readline(limits.max_line_bytes + 1)
            if not chunk:
                break
            total += len(chunk)
            if total > limits.max_file_bytes:
                raise StructureLimitError("file exceeds max_file_bytes")
            if len(chunk) > limits.max_line_bytes:
                raise StructureLimitError("line exceeds max_line_bytes")
            if _CONTROL_RE.search(chunk.decode("utf-8", errors="replace")):
                # Control bytes are legal in a transcript but must not reach
                # SQL identifiers, HTML, or CLI labels. They are stripped later.
                pass
            yield offset, chunk
            offset += len(chunk)
            if offset > limits.max_total_bytes:
                raise StructureLimitError("total bytes exceed max_total_bytes")


def decode_display(data: bytes) -> str:
    return _CONTROL_RE.sub("", data.decode("utf-8", errors="replace"))


def validate_rel_path(value: Any, max_chars: int | None = None) -> str:
    """Validate an opaque path label. It is never opened as a file."""
    if max_chars is None:
        from .config import DEFAULT_LIMITS
        max_chars = DEFAULT_LIMITS.max_path_chars
    if not isinstance(value, str) or not value:
        raise FilesystemBoundaryError("path label must be a non-empty string")
    if len(value) > max_chars or "\x00" in value or "\n" in value or "\r" in value:
        raise FilesystemBoundaryError("path label contains a control character")
    if "\\" in value:
        raise FilesystemBoundaryError("backslash path separators are not supported")
    if value.startswith("-"):
        raise FilesystemBoundaryError("path label must not start with a hyphen")
    if os.path.isabs(value) or (len(value) > 1 and value[1] == ":"):
        raise FilesystemBoundaryError("absolute path labels are not accepted")
    parts = value.replace("\\", "/").split("/")
    if ".." in parts:
        raise FilesystemBoundaryError("parent traversal is not accepted")
    return value


def resolve_within(root: Path, candidate: str, must_exist: bool = False) -> Path:
    """Resolve a real filesystem path and confirm it stays inside root."""
    if not isinstance(candidate, str) or not candidate:
        raise FilesystemBoundaryError("empty filesystem path")
    if "\x00" in candidate or "\n" in candidate or "\r" in candidate:
        raise FilesystemBoundaryError("filesystem path contains a control character")
    base = Path(root).resolve(strict=True)
    target = Path(candidate)
    if not target.is_absolute():
        target = base / target
    resolved = target.resolve(strict=must_exist)
    if not resolved.is_relative_to(base):
        raise FilesystemBoundaryError("resolved path escapes the allowed root")
    return resolved


def ensure_output_root(path: Path) -> Path:
    """Create or validate an output directory with restrictive permissions."""
    target = Path(path)
    if target.is_symlink() and target.exists():
        raise FilesystemBoundaryError("output root must not be a symlink")
    if target.exists():
        if not target.is_dir():
            raise FilesystemBoundaryError("output root is not a directory")
        resolved = target.resolve(strict=True)
    else:
        target.mkdir(parents=True, exist_ok=False, mode=0o700)
        resolved = target.resolve(strict=True)
    try:
        os.chmod(resolved, 0o700)
    except OSError:
        pass
    return resolved


def write_output(root: Path, name: str, text: str) -> Path:
    """Write one file inside root. Reject symlinks and escaping names."""
    base = Path(root).resolve(strict=True)
    if not name or "\x00" in name or "/" in name or "\\" in name or name.startswith("."):
        raise FilesystemBoundaryError("invalid output file name")
    target = base / name
    if target.is_symlink():
        raise FilesystemBoundaryError("output file must not be a symlink")
    resolved = target.resolve(strict=False)
    if not resolved.is_relative_to(base):
        raise FilesystemBoundaryError("output file escapes the output root")
    if resolved.exists() and not resolved.is_file():
        raise FilesystemBoundaryError("output target is not a regular file")
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    descriptor = os.open(resolved, flags, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    try:
        os.chmod(resolved, 0o600)
    except OSError:
        pass
    return resolved


def path_label_match(left: str, right: str) -> bool:
    """Compare two opaque path labels by suffix components. No filesystem access."""
    def norm(value: str) -> list[str]:
        value = value.replace("\\", "/").strip()
        while value.startswith("./"):
            value = value[2:]
        value = value.lstrip("/")
        return [p for p in value.split("/") if p and p != "."]
    a, b = norm(left), norm(right)
    if not a or not b:
        return False
    if a == b:
        return True
    n = min(len(a), len(b))
    return n >= 1 and a[-n:] == b[-n:]
