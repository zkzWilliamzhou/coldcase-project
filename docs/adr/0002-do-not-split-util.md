# ADR-0002: Do not split util.py yet

Date: 2026-11-14. Status: accepted, deferred work recorded.

## Context

`util.py` holds hashing, canonical serialization, path checks, streaming limits, time
parsing and label comparison. Locality is weak, and the architecture review flagged it as
"Worth exploring".

## Decision

Do not split it in this round. The deletion test says deleting `util.py` only moves the
same functions into callers; complexity does not concentrate. Splitting would create three
seams with one adapter each, which the codebase-design rule calls hypothetical seams. No
depth would be gained.

## Revisit when

A second consumer needs a different streaming policy, a different hash backend, or a
different path-validation policy. Two adapters make the seam real and the split worth
doing.

## Consequence

A future architecture review will see this file again. Do not re-suggest the split unless
the second-adapter condition is met.
