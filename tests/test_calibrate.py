import unittest

from coldcase.calibrate import calibrate


class CalibrationTests(unittest.TestCase):
    def test_basic_metrics(self):
        attrs = [
            {"path": "a.py", "line_no": 1, "verdict": "ai", "confidence": 0.9, "commit_epoch": 1},
            {"path": "a.py", "line_no": 2, "verdict": "unknown", "confidence": 0.0, "commit_epoch": 1},
            {"path": "a.py", "line_no": 3, "verdict": "human", "confidence": 0.0, "commit_epoch": 1},
        ]
        labels = [
            {"path": "a.py", "line_no": 1, "verdict": "ai"},
            {"path": "a.py", "line_no": 2, "verdict": "human"},
            {"path": "a.py", "line_no": 3, "verdict": "human"},
        ]
        result = calibrate(attrs, labels)
        self.assertEqual(result["labeled_lines"], 3)
        self.assertEqual(result["matched_lines"], 3)
        self.assertEqual(result["correct"], 2)
        self.assertEqual(result["accuracy_on_matched"], 0.6667)
        self.assertEqual(result["abstention_rate"], 0.3333)
        self.assertTrue(result["synthetic_or_user_supplied"])
        self.assertIn("not real-world accuracy", result["note"])

    def test_latest_commit_wins_for_duplicate_line(self):
        attrs = [
            {"path": "a.py", "line_no": 1, "verdict": "unknown", "confidence": 0.0, "commit_epoch": 1},
            {"path": "a.py", "line_no": 1, "verdict": "ai", "confidence": 0.8, "commit_epoch": 2},
        ]
        labels = [{"path": "a.py", "line_no": 1, "verdict": "ai"}]
        result = calibrate(attrs, labels)
        self.assertEqual(result["matched_lines"], 1)
        self.assertEqual(result["correct"], 1)

    def test_invalid_labels_are_ignored(self):
        result = calibrate([], [{"path": "a.py", "line_no": "x", "verdict": "bogus"}])
        self.assertEqual(result["labeled_lines"], 0)
        self.assertEqual(result["accuracy_on_matched"], 0.0)


if __name__ == "__main__":
    unittest.main()
