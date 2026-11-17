# ADR-0001: Extract a deep pipeline module from the CLI

Date: 2026-11-14. Status: accepted.

## Context

`cli.py` declared eight commands and performed six stages inside `cmd_scan`: path
validation, transcript discovery, git history reading, evidence matching, ledger creation
and head manifest writing. It also owned output path decisions. Its interface was nearly
as large as its implementation. The deletion test said "concentrates": deleting the module
would scatter the six-stage sequence into every caller.

## Decision

Introduce `coldcase/pipeline.py`. Its interface is `run_scan(...)` and
`write_bundle_file(...)`. It hides the six stages and all write path decisions. `cli.py`
becomes a thin adapter from argv to the module. The writer remains a hypothetical seam
because it has one adapter; no polymorphism is added.

## Constraint

No public command, argument, output schema, exit code or emitted string changes. The
frozen behaviour snapshot must stay byte-identical.

## Consequences

- Tests can call `run_scan` without constructing argv.
- Output paths have one owner, so path-validation changes land in one place.
- The command layer stops changing when a stage changes.
- One more module exists. That is a cost, accepted because depth increased.

## Verification

Recompute `tools/snapshot.py` and compare with `docs/behaviour-freeze.json`. Run the full
unit suite and all ten review rounds.
