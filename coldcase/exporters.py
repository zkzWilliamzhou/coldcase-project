"""Structured exports. The Agent Trace output is labeled as a mapping, not
certified conformance: the exact upstream field shape was not independently
verified in this build.
"""
from __future__ import annotations

import html
from typing import Any

from . import __version__
from .util import canonical_json, sha256_text

SPEC_NOTE = ("Agent Trace RFC v0.1.0 (github.com/cursor/agent-trace). "
             "coldcase exports a documented mapping, not certified conformance. "
             "Field shape was not independently verified.")


def _group(attributions: list[dict[str, Any]]) -> list[tuple[str, str, str, str, int, int, float]]:
    groups: list[tuple[str, str, str, str, int, int, float]] = []
    for item in attributions:
        commit = str(item.get("commit", ""))
        path = str(item.get("path", ""))
        verdict = str(item.get("verdict", "unknown"))
        session = str(item.get("session_id", ""))
        line_no = int(item.get("line_no", 0))
        confidence = float(item.get("confidence", 0.0))
        if (groups and groups[-1][0] == commit and groups[-1][1] == path
                and groups[-1][2] == verdict and groups[-1][3] == session
                and groups[-1][5] + 1 == line_no):
            last = groups[-1]
            groups[-1] = (last[0], last[1], last[2], last[3], last[4], line_no,
                          max(last[6], confidence))
        else:
            groups.append((commit, path, verdict, session, line_no, line_no, confidence))
    return groups


def export_agent_trace(attributions: list[dict[str, Any]],
                       meta: dict[str, Any]) -> dict[str, Any]:
    records = []
    for commit, path, verdict, session, start, end, confidence in _group(attributions):
        record = {
            "version": "0.1.0",
            "timestamp": "unknown",
            "files": [{
                "path": path,
                "conversations": [{
                    "contributor": {"type": verdict},
                    "ranges": [{"start_line": start, "end_line": end}],
                }],
            }],
        }
        record_id = sha256_text(canonical_json(record))[:32]
        records.append({
            "id": record_id,
            "record": record,
            "coldcase": {
                "commit": commit,
                "session": session,
                "confidence": confidence,
            },
        })
    return {
        "coldcase_format": "agent-trace-0.1.0-mapping",
        "generator": "coldcase/" + __version__,
        "spec_note": SPEC_NOTE,
        "record_count": len(records),
        "records": records,
    }


def export_json(attributions: list[dict[str, Any]],
                meta: dict[str, Any]) -> dict[str, Any]:
    counts: dict[str, int] = {}
    for item in attributions:
        verdict = str(item.get("verdict", "unknown"))
        counts[verdict] = counts.get(verdict, 0) + 1
    return {
        "coldcase_format": "coldcase-evidence/1",
        "generator": "coldcase/" + __version__,
        "meta": meta,
        "counts": dict(sorted(counts.items())),
        "total": len(attributions),
        "attributions": attributions,
    }


def render_markdown(attributions: list[dict[str, Any]],
                    meta: dict[str, Any]) -> str:
    counts: dict[str, int] = {}
    for item in attributions:
        verdict = str(item.get("verdict", "unknown"))
        counts[verdict] = counts.get(verdict, 0) + 1
    lines = [
        "# coldcase evidence report",
        "",
        "Generated offline by coldcase/%s." % __version__,
        "",
        "## Counts",
        "",
    ]
    for key in sorted(counts):
        lines.append("- %s: %d" % (key, counts[key]))
    lines += ["", "## Attributions", "",
              "| file:line | verdict | confidence | session | agent | evidence |",
              "|---|---|---|---|---|---|"]
    for item in attributions:
        evidence = ", ".join(str(v) for v in item.get("evidence", []))
        lines.append("| %s:%s | %s | %s | %s | %s | %s |" % (
            html.escape(str(item.get("path", ""))),
            html.escape(str(item.get("line_no", ""))),
            html.escape(str(item.get("verdict", ""))),
            html.escape(str(item.get("confidence", ""))),
            html.escape(str(item.get("session_id", ""))),
            html.escape(str(item.get("agent", ""))),
            html.escape(evidence),
        ))
    lines += [
        "",
        "## What this does not prove",
        "",
        "coldcase matches lines to transcript content. It does not prove an AI wrote a line,",
        "does not establish authorship or copyright, and does not detect AI-generated code.",
        "An `unknown` verdict means no usable transcript evidence was found; it does not mean",
        "a human wrote the line. Synthetic fixtures are labeled and are not accuracy evidence.",
        "",
    ]
    return "\n".join(lines)
