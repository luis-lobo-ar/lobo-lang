# Should Lobo show the whole graph or just a failing trace?

2026-12-29 · [Offline comparison](snapshots/2026-12-29-repair-feedback/compare.html) ·
[Mobile example](snapshots/2026-12-29-repair-feedback/locker-390.png) ·
[All 18 attempts](../benchmarks/results/2026-12-29-repair-feedback.json) ·
[Verification](../benchmarks/results/2026-12-29-repair-feedback-verification.json) ·
[Reproduce the checks](../benchmarks/repair-feedback/README.md)

**Failure-only feedback matched the always-visible graph's six accepted repairs and used
33.4% fewer reported tokens at the median within workflow.** Compared with samples alone,
failure-only used 1.0% more at the median. The total was 15.7% higher because two sessions
accounted for most of the difference. The sample controls passed four repairs.

**Only one of the six failure-only sessions received a trace.** The sample controls failed
on locker and invoice. On both workflows the failure-only session was already correct when
it first checked its code. That two-repair advantage cannot be attributed to delivered traces.
The data support trying failure-only feedback as a way to avoid sending unnecessary context.
They leave the causal effect on correctness open.

![Reported totals and actual exposure](snapshots/2026-12-29-repair-feedback/All-1200.png)

| Measure | Samples only | Graph + trace | Failure only |
| --- | ---: | ---: | ---: |
| Complete repairs | 4/6 | 6/6 | 6/6 |
| First checked submission matched all pairs | 3/6 | 2/6 | 5/6 |
| Correct native observations per backend | 462/466 | 466/466 | 466/466 |
| Workflows receiving a trace after a check | 0 | 4 | 1 |
| Traces returned after checks | 0 | 6 | 1 |
| Sample assertions passed during checks | 33/35 | 59/60 | 35/35 |
| Commands | 12 | 19 | 13 |
| Check submissions | 7 | 12 | 7 |
| Median agent seconds | 25.1 | 33.9 | 28.7 |
| Reported input plus output | 256,227 | 430,889 | 296,367 |
| Cached input included above | 234,048 | 397,427 | 270,728 |

All 18 sessions completed within the limits and reported usage. No lost, timed-out, repeated
or substituted assignments. Every final source compiled. C and LLVM agreed on all 1,398
final observations per backend, including the same four wrong pairs in the sample controls.
The 16 accepted candidates passed Lean and TLC. Both rejected candidates left Lean obligations
unproved and violated the model in TLC. The six graph sessions also received a trace in the
starting prompt. The exposure rows count only feedback after submission.

## What the traces changed

- **Course** supplied the only failure-only intervention. The
  [first submission](snapshots/2026-12-29-repair-feedback/outcomes/08/check-0.lobo) passed all five
  samples. The [Offer → Reject replay](snapshots/2026-12-29-repair-feedback/outcomes/08/replay-0/c.json)
  exposed a move from Offered to Denied. The policy requires the student to stay Offered.
  The [next submission](snapshots/2026-12-29-repair-feedback/outcomes/08/check-1.lobo) corrected that rule.
  The graph arm also used this witness. The sample control got it right immediately. This was
  the one task where failure-only used more tokens than graph plus trace.
- **Locker** illustrates a visible failure. The sample control finished with one failed sample
  and three wrong transitions. It missed collection from Deposited, timeout from Notified
  and release from Removed. The graph arm corrected a missing collection route, then saw that
  a Released locker could be allocated again. The failure-only session needed no diagnosis.
- **Invoice** illustrates a hidden failure. The sample control passed five samples but allowed
  Contest to reopen a Credited invoice. The graph arm initially allowed Void after a partial
  payment and failed to credit a settled invoice. It resolved those failures in two steps.
  Failure-only matched the policy on its first submission.
- **Catering** accounts for one control first-check failure. Its first check used the unchanged
  starter. Its first edited version passed. The graph session needed a trace to identify a
  cancellation after service. Auction and printing passed on the first submission in all arms.

The verifier replayed the shortest reachable failure for all ten defective intermediate submissions
on both native backends. Seven passed all five samples despite wrong behavior. Three traces were
withheld in the sample controls. Each of the seven returned post-submission witnesses was followed
by a corrected transition. Event order alone cannot establish what caused an edit.

## Saved repairs and intermediate errors

The first three result columns link to final sources. The last three show wrong state/event pairs at each submitted check.

