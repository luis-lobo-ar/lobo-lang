# Fresh matched context/author availability pilot

This pilot compares Lobo development with common check/sync access against additional semantic-context
and draft-authoring access. Product/compiler1.11.3 and all earlier research baselines remain frozen.
The registered design is [decision0077](../decisions/0077-matched-context-author-pilot.md);
[the manifest](snapshots/2026-12-28-context-author-study/registration/manifest.json) fixes all task and input
hashes before participant calls. Results and limits below distinguish correctness, tool adoption and cost.

## Protocol

Six task pairs, one attempt per arm per task,12 scored attempts: two fresh scalar domains (parcel pricing
and reservation allocation), each construction, comprehension and requirement change. These are small
programs, not realistic MVC/HTTP/storage applications. They were authored before any participant outcome;
old ledger/scheduler/frame and skill-study task/source files were neither reused nor edited. No retries,
replacement models or adaptive extra tasks. Alternating control/tools first gives three pairs in each
order. This is an exploratory pilot with little statistical power and a possible ceiling effect.

Both arms use GPT-5.6-Luna/high via the same codex-cli0.177.1,120-second wall limit,16command-execution
items and6 shared compiler-backed submissions. There is no hard token cap. Provider defaults/weights are
not immutable and parent study-development tokens/billing are unknown. Reported input+output includes
cached input; cache-write/reasoning categories are retained as reported without double counting output.
Only pairs with both usages known enter paired token summaries. Wall time includes tool/check work;
held-out grading occurs after the agent interval. Host/network/provider caching can affect latency.

Task, program, stable identity, common grammar and ordinary tool instruction bytes match within each pair.
The tools arm additionally receives context/author instructions and availability. Agents may choose ordinary
edits/checks in either arm. Thus this tests availability plus its documentation, not forced use, separate
command effects or equal prompt length. The commands are called through a task-local mailbox client;
the trusted host invokes the same frozen real compiler. A context query, author call, sync, native visible
check or rejected request all use the same six-submission allowance. No treatment-only free checks.

Construction starts from a compilable stub; change starts from a correct base with new behavior specified
separately. All original IDs must remain bound, and fixed policy/task/tool inputs stay unchanged. Both arms
select an ordinary final source root using exactly {"candidate":"workspace-relative/path.lobo"}; author
drafts and edited originals are equally eligible. Missing selection is a format failure, not a passing
candidate. Primary acceptance requires timely completion, exact response shape, complete grading and
fixed-input/ID/budget integrity. Late correctness does not upgrade a timeout.

Development visible checks use five examples; final native grading uses98parcel/104reservation cases,
including deterministic randomized and explicit boundary inputs. Independent Python oracles define expected
values; reference Lobo candidates pass and deliberately broken boundaries fail. Comprehension allows file
reading/static tools, prohibits execution/translation/simulation, and asks six predictions, direct calls,
impact and helper contracts (nine scored items per attempt). Only the context command is applicable there;
author and sync are rejected. Set-valued contract domains are order-independent; scalar/list integer types
exclude booleans. No global skills were deliberately supplied to either arm. Temporary authenticated Codex homes isolated
user configuration but did **not** fully isolate global skill access; the post-run trace audit below
corrects the stronger isolation expectation in the immutable registration. Provider instructions remain unknown.

## Validation before participants

The user's skill-reload steering was applied before the first participant call. TDD first failed on the
missing driver; expanded tests failed on missing permission/admission functions. A separate regression
caught an order-sensitive contract grader before registration, then passed after repair. No participant
outcome informed that fix.107 harness tests (93existing+14new) and15research tests pass before the run.

Independent native calibration runs four correct references and four compiled boundary faults. Actual
subprocess/mailbox probes run context→author→native check and require rejection of a seventh compiler
request,17commands and a short0.2s synthetic timeout. The synthetic probes are not participant attempts
or token observations; scored timeout remains120s. An initial synthetic-launch argument mismatch is
retained as a validation setup failure, then repaired in the probe adapter without changing model tasks.

The independent Conformance matrix compares specification and actual harness admission/access functions
on ten scenarios. Its strict engine executes a finite TLC model, two model defects, a weakened-specification
challenge, Lean policy proofs/two broken-rule controls, and three Python-policy mutations against unchanged
tests in fresh processes. A broken budget clause can pass the weakened specification while the independent
witness still rejects it. The first contract draft had missing adapter metadata; both schema errors and
corrected runs are retained. These are bounded/abstract policy checks, not a process/OS timing refinement,
proof of the grader's business requirements or adversarial filesystem isolation.

The unchanged334compiler/182editor receipts are reused from the1.11.3 implementation; no new full product
suite is claimed. The registration was committed at ddcb056 before source-free availability and scored
calls. Its source_commit field8988096 denotes product HEAD while writing the manifest; registered harness
and materials are bound by their hashes and the registration commit, not claimed present at that older HEAD.

## Results

All12 scored attempts completed on time with valid final shapes. Both arms accept6/6: construction2/2,
comprehension2/2 and change2/2 each. All808 planned development observations execute and pass across eight
native ELF candidates; all36 comprehension items pass. There are no scored timeouts, retries, replacements,
unattempted assignments or unknown scored usages. The excluded source-free availability check also has
known usage, retained separately:13 known usage records in total,12 in paired analysis.

