# Review log

Ten review rounds. Each round names what was checked, what failed, what changed, and the
command that proved the change. The executable checklist is
`python3 tools/review_rounds.py`. Its output is in `docs/review-rounds.log`.

Final state: 72 unit tests pass, 10 of 10 rounds pass, and the behaviour snapshot is
byte-identical before and after the architecture refactor.

## Rejected agent deliverables

The manager sent four research deliverables back before implementation started.

| Agent | Defect found | Action |
|---|---|---|
| Ideation Critic v1 | Cited a git-ai fork as the canonical repository and a third-party site as the Agent Trace spec. | Rejected. Re-audit with canonical sources. |
| Ideation Critic v2 | Cited five sources that could not be retrieved, claimed a schema 0.3.0 upgrade without a primary source, and self-certified its own citations as VERIFIED. | Rejected. v3 retracted the citations and classified each capability as NO VERIFIED EVIDENCE. |
| Product Lead v1 | Used two unverifiable statistics and a mirror for the canonical spec. | Rejected. v2 removed both numbers and fixed the source. |
| Security Auditor v1 | Invented CVE-2026-78679 and cited three weak blogs. | Rejected. v2 deleted the CVE, moved to primary Python, OWASP and Git documentation, and downgraded impractical controls. |

Accepted reports live under `docs/` with their retractions recorded in
`docs/PRIOR_ART.md`.

## Defects found during implementation

Seven tests failed on the first full run. Each failure names a real or expected control.

| Test | Finding | Fix |
|---|---|---|
| `test_secret_never_reaches_exports` | The token regex matched `sk-` but not `sk_live_`. A real key reached `evidence.json`. | Regex changed to `(?i)\bsk[-_][A-Za-z0-9_\-]{12,}\b`. |
| `test_api_key_is_redacted_with_stable_token` | Same root cause. | Same fix. |
| `test_prompt_secrets_are_redacted_in_excerpts` | Same root cause in transcript excerpts. | Same fix. |
| `test_text_excerpt_is_redacted` | Same root cause in attribution excerpts. | Same fix. |
| `test_html_escapes_all_transcript_derived_values` | `html.escape` left `onerror=alert` verbatim in a text node. | Added `_esc`, which escapes `=` as `&#61;` in addition to standard escaping. |
| `test_json_export_contains_counts_and_disclaimer` | Test fixture omitted the `disclaimer` key that the scan actually writes. | Fixed the fixture, not the program. |
| `test_no_forbidden_constructs` | The static rule banned the name `compile`, so the safe call `re.compile` tripped it. | Narrowed the rule to `eval`, `exec`, `system`, `popen`. |

Nine logic defects were found by reading the first end-to-end demo output:

1. A commit made before the transcript event was credited to that event. Added an explicit
   predates rejection and reduced the clock skew allowance from 300 s to 30 s.
2. `mixed` was unreachable because the ambiguous-session check ran first. Reordered the
   checks so disagreeing contributor classes produce `mixed` and same-class multi-session
   collisions still abstain.
3. Calibration counted one line once per commit, so `matched_lines` exceeded
   `labeled_lines`. It now scores only the most recent attribution for each (path, line).
4. Declared labels applied to every commit. Labels now carry an optional `commit` filter.
5. `_out_name` rejected a harmless `./` prefix. Fixed the parent comparison.
6. `blame` did not show which commit a row came from. Added a short hash column.
7. Excerpts were truncated before redaction, so a 400-character key could survive the cut.
   Redaction now runs on the full display value before truncation.
8. `demo.run` would delete any directory passed to `--out`. Added a synthetic marker file,
   a forbidden-root check, and a refusal for non-empty unmarked directories.
9. Ledger `append_many` had no rollback on a failed insert. Added `BEGIN IMMEDIATE` plus
   rollback on exception.

## Round 1: input handling and resource limits

Checked: streaming JSONL reader, per-file byte cap, per-line byte cap, total byte cap, JSON
depth and key limits, record and event caps, invalid UTF-8 and NUL handling.

Finding: a tool call whose `arguments` field contained a JSON string bypassed the depth
check, because `check_json_shape` only ran on the outer record. Fix: `_parse_arguments` now
calls `check_json_shape(parsed, limits)` on the decoded object. Regression test:
`test_nested_tool_arguments_are_depth_limited`.

Pass: 19 tests. Control present: `check_json_shape(parsed, limits)` in
`coldcase/transcripts/base.py`.

## Round 2: path and symlink trust

Checked: transcript-declared paths stay opaque, symlinked transcript files are skipped,
symlinked output is refused, output files resolve inside the bundle root, path labels reject
traversal, absolute paths and control characters, and the demo cannot delete a foreign
directory.

