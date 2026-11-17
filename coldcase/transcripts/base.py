"""Tolerant extraction of normalized events from undocumented JSONL records.

No upstream field name is assumed to be stable. Every adapter funnels through
this extractor, keeps the raw record out of the output, and records the parser
version. Transcript-declared paths become opaque labels; they are never opened.
"""
from __future__ import annotations

import json
from typing import Any

from ..config import Limits
from ..models import AI, HUMAN, UNKNOWN, AgentEvent, Label, SourceRef
from ..redaction import Redactor
from ..util import canonical_json, check_json_shape, line_hashes, sha256_text

PARSER_VERSION = "coldcase-0.1.0"

_WRITE_TOKENS = ("write", "create_file", "createfile", "notebookedit", "multiedit",
                 "str_replace", "strreplace", "apply_patch", "applypatch", "edit",
                 "replace", "patch", "insert", "fs_write")
_READ_TOKENS = ("read", "view", "open", "cat", "glob", "grep", "search")
_PATH_KEYS = ("file_path", "filepath", "path", "filename", "notebook_path",
              "target_file", "targetfile", "file")
_CONTENT_KEYS = ("content", "new_string", "newstring", "file_text", "filetext",
                 "code", "patch", "text", "old_string", "oldstring", "snippet",
                 "diff", "body", "source")
_ID_KEYS = ("id", "tool_use_id", "tooluseid", "call_id", "callid")
_SESSION_KEYS = ("sessionId", "session_id", "sessionid", "conversation_id",
                 "conversationId", "thread_id", "threadid")
_TIME_KEYS = ("timestamp", "ts", "time", "created_at", "createdAt", "date")
_MODEL_KEYS = ("model", "model_id", "modelId", "model_name")
_AGENT_KEYS = ("agent", "agent_name", "provider", "client")


def _get(obj: Any, *keys: str) -> Any:
    if not isinstance(obj, dict):
        return None
    for key in keys:
        if key in obj:
            return obj[key]
    return None


def _as_text(value: Any) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, (dict, list)):
        return canonical_json(value)
    if isinstance(value, (int, float, bool)):
        return str(value)
    return ""


def sanitize_label(value: Any) -> str:
    """Opaque path label. Absolute paths are allowed but never opened."""
    if not isinstance(value, str):
        return ""
    value = value.replace("\\", "/")
    value = "".join(ch for ch in value if ch >= " " and ch != "\x7f")
    parts = [part for part in value.split("/") if part and part not in (".", "..")]
    return "/".join(parts)[:4096]


def classify_tool(name: str) -> str:
    lowered = (name or "").lower().replace(" ", "_")
    if any(token in lowered for token in _WRITE_TOKENS):
        return "write"
    if any(token in lowered for token in _READ_TOKENS):
        return "read"
    if any(token in lowered for token in ("bash", "shell", "exec", "command", "run")):
        return "run"
    return "other"


def _parse_arguments(value: Any, limits: Limits) -> dict:
    if isinstance(value, dict):
        return value
    if isinstance(value, str) and len(value) <= limits.max_line_bytes:
        try:
            parsed = json.loads(value)
            if isinstance(parsed, dict):
                check_json_shape(parsed, limits)
                return parsed
        except (ValueError, TypeError):
            pass
    return {}


def _content_from_input(payload: dict) -> str:
    chunks = []
    for key in _CONTENT_KEYS:
        value = payload.get(key)
        if isinstance(value, str) and value:
            chunks.append(value)
        elif isinstance(value, (dict, list)):
            chunks.append(_as_text(value))
    edits = payload.get("edits")
    if isinstance(edits, list):
        for edit in edits:
            if isinstance(edit, dict):
                for key in ("new_string", "old_string", "content", "text"):
                    value = edit.get(key)
                    if isinstance(value, str) and value:
                        chunks.append(value)
    return "\n".join(chunks)


def _session_id(record: dict) -> str:
    raw = _get(record, *_SESSION_KEYS)
    msg = record.get("message")
    if raw is None and isinstance(msg, dict):
        raw = _get(msg, *_SESSION_KEYS)
    if not isinstance(raw, str) or not raw:
        return ""
    return "sess-" + sha256_text(raw)[:12]


def _observed_at(record: dict) -> str:
    raw = _get(record, *_TIME_KEYS)
    if not isinstance(raw, str):
        return ""
    return raw[:64]


def _model(record: dict) -> str:
    raw = _get(record, *_MODEL_KEYS)
    msg = record.get("message")
    if raw is None and isinstance(msg, dict):
        raw = _get(msg, *_MODEL_KEYS)
    if not isinstance(raw, str):
        return ""
    cleaned = "".join(ch for ch in raw if ch.isalnum() or ch in "._:-")
    return cleaned[:64]


def _contributor(record: dict, default: str) -> str:
    raw = record.get("contributor")
    if isinstance(raw, dict):
        raw = raw.get("type")
    if isinstance(raw, str):
        lowered = raw.strip().lower()
        if lowered in ("human", "ai", "hybrid", "mixed", "unknown"):
            return "mixed" if lowered == "hybrid" else lowered
    return default


def _role_of(record: dict) -> str:
    msg = record.get("message")
    role = _get(record, "role", "type", "kind")
    if isinstance(msg, dict) and not role:
        role = _get(msg, "role", "type")
    return str(role or "").lower()


