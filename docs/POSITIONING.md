# coldcase positioning

## Pitches, ranked

1. **"Point coldcase at a repo. It finds the transcript that wrote the line, even if the commit predates any provenance standard."**
   This is the winner. It names an artifact, a verb, and a condition that the alternatives do not claim. git-ai records attribution at commit time and stores it in Git Notes [1]. coldcase reads what is already on disk, so it works where git-ai has nothing to read and Agent Trace has nothing to receive [2]. The verdict is only as good as the transcript and the match.

2. **"coldcase turns leftover agent logs into Agent Trace records."**
   This names the standard and the export, which helps the tool enter a known ecosystem instead of inventing one. Agent Trace is an open RFC and its minimum valid record is JSON [2]. The export is not where the user starts.

3. **"Free, offline, zero dependencies. Run it on an air-gapped laptop in under 10 seconds."**
   This is an acquisition line, not a growth line. Keep it for the install section, not the headline.

## The 30 second demo

No AI setup is required. The repository bundles a script that creates a temporary git repository, writes a transcript in a documented synthetic format, and links two quoted lines to it. The script must print SYNTHETIC FIXTURE in its first line and write transcripts under a directory named `synthetic-fixtures/`. It must not write to any real editor or agent directory.

```
python -m coldcase.demo
cd /tmp/coldcase-demo-$$
coldcase blame src/auth.py --line 14
coldcase export --format agent-trace --out trace.json
```

The artifact is a single JSON file, `trace.json`, plus terminal output containing the file path, the line range, the source label `synthetic-fixtures/`, and a confidence value between 0 and 1. The confidence must appear as a number, not as "high" or "low".

This is honest because the fixture is explicitly synthetic and the output preserves that label. It demonstrates parsing and scoring against a known input; it does not demonstrate recovery of a real transcript or attribution of real code. A real run uses the same commands, minus the fixture generation step.

## README outline and opening

1. What coldcase answers
2. What it cannot answer
3. Supported and unsupported transcript formats
4. Install: `pipx install coldcase`, `uv tool install coldcase`, or one file download
5. 30 second demo
6. CLI reference: `coldcase blame`, `coldcase scan`, `coldcase export`
7. Output schema and confidence model
8. CI integration
9. Compatibility and limitations
10. Security, privacy, and data handling
11. Contributing
12. Roadmap
13. License

```
# coldcase

coldcase reads agent transcripts already on your disk and reconstructs
line-level attribution for a git repository. It runs offline and has no
external dependencies.

Run it on any commit, including commits made before attribution was recorded.

coldcase does not prove that an AI wrote a line. It reports a match against
a transcript, a confidence value, and the evidence it used.

Install with `pipx install coldcase`.
```

## Compatibility and limitations

| Area | Supported | Unsupported | Consequence |
|---|---|---|---|
| Input | JSONL and JSON transcripts with file paths and quoted text | SQLite-only stores, proprietary binary logs | coldcase reports no transcript evidence |
| Git history | Commits, diffs, line ranges | Rebased histories, copied or moved lines | attribution may follow the wrong commit |
| Output | Agent Trace JSON, JSONL, terminal output | Real-time agent capture | it reconstructs after the fact, not during the session |
| Classification | ai, human, mixed, unknown | None | `unknown` is the default when no transcript matches |
| Result | A match score, evidence path, range | A legal conclusion | it cannot prove copyright, ownership, or training-data origin |

`unknown` means that coldcase found no transcript evidence for the requested range under the current configuration. It does not mean a human wrote the line.

## Distribution factors

| Factor | Choice for coldcase | Reason |
|---|---|---|
| License | MIT | MIT keeps the project legible to the broadest set of internal legal reviews and permits vendoring into closed source products. This is a judgement, not a measured preference. |
| Install | `pipx install coldcase` plus a single downloadable Python file | No build step, no Rust toolchain, no Node |
| CI | Non-blocking scan job and a separate optional exit-code gate | Prevents a low-confidence tool from becoming a mandatory failure |
| Specification | Export Agent Trace 0.1.0 JSON; keep the internal schema separate | Agent Trace is an open, vendor-neutral RFC released under CC BY 4.0 [2] |
| Docs | One page per CLI command and one limitations page | A user must predict the answer before installing |
| Issue triage | Label reports `transcript-format`, `confidence`, `false-attribution`, `ci` | False attribution is a distinct failure class, not a generic bug |

The 100,000-star base rate is a vanishingly small fraction of repositories. Plan the roadmap around reproducible local results and CI adoption, not a star target.

## What a 105k-star outcome would actually require

A 105,000-star outcome requires every major coding agent to surface its transcript in a format coldcase can parse without per vendor glue. It requires users to keep those transcripts long enough for a deferred scan to find them. coldcase can work toward both conditions by shipping robust parsers and clear format documentation; it cannot create either condition by itself.

## Claims the project must not make

- coldcase does not detect AI-generated code. It matches text against stored transcripts.
- It does not determine authorship, originality, copyright, or ownership.
- It does not capture agents in real time. git-ai and Agent Trace already cover recording and storage [1][2].
- It does not read every agent log. Supported formats must be listed exactly.
- It does not prove that a transcript produced a commit, only that the transcript resembles the resulting lines.
- It does not replace review, testing, or security tooling.
- "unknown" is not a human verdict and is not evidence of human authorship.
- Synthetic fixtures are not demonstrations of recovery from real transcripts.
- The absence of a transcript is not evidence that no AI was used.
- A high confidence score is not a legal or compliance finding.

## Sources

[1] https://github.com/git-ai-project/git-ai
> "Git AI saves the final AI-attributions into a Git Note."

[2] https://github.com/cursor/agent-trace
> "This is the official repository for the Agent Trace specification, an open standard for tracking AI contributions in code. Version 0.1.0, January 2026. Licensed under CC BY 4.0."

[3] https://cognition.ai/blog/agent-trace
> "We're excited to join Cursor, Cloudflare, Vercel, git-ai, Google Jules, Amp, OpenCode and others in support of Agent Trace."
