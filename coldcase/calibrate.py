"""Evaluate predictions against user-supplied labeled fixtures.

Fixture numbers are never presented as real-world accuracy. Only the most recent
attribution for each (path, line) is scored, because a label describes the final
state of a line rather than every commit that ever touched it.
"""
from __future__ import annotations

from typing import Any

from .models import VALID_VERDICTS


def calibrate(attributions: list[dict[str, Any]],
              labels: list[dict[str, Any]]) -> dict[str, Any]:
    truth: dict[tuple[str, int], str] = {}
    for label in labels:
        verdict = str(label.get("verdict", "")).lower()
        if verdict not in VALID_VERDICTS:
            continue
        try:
            line_no = int(label.get("line_no", 0))
        except (TypeError, ValueError):
            continue
        if line_no > 0:
            truth[(str(label.get("path", "")), line_no)] = verdict

    latest: dict[tuple[str, int], tuple[int, dict[str, Any]]] = {}
    for item in attributions:
        key = (str(item.get("path", "")), int(item.get("line_no", 0)))
        raw_epoch = item.get("commit_epoch")
        epoch = int(raw_epoch) if isinstance(raw_epoch, (int, float)) else 0
        if key not in latest or epoch >= latest[key][0]:
            latest[key] = (epoch, item)

    matrix = {a: {b: 0 for b in VALID_VERDICTS} for a in VALID_VERDICTS}
    matched = 0
    brier_sum = 0.0
    for key, (_, item) in sorted(latest.items()):
        expected = truth.get(key)
        if expected is None:
            continue
        matched += 1
        predicted = str(item.get("verdict", "unknown"))
        if predicted not in VALID_VERDICTS:
            predicted = "unknown"
        matrix[expected][predicted] += 1
        probability = float(item.get("confidence", 0.0)) if predicted == "ai" else 0.0
        target = 1.0 if expected == "ai" else 0.0
        brier_sum += (probability - target) ** 2

    per_class = {}
    for verdict in VALID_VERDICTS:
        tp = matrix[verdict][verdict]
        predicted_total = sum(matrix[actual][verdict] for actual in VALID_VERDICTS)
        actual_total = sum(matrix[verdict].values())
        per_class[verdict] = {
            "precision": round(tp / predicted_total, 4) if predicted_total else 0.0,
            "recall": round(tp / actual_total, 4) if actual_total else 0.0,
            "support": actual_total,
        }
    correct = sum(matrix[v][v] for v in VALID_VERDICTS)
    unknown_total = sum(matrix[v]["unknown"] for v in VALID_VERDICTS)
    return {
        "coldcase_format": "coldcase-calibration/1",
        "labeled_lines": len(truth),
        "matched_lines": matched,
        "correct": correct,
        "accuracy_on_matched": round(correct / matched, 4) if matched else 0.0,
        "abstention_rate": round(unknown_total / matched, 4) if matched else 0.0,
        "brier_score_ai_probability": round(brier_sum / matched, 4) if matched else 0.0,
        "brier_note": "p(ai) is reported confidence for ai verdicts, 0 otherwise; not a fitted probability",
        "per_class": per_class,
        "confusion_matrix": matrix,
        "synthetic_or_user_supplied": True,
        "note": "Fixture numbers measure the mechanism on labeled data only. They are not real-world accuracy.",
    }
