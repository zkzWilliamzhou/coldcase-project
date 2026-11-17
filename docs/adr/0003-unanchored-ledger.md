# ADR-0003: Keep the local hash chain unanchored

Date: 2026-11-14. Status: accepted.

## Context

The ledger detects deletion, reordering, modification, truncation and prefix replay of
coldcase's own conclusions. Users may read that as legal-grade evidence. It is not. A party
who can rewrite both the ledger and `evidence.head.json` can forge the chain.

## Decision

Keep the chain local. Document the limit in the README, in `verify` output, in the HTML
report and in `LIMITATIONS.md`. Do not add a transparency log, a signing service, or a
network call. Those need an external trust dependency and break the offline, zero-dependency
contract.

## Consequence

`verify` prints `scope: local tamper evidence only; no external anchor`. Any future claim
that coldcase proves provenance to a third party must first change this ADR and add an
explicit opt-in anchor.
