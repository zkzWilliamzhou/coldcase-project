# coldcase

coldcase reads agent transcripts already on your disk and reconstructs
line-level attribution for a git repository. It runs offline and has no
external dependencies.

Run it on any commit, including commits made before attribution was recorded.

coldcase does not prove that an AI wrote a line. It reports a match against
a transcript, a confidence value, and the evidence it used.

Install with `pipx install coldcase`.

## What it answers

You point coldcase at a git repository and a directory of agent transcripts. It reads
the transcripts, hashes each cited line of text, reads added lines from git history, and
reports which session, agent and tool call left a matching line. Each row carries a
confidence number and the evidence that produced it.

The tool works on old commits. git-ai records attribution while an agent edits, so it has
no data for a commit made before you installed it. coldcase reads files that already sit
on your machine. See [docs/PRIOR_ART.md](docs/PRIOR_ART.md) for the comparison.

## What it cannot answer

coldcase does not detect AI-generated code. It matches source lines against text stored in
transcripts. It does not establish authorship, originality, copyright, ownership, or
training-data origin. It does not prove a transcript caused a commit. It does not capture
agents in real time. It cannot read a log format that is not listed below. A verdict of
`unknown` means coldcase found no usable transcript evidence. It does not mean a human
wrote the line. An absent transcript is not evidence that no AI was used.

Read [LIMITATIONS.md](LIMITATIONS.md) before you use the output in a review or an audit.

## 30 second demo

The demo builds a labeled synthetic repository. It prints `SYNTHETIC FIXTURE` on the first
line and writes its transcripts into `synthetic-fixtures/`. It never writes to a real editor
or agent directory. The fixture tests the mechanism. It is not evidence of recovery from
real transcripts.

```
python3 -m coldcase.demo --out /tmp/coldcase-demo
python3 -m coldcase blame --db /tmp/coldcase-demo/.coldcase/evidence.db --file src/auth.py
python3 -m coldcase export --db /tmp/coldcase-demo/.coldcase/evidence.db --format agent-trace --out trace.json
```

Open `/tmp/coldcase-demo/.coldcase/report.html` in a browser. The report is a single file
with no network requests and no JavaScript.

## Install

Python 3.10 or newer and git are required. There are no third-party runtime dependencies.

From this checkout:

```
python3 -m pip install -e .
coldcase version
```

Or run the module directly:

```
python3 -m coldcase version
```

After the package is published, `pipx install coldcase` and
`uv tool install coldcase` will work.

## Commands

| Command | What it does |
|---|---|
| `coldcase scan --repo R --transcripts T [--out-dir D]` | Parse transcripts, read git history, rebuild the evidence bundle. |
| `coldcase blame --db D [--file F] [--line N]` | Print one row per added line with verdict, confidence and evidence. |
| `coldcase export --db D --format agent-trace\|json --out F` | Write structured evidence beside the ledger. |
| `coldcase report --db D --format html\|markdown --out F` | Write a standalone report. |
| `coldcase verify --db D` | Recompute the hash chain. Exit code 1 means tampering or a missing manifest. |
| `coldcase calibrate --db D --labels L [--out F]` | Score predictions against labels you supply. |
| `coldcase demo [--out D]` | Build the synthetic fixture and run every step. |
| `coldcase version` | Print the version. |

A scan writes `evidence.db`, `evidence.head.json`, and whatever exports you request into one
bundle directory. Default bundle path is `<repo>/.coldcase`.

## Verdicts and confidence

| Verdict | Meaning |
|---|---|
| `ai` | A matching transcript line came from an AI-attributed event with corroboration. |
| `human` | A matching transcript line came from a human-attributed event, or a declared label. |
| `mixed` | Two near-equal candidates disagree about contributor class. |
| `unknown` | No match, weak match, conflicting sessions, or a time-impossible match. |

A bare content match is not enough. A verdict also needs a path match, a time window within
seven days, or another corroborating signal. coldcase refuses to attribute a commit that
predates the transcript event. When two sessions score within 0.08 of each other, the tool
abstains. The confidence value is a heuristic score, not a fitted probability and not a
legal finding. `calibrate` reports accuracy, abstention rate and a Brier score on labeled
fixtures. Those numbers measure the mechanism on the labeled data only.

## Supported transcript formats

| Adapter | Files it reads | Status |
|---|---|---|
| `claude-code` | JSONL with `message.content` text and tool_use blocks | Heuristic, tolerant |
| `codex` | rollout JSONL with tool_calls, turn and item records | Heuristic, tolerant |
| `cursor` | JSONL under an agent-transcripts path | Heuristic, unverified upstream schema |
| `aider` | `.aider.chat.history.md` Markdown | Prompts and replies only, no line ranges |
| `generic-jsonl` | Any `.jsonl` or `.json` record with text or tool blocks | Heuristic, tolerant |

Adapter detection uses file suffixes and record shape. No upstream field name is treated as
a stable contract. See [docs/TRANSCRIPT_FORMATS.md](docs/TRANSCRIPT_FORMATS.md), which marks
verified fields separately from inferred ones. coldcase never opens a path that a transcript
declares; it treats that path as an opaque label.

## Output formats

`json` exports the internal evidence record. `agent-trace` exports a documented mapping to
Agent Trace RFC v0.1.0 shape. The export says `agent-trace-0.1.0-mapping` and carries a
`spec_note` that says the upstream field shape was not independently verified. Do not
present it as certified conformance. The HTML and Markdown reports escape every
transcript-derived value.

## Privacy and security

The process makes no network calls. It does not import pickle, yaml, socket, urllib, http or
requests. It calls git with an argument list, `shell=False`, a minimal environment, a timeout
and `--end-of-options`. It caps file size, line length, JSON depth, key count and record
count. It redacts tokens, private keys, home directories and absolute repository roots before
any display value leaves the process, and hashes raw bytes before redaction. Every output
write stays inside the chosen bundle root and refuses symlinked targets.

The ledger is an append-only SHA-256 hash chain in SQLite. `verify` detects deleted rows,
reordered rows, edited records, truncation and prefix replay. It is local tamper evidence.
It is not externally anchored, so a party who can rewrite both the ledger and the head
manifest can forge it. See [docs/SECURITY_THREAT_MODEL.md](docs/SECURITY_THREAT_MODEL.md) and
[docs/adr/0003-unanchored-ledger.md](docs/adr/0003-unanchored-ledger.md).

## Development

```
python3 -m unittest discover -s tests
python3 tools/review_rounds.py
python3 tools/snapshot.py
```

The suite has 72 tests. `tools/review_rounds.py` runs ten review rounds and fails on any
round with a failing test or a missing control. `tools/snapshot.py` hashes CLI stdout and
six artifacts. The recorded digest in `docs/behaviour-freeze.json` gates refactors: the
architecture change described in [docs/ARCHITECTURE_REVIEW.md](docs/ARCHITECTURE_REVIEW.md)
was accepted only after that digest stayed byte-identical.

## License and credits

MIT. Skill definitions vendored under `.agents/skills/` carry their own upstream sources and
licenses, listed in [SKILLS.md](SKILLS.md). Research reports under `docs/` cite their sources
inline. The [PLAN.md](PLAN.md) and [.agents/WORKFLOW.md](.agents/WORKFLOW.md) record the
team gates and the self-grilling log.
