# Vendored agent skills

Direct `git clone` and raw-file download from GitHub are blocked in this sandbox. These skill
definitions were reconstructed from the upstream projects' public README, SKILL.md descriptions
and published documentation retrieved through the proxied web channel. They are working copies,
not byte-identical upstream files. Each SKILL.md records its source and license.

| Skill | Upstream repository | License | What it does here |
|---|---|---|---|
| skill-creator | anthropics/skills | Apache-2.0 | Agent Skills format: folder, SKILL.md, frontmatter, progressive disclosure |
| grilling, grill-me, improve-codebase-architecture, codebase-design, tdd, diagnosing-bugs, writing-great-skills | mattpocock/skills | MIT | Interview before building, deep modules, RED-GREEN-REFACTOR, architecture review |
| writing-guidelines | vercel-labs/agent-skills | MIT (repo) | Prose rules for docs and README |
| stop-slop (two variants) | hardikpandya/stop-slop, tomerose/stop-slop | MIT | Remove AI-writing patterns from all public prose |
| 14 superpowers skills | obra/superpowers | MIT | Brainstorm, plan, TDD, review, verify, finish |
| archify | tt-a1i/archify (installed locally) | - | Architecture diagrams |
| scientific-brainstorming, scientific-critical-thinking | installed locally | - | Structured ideation and adversarial evidence review |

The `vercel-labs/skills` CLI (`npx skills`) is the upstream installer; it could not be run here
because npm network access is blocked. Installation was done by vendoring the definitions.

Skills actually applied to this build: brainstorming (architectural path), grilling,
stop-slop, writing-guidelines, test-driven-development, verification-before-completion,
requesting-code-review, systematic-debugging, and improve-codebase-architecture.