| Phase | Control accepted | Additional tools accepted |
| --- | --- | --- |
| Construction | 2/2 | 2/2 |
| Comprehension | 2/2 | 2/2 |
| Requirement change | 2/2 | 2/2 |
| Total | 6/6 | 6/6 |

The tools arm invokes **context once**, on reservation comprehension; it returns complete checked facts.
It invokes **author zero times**. All development attempts use ordinary file edits and the common native
check. Thus this pilot observes almost no actual semantic-command use and no agent use of combined
authoring. The synthetic process validation exercises author, but is not evidence of agent benefit.

| Matched task | Control input+output | Tools input+output | Tools/control |
| --- | ---: | ---: | ---: |
| Parcel construction | 73,443 | 57,164 | 0.7783 |
| Reservation construction | 99,908 | 126,615 | 1.2673 |
| Parcel comprehension | 69,872 | 44,976 | 0.6437 |
| Reservation comprehension | 62,034 | 60,426 | 0.9741 |
| Parcel change | 88,516 | 72,355 | 0.8174 |
| Reservation change | 68,854 | 84,608 | 1.2288 |

All six pairs have known usage. Median paired reported input+output ratio is0.8957508 (10.4%lower),
with four pairs lower and two higher. Aggregate totals are446,144 versus462,627 (3.56%lower); aggregate
and median are different summaries. Median paired observed agent-wall ratio is0.8428107. These numbers
include instruction/interaction overhead and provider caching; they are not billing, compiler runtime or
a demonstrated command speedup. With only two pairs per phase and correctness at ceiling, no general
correctness or cost advantage is established.

## Post-run isolation and scope audit

The command audit catches six incidental taskvm skill-read commands in five attempts. Four attempts
successfully read the unrelated `/home/luis/.agents/skills/taskvm/SKILL.md`: control0,7,8 and tools9.
Control4 tries a nonexistent task-local taskvm path; control8 first tries an incorrect global path before
successfully reading the real skill. Some shell commands end with nonzero status after a successful skill
read because a later requested fixture file is absent; content, rather than shell exit alone, establishes
exposure. No additional agent/model was delegated and no external solution, network fetch or alternate
program execution is observed in the retained command traces. Comprehension commands otherwise read
files and use the registered static check/context interface; none executes/translates/simulates the program.

This is an observed failure of the expected global-skill isolation, despite equal configured model/budgets
and identical deliberate common materials. Global skill availability and selection were not fully controlled;
the reason agents selected taskvm was not isolated. The stronger registration claim remains preserved as
written, with this correction clearly marked. Automated primary6/6-versus6/6 scores remain unchanged;
we do not remove, rerun or replace inconvenient trials. Sparse context adoption, zero author adoption and
unequal incidental skill exposure mean the token/wall differences cannot be presented as clean effects
of the commands. Incidental out-of-scope skill output is withheld from public event projections; exact raw
events remain in the verified local archive, and command/exit/hash evidence records the exposure.

All eight selected development roots also pass a separate checked-artifact audit for three I64 inputs and
I64 output, preserving original stable IDs. The first audit adapter used `type` instead of checked-field
`ty` and failed; this post-run adapter error and its correction are retained without changing scoring.
Scope scanning alone does not prove adversarial isolation; the actual command projections support the
limited observations above.

## Evidence, preservation and interpretation

[All results](../benchmarks/results/2026-12-28-context-author-study.json) retain primary outcomes, known
usage, every pair and the posthoc exposure disclosure. [Verification](../benchmarks/results/2026-12-28-context-author-verification.json)
records fresh107 pre-run/109 post-analysis harness tests,15research tests, independent native calibration,
subprocess probes, strict Conformance and formal/fault controls, exact builds and archive hashes. All
setup/negative failures are retained. Public snapshots include initial/final sources, identities, final
answers, native cases and command/usage projections; full raw events and executable artifacts are retained
locally, not claimed backed up or publicly available. Evidence is unsigned local execution, not attestation.

All51 earlier paper objects/199pins and264 registered protected file hashes remain unchanged, including
the frozen1.11.2 binary, current1.11.3 compiler/libraries/editor and old tested skills/reference/studies.
The registered driver and material manifest remain byte-identical to the preregistration commit. Compiler
and editor suites are honestly reused; only research/harness/validation processes are fresh. A generated
Python bytecode file accidentally included in preregistration is removed from maintained tracking with a
local ignore rule; no registered source or scenario bytes are changed.

The supported conclusion is **no demonstrated correctness gain on these small tasks; command usefulness
remains unestablished**. This is also a tool-adoption and isolation finding: agents generally chose the
simpler existing workflow, and temporary CODEX_HOME alone did not isolate other global skill directories.
Before another comparison, separately register stronger host/skill isolation and tasks that actually need
semantic navigation or identity-aware multi-declaration edits; distinguish optional availability from a
required-use treatment. Those are proposals, not authorization for more calls or language/tool changes.
Stop at the registered12 scored attempts and preserve this pilot unchanged.
