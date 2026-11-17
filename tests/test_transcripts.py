import json
import shutil
import tempfile
import unittest
from pathlib import Path

from coldcase.config import Limits
from coldcase.errors import StructureLimitError
from coldcase.redaction import Redactor
from coldcase.transcripts import parse_all
from coldcase.util import sha256_text


def _line(record):
    return json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n"


class TranscriptTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="coldcase-transcripts-")
        self.root = Path(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_all_adapters_and_labels(self):
        claude = {"type": "assistant", "sessionId": "s1",
                  "timestamp": "2026-01-01T00:00:00+00:00",
                  "message": {"role": "assistant", "content": [{
                      "type": "tool_use", "name": "Write", "id": "t1",
                      "input": {"file_path": "src/a.py", "content": "alpha\nbeta\n"},
                  }]}}
        (self.root / "session.jsonl").write_text(_line(claude), encoding="utf-8")

        codex = {"type": "turn", "thread_id": "th1",
                 "timestamp": "2026-01-01T00:00:01+00:00",
                 "tool_calls": [{"name": "apply_patch", "id": "c1",
                                 "arguments": {"path": "src/b.py",
                                               "content": "gamma\n"}}]}
        (self.root / "rollout-1.jsonl").write_text(_line(codex), encoding="utf-8")

        (self.root / ".aider.chat.history.md").write_text(
            "> fix the bug\nApplied edit to src/c.py\n", encoding="utf-8")

        (self.root / "labels.jsonl").write_text(_line({
            "type": "marker",
            "coldcase_label": {"path": "src/a.py", "line_no": 3,
                               "verdict": "human", "commit": ""},
        }), encoding="utf-8")

        (self.root / "broken.jsonl").write_text("{not json}\n", encoding="utf-8")

        result = parse_all(self.root, Limits(), Redactor())
        self.assertGreaterEqual(result.stats["files_scanned"], 5)
        self.assertEqual(result.stats["declared_labels"], 1)
        self.assertGreaterEqual(result.stats["malformed_lines"], 1)
        for adapter in ("claude-code", "codex", "aider", "generic-jsonl"):
            self.assertIn(adapter, result.stats["adapters_used"])
        all_hashes = [h for event in result.events for h in event.line_hashes]
        self.assertIn(sha256_text("alpha"), all_hashes)
        self.assertIn(sha256_text("beta"), all_hashes)
        self.assertIn(sha256_text("gamma"), all_hashes)
        self.assertTrue(any(e.contributor_class == "human" and e.operation == "prompt"
                            for e in result.events))

    def test_deeply_nested_json_is_rejected(self):
        node = {}
        current = node
        for _ in range(200):
            current["x"] = {}
            current = current["x"]
        (self.root / "deep.jsonl").write_text(_line(node), encoding="utf-8")
        with self.assertRaises(StructureLimitError):
            parse_all(self.root, Limits(max_json_depth=32), Redactor())

    def test_nested_tool_arguments_are_depth_limited(self):
        node = {}
        current = node
        for _ in range(200):
            current["x"] = {}
            current = current["x"]
        record = {"type": "assistant", "message": {"role": "assistant", "content": [{
            "type": "tool_use", "name": "Write", "id": "t1",
            "arguments": json.dumps(node, separators=(",", ":")),
        }]}}
        (self.root / "nested.jsonl").write_text(_line(record), encoding="utf-8")
        with self.assertRaises(StructureLimitError):
            parse_all(self.root, Limits(max_json_depth=32), Redactor())

    def test_oversized_file_is_rejected(self):
        (self.root / "huge.jsonl").write_bytes(b"x" * 4096 + b"\n")
        with self.assertRaises(StructureLimitError):
            parse_all(self.root, Limits(max_file_bytes=1024), Redactor())

    def test_symlinked_transcript_file_is_skipped(self):
        outside = Path(tempfile.mkdtemp(prefix="coldcase-outside-"))
        try:
            target = outside / "secret.jsonl"
            target.write_text(_line({"type": "user", "message": {"role": "user",
                                     "content": "hello"}}), encoding="utf-8")
            (self.root / "link.jsonl").symlink_to(target)
            result = parse_all(self.root, Limits(), Redactor())
            self.assertEqual(result.stats["files_scanned"], 0)
        finally:
            shutil.rmtree(outside, ignore_errors=True)

    def test_prompt_secrets_are_redacted_in_excerpts(self):
        record = {"type": "user", "message": {"role": "user",
                  "content": "key sk_synthetic_NOT_A_REAL_KEY_1234567890"}}
        (self.root / "s.jsonl").write_text(_line(record), encoding="utf-8")
        result = parse_all(self.root, Limits(), Redactor())
        self.assertTrue(result.events)
        for event in result.events:
            self.assertNotIn("sk_live_ABCDEF", event.excerpt)


if __name__ == "__main__":
    unittest.main()
