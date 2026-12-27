# Blood, Lobo, Rust and Python: matched agent pilot

Completed2026-12-27 UTC. All36 registered attempts ran with GPT-5.6-Luna/high at the same
120-second,16-command-item,6-public-check limits. Blood and Rust accept9/9, Lobo8/9, Python7/9.
**All24 construction/change candidates pass their full final suites.** The differences are in source-only
comprehension, including one response-format failure. Lobo1.11.2/Core1.11 remains frozen.

| Language | Construction | Comprehension, strict | Requirement changes | Total |
| --- | --- | --- | --- | --- |
| Blood0.0.25 | 3/3 | 3/3 | 3/3 | 9/9 |
| Lobo1.11.2 | 3/3 | 2/3 | 3/3 | 8/9 |
| Rust1.92.0 | 3/3 | 3/3 | 3/3 | 9/9 |
| Python3.12.3 | 3/3 | 1/3 | 3/3 | 7/9 |

Every development task executes its final native/runtime suite:573 case observations per language,
2292/2292 pass. These overlap task requirements and public examples; they are not2292 independent tasks.
All18 Blood/Lobo/Rust final executables are ELF binaries; six Python candidates use its interpreter.
There are no timeouts, infrastructure stops, unknown scored usages, replacements or late public checks.
Comprehension tools remain disabled; twelve answers cover132 items,130/132 content items correct.

This is a small exploratory pilot on three public algorithm families with one repetition per phase/language.
It establishes feasibility and the observed outcomes, not a general language ranking, immutable model
behavior, causal syntax benefit or production readiness. All four can construct and change these programs.
No core expressiveness failure was observed; adding syntax is not required to solve these selected tasks.

## Failures and interpretation

Lobo and Python make the same ledger prediction error: after credits1000000 and1, they accept a debit
of1000001. The helper explicitly permits amounts only0..1000000. Correct final balance/peak are1000001,
rejected1, audit[1000000,1000001,1000001]; both answers predict balance0/rejected0. Source, requirements
and executable calibration agree, so this is an observed rule-application failure. One run cannot attribute
it to language, attention, training or documentation. The identity of the miss across languages argues
against treating it as uniquely Lobo syntax.

Python's scheduler answer gets all11 content items right but adds a keys field. Strict response shape
rejects it. The supplied schema-description object itself contains keys metadata, so priming/ambiguity is
plausible and untested. Treat this as format compliance, not Python semantic comprehension. A labeled
**posthoc content-only** diagnostic yields Blood3/3, Rust3/3, Lobo2/3, Python2/3; primary scores stay intact.
The [posthoc audit](snapshots/2026-12-27-blood-study/posthoc-audit.json) preserves all item differences,
extra keys and the unchanged primary outcomes. No response was repaired or retried.

A documentation audit found one omitted bound: the shared prose did not state the frozen validator's
maximum24 dependency entries per scheduler job. No submitted witness/counterexample exceeds it, so no
observed rejection depends on that ceiling. This does not prove the omission had no behavioral effect.
Keep the registered grader/input bytes and report the limitation; use one machine-readable contract for
future prose/validator generation. The schema metadata issue also motivates concrete payload examples.

Blood recovers three visible compiler errors: an untyped numeric literal, an unhandled Vec.pop failure,
and an i64/u64 conversion. Diagnostics identify the source and permitted repair; final candidates pass.
Lobo/Rust/Python have no visible compiler errors. Median development command counts are Blood5,
Lobo7, Rust4, Python4. Lobo performs identity synchronization/inspection in several tasks. This suggests
testing authoring/context tooling, not removing stable IDs or claiming that a particular diagnostic
caused a token improvement. Tool calls and final source are retained per attempt.

## Reported costs

All36 scored and one excluded source-free availability usage records are known. Scored input+output:
2326658 tokens; including availability:2335359. Cached input is already part of input, not added again.
These are accumulated provider counters across agent turns, not unique source tokens, billed cost, energy
or parent/harness-development tokens. Model alias is gpt-5.6-luna, reasoning high; CLI0.177.1.

| Language | Reported input+output,9 attempts | Cached input subset | Uncached input+output, derived | Median wall seconds |
| --- | --- | --- | --- | --- |
| Blood | 572476 | 487895 | 84581 | 40.85 |
| Lobo | 812910 | 713485 | 99425 | 46.93 |
| Rust | 443941 | 365419 | 78522 | 27.87 |
| Python | 497331 | 424184 | 73147 | 32.83 |

Median paired total-token ratios use the same family/phase and **all nine complete pairs**, including
failures. Versus Lobo: Blood0.83894, Rust0.66721, Python0.80720. For Blood specifically, construction
is0.65683 on3 pairs, comprehension1.00554 on3, changes0.83894 on3. Overall Blood's paired median
is16.1% lower here; its comprehension cost is essentially equal. Ratios of aggregate totals are different
statistics and must not replace these paired medians. Python's lower counts do not erase its failures.

Wall-time medians mix three matched phases, include startup/build/check work and are shared-host task
costs, not native runtime or compiler-speed measurements. Input counts are affected by source/guide size,
repeated context and tool turns. No profiling isolates a causal limiter; no runtime-speed superiority claim
is supported. OS caches/provider latency are uncontrolled; short TLC proposal checks ran on the shared
16-core host during part of the cohort. No native performance benchmark was requested or added here.

