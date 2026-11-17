---
name: skill-creator
description: Create or audit an Agent Skill following the open SKILL.md format
source: github.com/anthropics/skills
license: Apache-2.0
status: vendored-reconstruction
---

A skill is a folder containing a SKILL.md file plus optional scripts and reference files.

Rules:
1. SKILL.md starts with YAML frontmatter: `name` (lowercase, hyphens) and `description` (what it does AND when to use it; trigger words belong here).
2. The body is short. Put long reference material in separate files and point to them. Load references only when needed (progressive disclosure).
3. Write instructions imperatively. State the trigger condition, the steps, and the terminal state.
4. Include a "do not" list. Skills fail when they allow the model to guess.
5. Scripts must be deterministic, dependency-light, and have an exit code that a test can assert.
6. Test the trigger: a user utterance that should activate it, one that should not, and a case in between.
7. Never put secrets, absolute machine paths, or live credentials in a skill.
