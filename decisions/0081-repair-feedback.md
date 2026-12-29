# 0081 — Compare samples, always-visible graphs and failure-only traces

Accepted 2026-12-29, America/Chicago. Freeze product, proof tooling, previous registered studies
and tested skills at 763056a. This follow-up to [0080](0080-behavior-repair.md) tests whether
withholding the graph and giving a short trace only on failure can preserve repair correctness
with lower reported token usage. No language or library change.

## Delivery rules

Each new finite business workflow gets one attempt per arm. Use all six permutations of the three
arms once across the six workflows. The [manifest](../research/snapshots/2026-12-29-repair-feedback/registration/manifest.json)
binds order, source bytes, prompts, policy, compiler, driver and calibration. Commit before scoring.
The isolated host computes five samples and the same checked graph for every valid submission.

| Arm | Initial prompt | Feedback on each submitted check |
| --- | --- | --- |
| control | Task, starter sample outcomes and common limits | Five sample results |
| graph | Control plus current changing edges and shortest failing trace | Samples, current changing edges and shortest mismatch or null |
| trace | Byte-identical to control | Same samples, plus only the shortest reachable mismatch if one exists |

The trace arm has no advance notice of the extra feedback and receives no initial counterexample,
even though starter samples contain a failure. A sample pass can still have a failing transition.
Diagnostics for invalid source are common. No graph request option. The check client runs only
when invoked. The final exhaustive grade runs outside the agent interval with no second chance.

## Admission and comparisons

Reuse the frozen study's Codex isolation, client, compiler, grading, stop rule and budget.
One excluded source-free CLI isolation preflight. Then 18 fresh sequential GPT-5.6-Luna/high
sessions, each limited to 120 seconds including checks, 16 distinct command-execution items and
six client submissions. Edit items are separate. No hard token cap. Do not rerun assignments,
change tasks or replace missing participants. Stop after three consecutive infrastructure or agent
errors. Keep unattempted rows and unknown usage. Preserve all attempts and audit commands.

Primary outcome is a timely completed eligible repair with an intact client, original declarations
and IDs, exact native initial state and all pairs on both C and LLVM, proved Lean agreement and
completed TLC verification on the fixed finite policy. Weak fairness applies to state changes.
Report complete repairs, then within-workflow ratios of input plus output, counting cached input
once and reasoning within output. Report median and direction for trace/control, trace/graph
and graph/control, both for known pairs and for the subset where both passed. Show command and
check counts, elapsed time, first submitted draft correctness and whether witnesses reached agents.
Count the first submission as the first draft even if unchanged. Keep missing checks separate.
Replay reachable failures against their exact saved draft on both backends after scoring.

Only six matched triples. The first two comparisons address the new intervention. There is no
separate graph-only arm. Source rules and oracles share authorship. Do not extrapolate to unrelated
domains, whole applications, billing, immutable weights or a general effect on accuracy.
