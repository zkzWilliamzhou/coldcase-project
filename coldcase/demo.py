"""Build a labeled SYNTHETIC fixture and run the full pipeline.

The fixture is explicitly synthetic. It demonstrates the mechanism; it is not
evidence of recovery from real transcripts. Nothing is written to real editor
or agent directories.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

from . import cli

FIRST = "def check_token(token):\n    return token is not None\n"
FINAL = ("def check_token(token):\n"
         "    if token is None:\n"
         "        raise ValueError(\"missing token\")\n"
         "    return len(token) > 8\n")

PROMPT_RECORD = {
    "type": "user",
    "message": {"role": "user", "content": "Add strict token validation."},
    "sessionId": "demo-session-1",
    "timestamp": "2026-01-01T00:00:30+00:00",
}
WRITE_RECORD = {
    "type": "assistant",
    "message": {
        "role": "assistant",
        "content": [{
            "type": "tool_use",
            "name": "Write",
            "id": "toolu_demo_1",
            "input": {"file_path": "src/auth.py", "content": FINAL},
        }],
    },
    "sessionId": "demo-session-1",
    "timestamp": "2026-01-01T00:00:50+00:00",
    "model": "synthetic-model",
}
HUMAN_LABEL_RECORD = {
    "type": "marker",
    "coldcase_label": {"path": "src/auth.py", "line_no": 4, "verdict": "human"},
}


def _git(repo: Path, args: list[str], dates: dict[str, str]) -> None:
    import shutil
    git = shutil.which("git")
    if not git:
        raise RuntimeError("git executable not found")
    env = {
        "PATH": os.pathsep.join([str(Path(git).parent), "/usr/bin", "/bin"]),
        "LC_ALL": "C",
        "HOME": os.path.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.path.devnull,
        "GIT_CONFIG_SYSTEM": os.path.devnull,
        "GIT_TERMINAL_PROMPT": "0",
    }
    env.update(dates)
    completed = subprocess.run(
        [git, "-C", str(repo)] + args,
        shell=False, env=env, cwd=str(repo), capture_output=True,
        text=True, timeout=30, check=False,
    )
    if completed.returncode != 0:
        raise RuntimeError("demo git step failed: " + completed.stderr[:200])


def run(out: str | None = None) -> int:
    print("SYNTHETIC FIXTURE")
    root = Path(out or os.environ.get("COLDCASE_DEMO_DIR", "/tmp/coldcase-demo")).resolve()
    marker = root / ".coldcase-demo-marker"
    forbidden = {Path("/").resolve(), Path.home().resolve(), Path.cwd().resolve()}
    if root in forbidden:
        raise RuntimeError("demo root must not be /, HOME, or the current directory")
    if root.is_symlink():
        raise RuntimeError("demo root must not be a symlink")
    if root.exists():
        if not root.is_dir():
            raise RuntimeError("demo root is not a directory")
        if not marker.is_file() and any(root.iterdir()):
            raise RuntimeError("refusing to delete a non-empty directory without the synthetic marker")
        shutil.rmtree(root)
    root.mkdir(parents=True, mode=0o700)
    marker.write_text("SYNTHETIC FIXTURE\n", encoding="utf-8")
    (root / "src").mkdir()
    fixtures = root / "synthetic-fixtures"
    fixtures.mkdir()

    (root / "src" / "auth.py").write_text(FIRST, encoding="utf-8")
    _git(root, ["init", "-q"], {})
    first_dates = {
        "GIT_AUTHOR_DATE": "2026-01-01T00:00:00+00:00",
        "GIT_COMMITTER_DATE": "2026-01-01T00:00:00+00:00",
    }
    _git(root, ["add", "src/auth.py"], {})
    _git(root, ["-c", "user.name=coldcase-demo", "-c", "user.email=demo@localhost",
                "commit", "-q", "-m", "baseline"], first_dates)

    transcript = fixtures / "session-1.jsonl"
    with open(transcript, "w", encoding="utf-8", newline="\n") as handle:
        for record in (PROMPT_RECORD, WRITE_RECORD, HUMAN_LABEL_RECORD):
            handle.write(json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n")

    (root / "src" / "auth.py").write_text(FINAL, encoding="utf-8")
    second_dates = {
        "GIT_AUTHOR_DATE": "2026-01-01T00:01:00+00:00",
        "GIT_COMMITTER_DATE": "2026-01-01T00:01:00+00:00",
    }
    _git(root, ["add", "src/auth.py"], {})
    _git(root, ["-c", "user.name=coldcase-demo", "-c", "user.email=demo@localhost",
                "commit", "-q", "-m", "agent edit"], second_dates)

    labels = [
        {"path": "src/auth.py", "line_no": 1, "verdict": "human"},
        {"path": "src/auth.py", "line_no": 2, "verdict": "ai"},
        {"path": "src/auth.py", "line_no": 3, "verdict": "ai"},
        {"path": "src/auth.py", "line_no": 4, "verdict": "human"},
    ]
    (root / "labels.json").write_text(
        json.dumps(labels, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")

    out_dir = root / ".coldcase"
    db = str(out_dir / "evidence.db")
    steps = [
        ["scan", "--repo", str(root), "--transcripts", str(fixtures),
         "--out-dir", str(out_dir)],
        ["blame", "--db", db, "--file", "src/auth.py"],
        ["export", "--db", db, "--format", "agent-trace", "--out", "trace.json"],
        ["export", "--db", db, "--format", "json", "--out", "evidence.json"],
        ["report", "--db", db, "--format", "html", "--out", "report.html"],
        ["report", "--db", db, "--format", "markdown", "--out", "report.md"],
        ["calibrate", "--db", db, "--labels", str(root / "labels.json"),
         "--out", "calibration.json"],
        ["verify", "--db", db],
    ]
    for step in steps:
        code = cli.main(step)
        if code != 0:
            print("demo step failed: " + " ".join(step))
            return code
    print("demo_root=%s" % root)
    print("fixtures=%s" % (root / "synthetic-fixtures").name)
    print("artifacts=trace.json,evidence.json,report.html,report.md,calibration.json,evidence.db")
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
