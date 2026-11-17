"""Match transcript evidence to added lines, and abstain when evidence is weak.

A bare content match is never enough. A verdict needs corroboration from a path
match, a bounded time window, or multiple lines from the same session. A commit
that predates the transcript event is never attributed to that event. Conflicting
sessions produce "unknown", not a guess.
"""
from __future__ import annotations

from collections import defaultdict

from .config import Limits
from .models import AI, HUMAN, MIXED, UNKNOWN, AddedLine, AgentEvent, Attribution, Label
from .redaction import Redactor
from .util import parse_iso_epoch, path_label_match


def _score(event: AgentEvent, line: AddedLine,
           limits: Limits) -> tuple[float, list[str], bool]:
    """Return (score, evidence, rejected). Rejected means impossible in time."""
    evidence = ["exact-line-match"]
    event_epoch = parse_iso_epoch(event.observed_at)
    if (event_epoch is not None and line.commit_epoch is not None
            and line.commit_epoch + limits.clock_skew_seconds < event_epoch):
        return 0.0, ["commit-predates-transcript-event"], True
    corroborated = False
    score = 0.60
    if event.file_path and path_label_match(event.file_path, line.path):
        score += 0.20
        evidence.append("path-match")
        corroborated = True
    if (event_epoch is not None and line.commit_epoch is not None
            and abs(line.commit_epoch - event_epoch) <= limits.time_window_seconds):
        score += 0.12
        evidence.append("time-window")
        corroborated = True
    if event.operation in ("write", "edit"):
        score += 0.05
    if event.session_id:
        score += 0.03
    if not corroborated:
        score = 0.45
        evidence.append("content-match-only-abstain")
    evidence.append("tool:" + event.operation)
    if event.session_id:
        evidence.append("session:" + event.session_id)
    evidence.append("transcript:%s#%d" % (event.source.path_label,
                                          event.source.byte_offset))
    return round(min(score, 0.99), 3), evidence, False


def reconstruct(events: list[AgentEvent], labels: list[Label],
                added_lines: list[AddedLine], limits: Limits,
                redactor: Redactor) -> list[Attribution]:
    index: dict[str, list[AgentEvent]] = defaultdict(list)
    for event in events:
        if event.operation in ("write", "edit"):
            for line_hash in event.line_hashes:
                index[line_hash].append(event)

    label_index: dict[tuple[str, int], list[Label]] = defaultdict(list)
    for label in labels:
        label_index[(label.path, label.line_no)].append(label)

    attributions: list[Attribution] = []
    for line in added_lines:
        excerpt = redactor.text(line.text[:120])
        declared = []
        for (label_path, line_no), candidates in label_index.items():
            if line_no == line.line_no and path_label_match(label_path, line.path):
                for label in candidates:
                    if label.commit and label.commit != line.commit:
                        continue
                    declared.append(label.verdict)
        if declared:
            distinct = set(declared)
            verdict = next(iter(distinct)) if len(distinct) == 1 else MIXED
            attributions.append(Attribution(
                commit=line.commit, path=line.path, line_no=line.line_no,
                verdict=verdict, confidence=0.9,
                session_id="", agent="declared", model="",
                evidence=("declared-label-from-transcript", "not-independent-proof"),
                text_excerpt=excerpt, commit_epoch=line.commit_epoch,
            ))
            continue

        candidates = index.get(line.line_hash, [])
        if not candidates:
            attributions.append(Attribution(
                commit=line.commit, path=line.path, line_no=line.line_no,
                verdict=UNKNOWN, confidence=0.0,
                session_id="", agent="", model="",
                evidence=("no-transcript-line-match",),
                text_excerpt=excerpt, commit_epoch=line.commit_epoch,
            ))
            continue

        best_by_session: dict[str, tuple[float, AgentEvent, list[str]]] = {}
        rejections: list[str] = []
        for event in candidates:
            score, evidence, rejected = _score(event, line, limits)
            if rejected:
                rejections.extend(evidence)
                continue
            key = event.session_id or event.event_id
            if key not in best_by_session or score > best_by_session[key][0]:
                best_by_session[key] = (score, event, evidence)
        if not best_by_session:
            attributions.append(Attribution(
                commit=line.commit, path=line.path, line_no=line.line_no,
                verdict=UNKNOWN, confidence=0.0,
                session_id="", agent="", model="",
                evidence=tuple(sorted(set(rejections))),
                text_excerpt=excerpt, commit_epoch=line.commit_epoch,
            ))
            continue

        ranked = sorted(best_by_session.values(),
                        key=lambda item: (-item[0], item[1].event_id))
        top_score, top_event, top_evidence = ranked[0]
        if top_score < limits.min_confidence:
            attributions.append(Attribution(
                commit=line.commit, path=line.path, line_no=line.line_no,
                verdict=UNKNOWN, confidence=0.0,
                session_id="", agent="", model="",
                evidence=tuple(top_evidence + ["below-confidence-threshold"]),
                text_excerpt=excerpt, commit_epoch=line.commit_epoch,
            ))
            continue
        near = [item for item in ranked
                if item[0] >= top_score - limits.ambiguity_margin]
        sessions = {item[1].session_id or item[1].event_id for item in near}
        classes = {item[1].contributor_class for item in near}
        if len(classes) == 1 and len(sessions) > 1:
            attributions.append(Attribution(
                commit=line.commit, path=line.path, line_no=line.line_no,
                verdict=UNKNOWN, confidence=0.0,
                session_id="", agent="", model="",
                evidence=("ambiguous-sessions:%d" % len(sessions),),
                text_excerpt=excerpt, commit_epoch=line.commit_epoch,
            ))
            continue
        if len(classes) > 1:
            verdict = MIXED
            confidence = round(top_score * 0.8, 3)
        else:
            only = next(iter(classes))
            verdict = only if only in (AI, HUMAN) else UNKNOWN
            confidence = top_score if verdict != UNKNOWN else 0.0
        attributions.append(Attribution(
            commit=line.commit, path=line.path, line_no=line.line_no,
            verdict=verdict, confidence=confidence,
            session_id=top_event.session_id,
            agent=top_event.agent,
            model=top_event.model,
            evidence=tuple(top_evidence + ["schema-version:coldcase-0.1.0"]),
            text_excerpt=excerpt, commit_epoch=line.commit_epoch,
        ))
    attributions.sort(key=lambda item: (item.commit, item.path, item.line_no))
    return attributions
