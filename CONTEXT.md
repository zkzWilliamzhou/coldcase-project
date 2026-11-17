# CONTEXT.md

Shared language for this codebase, kept deliberately short. Vocabulary comes from
`codebase-design`. Do not replace these words with "component", "service", "API" or
"boundary" in design notes.

## Vocabulary

- **module**: one Python file with a stated responsibility.
- **interface**: the public functions a caller uses.
- **depth**: how much implementation hides behind a small interface.
- **seam**: a place where one implementation could be swapped for another.
- **adapter**: a real implementation on one side of a seam. One adapter is a hypothetical
  seam; two make it real.
- **leverage**: a small amount of code that enables a large amount of behaviour.
- **locality**: things that change together live together.
- **deletion test**: delete the module. If complexity merely moves, it was shallow. If it
  concentrates, deepening pays off.

## Domain model

- **Transcript**: a file already on disk that records an agent session. It is untrusted
  input. Never opened by a path declared inside it.
- **Event**: one normalized, evidence-bearing action extracted from a transcript record.
- **Added line**: one line introduced by a git commit, with a content hash.
- **Attribution**: a verdict for one added line. Values: `ai`, `human`, `mixed`,
  `unknown`.
- **Abstention**: a deliberate `unknown` verdict with zero confidence. It is not a human
  verdict and not evidence of human authorship.
- **Ledger**: an append-only, SHA-256 hash-chained SQLite record of coldcase's own
  conclusions. It is local tamper evidence, not externally anchored proof.
- **Bundle**: the directory holding the ledger, head manifest and exported reports.
- **Fixture**: a labeled synthetic repository used to test the mechanism. It is never
  accuracy evidence about real repositories.

## Invariants

1. coldcase matches text. It does not detect AI-generated code and does not prove
   authorship.
2. Hashing depends on raw bytes and canonical relative paths only. Never mtime, ctime,
   locale, or environment.
3. Redaction happens after hashing and before any display. Raw content never leaves the
   process.
4. Every git call uses an argv list, `shell=False`, a known executable,
   `--end-of-options`, a minimal environment and a timeout.
5. Every transcript-declared path is an opaque label. It is never opened.
6. Every output write goes through one writer and stays inside the chosen bundle root.
7. Weak, conflicting, or time-impossible evidence produces `unknown`.
8. The public CLI is frozen. A behaviour snapshot gates every refactor.

## Decisions

See `docs/adr/`. Decision dates are recorded there.
