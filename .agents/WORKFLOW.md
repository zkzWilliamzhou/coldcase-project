# Team workflow (strict gates)

The manager (main agent) owns the plan. No agent may change the spec. An agent that
returns unsupported claims, invented sources, missing sections, or unverified output
is sent back with the specific defect named, and repeats its part until it passes.

| Gate | Owner | Deliverable | Pass condition |
|---|---|---|---|
| G0 | Ideation Critic | prior-art report | every claim sourced or explicitly marked unverified |
| G1 | Compatibility Researcher | format + spec report | verified vs inferred fields separated |
| G2 | Security Auditor | threat model + 8-round checklist | 20 attacks, each with a named test |
| G3 | Product Lead | positioning + limitations | no invented numbers, no hype |
| G4 | Manager | PLAN.md + design | design approved (user ordered autonomous execution) |
| G5 | Test Engineer | test matrix + behaviour snapshot | RED tests written first |
| G6 | Manager | implementation | full suite green, CLI end-to-end on a fixture |
| G7 | Security Auditor / Manager | 10 review rounds | every round logged with findings and fixes |
| G8 | Architecture Reviewer | architecture report + refactor | snapshot byte-identical before/after |
| G9 | Release Auditor | final verification | all gates re-run, artifacts reproducible |

Rule: a failed gate blocks everything downstream. No "looks fine" verdicts.
