# coldcase: approved design and plan

## 0. Classification (brainstorming skill)
Architectural path: a new project, no existing flow. The design below is the written
spec. The user explicitly ordered autonomous execution ("start working until the work
is done"), so the approval gate is satisfied by that directive and this document is the
approval artifact. No further questions were asked.

## 1. Self-grilling log (grilling skill)
Q: What is the actual job? A: Answer "which agent session, prompt and tool call produced
this line" for a commit that was made before anyone installed attribution hooks.
Q: Why is this not git-ai? A: git-ai needs agents to checkpoint while editing; it cannot
see old commits. OpenQED extracts decisions, not line ranges. Grain reads Cursor telemetry
on macOS only. Repowise infers at commit level from markers. Agent Trace is an output
schema, not a reader.
Q: What is the strongest reason this is wrong? A: The five capabilities can be piped
together from existing tools; the joint combination may not be defensible. Mitigation:
the novelty statement is falsifiable and the README states limits up front.
Q: What must never be claimed? A: That we detect AI code, prove authorship, prove a
transcript caused a commit, or that 'unknown' means human.
Q: What does 'done' mean? A: A zero-dependency offline CLI that runs end to end on a
labeled synthetic fixture, exports Agent Trace-shaped records, abstains on weak evidence,
has a hash-chained ledger that detects tampering, passes 10 review rounds, and survives
an architecture refactor with byte-identical behaviour.
Q: What is cut (YAGNI)? A: Real-time capture, cloud sync, a web UI, LLM calls, a daemon,
plugin SDK, multi-language ports, live star tracking.
Q: What is the one-line pitch? A: "Point coldcase at a repo. It finds the transcript that
wrote the line, even if the commit predates any provenance standard."
Q: What is the failure condition? A: If line attribution recall on held-out labeled
histories is near zero when agent version, file path, or edit window changes, the wedge dies.
Q: What data is honest? A: Synthetic fixtures are labeled SYNTHETIC and are used to test
the mechanism. They are never presented as real-world accuracy evidence.
Q: Can we promise 105k stars? A: No. Star counts are an external outcome. We can only
build the strongest distribution-ready artifact and say plainly that it is not guaranteed.

## 2. Prior-art verdict
PARTIALLY NOVEL, as a joint combination. Verified nearest neighbours: git-ai
(write-time line attribution, Git Notes), OpenQED (session context nuggets), Grain
(Cursor telemetry, macOS), Repowise (commit-level inference from markers), Agent Trace
(Cursor RFC v0.1.0 output schema). The defensible statement: no verified tool does
retroactive, multi-format, line-level reconstruction that emits Agent Trace-shaped
records with calibrated confidence and an explicit unknown class, sealed in a local
hash-chained ledger. This is a claim about verified evidence, not a claim about the
whole world.

## 3. Functional requirements
FR1  scan: discover transcript files under user-specified roots, read-only, no network.
FR2  parse: adapters for claude-code JSONL, codex rollout JSONL, aider Markdown,
     cursor JSONL, generic JSONL; each tolerant, each records parser version.
FR3  normalize: AgentEvent with source, observed_at, agent, model, session_id,
     file_path, operation, content_hash, prompt_ref, tool_call_id, confidence inputs.
FR4  reconstruct: align events to git diff hunks by path + exact/fuzzy content match
     + bounded time window; produce per-line verdicts ai / human / mixed / unknown.
FR5  abstain: emit unknown when evidence is missing, ambiguous, or conflicting.
FR6  blame: git-blame-like output with session, agent, model, confidence, evidence.
FR7  export: Agent Trace v0.1.0-shaped JSON records, clearly labeled as a mapping.
FR8  ledger: SQLite, append-only, SHA-256 hash chain; verify detects delete, reorder,
     edit, truncate, prefix replay.
FR9  report: standalone offline HTML + JSON + Markdown, all values HTML-escaped.
FR10 demo: one command creates a labeled synthetic repo + transcripts, runs blame,
     and prints the artifact. Labeled SYNTHETIC in the first line of output.
FR11 calibrate: evaluate attribution on labeled fixtures; report precision, recall,
     abstention rate, and confidence calibration; never present fixture numbers as
     real-world accuracy.
FR12 privacy: redact secrets, home dirs and absolute paths before any output;
     hash raw bytes before redaction; never write outside the chosen output root.

## 4. Non-functional requirements
NFR1 Python 3.10+ standard library only. No third-party runtime dependencies.
NFR2 No network calls, no telemetry, no eval/exec/pickle/yaml.load, no shell=True.
NFR3 All subprocess calls use argv lists, a known git executable, --end-of-options,
     minimal env, and a timeout.
NFR4 Hard caps on file size, line length, JSON depth, record count and total records.
NFR5 All paths resolved and checked against the canonical repo root; symlinks rejected.
NFR6 All SQL parameterized; identifiers from a fixed internal enum.
NFR7 Deterministic: hashes depend on bytes and canonical relative paths only, not mtime.
NFR8 HTML contains no inline JavaScript; all transcript-derived text is escaped.

## 5. Architecture (initial)
cli -> (scan/parsers) -> normalizer -> git reader -> matcher -> ledger ->
exporters -> report. Each stage is a module with a single public function and a
small interface. EvidenceWriter centralises every filesystem write.

## 6. Workflow and gates
See .agents/WORKFLOW.md. Gates G0..G9. Agents are dispatched for research and audit;
the manager implements and reviews. Any rejected deliverable is re-dispatched with
the defect named.

## 7. Ten review rounds
1 input handling and limits; 2 path/symlink trust; 3 subprocess and git;
4 persistence and hash chain; 5 output rendering and secret leakage;
6 determinism and resource bounds; 7 isolation and supply chain;
8 final regression + behaviour freeze; 9 every command end to end; 10 release audit after refactor. Each round: run tests, log findings in
docs/REVIEW.md, fix, re-run, and record the command output.

## 8. Behaviour freeze + architecture
After round 8, capture a byte-level behaviour snapshot (CLI outputs, JSON exports,
ledger verification, exit codes) on the frozen fixture. Then run the
improve-codebase-architecture skill, apply only deepening refactors, and re-compare
the snapshot after every step. Any difference is a regression and blocks the refactor.

## 9. Honest scope statement
105k GitHub stars is an aspiration, not a deliverable. No program built in this
sandbox can produce an external star count. What is delivered is a technically
differentiated, documented, tested, security-reviewed artifact plus the evidence
needed to judge its novelty.
