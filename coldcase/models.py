"""Immutable internal records. Every field that reaches an output is a display value."""
from __future__ import annotations

from dataclasses import dataclass

AI = "ai"
HUMAN = "human"
MIXED = "mixed"
UNKNOWN = "unknown"
VALID_VERDICTS = (AI, HUMAN, MIXED, UNKNOWN)

WRITE_OPS = ("write", "edit")
INDEXED_OPS = ("write", "edit")


@dataclass(frozen=True)
class SourceRef:
    adapter: str
    parser_version: str
    path_label: str
    byte_offset: int
    format_label: str

    def to_dict(self) -> dict:
        return {
            "adapter": self.adapter,
            "parser_version": self.parser_version,
            "path_label": self.path_label,
            "byte_offset": self.byte_offset,
            "format_label": self.format_label,
        }


@dataclass(frozen=True)
class AgentEvent:
    event_id: str
    source: SourceRef
    operation: str
    agent: str
    model: str
    session_id: str
    observed_at: str
    file_path: str
    content_sha256: str
    line_hashes: tuple[str, ...]
    excerpt: str
    contributor_class: str
    prompt_ref: str
    tool_call_id: str

    def to_dict(self) -> dict:
        return {
            "event_id": self.event_id,
            "source": self.source.to_dict(),
            "operation": self.operation,
            "agent": self.agent,
            "model": self.model,
            "session_id": self.session_id,
            "observed_at": self.observed_at,
            "file_path": self.file_path,
            "content_sha256": self.content_sha256,
            "line_hashes": list(self.line_hashes),
            "excerpt": self.excerpt,
            "contributor_class": self.contributor_class,
            "prompt_ref": self.prompt_ref,
            "tool_call_id": self.tool_call_id,
        }


@dataclass(frozen=True)
class Label:
    """An explicitly declared provenance label from a transcript. Not proof."""
    path: str
    line_no: int
    verdict: str
    commit: str = ""

    def to_dict(self) -> dict:
        return {"path": self.path, "line_no": self.line_no,
                "verdict": self.verdict, "commit": self.commit}


@dataclass(frozen=True)
class AddedLine:
    commit: str
    commit_epoch: int | None
    path: str
    line_no: int
    text: str
    line_hash: str


@dataclass(frozen=True)
class Attribution:
    commit: str
    path: str
    line_no: int
    verdict: str
    confidence: float
    session_id: str
    agent: str
    model: str
    evidence: tuple[str, ...]
    text_excerpt: str
    commit_epoch: int | None = None

    def to_dict(self) -> dict:
        return {
            "kind": "attribution",
            "commit": self.commit,
            "commit_epoch": self.commit_epoch,
            "path": self.path,
            "line_no": self.line_no,
            "verdict": self.verdict,
            "confidence": self.confidence,
            "session_id": self.session_id,
            "agent": self.agent,
            "model": self.model,
            "evidence": list(self.evidence),
            "text_excerpt": self.text_excerpt,
        }
