"""Read-only git history access.

Every git call uses an argv list, shell=False, a validated executable, a minimal
environment, a timeout, and --end-of-options. Transcript paths are never passed
to git. Only validated commit hashes become arguments.
"""
from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

from .config import Limits
from .errors import FilesystemBoundaryError, GitError
from .models import AddedLine
from .redaction import Redactor
from .util import is_commit_hash, parse_iso_epoch, sha256_text, normalize_line, validate_rel_path

_HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")
_GIT = ""


def git_executable() -> str:
    global _GIT
    if _GIT:
        return _GIT
    import shutil
    found = shutil.which("git")
    if not found:
        raise GitError("git executable not found")
    resolved = Path(found).resolve(strict=True)
    if not resolved.is_file() or not os.access(resolved, os.X_OK):
        raise GitError("git executable is not usable")
    _GIT = str(resolved)
    return _GIT


def _base_env() -> dict[str, str]:
    git_dir = str(Path(git_executable()).parent)
    return {
        "PATH": git_dir + os.pathsep + "/usr/bin" + os.pathsep + "/bin",
        "LC_ALL": "C",
        "LANG": "C",
        "HOME": os.path.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.path.devnull,
        "GIT_CONFIG_SYSTEM": os.path.devnull,
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_PAGER": "cat",
        "GIT_OPTIONAL_LOCKS": "0",
    }


def run_git(repo: Path, args: list[str], limits: Limits,
            env_extra: dict[str, str] | None = None,
            redactor: Redactor | None = None) -> str:
    validate_repo(repo)
    env = _base_env()
    if env_extra:
        env.update(env_extra)
    argv = [git_executable(), "--no-pager", "-c", "core.quotePath=false",
            "-C", str(repo)] + list(args)
    try:
        completed = subprocess.run(
            argv,
            shell=False,
            env=env,
            cwd=str(repo),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=limits.git_timeout_seconds,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise GitError("git invocation failed: " + type(exc).__name__) from exc
    if completed.returncode != 0:
        detail = (completed.stderr or "").strip()[:400]
        if redactor is not None:
            detail = redactor.text(detail)
        raise GitError("git exited %d: %s" % (completed.returncode, detail))
    return completed.stdout


def validate_repo(repo: Path) -> Path:
    resolved = Path(repo).resolve(strict=True)
    if not resolved.is_dir():
        raise GitError("repository path is not a directory")
    if not (resolved / ".git").exists():
        raise GitError("not a git repository (no .git entry)")
    return resolved


def list_commits(repo: Path, limits: Limits) -> list[tuple[str, int | None]]:
    out = run_git(repo, ["log", "--format=%H%x1f%cI", "--no-merges",
                         "-n", str(limits.max_commits)], limits)
    commits = []
    for line in out.splitlines():
        if not line.strip():
            continue
        parts = line.split("\x1f")
        commit = parts[0].strip()
        if not is_commit_hash(commit):
            continue
        epoch = parse_iso_epoch(parts[1].strip()) if len(parts) > 1 else None
        commits.append((commit, epoch))
    return commits


def _diff_path(value: str) -> str:
    value = value.strip()
    if value.startswith('"') and value.endswith('"'):
        value = value[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    if value.startswith("b/"):
        value = value[2:]
    if value == "/dev/null" or not value:
        return ""
    try:
        return validate_rel_path(value)
    except FilesystemBoundaryError:
        return ""


def read_added_lines(repo: Path, limits: Limits,
                     redactor: Redactor | None = None) -> list[AddedLine]:
    added: list[AddedLine] = []
    for commit, epoch in list_commits(repo, limits):
        out = run_git(repo, ["show", "--format=", "--no-ext-diff", "--no-color",
                             "--unified=0", "--root", "--end-of-options", commit],
                      limits, redactor=redactor)
        current_path = ""
        new_line = 0
        for raw in out.splitlines():
            line = raw.rstrip("\r")
            if line.startswith("+++ "):
                current_path = _diff_path(line[4:])
                new_line = 0
                continue
            if line.startswith("@@ "):
                match = _HUNK_RE.match(line)
                new_line = int(match.group(1)) if match else 0
                continue
            if not current_path or new_line <= 0:
                continue
            if line.startswith("\\"):
                continue
            if line.startswith("+") and not line.startswith("+++"):
                text = normalize_line(line[1:])
                added.append(AddedLine(
                    commit=commit,
                    commit_epoch=epoch,
                    path=current_path,
                    line_no=new_line,
                    text=text,
                    line_hash=sha256_text(text),
                ))
                new_line += 1
            elif line.startswith(" "):
                new_line += 1
            elif line.startswith("-"):
                continue
    added.sort(key=lambda item: (item.commit, item.path, item.line_no))
    return added
