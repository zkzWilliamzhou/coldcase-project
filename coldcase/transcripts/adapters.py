"""Format adapters. Detection is heuristic and version-tolerant by design."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..config import Limits
from ..models import AI, HUMAN, AgentEvent, Label, SourceRef
from ..redaction import Redactor
from ..util import check_json_shape, decode_display, iter_limited_lines, sha256_text, canonical_json
from .base import PARSER_VERSION, extract_events

SUFFIXES = (".jsonl", ".json", ".md")


class Adapter:
    name = "generic"
    suffixes = SUFFIXES

    def detect(self, path_label: str, first_line: str) -> bool:
        return Path(path_label).suffix.lower() in self.suffixes

    def parse(self, path: Path, path_label: str, limits: Limits,
              redactor: Redactor) -> tuple[list[AgentEvent], list[Label], dict]:
        return _parse_jsonl(path, path_label, self.name, "observed-jsonl", limits, redactor)


class ClaudeCodeAdapter(Adapter):
    name = "claude-code"

    def detect(self, path_label: str, first_line: str) -> bool:
        lowered = first_line.lower()
        return '"message"' in lowered or '"sessionid"' in lowered or '"type":"assistant"' in lowered


class CodexAdapter(Adapter):
    name = "codex"

    def detect(self, path_label: str, first_line: str) -> bool:
        lowered = first_line.lower()
        return ("rollout" in path_label.lower() or '"thread_id"' in lowered
                or '"type":"turn"' in lowered or '"item"' in lowered)


class CursorAdapter(Adapter):
    name = "cursor"

    def detect(self, path_label: str, first_line: str) -> bool:
        lowered = path_label.lower()
        return "agent-transcripts" in lowered or "cursor" in lowered


class AiderAdapter(Adapter):
    name = "aider"
    suffixes = (".md",)

    def detect(self, path_label: str, first_line: str) -> bool:
        return (path_label.lower().endswith(".md")
                and ("aider" in path_label.lower() or first_line.lstrip().startswith(">")))

    def parse(self, path: Path, path_label: str, limits: Limits,
              redactor: Redactor) -> tuple[list[AgentEvent], list[Label], dict]:
        events: list[AgentEvent] = []
        records = 0
        for offset, raw in iter_limited_lines(path, limits):
            text = decode_display(raw).rstrip("\r\n")
            if not text.strip():
                continue
            if records >= limits.max_records:
                from ..errors import StructureLimitError
                raise StructureLimitError("record count exceeds max_records")
            records += 1
            is_prompt = text.lstrip().startswith(">") or text.lstrip().startswith("# ")
            contributor = HUMAN if is_prompt else AI
            operation = "prompt" if is_prompt else "response"
            digest = sha256_text(text)
            event_id = sha256_text(canonical_json([
                self.name, path_label, offset, operation, digest,
            ]))[:16]
            source = SourceRef(
                adapter=self.name,
                parser_version=PARSER_VERSION,
                path_label=path_label,
                byte_offset=offset,
                format_label="observed-markdown",
            )
            events.append(AgentEvent(
                event_id=event_id,
                source=source,
                operation=operation,
                agent=self.name,
                model="",
                session_id="",
                observed_at="",
                file_path="",
                content_sha256=digest,
                line_hashes=(),
                excerpt=redactor.text(text[:240]),
                contributor_class=contributor,
                prompt_ref="",
                tool_call_id="",
            ))
        return events, [], {"records": records, "malformed_lines": 0}


class GenericAdapter(Adapter):
    name = "generic-jsonl"
    suffixes = (".jsonl", ".json")

    def detect(self, path_label: str, first_line: str) -> bool:
        return Path(path_label).suffix.lower() in self.suffixes


def _parse_jsonl(path: Path, path_label: str, adapter: str, format_label: str,
                 limits: Limits, redactor: Redactor) -> tuple[list[AgentEvent], list[Label], dict]:
    events: list[AgentEvent] = []
    labels: list[Label] = []
    records = 0
    malformed = 0
    for offset, raw in iter_limited_lines(path, limits):
        text = decode_display(raw).strip()
        if not text:
            continue
        if records >= limits.max_records:
            from ..errors import StructureLimitError
            raise StructureLimitError("record count exceeds max_records")
        records += 1
        try:
            record: Any = json.loads(text)
        except (ValueError, TypeError):
            malformed += 1
            continue
        if not isinstance(record, dict):
            malformed += 1
            continue
        check_json_shape(record, limits)
        new_events, new_labels = extract_events(
            record, adapter, path_label, offset, redactor, limits, format_label)
        events.extend(new_events)
        labels.extend(new_labels)
        if len(events) >= limits.max_events:
            from ..errors import StructureLimitError
            raise StructureLimitError("event count exceeds max_events")
    return events, labels, {"records": records, "malformed_lines": malformed}


def all_adapters() -> list[Adapter]:
    return [ClaudeCodeAdapter(), CodexAdapter(), CursorAdapter(),
            AiderAdapter(), GenericAdapter()]
