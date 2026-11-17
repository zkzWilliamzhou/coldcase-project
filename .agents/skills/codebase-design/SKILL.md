---
name: codebase-design
description: Shared discipline for designing deep modules
source: github.com/mattpocock/skills
license: MIT
status: vendored-reconstruction
---

Principles:
- A deep module hides a lot of implementation behind a small interface. Depth is the ratio.
- The interface is the test surface: if you cannot test the module through its interface, the interface is wrong.
- One adapter is a hypothetical seam; two adapters make the seam real. Do not add a second adapter speculatively.
- Locality: things that change together live together.
- Leverage: a small amount of code should enable a large amount of behaviour.
- The deletion test: delete the module. If complexity merely moves, it was shallow.
