"""Shared test helpers. All fixtures are explicitly synthetic."""
from __future__ import annotations

import contextlib
import io
import shutil
import tempfile
from pathlib import Path

from coldcase import cli, demo


@contextlib.contextmanager
def capture():
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer), contextlib.redirect_stderr(buffer):
        yield buffer


def demo_root():
    path = Path(tempfile.mkdtemp(prefix="coldcase-test-"))
    with capture():
        code = demo.run(str(path))
    if code != 0:
        raise RuntimeError("demo fixture failed")
    return path


def cleanup(path: Path) -> None:
    if path.exists() and not path.is_symlink():
        shutil.rmtree(path, ignore_errors=True)


def run_cli(args):
    with capture() as buffer:
        code = cli.main(args)
    return code, buffer.getvalue()