def _make_event(record: dict, adapter: str, path_label: str, offset: int,
                index: int, redactor: Redactor, *, operation: str, content: str,
                file_path: str, contributor: str, tool_call_id: str,
                prompt_ref: str, indexed: bool,
                format_label: str = "observed-jsonl") -> AgentEvent:
    session = _session_id(record)
    digest = sha256_text(content) if content else ""
    hashes = line_hashes(content) if indexed and content else ()
    excerpt = redactor.text(content)[:240]
    event_id = sha256_text(canonical_json([
        adapter, path_label, offset, index, operation, digest, session, file_path,
    ]))[:16]
    source = SourceRef(
        adapter=adapter,
        parser_version=PARSER_VERSION,
        path_label=path_label,
        byte_offset=offset,
        format_label=format_label,
    )
    return AgentEvent(
        event_id=event_id,
        source=source,
        operation=operation,
        agent=adapter,
        model=_model(record),
        session_id=session,
        observed_at=_observed_at(record),
        file_path=sanitize_label(file_path),
        content_sha256=digest,
        line_hashes=hashes,
        excerpt=excerpt,
        contributor_class=contributor,
        prompt_ref=prompt_ref,
        tool_call_id=tool_call_id,
    )


def extract_events(record: dict, adapter: str, path_label: str, offset: int,
                   redactor: Redactor, limits: Limits,
                   format_label: str = "observed-jsonl") -> tuple[list[AgentEvent], list[Label]]:
    """Return normalized events and any explicitly declared labels."""
    events: list[AgentEvent] = []
    labels: list[Label] = []
    declared = record.get("coldcase_label")
    if isinstance(declared, dict):
        verdict = str(declared.get("verdict", "")).lower()
        if verdict in ("ai", "human", "mixed", "unknown"):
            try:
                line_no = int(declared.get("line_no", 0))
            except (TypeError, ValueError):
                line_no = 0
            if line_no > 0:
                labels.append(Label(
                    path=sanitize_label(declared.get("path", "")),
                    line_no=line_no,
                    verdict=verdict,
                    commit=sanitize_label(declared.get("commit", ""))[:64],
                ))

    role = _role_of(record)
    default_contributor = HUMAN if role in ("user", "human") else AI
    contributor = _contributor(record, default_contributor)
    msg = record.get("message") if isinstance(record.get("message"), dict) else record
    content_node = _get(msg, "content", "blocks", "parts", "text", "output")
    items: list[tuple[str, str, str, dict, str, str]] = []
    # item = (kind, text, tool_name, payload, file_path, tool_id)

    if isinstance(content_node, str) and content_node:
        operation = "prompt" if contributor == HUMAN else "response"
        items.append(("text", content_node, "", {}, "", ""))
    elif isinstance(content_node, list):
        for block in content_node:
            if isinstance(block, str):
                items.append(("text", block, "", {}, "", ""))
            elif isinstance(block, dict):
                btype = str(_get(block, "type", "role", "kind") or "").lower()
                if any(t in btype for t in ("tool_use", "tool_call", "function_call",
                                            "toolresult", "tool_result", "function_call_output")):
                    if "result" in btype or "output" in btype:
                        items.append(("result", _as_text(_get(block, "content", "output",
                                                               "text", "result")),
                                      "", {}, "", str(_get(block, *_ID_KEYS) or "")))
                    else:
                        name = str(_get(block, "name", "tool_name", "toolName") or "")
                        if not name and isinstance(block.get("function"), dict):
                            name = str(block["function"].get("name") or "")
                        payload = _parse_arguments(
                            _get(block, "input", "arguments", "args", "parameters",
                                 "function", "tool_input"), limits)
                        items.append(("tool", "", name, payload, "", str(_get(block, *_ID_KEYS) or "")))
                elif "text" in btype or "output_text" in btype or not btype:
                    text = _as_text(_get(block, "text", "content", "value"))
                    if text:
                        items.append(("text", text, "", {}, "", ""))

    for key in ("tool_calls", "toolCalls", "function_call", "tool"):
        node = record.get(key)
        if isinstance(node, list):
            for block in node:
                if isinstance(block, dict):
                    name = str(_get(block, "name", "tool_name") or "")
                    if not name and isinstance(block.get("function"), dict):
                        name = str(block["function"].get("name") or "")
                    payload = _parse_arguments(
                        _get(block, "input", "arguments", "args", "parameters", "function"), limits)
                    items.append(("tool", "", name, payload, "", str(_get(block, *_ID_KEYS) or "")))
        elif isinstance(node, dict):
            name = str(_get(node, "name", "tool_name") or "")
            payload = _parse_arguments(_get(node, "input", "arguments", "args"), limits)
            items.append(("tool", "", name, payload, "", str(_get(node, *_ID_KEYS) or "")))

    if not items and isinstance(record.get("content"), str):
        items.append(("text", record["content"], "", {}, "", ""))

    for index, (kind, text, tool_name, payload, extra_path, tool_id) in enumerate(items):
        if kind == "tool":
            op = classify_tool(tool_name)
            payload = payload if isinstance(payload, dict) else {}
            raw_path = _get(payload, *_PATH_KEYS) or extra_path
            file_path = sanitize_label(raw_path)
            content = _content_from_input(payload)
            indexed = op in ("write", "edit")
            events.append(_make_event(
                record, adapter, path_label, offset, index, redactor,
                operation=op, content=content, file_path=file_path,
                contributor=contributor, tool_call_id=tool_id,
                prompt_ref="", indexed=indexed, format_label=format_label))
        elif kind == "result":
            events.append(_make_event(
                record, adapter, path_label, offset, index, redactor,
                operation="result", content=text, file_path="",
                contributor=contributor, tool_call_id=tool_id,
                prompt_ref="", indexed=False, format_label=format_label))
        else:
            operation = "prompt" if contributor == HUMAN else "response"
            event = _make_event(
                record, adapter, path_label, offset, index, redactor,
                operation=operation, content=text, file_path="",
                contributor=contributor, tool_call_id=tool_id,
                prompt_ref="", indexed=False, format_label=format_label)
            events.append(event)

    return events, labels
