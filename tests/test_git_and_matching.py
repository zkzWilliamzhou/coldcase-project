import shutil
import tempfile
import unittest
from pathlib import Path

from coldcase.config import Limits
from coldcase.gitreader import read_added_lines
from coldcase.matching import reconstruct
from coldcase.models import (AI, HUMAN, MIXED, UNKNOWN, AddedLine, AgentEvent,
                             Label, SourceRef)
from coldcase.redaction import Redactor
from coldcase.util import line_hashes, parse_iso_epoch, sha256_text
from tests.helpers import demo_root

TS = "2026-01-01T00:00:00+00:00"
EPOCH = parse_iso_epoch(TS)


def make_event(content, *, session="s1", path="src/a.py", contributor=AI,
               timestamp=TS, event_id="e1"):
    return AgentEvent(
        event_id=event_id,
        source=SourceRef(adapter="test", parser_version="test",
                         path_label="s.jsonl", byte_offset=0,
                         format_label="observed-jsonl"),
        operation="write", agent="test", model="", session_id=session,
        observed_at=timestamp, file_path=path,
        content_sha256=sha256_text(content), line_hashes=line_hashes(content),
        excerpt="", contributor_class=contributor, prompt_ref="", tool_call_id="",
    )


def make_line(text="alpha", *, epoch=EPOCH, line_no=1):
    return AddedLine(commit="a" * 40, commit_epoch=epoch, path="src/a.py",
                     line_no=line_no, text=text, line_hash=sha256_text(text))


class MatchingTests(unittest.TestCase):
    def setUp(self):
        self.limits = Limits()
        self.redactor = Redactor()

    def run_reconstruct(self, events, lines, labels=()):
        return reconstruct(events, list(labels), lines, self.limits, self.redactor)

    def test_exact_path_time_match_is_ai(self):
        result = self.run_reconstruct([make_event("alpha\n")], [make_line()])
        self.assertEqual(result[0].verdict, AI)
        self.assertGreaterEqual(result[0].confidence, 0.9)
        self.assertIn("path-match", result[0].evidence)

    def test_commit_before_transcript_is_rejected(self):
        line = make_line(epoch=EPOCH - 100)
        result = self.run_reconstruct([make_event("alpha\n")], [line])
        self.assertEqual(result[0].verdict, UNKNOWN)
        self.assertIn("commit-predates-transcript-event", result[0].evidence)

    def test_no_candidate_is_unknown(self):
        result = self.run_reconstruct([], [make_line()])
        self.assertEqual(result[0].verdict, UNKNOWN)
        self.assertEqual(result[0].confidence, 0.0)

    def test_content_match_without_corroboration_abstains(self):
        event = make_event("alpha\n", path="", timestamp="")
        result = self.run_reconstruct([event], [make_line()])
        self.assertEqual(result[0].verdict, UNKNOWN)
        self.assertIn("below-confidence-threshold", result[0].evidence)

    def test_two_sessions_same_class_abstain(self):
        events = [make_event("alpha\n", session="s1", event_id="e1"),
                  make_event("alpha\n", session="s2", event_id="e2")]
        result = self.run_reconstruct(events, [make_line()])
        self.assertEqual(result[0].verdict, UNKNOWN)
        self.assertTrue(any(e.startswith("ambiguous-sessions")
                            for e in result[0].evidence))

    def test_human_and_ai_evidence_produces_mixed(self):
        events = [make_event("alpha\n", session="s1", contributor=AI, event_id="e1"),
                  make_event("alpha\n", session="s2", contributor=HUMAN, event_id="e2")]
        result = self.run_reconstruct(events, [make_line()])
        self.assertEqual(result[0].verdict, MIXED)

    def test_declared_label_takes_effect(self):
        label = Label(path="src/a.py", line_no=1, verdict=HUMAN)
        result = self.run_reconstruct([], [make_line()], [label])
        self.assertEqual(result[0].verdict, HUMAN)

    def test_declared_label_with_wrong_commit_is_ignored(self):
        label = Label(path="src/a.py", line_no=1, verdict=HUMAN, commit="b" * 40)
        result = self.run_reconstruct([], [make_line()], [label])
        self.assertEqual(result[0].verdict, UNKNOWN)

    def test_text_excerpt_is_redacted(self):
        secret = "sk_synthetic_NOT_A_REAL_KEY_1234567890"
        line = make_line(text="token " + secret)
        result = self.run_reconstruct([], [line])
        self.assertNotIn(secret, result[0].text_excerpt)

    def test_commit_epoch_is_propagated(self):
        result = self.run_reconstruct([], [make_line()])
        self.assertEqual(result[0].commit_epoch, EPOCH)


class GitReaderTests(unittest.TestCase):
    def setUp(self):
        self.root = demo_root()

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_read_added_lines_from_two_commits(self):
        lines = read_added_lines(self.root, Limits(), Redactor())
        self.assertEqual(len(lines), 5)
        self.assertEqual({line.path for line in lines}, {"src/auth.py"})
        self.assertEqual(len({line.commit for line in lines}), 2)

    def test_git_never_receives_a_transcript_path(self):
        from coldcase import gitreader
        source = Path(gitreader.__file__).read_text(encoding="utf-8")
        self.assertIn("--end-of-options", source)
        self.assertIn("shell=False", source)


if __name__ == "__main__":
    unittest.main()
