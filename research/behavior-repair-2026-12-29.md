# Did behavioral feedback help agents repair Lobo?

2026-12-29 · [Interactive comparison](snapshots/2026-12-29-behavior-repair/repairs.html) ·
[Reproduction](../benchmarks/behavior-repair/README.md) ·
[All attempts](../benchmarks/results/2026-12-29-behavior-repair.json) ·
[Verification](../benchmarks/results/2026-12-29-behavior-repair-verification.json)

**One more complete repair, higher token use in every pair.** All six agents given a behavioral
graph and shortest counterexample passed. Five of six controls passed. Only rental separated
the two arms. At this size we have evidence of a useful diagnosis in one pair and no general
estimate of improved accuracy. The extra context and checks did not save tokens.

| Registered measure | Samples | Samples + graph and trace |
| --- | ---: | ---: |
| Completed on time | 6/6 | 6/6 |
| Full repairs accepted | 5/6 | 6/6 |
| Native observations passed on each backend | 447/448 | 448/448 |
| Commands | 13 | 20 |
| Visible checks | 6 | 11 |
| Total reported tokens | 270,728 | 427,048 |
| Of which cached input | 245,409 | 384,595 |
| Median agent seconds | 27.5 | 33.3 |

All 12 usages are known. No scored timeouts, substitutions, retries or unattempted assignments.
All final candidates compiled. The one rejected repair failed Lean step agreement and TLC
conformance and had the same wrong transition in both native builds. C and LLVM observations
agree across all 896 rows per backend. Each row is one observation, including initial states.

## Why rental matters

![Two repairs of the same expired rental bug](snapshots/2026-12-29-behavior-repair/repairs-1200.png)

Both agents' first saved checks passed all five samples. Both still allowed Void to move an
Expired rental to Closed. The control submitted that version. The other agent received
Reserve → Lapse → Void, with Expired required instead of Closed. Its next edit changed exactly
the Expired arm to return the current state. The second check and exhaustive grade passed.

Compare the [control](snapshots/2026-12-29-behavior-repair/observations/00/candidate.lobo),
[graph-assisted first draft](snapshots/2026-12-29-behavior-repair/observations/01/check-0.lobo),
[feedback](snapshots/2026-12-29-behavior-repair/observations/01/feedback.json),
[native replay](snapshots/2026-12-29-behavior-repair/observations/01/replay-0-c.json)
and [final repair](snapshots/2026-12-29-behavior-repair/observations/01/candidate.lobo).

## What happened before submission

This draft analysis is post hoc. It does not change the registered scores. All 85 sample
observations passed across the 17 submitted checks. Six checked drafts still had a wrong
transition. Their shortest traces were reproduced offline on C and LLVM, bound to those
exact revisions. The control saw only the five samples.

| Workflow | Wrong pairs at successive control checks | Wrong pairs at successive graph checks | Issue still present after the graph agent's first edit |
| --- | --- | --- | --- |
| Rental | 1 | 1 → 0 | Void changed an expired rental |
| Expense | 0 | 0 | None |
| Equipment repair | 0 | 1 → 0 | Fix completed work while waiting for parts |
| License | 0 | 1 → 0 | Submit reopened a rejected application |
| Publication | 0 | 0 | None |
| Freight | 0 | 2 → 1 → 0 | Report lost a load before departure and Accept skipped inspection |

**First checked drafts matched every pair in 5/6 controls and 2/6 graph attempts.**
All five displayed post-edit mismatches were followed by corrections. The graph arm used
three checks on freight, receiving the two shortest witnesses in sequence. In three of the
four workflows where feedback preceded a correction, the control already succeeded.
Random variation, strategy and additional feedback could all contribute. This design cannot
isolate the graph's effect on the first edit or the trace's effect on the last one.

## Per-pair cost

C means control and G means graph plus trace. Counts are commands/checks. Times are seconds.
The final column divides graph tokens by control tokens.

| Workflow | C tokens | C counts | C time | G tokens | G counts | G time | G/C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Rental | 42,072 | 2/1 | 24.6 | 77,514 | 4/2 | 32.8 | 1.842 |
| Expense | 56,020 | 3/1 | 32.1 | 57,087 | 3/1 | 28.3 | 1.019 |
| Equipment repair | 43,618 | 2/1 | 39.6 | 86,105 | 4/2 | 44.2 | 1.974 |
| License | 42,800 | 2/1 | 28.1 | 67,811 | 3/2 | 33.9 | 1.584 |
| Publication | 42,994 | 2/1 | 25.0 | 43,780 | 2/1 | 25.9 | 1.018 |
| Freight | 43,224 | 2/1 | 26.9 | 94,751 | 4/3 | 46.4 | 2.192 |

The median paired increase was 71.3% across all six tasks and 58.4% on the five where
both arms passed. The two pairs with equal command and check counts had increases below
2%. These comparisons describe different tasks. We cannot assign the whole increase to
prompt length, number of checks or any single feature.

