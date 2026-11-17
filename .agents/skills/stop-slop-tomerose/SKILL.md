---
name: stop-slop-41
description: Detect and remove 41 AI-writing anti-patterns with a 5-dimension score
source: github.com/tomerose/stop-slop
license: MIT
status: vendored-reconstruction
---

Five dimensions, 1-10 each: directness, rhythm, trust, authenticity, density.
Score below 35/50: rewrite.

Delete on sight: "Here's the thing:", "Let me be clear", "The truth is,",
"Not because X. Because Y.", "game-changer", "navigate challenges", "deep dive",
all adverbs (really, just, literally, genuinely, honestly, simply), fake agency
("the data tells us"), vague declarations ("the implications are significant").
Prefer a short declarative sentence over a dramatic fragment.