| Workflow | Samples | Graph | Failure only | Samples drafts | Graph drafts | Failure only drafts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Locker | [Fail](snapshots/2026-12-29-repair-feedback/outcomes/00/candidate.lobo) | [Pass](snapshots/2026-12-29-repair-feedback/outcomes/01/candidate.lobo) | [Pass](snapshots/2026-12-29-repair-feedback/outcomes/02/candidate.lobo) | 3 | 2 → 1 → 0 | 0 |
| Auction | [Pass](snapshots/2026-12-29-repair-feedback/outcomes/03/candidate.lobo) | [Pass](snapshots/2026-12-29-repair-feedback/outcomes/05/candidate.lobo) | [Pass](snapshots/2026-12-29-repair-feedback/outcomes/04/candidate.lobo) | 0 | 0 | 0 |
| Course | [Pass](snapshots/2026-12-29-repair-feedback/outcomes/07/candidate.lobo) | [Pass](snapshots/2026-12-29-repair-feedback/outcomes/06/candidate.lobo) | [Pass](snapshots/2026-12-29-repair-feedback/outcomes/08/candidate.lobo) | 0 | 1 → 0 | 1 → 0 |
| Invoice | [Fail](snapshots/2026-12-29-repair-feedback/outcomes/11/candidate.lobo) | [Pass](snapshots/2026-12-29-repair-feedback/outcomes/09/candidate.lobo) | [Pass](snapshots/2026-12-29-repair-feedback/outcomes/10/candidate.lobo) | 1 | 2 → 1 → 0 | 0 |
| Printing | [Pass](snapshots/2026-12-29-repair-feedback/outcomes/13/candidate.lobo) | [Pass](snapshots/2026-12-29-repair-feedback/outcomes/14/candidate.lobo) | [Pass](snapshots/2026-12-29-repair-feedback/outcomes/12/candidate.lobo) | 0 | 0 | 0 |
| Catering | [Pass](snapshots/2026-12-29-repair-feedback/outcomes/17/candidate.lobo) | [Pass](snapshots/2026-12-29-repair-feedback/outcomes/16/candidate.lobo) | [Pass](snapshots/2026-12-29-repair-feedback/outcomes/15/candidate.lobo) | 6 → 0 | 1 → 0 | 0 |

## Session usage

Each mode shows reported tokens, commands/checks and wall seconds.

| Workflow | Samples | C/K | Sec | Graph | C/K | Sec | Failure only | C/K | Sec |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Locker | 42,572 | 2/1 | 25.7 | 91,087 | 4/3 | 35.4 | 54,172 | 2/1 | 29.4 |
| Auction | 42,542 | 2/1 | 30.2 | 57,809 | 3/1 | 26.0 | 42,597 | 2/1 | 24.4 |
| Course | 42,769 | 2/1 | 23.7 | 69,186 | 3/2 | 40.4 | 70,598 | 3/2 | 33.1 |
| Invoice | 42,523 | 2/1 | 23.3 | 93,201 | 4/3 | 37.8 | 43,022 | 2/1 | 28.7 |
| Printing | 42,811 | 2/1 | 26.5 | 43,660 | 2/1 | 25.0 | 43,189 | 2/1 | 28.6 |
| Catering | 43,010 | 2/2 | 24.6 | 75,946 | 3/2 | 32.3 | 42,789 | 2/1 | 25.3 |

| Token ratio | Known pairs | Lower / equal / higher | Median | Both passed | Median when both passed |
| --- | ---: | ---: | ---: | ---: | ---: |
| trace/control | 6 | 1 / 0 / 5 | 1.0103 | 4 | 1.0051 |
| trace/graph | 6 | 5 / 0 / 1 | 0.6658 | 6 | 0.6658 |
| graph/control | 6 | 0 / 0 / 6 | 1.6917 | 4 | 1.4883 |

Here control means samples only, graph means graph plus trace, and trace means failure only.

## Study design and limits

The [decision](../decisions/0081-repair-feedback.md) and
[registration](snapshots/2026-12-29-repair-feedback/registration/manifest.json) were committed at
77229b3 before scoring. The product baseline is 763056a. Compiler 1.11.3, Core 1.11,
native libraries, proof tooling, editor, tested skills and earlier study inputs stayed frozen.
The driver loads the prior runner into its own process. It checks model, reasoning, invocation,
executable hashes and budgets against the [prior registration](snapshots/2026-12-29-behavior-repair/registration/manifest.json).

Each workflow uses all three arms. The six permutations occur once each, with each arm first,
second and third twice. All 18 assignments use a fresh sequential Codex CLI 0.177.1 process
with GPT-5.6-Luna and high reasoning, 120 seconds including checks, 16 distinct command-execution
items and six check submissions. File edits are separate items. There is no hard token cap.
The host grades the saved source after each interval. No follow-up instructions are sent.
The stop rule is three consecutive infrastructure or agent errors.

The initial samples show three correct changes, one correct no-op and one known failure.
The control and failure-only prompts are identical down to the bytes. All sessions receive
the brief, same source for the workflow and instructions to run the same five sample cases.
The host computes the current checked transition graph and runs the five cases on LLVM for
each valid submission. Only the information sent back differs.

| Mode | At the start | At each valid check |
| --- | --- | --- |
| Samples only | Common prompt | Five sample results |
| Graph + trace | Common prompt plus current changing edges and a shortest mismatch | Samples, changing edges and one shortest mismatch or null |
| Failure only | Common prompt | Samples, plus one shortest mismatch only if the submitted program disagrees with policy |

