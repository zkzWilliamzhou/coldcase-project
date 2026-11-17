# Limitations

Read this before you use coldcase output in a code review, an incident report, or an audit.

## What a verdict means

coldcase compares a source line's SHA-256 hash against hashes of text found in agent
transcripts. It reports a match, a heuristic confidence number, and the evidence it used.
It does not detect AI-generated code, does not establish authorship, and does not prove that
a transcript produced a commit. A paste from a chat window, a copied snippet, and an agent
edit can produce the same line. `unknown` means no usable evidence was found. It does not
mean a human wrote the line.

## Evidence boundaries

- Only transcript formats in the README table are read. SQLite-only stores, proprietary
  binary logs and encrypted stores produce no evidence.
- A transcript must still exist on disk. If a user deleted the session, coldcase cannot
  reconstruct it.
- Rebased, squashed, amended or moved lines may match the wrong commit. The git reader uses
  `git show --unified=0` and does not track renames across commits.
- The time window is seven days. Events outside it can still get a path corroboration, but
  lose the time signal.
- A commit that predates a transcript event is never attributed to that event.
- When two sessions score within 0.08 of each other, coldcase abstains.
- Declared labels in a transcript are treated as assertions, not independent proof.

## Confidence

The confidence value is a weighted heuristic. It is not a fitted probability, not calibrated
against production repositories, and not a compliance finding. `calibrate` reports accuracy,
abstention rate and a Brier score on labeled fixtures. Those numbers describe the mechanism
on the labeled data only. The project has no measured accuracy on real, held-out histories.
Do not quote a confidence number as a probability that an AI wrote a line.

## Agent Trace export

The export is labeled `agent-trace-0.1.0-mapping`. It follows the documented shape of the
Cursor Agent Trace RFC v0.1.0, but this build did not independently verify the exact upstream
field schema. Do not describe it as certified conformance. Storage, rebase handling and
generated-script handling are undefined in the RFC and remain undefined here.

## Ledger

The hash chain detects local tampering. It is not externally anchored. Anyone who can rewrite
both `evidence.db` and `evidence.head.json` can forge the chain. `verify` prints the scope
limitation. For legal-grade evidence, add an external anchor through a separate, explicit
opt-in process and update ADR-0003.

## Privacy

Redaction is pattern-based. It catches common token shapes, bearer values, AWS keys, GitHub
tokens, JWTs and private key blocks. It can miss an unusual secret format and can over-redact
a long alphanumeric identifier. Review exports before sharing them. Raw transcript bytes are
hashed before redaction and never written to the bundle. Absolute paths are scrubbed from
display values, but the repository file names and relative paths remain by design.

## Performance and platforms

The scan reads at most 500 commits, 20,000 transcript files, 256 MiB total transcript bytes
and 64 MiB per file. A repository with more than 500 commits is truncated to the newest 500.
Tests run on Linux with Python 3.10. Windows filesystem semantics, symlink behaviour and
`O_NOFOLLOW` are not verified here. macOS is not verified here.

## Not verified

- Performance on a repository with 500 commits.
- Accuracy on real, independently labeled multi-agent histories.
- Behaviour on Windows and macOS filesystems.
- Rendering of the HTML report in more than one browser engine.
- Compatibility with future transcript format versions.

## Star count

105,000 GitHub stars is an aspiration, not a property of this program. A star count is an
external outcome that depends on distribution, timing, maintainers and users. See
[docs/POSITIONING.md](docs/POSITIONING.md) for the honest assessment.