## Registered methods and preservation

[Decision0075](../decisions/0075-blood-matched-agent-pilot.md) and the
[exact registration](snapshots/2026-12-27-blood-study/registration/manifest.json) were pushed in commita5516fd
before canary/scored calls. The [original human protocol](snapshots/2026-12-27-blood-study/registered-study-report.md.txt)
is preserved byte-for-byte. The new cohort has ledger, scheduler and frames construction/comprehension/
changes in all four languages. Rotating sequential order, one repetition, no hard token cap; do not merge
historical Sol/Luna or harder v3 outcomes with this cohort. No language-specific skill is installed.

The same shared task/domain/schema, deterministic independent Python oracles and public/private cases
apply to all four. Source-only comprehension includes TASK/GUIDE once and omits fixed CLI/check adapters.
The guide sizes are Blood2599, Lobo3045, Rust1588, Python1524 bytes: this compares guided language/toolchain
use, not a controlled syntax-only or prior-familiarity effect. Full semantic-store/provider/property workflows
are not isolated. Fixed IO wrappers are excluded from algorithm edits; Blood numeric frame bytes normalize
to common lowercase hex. Changed DTOs expose new enum/field shapes before agents adapt base logic.

Blood releasev0.0.25 resolves to commit427981f4d5a53da52eaa1f70b75170bd23c2de46 and archive SHA256
0c5e90877eda2a174500dbe02f37b35b0c5e771a7e60919b3eb42cb517fd7e84 (140098080bytes). Its local binary
reports blood0.0.25/store vintagee480e909; it differs from the dev revision in the earlier
[source review](blood-comparison-2026-12-27.md). Archive/metadata/tag resolution and all69 toolchain file
hashes are retained. Every graded compile has a fresh external cache; no participant invokes an explicit
shared Blood cache. Bundled immutable standard artifacts are permitted, like other installed toolchains.
Lobo uses the pinned native binary SHA2568d9f84530b8d34a6a72597d25befc249a604430a6569656b4184721e1e444d9d;
Rust optimized native and Python stdlib use recorded versions. Grading occurs after the agent window.

Calibration first builds24 references and24 deliberately broken boundary variants: references pass,
mutants compile and fail,4584 case observations. Another96 comprehension prediction/witness checks agree
with executable references (Python uses its runtime). These are finite validation, not formal proof.
All400 protected files, registered code/input/toolchain hashes and49 prior paper entry objects/189pins
remain unchanged. The earlier312-pass compiler receipt is reused by hash; no new full compiler/editor run.

Setup/calibration failures are retained: in-checkout Blood cache rejection; missing manifest separators/
unhandled UTF-8 conversion; nonexistent str.bytes; stale skill path/wrong paper-index discovery. Harness
and report tests first failed for missing new modules, then93 total harness and15 research tests pass.
The source exporter later tried reading generated Python bytecode as UTF-8. Its failed partial export/log
is preserved. A separate after-score preparation step relocates18 bytecode files with hashes, leaving
source/grading/prompt/code unchanged; the registered report then exports and audits all36 attempts.
This is an artifact-layout repair, not a treatment, source repair or primary regrading.

See the [public data](../benchmarks/results/2026-12-27-blood-study.json),
[attempt exports](../benchmarks/fixtures/blood-study-20261227),
[evidence map](snapshots/2026-12-27-blood-study/README.md),
[verification](verification-blood-matched-study-2026-12-27.json) and
[paper preservation](../benchmarks/results/2026-12-27-blood-paper-preservation.json).

Raw ignored local archive: 2851members, 292412315bytes, SHA256
0746921f2fb3af602906a6894212b67d16aaee6bf83ebcaeed8f3f6900bb4ae9. Every member's bytes/hash were verified. Its
[manifest](snapshots/2026-12-27-blood-study/raw-archive-manifest.json) records limits: local retention,
not off-device backup; credentials stayed outside evidence. Final document/index checks are outside
the closed raw archive.

## What to test next, without unfreezing Lobo

The [before/after design proposals](blood-inspired-lobo-design-2026-12-27.md) model five candidates:
revision-bound semantic/authoring queries, scoped cleanup, explicit local mutation, service/provider wiring,
and generated codecs/property/replay tooling. Prefer tooling/library steps before new syntax. Keep current
constructors, prefix try, actions, grants, stable IDs and selective test-session semantics; copying Blood's
entire language is not the goal. Provider substitution cannot mint authority, reset quotas or make declared
actionful checks pure.

Three [abstract TLA+ models](models/blood-inspired-2026-12-27/README.md) complete safety/progress checks;
nine deliberate defects fail their named invariant, including always-deny/reject variants. Two authoring
failures are retained: mixed result tags caused a TLC runtime exception; a stale-base publish guard caused
a progress counterexample. Correcting the assignment allows conflict completion without weakening the
property. These are bounded proposal models, not implementation/refinement/Lean proofs or measured agent
gains. No proposed syntax, compiler, library, editor or skill change is implemented. Stop at the registered36.
