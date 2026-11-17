"""Discover and parse transcript files under a validated root."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from ..config import Limits
from ..errors import StructureLimitError, TranscriptError
from ..models import AgentEvent, Label
from ..redaction import Redactor
from ..util import decode_display
from .adapters import Adapter, all_adapters


@dataclass
class ParseResult:
    events: list[AgentEvent] = field(default_factory=list)
    labels: list[Label] = field(default_factory=list)
    stats: dict = field(default_factory=dict)


def _first_line(path: Path, limits: Limits) -> str:
    with open(path, "rb") as handle:
        data = handle.read(min(limits.max_line_bytes, 8192))
    return decode_display(data).strip()


def discover(root: Path, limits: Limits) -> list[tuple[Path, str]]:
    """Return (absolute path, safe relative label). Never follows symlinks."""
    base = Path(root).resolve(strict=True)
    if not base.is_dir():
        raise TranscriptError("transcript root is not a directory")
    found: list[tuple[Path, str]] = []
    total_bytes = 0
    for dirpath, dirnames, filenames in os.walk(base, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames
                             if not (Path(dirpath) / d).is_symlink())
        for name in sorted(filenames):
            candidate = Path(dirpath) / name
            if candidate.is_symlink():
                continue
            if candidate.suffix.lower() not in (".jsonl", ".json", ".md"):
                continue
            try:
                size = candidate.stat().st_size
            except OSError:
                continue
            if size > limits.max_file_bytes:
                raise StructureLimitError("transcript file exceeds max_file_bytes")
            total_bytes += size
            if total_bytes > limits.max_total_bytes:
                raise StructureLimitError("total transcript bytes exceed max_total_bytes")
            if len(found) >= limits.max_files:
                raise StructureLimitError("transcript file count exceeds max_files")
            label = candidate.relative_to(base).as_posix()
            found.append((candidate, label))
    return found


def parse_all(root: Path, limits: Limits, redactor: Redactor) -> ParseResult:
    adapters: list[Adapter] = all_adapters()
    result = ParseResult()
    used: set[str] = set()
    files_scanned = 0
    records = 0
    malformed = 0
    for path, label in discover(root, limits):
        first = _first_line(path, limits)
        selected = None
        for adapter in adapters:
            if Path(label).suffix.lower() in adapter.suffixes and adapter.detect(label, first):
                selected = adapter
                break
        if selected is None:
            continue
        events, labels, stats = selected.parse(path, label, limits, redactor)
        files_scanned += 1
        used.add(selected.name)
        records += int(stats.get("records", 0))
        malformed += int(stats.get("malformed_lines", 0))
        result.events.extend(events)
        result.labels.extend(labels)
        if len(result.events) > limits.max_events:
            raise StructureLimitError("event count exceeds max_events")
    result.stats = {
        "files_scanned": files_scanned,
        "records": records,
        "events": len(result.events),
        "declared_labels": len(result.labels),
        "malformed_lines": malformed,
        "adapters_used": sorted(used),
    }
    return result
