---
name: improve-codebase-architecture
description: Surface architectural friction and propose deepening opportunities
source: github.com/mattpocock/skills
license: MIT
status: vendored-reconstruction
---

Goal: turn shallow modules into deep ones. Aim at testability and AI-navigability.

Vocabulary (use exactly): module, interface, depth, seam, adapter, leverage, locality.
Banned words: component, service, API, boundary.

Process:
1. Call the codebase-design skill for the shared vocabulary.
2. Scope before you scan: read recent git history and weight modules that changed most. YAGNI.
3. Apply the deletion test to anything you suspect is shallow: would deleting it concentrate complexity, or just move it? "Concentrates" is the signal.
4. Write a self-contained HTML report to a temp directory. Nothing lands in the repo.
5. Each candidate card: files, problem, solution, benefits, before/after diagram, strength badge (Strong / Worth exploring / Speculative).
6. Do NOT propose interfaces yet. Ask which candidate to explore.
7. After selection, run grilling, then update CONTEXT.md and ADRs as decisions crystallise.

HARD CONSTRAINT when applied to a behaviour-frozen codebase: refactors may change module
structure and internal interfaces only. Public CLI commands, arguments, output schemas, exit
codes, and all golden fixtures must stay byte-identical. Prove this with a before/after
behaviour snapshot before editing anything.
