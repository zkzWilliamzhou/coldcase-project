"""Hard resource limits and scoring thresholds.

Every limit is a release blocker: an input that exceeds it is rejected rather
than partially processed. Limits are deliberately conservative because the
input is untrusted transcript data.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Limits:
    max_file_bytes: int = 64 * 1024 * 1024
    max_line_bytes: int = 1024 * 1024
    max_total_bytes: int = 256 * 1024 * 1024
    max_json_depth: int = 64
    max_json_keys: int = 4096
    max_records: int = 200_000
    max_events: int = 200_000
    max_files: int = 20_000
    max_excerpt_chars: int = 240
    max_path_chars: int = 4096
    max_commits: int = 500
    time_window_seconds: int = 7 * 24 * 3600
    clock_skew_seconds: int = 30
    min_confidence: float = 0.55
    ambiguity_margin: float = 0.08
    git_timeout_seconds: int = 20


DEFAULT_LIMITS = Limits()