A failure can concern a transition absent from the samples. A trace supplies the expected
destination. The graph represents the actual draft with self-loops omitted. Agents choose when
to submit. The failure-only arm has no warning about the extra feedback. Checking runs on
submission and the final grade is withheld. The study does not test automatic intervention
on every edit or a graph-only arm.

The six new business rules cover lockers, auctions, enrollment, invoicing, print jobs and event
catering. Each reference has 8–10 states, 8–9 events and no payloads. Three starters match on state
and three on event. The seeded versions change 35 pairs across the six tasks. All states
are reachable under the intended rules. No previous workflow or scored attempt was reused. Sources and
prose were written for this study. The native grade expands the rule table independently of the
preview. The reference, requirements and oracle share authorship, so an error in a rule could
survive the cross-checks.

Before scoring, [calibration](snapshots/2026-12-29-repair-feedback/registration/calibration.json)
rejected all six compiled starters. Lean left obligations unproved and TLC found violations.
Both native backends recorded exactly the seeded errors. Each of the six reference solutions
passed. The host tests every state/event combination even if a bad step makes a state unreachable,
plus the initial state, for 466 observations per backend per arm. The graph's shortest witness
is for a reachable failure. A single trace need not expose every bad edge.

A complete repair needs a timely completed turn, an intact client and an edit confined to the
step body with all IDs retained. Both C and LLVM must return every expected state. Lean checks
initial, step and finite-trace agreement in the generated model. TLC checks conformance, terminal
stability and progress under weak fairness of state changes. No claim follows about arbitrary
Lobo code, compiler correctness, concurrent actors or HTTP and database behavior.

### What the numbers count

An attempt is the unit of grading. A state/event pair is a repeated observation of one attempt.
All comparisons use reported input plus output, including cached input once and reasoning within
output. The median of within-task token ratios differs from the ratio of totals. The successful
subset keeps only tasks both compared arms passed. The first draft means the first check
submission. The analysis distinguishes returned feedback from additional diagnoses generated
by replay. Stderr, command results and time during checks remain in the experiment record.
Provider billing, parent development usage, immutable model weights, cache policy and latency
are outside the measurement. The preflight and host verification are excluded from agent totals.

One excluded source-free preflight returned READY after a real workspace write and an absence
check for the host home and prior global skill paths. It used 18,734 input and 142 output tokens.
Each scored process had a separate bubblewrap filesystem view with an ephemeral home,
read-only login and model catalog, and an isolated workspace. Model inference still uses the
provider. This setup limits accidental access to earlier studies, with no guarantee about
provider-side context.

## Audit, failures and retention

All 26 request responses appear in completed command output. The audit found no external skill
reads or out-of-scope file changes. Every client was intact at grading. Three compound command
items exited 129 trying Git comparisons in the isolated non-repository workspace. Auction graph
ran the check separately after the failed Git command. Course failure-only had already run the
check before Git failed. Catering graph read the source before Git failed. All such commands
remain in usage and wall times. The read-only model catalog caused 54 cache-write diagnostics.
Neither behavior triggered a replacement session.

The first post-run response audit matched raw JSON strings. It counted zero because the private
log sorted object keys and the client preserved insertion order. A regression using reordered
keys and duplicated requests failed. The repair parses complete JSON lines and consumes one
matching output per request. A comparison with the first analysis confirmed that only the
responses_seen fields changed. The registered code, participant inputs, scores, timing, raw logs
and token summaries are unchanged. The original analysis is retained privately.

Tests preceded the driver, paired statistics, draft audit, public validator and viewer. The first
driver test failed at import, then the new statistics test failed before implementation. The six
pre-run tests also exercised a real isolated client and a hidden failure behind five passing samples.
New analysis, audit and offline tests failed before their implementations. A singular/plural UI
fixture failed before the wording fix. The final 18 new tests, 19 previous runner tests,
28 behavior tests and 15 research tests passed. The documented replay and positive verification
succeeded. Browser checks covered the aggregate and six workflow views at 390 and 1200 pixels.
The unchanged compiler and extension use their previous test receipts.

Public evidence includes the prompts, policy, starter and reference for each workflow, all submitted
sources, per-check feedback, replay records, candidate observations, proof logs, commands, usage
and hashes. Private process events, stderr, preflight, calibration, earlier audit and test logs
remain under benchmarks/private-evidence/feedback-20261229. Temporary homes, workspaces and
native builds were released. No product, editor, language, skill or prior study input changed.

## Recommendation

For finite workflow repairs, try the ordinary prompt with an automatic shortest mismatch on
failure. Keep the complete graph available for deeper inspection. On-demand access itself was
not measured. For the next causal test, take the same failing draft and randomly vary the feedback
before the next edit. Measure successful corrections and incremental tokens from that point.
This would avoid counting already-correct drafts as evidence that a trace helped.
