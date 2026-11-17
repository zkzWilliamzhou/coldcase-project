---
name: diagnosing-bugs
description: Root-cause-first diagnosis loop
source: github.com/mattpocock/skills
license: MIT
status: vendored-reconstruction
---

1. Reproduce. If it does not reproduce, do not fix it.
2. State the smallest input that fails.
3. Form one hypothesis, then design an experiment that would disprove it.
4. Read the evidence. Change one thing at a time.
5. Fix the cause, not the symptom. Add a regression test named after the cause.
6. Re-run the full suite. Report what changed and why.
