import os
import unittest

from coldcase.config import Limits
from coldcase.matching import reconstruct
from coldcase.models import AddedLine
from coldcase.redaction import Redactor
from coldcase.util import sha256_text


class RedactionTests(unittest.TestCase):
    def test_api_key_is_redacted_with_stable_token(self):
        redactor = Redactor()
        secret = "sk_synthetic_NOT_A_REAL_KEY_1234567890"
        first = redactor.text("token " + secret)
        second = redactor.text("again " + secret)
        self.assertNotIn(secret, first)
        self.assertIn("SECRET#1", first)
        self.assertIn("SECRET#1", second)
        self.assertEqual(redactor.token_count, 1)

    def test_bearer_and_aws_key_are_redacted(self):
        redactor = Redactor()
        text = redactor.text(
            "Authorization: Bearer abcdefghijklmnop1234 and AKIAIOSFODNN7EXAMPLE")
        self.assertNotIn("abcdefghijklmnop1234", text)
        self.assertNotIn("AKIAIOSFODNN7EXAMPLE", text)

    def test_home_and_repo_roots_are_scrubbed(self):
        redactor = Redactor(home="/home/alice", roots=["/work/repo"])
        text = redactor.text("/home/alice/.ssh/config /work/repo/src/a.py")
        self.assertNotIn("/home/alice", text)
        self.assertNotIn("/work/repo", text)
        self.assertIn("~", text)
        self.assertIn(".", text)

    def test_benign_hex_and_numbers_survive(self):
        redactor = Redactor()
        benign = ("The digest is 0123456789abcdef0123456789abcdef"
                  "0123456789abcdef0123456789abcdef and 42 files changed.")
        self.assertEqual(redactor.text(benign), benign)

    def test_jwt_and_private_key_are_redacted(self):
        redactor = Redactor()
        jwt = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.abcdefghijklmnopqrstuvwxyz"
        key = "-----BEGIN RSA PRIVATE KEY-----\nMIIEowIBAAKCAQEA\n-----END RSA PRIVATE KEY-----"
        result = redactor.text(jwt + " " + key)
        self.assertNotIn(jwt, result)
        self.assertNotIn("MIIEowIBAAKCAQEA", result)

    def test_long_secret_is_not_leaked_by_excerpt_truncation(self):
        secret = "sk_live_" + "A" * 400
        text = "prefix " + secret
        line = AddedLine(commit="a" * 40, commit_epoch=0, path="src/a.py",
                         line_no=1, text=text, line_hash=sha256_text(text))
        result = reconstruct([], [], [line], Limits(), Redactor())
        self.assertNotIn(secret, result[0].text_excerpt)
        self.assertIn("SECRET#1", result[0].text_excerpt)

    def test_non_string_input_is_safe(self):
        self.assertEqual(Redactor().text(None), "")


if __name__ == "__main__":
    unittest.main()
