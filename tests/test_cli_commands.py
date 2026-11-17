"""Round 9: every public command runs end to end on the synthetic fixture."""
import contextlib
import io
import shutil
import tempfile
import unittest
from pathlib import Path

from coldcase import cli, demo


class CommandTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="coldcase-cmds-"))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(demo.run(str(self.root)), 0)
        self.db = str(self.root / ".coldcase" / "evidence.db")

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def run_cli(self, args):
        with contextlib.redirect_stdout(io.StringIO()) as out, \
             contextlib.redirect_stderr(io.StringIO()) as err:
            code = cli.main(args)
        return code, out.getvalue() + err.getvalue()

    def test_all_eight_commands_exit_zero(self):
        commands = [
            ["scan", "--repo", str(self.root),
             "--transcripts", str(self.root / "synthetic-fixtures"),
             "--out-dir", str(self.root / ".coldcase")],
            ["blame", "--db", self.db],
            ["blame", "--db", self.db, "--file", "src/auth.py", "--line", "2"],
            ["export", "--db", self.db, "--format", "agent-trace", "--out", "trace.json"],
            ["export", "--db", self.db, "--format", "json", "--out", "evidence.json"],
            ["report", "--db", self.db, "--format", "html", "--out", "report.html"],
            ["report", "--db", self.db, "--format", "markdown", "--out", "report.md"],
            ["verify", "--db", self.db],
            ["calibrate", "--db", self.db,
             "--labels", str(self.root / "labels.json")],
            ["version"],
        ]
        for command in commands:
            with self.subTest(command=command[0]):
                code, text = self.run_cli(command)
                self.assertEqual(code, 0, text)
                self.assertTrue(text.strip(), command[0])

    def test_blame_output_columns(self):
        code, text = self.run_cli(["blame", "--db", self.db,
                                   "--file", "src/auth.py", "--line", "2"])
        self.assertEqual(code, 0)
        row = text.strip().splitlines()[0]
        self.assertEqual(len(row.split("\t")), 8)
        self.assertIn("src/auth.py:2", row)

    def test_verify_prints_ok_true(self):
        code, text = self.run_cli(["verify", "--db", self.db])
        self.assertEqual(code, 0)
        self.assertIn('"ok":true', text)

    def test_unsupported_format_is_rejected_cleanly(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as raised:
                cli.main(["export", "--db", self.db,
                          "--format", "xml", "--out", "x.json"])
        self.assertEqual(raised.exception.code, 2)

    def test_missing_db_returns_error_code(self):
        code, _ = self.run_cli(["verify", "--db", str(self.root / "no.db")])
        self.assertEqual(code, 2)

    def test_version_string(self):
        code, text = self.run_cli(["version"])
        self.assertEqual(code, 0)
        self.assertTrue(text.strip().startswith("coldcase/"))


if __name__ == "__main__":
    unittest.main()
