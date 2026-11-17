# Architecture review

Applied skill: `improve-codebase-architecture` with the `codebase-design` vocabulary.
The visual report lives outside the repository at
`/data/workspace/coldcase-architecture-review.html`; nothing from the review landed in the
source tree except this decision record.

## Constraint

Behaviour freeze in force. The frozen SHA-256 snapshot is

```
cd035460919b265af125e1ddc31cb2aaf16d3aef76521a9d92ab2a6992fadeb3
```

It covers CLI stdout and six artifacts: `trace.json`, `evidence.json`, `report.html`,
`report.md`, `calibration.json`, `evidence.head.json`. A refactor may change module
structure and internal interfaces only. Any byte difference blocks the change.

## Scope from change hotspots

The eight review rounds changed `cli.py`, `util.py`, `ledger.py`, `redaction.py` and
`report.py` most often. Only those modules went through the deletion test.

## Ranked candidates

| Rank | Module | Strength | Deletion test | Action |
|---|---|---|---|---|
| 1 | `cli.py` | Strong | Concentrates complexity | Deepened into `pipeline.py` |
| 2 | `util.py` | Worth exploring | Only moves complexity | Deferred, ADR-0002 |
| 3 | `transcripts/adapters.py` | Worth exploring | Concentrates policy, adds indirection | Deferred |
| 4 | `exporters.py` / `report.py` | Speculative | Already deep | Rejected |

### Candidate 1, applied

`cli.py` declared eight commands and also performed six stages inside `cmd_scan`:
path validation, transcript discovery, git history reading, evidence matching, ledger
creation, and head manifest writing. Its interface was nearly as large as the
implementation it hid. Deleting it would scatter those six stages into every caller, so
the deletion test said "concentrates". That is a shallow module.

The change introduces `pipeline.py`. Its interface is `run_scan(...)` plus
`write_bundle_file(...)`. It hides all six stages and all output path decisions. `cli.py`
becomes one thin adapter from argv to the module. Leverage comes from hiding six stages,
not from polymorphism: with one adapter the writer stays a hypothetical seam, which the
codebase-design rule permits.

### Candidate 2, deferred

`util.py` holds hashing, canonical serialization, path checks, streaming limits, time
parsing and label comparison. Locality is weak. But deleting it only moves the same
functions, so there is no concentration. Splitting it would create three seams with one
adapter each, three hypothetical seams and no depth gain. Revisit when a second consumer
needs a different streaming policy or hash backend. ADR-0002 records the rejection.

### Candidate 3, deferred

`_parse_jsonl` and the Aider Markdown reader repeat the same line, record and byte budget
loop. A shared loop needs a callback to absorb two record shapes. That callback is a
second adapter and would make the seam real, but adds indirection to the hottest input
path. Deferred until a third transcript shape appears.

### Candidate 4, rejected

`exporters.py` and `report.py` already hide their escaping rules behind one small call
each. Their output shapes differ (JSON versus HTML text nodes). Merging would widen a
small interface rather than narrow it.

## Self-grilling loop

The user pre-authorized autonomous execution, so the manager ran the grilling loop and
recorded it here instead of stopping for a question.

Q: Which candidate gives depth without touching public behaviour? A: Candidate 1. It moves
code between modules and keeps every string, schema and exit code.

Q: Why not split `util.py` too? A: One adapter per new seam means three hypothetical seams.
The deletion test says no concentration. That is a hypothetical refactor, not a deepening.

Q: What would make this refactor a failure? A: Any change in the frozen snapshot digest,
even one byte in a report. A new import cycle, a new third-party dependency, or a public
signature change also fails.

Q: What is the smallest proof? A: Recompute the snapshot after the edit and compare the
digest. Then run the full unit suite and all ten review rounds.

Q: What did we not check? A: Performance on a repository with 500 commits, and behaviour
on a Windows filesystem. Both are listed in LIMITATIONS.md.

## Decisions

- ADR-0001: extract `pipeline.py`, keep `cli.py` as a thin adapter.
- ADR-0002: do not split `util.py` until a second adapter exists.
- ADR-0003: keep the local hash chain unanchored and document the limit instead of adding
  an external trust dependency.

## Outcome

Recorded after verification in `docs/REVIEW.md` and `docs/behaviour-freeze.json`.
