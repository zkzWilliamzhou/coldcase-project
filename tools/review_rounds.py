"""Executable eight-round review. Each round runs its own test selection plus a
static assertion. Exit code is non-zero if any round fails.
"""
from __future__ import annotations

import contextlib
import io
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

ROUNDS = [
    ("1 input handling and resource limits",
     ["tests.test_transcripts", "tests.test_util"],
     [("coldcase/transcripts/base.py", "check_json_shape(parsed, limits)"),
      ("coldcase/util.py", "iter_limited_lines")]),
    ("2 path and symlink trust",
     ["tests.test_util.UtilTests.test_resolve_within_rejects_symlink_escape",
      "tests.test_util.UtilTests.test_write_output_rejects_symlink_and_escape",
      "tests.test_e2e.EndToEndTests.test_demo_refuses_to_delete_a_foreign_non_empty_directory",
      "tests.test_e2e.EndToEndTests.test_git_option_like_filename_is_safe"],
     [("coldcase/util.py", "O_NOFOLLOW"),
      ("coldcase/demo.py", "synthetic marker")]),
    ("3 subprocess and git",
     ["tests.test_git_and_matching.GitReaderTests"],
     [("coldcase/gitreader.py", "shell=False"),
      ("coldcase/gitreader.py", "--end-of-options"),
      ("coldcase/gitreader.py", "GIT_TERMINAL_PROMPT")]),
    ("4 persistence and hash chain",
     ["tests.test_ledger"],
     [("coldcase/ledger.py", "self.connection.rollback()"),
      ("coldcase/ledger.py", "record-hash-mismatch")]),
    ("5 output rendering and secret leakage",
     ["tests.test_output", "tests.test_redaction",
      "tests.test_e2e.EndToEndTests.test_secret_never_reaches_exports"],
     [("coldcase/report.py", "def _esc"),
      ("coldcase/redaction.py", "sk[-_]")]),
    ("6 determinism and resources",
     ["tests.test_e2e.EndToEndTests.test_deterministic_outputs_across_runs",
      "tests.test_util.UtilTests.test_sha256_file_ignores_mtime",
      "tests.test_calibrate"],
     [("coldcase/util.py", "hashlib.sha256"),
      ("coldcase/calibrate.py", "commit_epoch")]),
    ("7 isolation and supply chain",
     ["tests.test_e2e.EndToEndTests.test_no_forbidden_constructs",
      "tests.test_e2e.EndToEndTests.test_no_outbound_network_during_scan"],
     [("coldcase/cli.py", "sqlite3.Error"),
      ("coldcase/ledger.py", "PRAGMA table_info(entries)")]),
    ("8 final regression and behaviour freeze",
     ["tests.test_e2e.EndToEndTests.test_demo_pipeline_produces_all_artifacts",
      "tests.test_git_and_matching.MatchingTests",
      "tests.test_calibrate"],
     [("PLAN.md", "Behaviour freeze")]),
    ("9 functional requirements, every command end to end",
     ["tests.test_cli_commands"],
     [("coldcase/pipeline.py", "def run_scan"),
      ("coldcase/cli.py", "pipeline.run_scan")]),
    ("10 release audit, byte-identical behaviour after architecture refactor",
     ["tests.test_behaviour_freeze",
      "tests.test_e2e.EndToEndTests.test_no_forbidden_constructs",
      "tests.test_e2e.EndToEndTests.test_secret_never_reaches_exports"],
     [("docs/adr/0001-extract-pipeline.md", "Status: accepted"),
      ("docs/behaviour-freeze.json", "cd035460919b265af125")]),
]


def run_round(name, tests, checks):
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    for label in tests:
        suite.addTests(loader.loadTestsFromName(label))
    buffer = io.StringIO()
    with contextlib.redirect_stderr(buffer):
        result = unittest.TextTestRunner(stream=buffer, verbosity=0).run(suite)
    for relative, needle in checks:
        path = ROOT / relative
        if not path.is_file() or needle not in path.read_text(encoding="utf-8"):
            result.errors.append((name, "static check failed: " + relative))
            break
    passed = result.wasSuccessful()
    print("ROUND %s | tests=%d | failures=%d | errors=%d | %s" % (
        name, result.testsRun, len(result.failures), len(result.errors),
        "PASS" if passed else "FAIL"))
    if not passed:
        print(buffer.getvalue()[-2000:])
    return passed


def main():
    results = [run_round(*round_spec) for round_spec in ROUNDS]
    print("TOTAL: %d/%d rounds passed" % (sum(results), len(results)))
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
