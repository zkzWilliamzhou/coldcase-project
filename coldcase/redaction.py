"""Value-only secret redaction applied to display strings.

Raw bytes are always hashed BEFORE redaction. Redaction never changes the
canonical byte stream used for content hashes. Replacement tokens are stable
within one run so an investigator can correlate without seeing the secret.
"""
from __future__ import annotations

import os
import re
from typing import Iterable

_PATTERNS = (
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"(?i)\bsk[-_][A-Za-z0-9_\-]{12,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9\-]{10,}\b"),
    re.compile(r"\beyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\b"),
    re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._\-]{12,}\b"),
    re.compile(r"(?i)\b(?:api[_-]?key|access[_-]?token|secret|password|passwd|pwd)\s*[:=]\s*[\"']?[A-Za-z0-9._\-/+=]{12,}"),
    re.compile(r"(?i)\bhttps?://[^\s/@]+:[^\s/@]+@"),
)


class Redactor:
    def __init__(self, home: str | None = None, roots: Iterable[str] = ()) -> None:
        self._tokens: dict[str, str] = {}
        self._home = os.path.abspath(home or os.path.expanduser("~"))
        self._roots = sorted((os.path.abspath(r) for r in roots), key=len, reverse=True)

    def text(self, value: str) -> str:
        if not isinstance(value, str):
            return ""
        result = value
        for pattern in _PATTERNS:
            def replace(match: re.Match) -> str:
                raw = match.group(0)
                if raw not in self._tokens:
                    self._tokens[raw] = "SECRET#%d" % (len(self._tokens) + 1)
                return self._tokens[raw]
            result = pattern.sub(replace, result)
        for root in self._roots:
            if root and root != os.sep:
                result = result.replace(root, ".")
        if self._home and self._home != os.sep:
            result = result.replace(self._home, "~")
        return result

    @property
    def token_count(self) -> int:
        return len(self._tokens)


def redact_text(value: str, redactor: Redactor) -> str:
    return redactor.text(value)
