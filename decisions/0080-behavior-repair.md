# 0080 — Measure graph and counterexample feedback during repair

Accepted 2026-12-29 in America/Chicago. Freeze product and behavior preview at 84c5807.
The prior service [validation](0079-fulfillment-validation.md) found that only one of eight
seeded defects changed the model. Restrict this pilot to model-expressible faults. It cannot
estimate the benefit for HTTP, persistence, human diagrams or general software repair.

## Before scoring

Six new workflows in a fixed order, two attempts per workflow. Each pair receives the same
broken file, brief, grammar limits, client and five visible native cases including one initial
failure. Every other state/event pair must follow the brief even if the visible cases pass.
The graph arm also gets the actual changing edges and a shortest reachable mismatch directly
in its initial prompt and after each check. The preview computes the same data in both arms.
Unchanged edges are implicit. This measures joint feedback with its token cost. The control
does not see the graph, expected policy file, or exhaustive test outcomes. No arm receives
a complete table of correct edges. The trace can disclose a correct destination.
The prose and policy were authored together. Reference code and native oracle derive from
the policy, so a shared error in requirements encoding could survive calibration.

Register the [schedule and input hashes](../research/snapshots/2026-12-29-behavior-repair/registration/manifest.json)
in Git before scored calls. Alternate first arm by task. One real excluded source-free
isolation probe, then one fresh GPT-5.6-Luna/high Codex process per assignment, sequentially.
Run with a private home and workspace, no host projects or global skills mounted, ordinary
Codex workspace sandbox, same read-only login and model catalog. The CLI has connectivity
for inference. This is a check of skill isolation, not an adversarial security guarantee.
Audit commands afterwards. Record deviations without silently dropping attempts.

## Criteria and stopping rule

120 seconds including check work, 16 distinct command-execution items and six client submissions
per attempt. No hard token cap. Grade the final saved file, independent of reply wording.
Primary outcome is timely completed repair, unmodified check client, eligible step-only edit,
preserved IDs, every native initial and pair observation correct on C and LLVM, Lean proof and
TLC completion on the reviewed finite policy. Host grading is outside the agent clock.
Each machine is deterministic. Inactive events preserve state. Eventual terminal stability
assumes weak fairness of state changes. An unproved obligation or unavailable check cannot pass.

Retain every assignment, first attempts only. No retry, model substitution, tuning or adaptive
tasks. Stop after three consecutive infrastructure/model failures, retain unattempted rows.
Report acceptance, native mismatches, commands, checks, wall time, usage and audit results.
Compare graph/control input plus output ratios within pairs with both usages known, including
cached input, without double-counting reasoning. Report median and direction counts, show
failures, and separate cost of successful pairs. Do not infer billing, latency guarantees,
independent effects of graph vs trace, training history or population-level gains.
