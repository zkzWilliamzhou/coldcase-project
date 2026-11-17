"""Round 10: the public behaviour is frozen. A refactor must not change one byte."""
import json
import unittest
from pathlib import Path

from tools.snapshot import compute

ROOT = Path(__file__).resolve().parents[1]


class BehaviourFreezeTests(unittest.TestCase):
    def test_snapshot_matches_recorded_digest(self):
        recorded = json.loads((ROOT / "docs" / "behaviour-freeze.json").read_text(
            encoding="utf-8"))
        current = compute()
        self.assertEqual(recorded["behavior_sha256"], current["behavior_sha256"])
        self.assertEqual(recorded["stdout_sha256"], current["stdout_sha256"])
        self.assertEqual(recorded["artifacts"], current["artifacts"])

    def test_freeze_file_is_complete(self):
        recorded = json.loads((ROOT / "docs" / "behaviour-freeze.json").read_text(
            encoding="utf-8"))
        self.assertEqual(len(recorded["artifacts"]), 6)
        self.assertIn("behavior_sha256", recorded)
        self.assertIn("stdout_bytes", recorded)


if __name__ == "__main__":
    unittest.main()
