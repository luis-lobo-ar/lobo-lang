# Blood, Lobo, Rust and Python: matched agent pilot

Registered 2026-12-27 UTC. Status: registration complete; scored trials pending.

[Decision0075](../decisions/0075-blood-matched-agent-pilot.md) selects36 fresh attempts on ledger,
scheduler and binary-frame parsing: construction, source-only comprehension and requirement changes in
Blood, Lobo, Rust and Python. All use GPT-5.6-Luna/high with120seconds,16 command-execution items and
6 visible checks. No hard token cap is available. Participants run sequentially in a predetermined
rotating language order; none is a historical control. One repetition per assignment is an exploratory
pilot, not a powered superiority test or an unseen benchmark.

The exact [registration](snapshots/2026-12-27-blood-study/registration/manifest.json) pins code, schedule,
all delivered bytes/prompts, toolchain and native calibration. Blood0.0.25 release commit
427981f4d5a53da52eaa1f70b75170bd23c2de46 differs from the dev revision in the earlier
[source review](blood-comparison-2026-12-27.md). The140098080-byte Linux release archive SHA256 is
0c5e90877eda2a174500dbe02f37b35b0c5e771a7e60919b3eb42cb517fd7e84. It is isolated locally;
no global installer or PATH changes. Every graded Blood compile gets a fresh external cache and emits a
native executable. Its bundled standard store is immutable, like other languages' supplied toolchains;
OS caches are not flushed. Rust uses optimized native builds; Lobo uses the frozen native compiler;
Python uses its stdlib interpreter. The grader recompiles candidates and checks actual output.

All48 calibration variants build:24 references pass,24 boundary mutants fail,4584 case observations.
Another96 prediction/witness/counterexample checks agree with executable references (Python uses its
runtime). Shared response shape and closed-input domains are disclosed. Comprehension includes TASK
and GUIDE once, omits fixed CLI adapters and check implementation, and accepts a single bare JSON object.
Construction edits a compile-valid stub. Changes start from base logic with updated fixed DTOs; new enum
cases can require static exhaustiveness work. Six visible submissions remain available; each submission
runs the original public case set (7/9 base,8/12 changed depending on family).

Guide bytes: Blood2599, Lobo3045, Rust1588, Python1524. No language-specific skill is installed. This is
a whole language/toolchain plus compact-guide comparison; it does not isolate language familiarity,
syntax, full semantic-store workflow or skill effects. Final grading is outside participant time;
pending public checks can drain after termination without more usable time. Completion and candidate
correctness are separate. Token counts include failures when reported; unknowns are never zero.

Setup retained two reference-adapter calibration failures: missing package separators/unhandled UTF-8
conversion and the nonexistent str.bytes method. The first hello build rejected an in-checkout cache;
the external-cache build succeeded. Discovery also found a stale skill path and a wrong paper-index
filename before resolving their actual locations. New harness/report tests first failed for missing new
modules, then passed13 tests including real prompt-generation interception without a model call.
All failures occurred before registration/calls and remain in the raw evidence.

Frozen Lobo products/libraries/editor/skills and all old studies remain unchanged. The earlier312-pass
compiler receipt is reused by hash; it is not a new full compiler/editor run. Native reference calibration
and focused research/harness/link checks are new. Results, audit, limitations and separate Blood-inspired
proposal models will be added after the registered run. No outcomes are claimed yet.
