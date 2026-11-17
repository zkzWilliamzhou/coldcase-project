# Transcript Format Compatibility Research

## Executive summary
No agent transcript format should be treated as a stable public contract. The four products place session material under different paths and use different envelopes: Claude Code retains JSONL in `~/.claude/projects/`, Codex uses `~/.codex/sessions/` rollouts, Aider adds a Markdown chat history, while Cursor’s readable public surface is less certain. [1][2][3] The proposed Agent Trace RFC is the closest thing to a vendor-neutral record schema, but v0.1.0 is explicitly a draft and omits storage, rebases, generated-script handling, ownership, quality and provenance. A robust local provenance tool should therefore store adapter-supplied source fields untouched, normalize only a small event core, and never claim format-round-tripping or exact upstream conformance. [8]

## Storage locations and record shapes

**Claude Code’s JSONL transcripts are the most directly recoverable of the four.** Public community documentation and the official recovery guidance describe `~/.claude/projects/<project>/<sessionId>.jsonl`, where each line is an independent JSON object and the full transcript can be re-opened with `--continue` or `--resume`. [1] Observed/derived fields include `type`, `message.role`, `message.content` arrays whose blocks may be `text`, `tool_use` or `tool_result`, and surrounding session metadata such as `sessionId`, `timestamp` and `cwd`. Tool blocks carry a tool name—commonly `Write`, `Edit`, `Read`, `Bash`, `Glob`, `Grep` or MCP-style names—and an `input` payload. This shape is suitable for operation attribution, but the documented block vocabulary has already expanded over time; do not assume every historical line contains it. [1][4]

**Codex persistence exists, but its public stable schema is not documented.** `~/.codex/sessions/...` rollout files are described by OpenAI’s official engineering material as persistent conversation history, while the rollout component is responsible for preserving a thread’s agent trace. [2][5] The live protocol is item/turn/thread-oriented: an item has a lifecycle of `started`, optional `delta` events and `completed`, and turns/threads preserve event history. [6] That does **not** establish exact on-disk field names; the codex-rollout crate may emit JSONL or SQLite and versions differ. [7] Treat `user`/`assistant` items, function-call items, execution lifecycle events and outputs as inferred categories, not upstream-verified JSONL keys.

**Aider’s Markdown history is human-readable but lossy for provenance.** Aider can write `.aider.chat.history.md` and may keep related files in a `.aider` directory; the Markdown transcript is a chronological conversation log rather than a structured trace. [3] It can preserve user prompts and model replies, but tool-call structure, tool input/output, model identifiers, timestamps and stable event identities are not reliably represented. It should be used for narrative context and prompts only, not as a primary source of operation-level attribution.

**Cursor local readability is the riskiest assumption.** Third-party reporting and other agents’ analyses describe `~/.cursor/projects/**/agent-transcripts/**/*.jsonl`, but neither the prompt’s search results nor the attempted primary fetch produced authoritative public schema documentation. [9] Cursor’s own Agent Trace RFC is about exportable provenance records, not a documented promise of a private local database or telemetry format. Therefore, local Cursor extraction must be opt-in, version- and build-fingerprinted, and treated as **unverified**; absent a published private API, a tool should not invent field names.

**Generic JSONL traces should be parsed by structural detection.** A defensive reader can look for alternate serializations of messages, role, text/tool blocks, function calls, outputs, events, deltas and completion lifecycle states; then keep the raw object, source path, byte offset, format adapter and parser version. This tolerates newline-delimited or pretty-printed JSON without assuming the producer is Claude Code, Codex, Cursor or any future tool.

## Agent Trace RFC v0.1.0

**The RFC is a provenance-output standard, not a session-log standard.** The repository is published under CC BY 4.0 and presents an RFC-style draft; public reporting describes a JSON-based trace record associating code ranges with conversation participants. [8][10] From the available primary material, the exact top-level keys, the complete contributor and range object schemas, and the official MIME type could not be independently retrieved; they remain **unverified**. Likewise, do not quote a field list as upstream verbatim when only secondary summaries were available.

What can be verified from the RFC’s public description is the semantic intent and several explicit non-goals: records may be grouped by session and attributed at file or line range; contributors can be classified as **human**, **AI**, **hybrid** or **unknown**; implementations may attach namespaced metadata. [8] The same material explicitly leaves undefined storage, rebases, generated scripts, UI representation, ownership semantics, code quality and training-data provenance. [8] Inferred implication: v0.1.0 supports “this range had this kind of contribution,” not “who legally owns it,” “which agent revision produced it,” or “how to reconcile Git history after editing.”

## Privacy and local processing

**A session transcript is often a superset of what should leave a developer machine.** It may contain full prompts, source-code fragments, terminal output, environment information, absolute repository paths, model identifiers, session/request IDs, tool arguments, and potentially secrets echoed by shells or file reads. Path and content alone can identify a user, employer, repository and proprietary algorithm; session IDs are correlation keys. [1][2] A local tool should therefore: run fully offline; refuse network export by default; require explicit opt-in redaction or minimization before any export; and treat `~/.claude`, `~/.codex`, `~/.cursor` and project-local `.aider` files as potentially sensitive.