Findings: (a) writes used plain `open`, which follows a symlink swapped after the check;
(b) the demo deleted arbitrary directories; (c) path labels kept `..` components. Fixes:
`O_NOFOLLOW` on output writes, marker guard plus forbidden roots in `demo.run`, and
`sanitize_label` now drops `.` and `..` parts.

Pass: 4 tests. Controls: `O_NOFOLLOW` and `synthetic marker`.

## Round 3: subprocess and git

Checked: every git call uses an argv list, `shell=False`, a resolved git executable,
`--end-of-options`, `GIT_CONFIG_NOSYSTEM`, `GIT_TERMINAL_PROMPT=0`, a 20 s timeout and a
minimal environment. A filename beginning with `--upload-pack=` was committed and read
without being parsed as an option.

Finding: none in this round. The controls were present from the first implementation.

Pass: 2 tests.

## Round 4: persistence and hash chain

Checked: parameterized SQL, fixed identifier schema, read-only open of foreign databases,
append-only writes, and verification of deletion, modification, reordering, truncation and
prefix replay against the head manifest.

Finding: no rollback on a failed multi-record append. Fix recorded above. A second check
rejects an `entries` table whose column list differs from the fixed tuple.

Pass: 8 tests.

## Round 5: output rendering and secret leakage

Checked: HTML escaping, no inline JavaScript, no `javascript:` context, Markdown escaping,
Agent Trace mapping label, JSON counts, deterministic exports, and secret redaction across
every display surface.

Findings: the `sk_live_` regex, the `=` escaping gap, and truncate-before-redact. All three
fixed above. An end-to-end test commits a source line containing a live-shaped key and
asserts the key appears in neither `evidence.json` nor `report.html`, while `SECRET#1`
does appear.

Pass: 14 tests.

## Round 6: determinism and resources

Checked: hashes depend on bytes and canonical relative paths only, `touch` and `LC_ALL`
changes do not change a digest, two consecutive demo runs produce identical stdout and
artifact bytes, and calibration reports the same numbers on the same fixture.

Finding: Calibration double counting, fixed in the logic defects listed above.

Pass: 5 tests.

## Round 7: isolation and supply chain

Checked: an AST scan rejects `pickle`, `marshal`, `yaml`, `socket`, `urllib`, `http`,
`requests`, `httpx`, `telnetlib`, `ftplib`, `eval`, `exec`, `system`, `popen` and any
`shell=True`; a scan runs with `socket.socket` and `socket.create_connection` replaced by
functions that raise; the CLI catches `sqlite3.Error` instead of printing a traceback.

Finding: none in this round. Optional hardening (seccomp, import hooks, `-I`, strace) is
documented as optional in `docs/SECURITY_THREAT_MODEL.md`, not treated as a release blocker.

Pass: 2 tests.

## Round 8: final regression and behaviour freeze

Checked: the whole demo pipeline produces all artifacts, matching verdicts stay stable, and
calibration numbers stay stable. The behaviour snapshot was captured to
`docs/behaviour-freeze.json` with digest
`cd035460919b265af125e1ddc31cb2aaf16d3aef76521a9d92ab2a6992fadeb3`.

Pass: 14 tests.

## Architecture refactor under the freeze

The `improve-codebase-architecture` skill and the `codebase-design` vocabulary produced a
ranked report at `/data/workspace/coldcase-architecture-review.html`. Candidate 1
(`cli.py` is shallow) was applied: `coldcase/pipeline.py` now hides the six-stage scan
pipeline behind `run_scan`, and `cli.py` is a thin adapter. Decisions are in
`docs/ARCHITECTURE_REVIEW.md`, `CONTEXT.md` and `docs/adr/`.

Verification: `python3 tools/snapshot.py` after the refactor returned
`cd035460919b265af125e1ddc31cb2aaf16d3aef76521a9d92ab2a6992fadeb3`. CLI stdout, all six
artifacts, all verdicts, all confidence numbers, all schemas and all exit codes are
byte-identical. No function of the program changed.

## Round 9: functional requirements, every command end to end

Checked: all eight commands run on the synthetic fixture, `blame` prints eight tab-separated
columns, `verify` prints `"ok":true`, `version` prints the version, an unsupported format
exits 2, and a missing database returns 2 rather than a traceback.

Finding: `blame` was expected to print nine columns; the format has nine values but eight
tab-separated fields. Fixed the assertion. An unsupported `--format` value is rejected by
argparse with `SystemExit(2)` before `main` can return a code; the test now asserts that
exit code.

Pass: 6 tests.

## Round 10: release audit

Checked: the recorded snapshot matches a fresh run, no forbidden constructs exist, no secret
reaches exports, ADR-0001 is present, and the freeze digest is recorded.

Finding: none. All four tests pass.

Pass: 4 tests.

## Final command output

```
$ python3 -m unittest discover -s tests
Ran 72 tests in 0.980s
OK

$ python3 tools/review_rounds.py
TOTAL: 10/10 rounds passed
```
