"""Capture a byte-level behaviour snapshot of the frozen CLI.

Runs the synthetic demo at a fixed path and hashes stdout plus every artifact.
Any change to public CLI output, exports, reports, calibration, or ledger
verification changes the digest.
"""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from coldcase import demo  # noqa: E402

DEMO_ROOT = Path("/tmp/coldcase-snapshot")
ARTIFACTS = ("trace.json", "evidence.json", "report.html", "report.md",
             "calibration.json", "evidence.head.json")


def compute() -> dict:
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        code = demo.run(str(DEMO_ROOT))
    if code != 0:
        raise SystemExit("demo failed during snapshot")
    stdout = buffer.getvalue()
    combined = hashlib.sha256()
    combined.update(stdout.encode("utf-8"))
    per_file = {}
    for name in ARTIFACTS:
        data = (DEMO_ROOT / ".coldcase" / name).read_bytes()
        per_file[name] = hashlib.sha256(data).hexdigest()
        combined.update(data)
    return {
        "behavior_sha256": combined.hexdigest(),
        "stdout_sha256": hashlib.sha256(stdout.encode("utf-8")).hexdigest(),
        "stdout_bytes": len(stdout),
        "artifacts": per_file,
        "demo_root": str(DEMO_ROOT),
    }


if __name__ == "__main__":
    print(json.dumps(compute(), sort_keys=True, indent=2))