The event audit found only source reads, changes to workflow.lobo, check commands and
Git inspection attempts. No observed global skill reads. Four command items attempted
Git inspection in a workspace without a repository, one control and three graph attempts.
Their failed commands and output count in the results. The CLI logged 35 read-only
catalog write errors and one model-list refresh timeout in equipment repair control.
All sessions completed. These issues constrain latency and cost interpretation.

## What the comparison measured

Six fresh finite workflow repairs, two fresh sessions per workflow. Each pair shared the exact
same broken Lobo source, prose requirements, edit scope, grammar hints and five native samples.
Only the graph arm received the current changing edges and one shortest reachable mismatch,
both in its initial prompt and after each visible check. The predicted change was higher complete
repair acceptance and lower token use. The graph represents the submitted implementation.
The witness reveals the destination required for one mismatch. Subjects never saw the full
reference implementation or received a rendered diagram.

[Decision 0080](../decisions/0080-behavior-repair.md) and the
[registration](snapshots/2026-12-29-behavior-repair/registration/manifest.json) were committed at
ddd1b52 before scoring. The baseline is 84c5807. The compiler, libraries, editor, behavior preview,
tested skills and prior study materials stayed frozen. Each workflow has eight to ten states,
eight or nine events and four to six wrong transitions. Three starters dispatch on state.
Three dispatch on event. The first arm alternates by workflow.
The samples exercise one seeded fault, three correct changes and one rejected event.

The same GPT-5.6-Luna alias, high reasoning and Codex CLI 0.177.1 served all assignments.
Each had 120 seconds including the check client, 16 command-execution items and six check requests.
File-edit items were distinct from commands. There was no hard token cap. The harness graded
the saved source after the process finished. A status message could neither pass a broken
implementation nor fail an otherwise correct repair. Both arms used the same check pipeline,
including graph computation, so these agent times cannot price the added verifier computation
relative to running samples alone.

One excluded source-free model check used a real command to test visible workspace access,
absence of the host home and global taskvm paths, and a write inside the workspace. It passed
with 18,716 input and 135 output tokens. Each scored process had a separate bubblewrap view,
a fresh home, and only its task in the workspace. The CLI used its existing login and model catalog
read-only. Attempts to refresh the read-only catalog produced diagnostics. The host never provided
the other attempts' files. Command and file-change records were reviewed after scoring. This
improves the skill boundary in the [previous pilot](context-author-study-2026-12-28.md).
We cannot observe all provider instructions or guarantee fixed weights, cache behavior or network latency.

## Calibration and grading

The [calibration record](snapshots/2026-12-29-behavior-repair/registration/calibration.json)
covers six correct references and six rejected starters. On each backend the starters had 31 wrong
pairs in total. The references had none. Lean proved all six references and left each starter
unproved. TLC exhausted the references and reported a violation for every starter.

The host compares initial state plus every state/event pair to the declared rules, including
unchanged pairs. Its native oracle directly expands the requirements table, independently of
the preview's interpretation of candidate code. Prose, oracle, reference and formal policy share
authorship and rule data. A misencoded requirement could affect more than one check.
The preview requires complete C and LLVM observations, Lean proof of initial, step and
finite-trace agreement and TLC checking with weak fairness of continuously enabled changes.
None establishes that external users will submit events or that a real service will commit
a transaction. The [HTTP and SQLite validation](fulfillment-2026-12-28.md) found seven of
eight deliberately chosen application defects outside this model boundary.

The paired token measure adds provider input and output, counts cached input once and keeps
reasoning within output. It covers the whole agent session, including unsuccessful commands.
It excludes experiment development, the availability check and host grading. Cached tokens can
dominate these counts. Total usage does not measure billed cost. Median ratios are calculated
per task using the graph observation divided by the control observation, then taking the
median across tasks with both usages reported.

## Engineering record and next experiment

Test-first failures covered the missing runner, task and admission functions, host checks,
process controls, summaries, replay and offline validation. Ten pre-run harness tests passed.
They included real sample execution and filesystem isolation, a synthetic timeout, a seventh
request, command counting and integrity checks. Lint identified implicit request-loop state
before registration. It was initialized explicitly. Nineteen delivery tests, 15 research tests,
28 preview tests, Ruff and both documented rental commands passed. The initial browser checks
passed at widths 390 and 1200. A new singular/plural assertion then failed on the first
rendering. After correction both layouts passed for all six workflows. Earlier compiler and
extension test receipts cover the unchanged product. No fresh compiler or extension suite is claimed.

Public artifacts retain both prompts, starters, reference solutions, policies, candidate sources,
intermediate sources and responses, outcomes, native rows, replay evidence, proof logs and hashes.
Private process events and raw tool outputs remain under benchmarks/private-evidence/repair-20261229.
Temporary process homes, workspaces and native build directories were released.

**Recommendation for the next test.** Compute the full graph in tooling. Start with the
ordinary prompt. On a failed check return just the shortest trace and expected versus actual
state. Make the complete graph available on demand. Compare this with samples alone and
always-visible graph plus trace on fresh tasks with repeated pairs. This is a hypothesis for
a future study. No trace-only arm was run here.