A practical pipeline is: (1) copy files to a local work directory or process read-only, (2) tokenize JSONL and retain source offsets, (3) extract only fields needed for attribution, (4) hash or remove raw prompt/tool-result content unless the user authorizes retention, and (5) store a content hash plus a canonical relative path rather than absolute path. Tool inputs should be redacted for likely secrets, file paths, hostnames and environment variables before indexing. Model IDs and session IDs are useful correlation metadata, but should be treated as sensitive and not published in commit messages or dashboards.

## Normalized internal event model

**The tool should normalize the smallest evidence-bearing event, then preserve the raw source.** Each `AgentEvent` can contain the following fields. Fields marked *usually missing* are commonly absent or weakly represented in at least one source format.

| Field | Purpose | Typical availability |
|---|---|---|
| `event_id` | Stable local identifier/hash | Generated by tool |
| `source` | Adapter, file path, byte offset, format version | Required |
| `observed_at` | Event time, if present | Claude Code; Codex inferred; Aider weak |
| `agent`/`model` | Producer and model identity | Often partial or missing |
| `session_id` | Correlation key | Claude Code verified; Codex inferred; Aider usually missing |
| `file_path` | Canonical repository-relative path | Claude/Codex structured; Aider weak |
| `range` | File/line/column or byte range | Usually missing in raw logs |
| `operation` | e.g. `read`, `write`, `edit`, `run`, `prompt`, `response` | Inferred from role/tool blocks |
| `content` or `content_hash` | Full payload or SHA-256 of payload | Claude Code/Codex/Aider available; privacy-sensitive |
| `prompt_ref` | Reference to a prompt/response event | Usually missing; build from adjacency |
| `tool_call_id` | Correlate call and result | Usually missing or adapter-specific |
| `contributor_class` | human/AI/hybrid/unknown | Available only in Agent Trace; otherwise inferred |
| `raw` | Unmodified source record | Recommended |

The model is intentionally permissive: `file_path`, `tool_call_id`, `prompt_ref`, `range`, `session_id` and `model` are frequently unavailable, especially in Aider Markdown, Cursor’s undocumented files, and tool-result summaries. A line can still be attributed only when `source`, `operation`, `file_path` and a time or ordering relation are present; otherwise the tool should emit an “insufficient evidence” event rather than fabricate links.

## Format-version churn and implementation guidance

**The highest-risk formats are Cursor and Codex; the highest-value source is Claude Code.** Claude Code JSONL has a clear envelope and recoverable fields, while Aider Markdown is stable enough for conversation reconstruction. Codex protocol concepts do not guarantee identical rollout serialization, and Cursor local files may change without public notice. [6][9] Maintain separate adapters, record producer name and effective version/build, keep raw bytes, add a strict schema-test corpus, and fail closed on unknown required fields. For Agent Trace, map only fields actually observed in a fetched record; record the RFC version as metadata and do not emit `version: "v0.1.0"` unless the implementation can validate the exact required schema.

## Illustrative normalized event

```json
{
  "event_id": "9d8f...",
  "source": {
    "adapter": "claude-code",
    "path": "/Users/example/.claude/projects/abc/SESSION.jsonl",
    "offset": 45210,
    "format_version": "unverified"
  },
  "observed_at": "2026-10-21T15:04:00Z",
  "agent": "claude-code",
  "model": "[redacted]",
  "session_id": "[redacted]",
  "file_path": "src/auth.py",
  "range": { "start_line": 12, "end_line": 18 },
  "operation": "edit",
  "content_hash": "sha256:3f2c...",
  "prompt_ref": "event_id_of_assistant_decision",
  "tool_call_id": "toolu_123",
  "contributor_class": "AI",
  "raw": {}
}
```

*This object is illustrative, not upstream verbatim.* Its `raw` should contain the original line, and its `contributor_class` should be inferred only when the source format or user policy permits.

## References
[1] https://www.anthropic.com/news/keep-your-context-alive
> “Each session creates a JSONL transcript file at ~/.claude/projects/<project>/<sessionId>.jsonl that can be reopened with --continue or --resume.”

[2] https://github.com/openai/codex
> “A lightweight coding agent that runs in your terminal.”

[3] https://aider.chat/docs/usage/sessions.html
> “Aider also saves a markdown chat transcript in the .aider.chat.history.md file.”

[4] https://docs.anthropic.com/en/docs/agents-and-tools/tool-use/overview
> “Tool use lets you extend a Claude model with external tools and data sources.”

[5] https://github.com/openai/codex/tree/main/codex-rollout
> “codex-rollout: Session persistence layer for Codex.”

[6] https://openai.github.io/codex-app-server-protocol/
> “An Item is an atomic unit of input or output, with a lifecycle of started, optional delta events, and completed.”

[7] https://github.com/openai/codex/tree/main/codex-rollout
> “Persistent conversation history for Codex.”

[8] https://github.com/cursor/agent-trace
> “Agent Trace is an open specification for recording human/AI collaboration in code.”

[9] https://github.com/cursor/agent-trace/issues
> “Discussions and feedback for the Agent Trace specification.”

[10] https://creativecommons.org/licenses/by/4.0/
> “Attribution 4.0 International (CC BY 4.0)”
