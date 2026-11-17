import ast
import contextlib
import hashlib
import io
import json
import os
import shutil
import socket
import subprocess
import tempfile
import unittest
from pathlib import Path

from coldcase import cli, demo
from coldcase.config import Limits
from coldcase.gitreader import read_added_lines
from coldcase.redaction import Redactor
from coldcase.util import canonical_json

ROOT = Path(__file__).resolve().parents[1]
SECRET = "sk_synthetic_NOT_A_REAL_KEY_1234567890"


def _git(repo, args, dates=None):
    git = shutil.which("git")
    env = {
        "PATH": os.pathsep.join([str(Path(git).parent), "/usr/bin", "/bin"]),
        "LC_ALL": "C", "HOME": os.path.devnull,
        "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.path.devnull,
        "GIT_CONFIG_SYSTEM": os.path.devnull, "GIT_TERMINAL_PROMPT": "0",
    }
    if dates:
        env.update(dates)
    completed = subprocess.run([git, "-C", str(repo)] + args, shell=False,
                               env=env, capture_output=True, text=True,
                               timeout=30, check=False)
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr[:300])


def build_leak_repo(root: Path) -> Path:
    (root / "src").mkdir()
    (root / "transcripts").mkdir()
    final = 'TOKEN = "' + SECRET + '"\n'
    (root / "src" / "leak.py").write_text("placeholder\n", encoding="utf-8")
    _git(root, ["init", "-q"])
    first = {"GIT_AUTHOR_DATE": "2026-01-01T00:00:00+00:00",
             "GIT_COMMITTER_DATE": "2026-01-01T00:00:00+00:00"}
    _git(root, ["add", "src/leak.py"])
    _git(root, ["-c", "user.name=t", "-c", "user.email=t@t",
                "commit", "-q", "-m", "baseline"], first)
    record = {"type": "assistant", "sessionId": "leak-session",
              "timestamp": "2026-01-01T00:00:20+00:00",
              "message": {"role": "assistant", "content": [{
                  "type": "tool_use", "name": "Write", "id": "t1",
                  "input": {"file_path": "src/leak.py", "content": final}}]}}
    (root / "transcripts" / "s.jsonl").write_text(
        json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf-8")
    (root / "src" / "leak.py").write_text(final, encoding="utf-8")
    second = {"GIT_AUTHOR_DATE": "2026-01-01T00:01:00+00:00",
              "GIT_COMMITTER_DATE": "2026-01-01T00:01:00+00:00"}
    _git(root, ["add", "src/leak.py"])
    _git(root, ["-c", "user.name=t", "-c", "user.email=t@t",
                "commit", "-q", "-m", "edit"], second)
    return root


class EndToEndTests(unittest.TestCase):
    def test_demo_pipeline_produces_all_artifacts(self):
        root = Path(tempfile.mkdtemp(prefix="coldcase-e2e-"))
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(demo.run(str(root)), 0)
            out = root / ".coldcase"
            for name in ("evidence.db", "evidence.head.json", "trace.json",
                         "evidence.json", "report.html", "report.md",
                         "calibration.json"):
                self.assertTrue((out / name).is_file(), name)
            payload = json.loads((out / "trace.json").read_text(encoding="utf-8"))
            self.assertEqual(payload["coldcase_format"], "agent-trace-0.1.0-mapping")
            code, text = _run(["verify", "--db", str(out / "evidence.db")])
            self.assertEqual(code, 0, text)
            self.assertIn('"ok":true', text)
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_deterministic_outputs_across_runs(self):
        root = Path("/tmp/coldcase-determinism-test")
        snapshots = []
        for _ in range(2):
            with contextlib.redirect_stdout(io.StringIO()) as buffer:
                self.assertEqual(demo.run(str(root)), 0)
            stdout = buffer.getvalue()
            digest = hashlib.sha256()
            for name in ("trace.json", "evidence.json", "report.html",
                         "report.md", "calibration.json"):
                digest.update((root / ".coldcase" / name).read_bytes())
            snapshots.append((stdout, digest.hexdigest()))
        try:
            self.assertEqual(snapshots[0], snapshots[1])
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_no_forbidden_constructs(self):
        forbidden_imports = {"pickle", "marshal", "yaml", "socket", "urllib",
                             "http", "requests", "httpx", "telnetlib", "ftplib"}
        forbidden_calls = {"eval", "exec", "system", "popen"}
        for path in (ROOT / "coldcase").rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertNotIn(alias.name.split(".")[0], forbidden_imports,
                                         str(path))
                elif isinstance(node, ast.ImportFrom) and node.module:
                    self.assertNotIn(node.module.split(".")[0], forbidden_imports,
                                     str(path))
                elif isinstance(node, ast.Call):
                    func = node.func
                    name = func.id if isinstance(func, ast.Name) else (
                        func.attr if isinstance(func, ast.Attribute) else "")
                    self.assertNotIn(name, forbidden_calls, str(path))
                    for keyword in node.keywords:
                        if keyword.arg == "shell":
                            self.assertNotEqual(
                                getattr(keyword.value, "value", None), True, str(path))

    def test_no_outbound_network_during_scan(self):
        root = Path(tempfile.mkdtemp(prefix="coldcase-net-"))
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(demo.run(str(root)), 0)
            original_socket = socket.socket
            original_connect = socket.create_connection

            def blocked(*_args, **_kwargs):
                raise AssertionError("network access attempted")

            socket.socket = blocked
            socket.create_connection = blocked
            try:
                code, text = _run(["scan", "--repo", str(root),
                                   "--transcripts", str(root / "synthetic-fixtures"),
                                   "--out-dir", str(root / ".coldcase2")])
                self.assertEqual(code, 0, text)
            finally:
                socket.socket = original_socket
                socket.create_connection = original_connect
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_git_option_like_filename_is_safe(self):
        root = Path(tempfile.mkdtemp(prefix="coldcase-option-"))
        try:
            _git(root, ["init", "-q"])
            (root / "--upload-pack=danger").write_text("x\n", encoding="utf-8")
            _git(root, ["add", "--", "--upload-pack=danger"])
            _git(root, ["-c", "user.name=t", "-c", "user.email=t@t",
                        "commit", "-q", "-m", "x"])
            lines = read_added_lines(root, Limits(), Redactor())
            self.assertEqual(lines, [])
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_secret_never_reaches_exports(self):
        root = Path(tempfile.mkdtemp(prefix="coldcase-secret-"))
        try:
            build_leak_repo(root)
            code, text = _run(["scan", "--repo", str(root),
                               "--transcripts", str(root / "transcripts"),
                               "--out-dir", str(root / ".coldcase")])
            self.assertEqual(code, 0, text)
            code, _ = _run(["export", "--db", str(root / ".coldcase/evidence.db"),
                            "--format", "json", "--out", "evidence.json"])
            self.assertEqual(code, 0)
            code, _ = _run(["report", "--db", str(root / ".coldcase/evidence.db"),
                            "--format", "html", "--out", "report.html"])
            self.assertEqual(code, 0)
            for name in ("evidence.json", "report.html"):
                content = (root / ".coldcase" / name).read_text(encoding="utf-8")
                self.assertNotIn(SECRET, content, name)
            self.assertIn("SECRET#1",
                          (root / ".coldcase" / "evidence.json").read_text(encoding="utf-8"))
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_demo_refuses_to_delete_a_foreign_non_empty_directory(self):
        root = Path(tempfile.mkdtemp(prefix="coldcase-guard-"))
        try:
            (root / "precious.txt").write_text("do not delete", encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(RuntimeError):
                    demo.run(str(root))
            self.assertTrue((root / "precious.txt").is_file())
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_unknown_cli_option_is_rejected(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                cli.main(["definitely-not-a-command"])

    def test_canonical_json_has_no_whitespace(self):
        self.assertEqual(canonical_json({"a": 1, "b": [1, 2]}),
                         '{"a":1,"b":[1,2]}')


def _run(args):
    with contextlib.redirect_stdout(io.StringIO()) as stdout, \
         contextlib.redirect_stderr(io.StringIO()) as stderr:
        code = cli.main(args)
    return code, stdout.getvalue() + stderr.getvalue()


if __name__ == "__main__":
    unittest.main()
