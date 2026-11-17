import json
import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path

from coldcase.ledger import Ledger
from coldcase.util import ensure_output_root


def fresh(tmp):
    root = ensure_output_root(Path(tmp) / "out")
    db = root / "evidence.db"
    ledger = Ledger(db, create=True)
    head = ledger.append_many([
        {"kind": "meta", "n": 0},
        {"kind": "attribution", "n": 1},
        {"kind": "attribution", "n": 2},
    ])
    ledger.write_head(root, head, 3)
    ledger.close()
    return root, db, root / "evidence.head.json"


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="coldcase-ledger-")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_clean_chain_verifies(self):
        root, db, head = fresh(self.tmp)
        ledger = Ledger(db, create=False)
        result = ledger.verify(head)
        ledger.close()
        self.assertTrue(result["ok"], result["issues"])
        self.assertEqual(result["count"], 3)

    def test_sql_injection_string_is_stored_as_literal(self):
        root = ensure_output_root(Path(self.tmp) / "out2")
        db = root / "evidence.db"
        ledger = Ledger(db, create=True)
        hostile = "1' UNION SELECT name FROM sqlite_master;--"
        ledger.append_many([{"kind": "attribution", "id": hostile}])
        ledger.close()
        ledger = Ledger(db, create=False)
        records = ledger.all_records()
        ledger.close()
        self.assertEqual(records[0]["id"], hostile)

    def test_deleted_row_is_detected(self):
        root, db, head = fresh(self.tmp)
        connection = sqlite3.connect(str(db))
        connection.execute("DELETE FROM entries WHERE seq=2")
        connection.commit()
        connection.close()
        ledger = Ledger(db, create=False)
        result = ledger.verify(head)
        ledger.close()
        self.assertFalse(result["ok"])
        self.assertTrue(any("seq-gap" in i or "prev-hash" in i
                            for i in result["issues"]))

    def test_modified_record_is_detected(self):
        root, db, head = fresh(self.tmp)
        connection = sqlite3.connect(str(db))
        connection.execute("UPDATE entries SET canonical_record=? WHERE seq=3",
                           (json.dumps({"kind": "attribution", "n": 999}),))
        connection.commit()
        connection.close()
        ledger = Ledger(db, create=False)
        result = ledger.verify(head)
        ledger.close()
        self.assertFalse(result["ok"])
        self.assertTrue(any("record-hash-mismatch" in i for i in result["issues"]))

    def test_reordered_chain_is_detected(self):
        root, db, head = fresh(self.tmp)
        connection = sqlite3.connect(str(db))
        connection.execute("UPDATE entries SET prev_hash=? WHERE seq=2", ("f" * 64,))
        connection.commit()
        connection.close()
        ledger = Ledger(db, create=False)
        result = ledger.verify(head)
        ledger.close()
        self.assertFalse(result["ok"])
        self.assertTrue(any("prev-hash-mismatch" in i for i in result["issues"]))

    def test_truncation_is_detected(self):
        root, db, head = fresh(self.tmp)
        connection = sqlite3.connect(str(db))
        connection.execute("DELETE FROM entries WHERE seq>1")
        connection.commit()
        connection.close()
        ledger = Ledger(db, create=False)
        result = ledger.verify(head)
        ledger.close()
        self.assertFalse(result["ok"])
        self.assertTrue(any("count-mismatch" in i for i in result["issues"]))

    def test_prefix_replay_is_detected(self):
        root, db, head = fresh(self.tmp)
        connection = sqlite3.connect(str(db))
        rows = connection.execute(
            "SELECT seq, prev_hash, canonical_record, record_hash FROM entries "
            "ORDER BY seq LIMIT 2").fetchall()
        connection.close()
        replay_root = ensure_output_root(Path(self.tmp) / "replay")
        replay_db = replay_root / "evidence.db"
        other = Ledger(replay_db, create=True)
        other.close()
        connection = sqlite3.connect(str(replay_db))
        for row in rows:
            connection.execute(
                "INSERT INTO entries (seq, prev_hash, canonical_record, record_hash) "
                "VALUES (?, ?, ?, ?)", row)
        connection.commit()
        connection.close()
        ledger = Ledger(replay_db, create=False)
        result = ledger.verify(head)
        ledger.close()
        self.assertFalse(result["ok"])
        self.assertTrue(any("count-mismatch" in i or "head-mismatch" in i
                            for i in result["issues"]))

    def test_missing_manifest_is_reported(self):
        root, db, head = fresh(self.tmp)
        head.unlink()
        ledger = Ledger(db, create=False)
        result = ledger.verify(head)
        ledger.close()
        self.assertFalse(result["ok"])
        self.assertIn("manifest-missing", result["issues"])


if __name__ == "__main__":
    unittest.main()
