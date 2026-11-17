"""Typed errors. Callers must handle these rather than catching Exception."""


class ColdcaseError(Exception):
    pass


class FilesystemBoundaryError(ColdcaseError):
    pass


class StructureLimitError(ColdcaseError):
    pass


class TranscriptError(ColdcaseError):
    pass


class GitError(ColdcaseError):
    pass


class LedgerError(ColdcaseError):
    pass
