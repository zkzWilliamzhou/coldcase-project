import os
import tempfile
import unittest
from pathlib import Path

from coldcase.config import Limits
from coldcase.errors import FilesystemBoundaryError, StructureLimitError
from coldcase.util import (canonical_json, check_json_shape, decode_display,
                           ensure_output_root, is_commit_hash, line_hashes,
                           normalize_line, parse_iso_epoch, path_label_match,
                           resolve_within, sha256_bytes, sha256_file, sha256_text,
                           validate_rel_path, write_output)


class UtilTests(unittest.TestCase):
    def test_canonical_json_is_deterministic(self):
        self.assertEqual(canonical_json({"b": 1, "a": [2, 3]}),
                         '{"a":[2,3],"b":1}')
        self.assertEqual(canonical_json({"a": 1}), canonical_json({"a": 1}))

    def test_sha256_is_stable_and_content_only(self):
        self.assertEqual(sha256_text("abc"),
                         "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
        self.assertEqual(sha256_bytes(b"abc"), sha256_text("abc"))
        self.assertNotEqual(sha256_text("abc"), sha256_text("abcd"))

    def test_normalize_line_handles_crlf_and_nul(self):
        self.assertEqual(normalize_line("x\r\n"), "x")
        self.assertEqual(normalize_line("a\x00b   "), "ab")
        self.assertEqual(line_hashes("a\n\nb\n"),
                         (sha256_text("a"), sha256_text("b")))

    def test_commit_hash_and_iso_parsing(self):
        self.assertTrue(is_commit_hash("a" * 40))
        self.assertFalse(is_commit_hash("--upload-pack=/etc/passwd"))
        self.assertIsNotNone(parse_iso_epoch("2026-01-01T00:00:00+00:00"))
        self.assertIsNone(parse_iso_epoch("not-a-date"))

    def test_json_depth_limit(self):
        node = {}
        current = node
        for _ in range(100):
            current["x"] = {}
            current = current["x"]
        with self.assertRaises(StructureLimitError):
            check_json_shape(node, Limits(max_json_depth=32))

    def test_json_key_limit(self):
        with self.assertRaises(StructureLimitError):
            check_json_shape({str(i): i for i in range(50)},
                             Limits(max_json_keys=10))

    def test_iter_limited_lines_enforces_line_cap(self):
        from coldcase.util import iter_limited_lines
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "big.jsonl"
            path.write_bytes(b"x" * 100 + b"\n")
            with self.assertRaises(StructureLimitError):
                list(iter_limited_lines(path, Limits(max_line_bytes=10)))

    def test_sha256_file_ignores_mtime(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "f"
            path.write_bytes(b"fixed bytes")
            first = sha256_file(path, Limits())
            os.utime(path, (1, 1))
            self.assertEqual(first, sha256_file(path, Limits()))

    def test_validate_rel_path_rejects_traversal_and_controls(self):
        for bad in ("../etc/passwd", "/etc/passwd", "a\x00b", "a\nb",
                    "-leading", "a\\..\\b", "C:/x"):
            with self.subTest(bad=bad), self.assertRaises(FilesystemBoundaryError):
                validate_rel_path(bad)
        self.assertEqual(validate_rel_path("src/auth.py"), "src/auth.py")

    def test_path_label_match_suffix_and_absolute(self):
        self.assertTrue(path_label_match("/home/me/repo/src/a.py", "src/a.py"))
        self.assertTrue(path_label_match("./src/a.py", "src/a.py"))
        self.assertFalse(path_label_match("src/b.py", "src/a.py"))

    def test_resolve_within_rejects_symlink_escape(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "repo"
            base.mkdir()
            outside = Path(tmp) / "outside"
            outside.write_text("x", encoding="utf-8")
            (base / "link").symlink_to(outside)
            with self.assertRaises(FilesystemBoundaryError):
                resolve_within(base, "link")

    def test_write_output_rejects_symlink_and_escape(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = ensure_output_root(Path(tmp) / "out")
            outside = Path(tmp) / "foreign"
            outside.write_text("x", encoding="utf-8")
            (root / "report.html").symlink_to(outside)
            with self.assertRaises(FilesystemBoundaryError):
                write_output(root, "report.html", "data")
            with self.assertRaises(FilesystemBoundaryError):
                write_output(root, "sub/report.html", "data")
            target = write_output(root, "ok.txt", "data")
            self.assertEqual(target.read_text(encoding="utf-8"), "data")

    def test_decode_display_strips_control_bytes(self):
        self.assertEqual(decode_display(b"a\x00b\x01c"), "abc")


if __name__ == "__main__":
    unittest.main()
