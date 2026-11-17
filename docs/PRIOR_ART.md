# Novelty review, version 3: evidence-only revision

## Source corrections and retractions

I retract citations [5], [8], [9], [10], and [11] from the previous reports in full. I have no retrievable primary document for `lib.rs/toolpath-codex`, `sourcepulse.org`, `opentraces.ai`, `pkg.go.dev/atb`, or `npm.io/@omegaengine/audit`; I therefore do not use them to support any factual claim. I also retract the unsupported statement that Agent Trace has progressed to schema 0.3.0. The directly retrieved Agent Trace specification identifies itself as **Version 0.1.0, Status RFC, January 2026**; no higher schema version is established here. The previous “source-status” table is replaced by the evidence statements below.

| No. | Source | Exact evidence seen | Verification status |
|---:|---|---|---|
| 1 | Claude Code, Sessions | “默认情况下,Claude Code 将文本记录存储为 JSONL” | Primary documentation retrieved |
| 2 | Aider, Git integration | “如果 aider 编写了提交中的更改,则会在 git 作者和 git 提交者姓名元数据中附加 ‘(aider)’。” | Primary documentation retrieved |
| 3 | Agent Trace specification | “Version: 0.1.0 / Status: RFC / Date: January 2026”; “unknown … Origin cannot be determined” | Primary specification retrieved |
| 4 | GitHub `n8n-io/n8n` | The retrieved repository page displays “Star 209k” and “208.6k stars” | Primary GitHub repository page retrieved |

I further retract the “1,000 labels across 30 repositories and 3 agent versions” evaluation requirement. It was a proposed protocol, not a verified requirement, and this report makes no claim about how novelty should be benchmarked. All live repository popularity figures other than n8n’s are removed; n8n’s two star values are presented only as the two numbers observed on that retrieved page.

## Answers to the five capability questions

**(a) Retroactive line attribution from preexisting transcripts: NO VERIFIED EVIDENCE.** Claude Code is verified to write JSONL transcripts containing messages, tool-use records, results, and requests, but its documentation warns that the entry format is internal and changes between versions. It is not verified to attribute individual lines in earlier commits from those files. Aider is verified to label its own commits in git author/committer metadata; this is commit-level attribution by a tool acting at commit time, not line attribution from transcripts already on disk.

**(b) One offline binary reading five named transcript formats: NO VERIFIED EVIDENCE.** No retrieved source shows a single tool that locally reads Claude Code, Codex, Aider, Cursor, and generic JSONL transcripts. Claude Code is verified to produce JSONL; no source here verifies a common reader for the full set.

**(c) Export of Agent Trace records: NO VERIFIED EVIDENCE.** Agent Trace is verified as a data specification, not a product, and its storage mechanism is implementation-defined. This establishes the record format, not a tool that emits such records.

**(d) Explicit per-line “unknown” with a calibrated confidence score: NO VERIFIED EVIDENCE.** Agent Trace defines `unknown` as “Origin cannot be determined,” but no retrieved text specifies a calibrated confidence score attached to it.

**(e) Hash-chained provenance claims: NO VERIFIED EVIDENCE.** No retrieved primary source shows a tool or the specification producing a chain of hashes over its own provenance claims.

## Novelty statement

**No verified tool does all of the following: retrospectively attribute source lines in preexisting commits from on-disk transcripts; ingest Claude Code, Codex, Aider, Cursor, and generic JSONL transcripts in one offline binary; emit Agent Trace records; report an explicit per-line “unknown” class with a calibrated confidence score; and hash-chain its provenance claims.** This statement follows directly from the five NO VERIFIED EVIDENCE answers; it is a statement about absent verified evidence, not a proof that no such implementation exists. It would be falsified by one primary-source document demonstrating every listed capability in a single tool.

## Strongest honest counter-argument

Agent Trace already defines a vendor-neutral, line-granular `unknown` category, while Claude Code and Aider preserve local records or commit metadata that could in principle be combined by a later reader. A diligent implementer might therefore reproduce parts of the proposed bundle without any one tool satisfying all five criteria. The remaining gap is thus an integration and evidence-calibration claim, not a claim that every underlying primitive is absent.
