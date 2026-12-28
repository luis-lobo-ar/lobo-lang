# Semantic context and draft authoring: implementation evidence

Compiler1.11.3 implements the first two selected Blood-inspired tooling proposals. Core1.11, the native
ABI and generated program semantics remain unchanged. This is engineering validation; it measures no
agent construction, comprehension, requirement-change or token benefit. Prior comparison findings remain
historical results for frozen1.11.2.

## Delivered behavior

`lobo context` checks an explicit source closure and returns bounded, versioned JSON: stable declaration
IDs, signatures, actions, contracts, direct calls, function references, types, unknown callback counts,
optional bodies/callers and declared test links. Exact running executable and captured input bytes bind
the revision. Implementation and reachable checked-declaration digests distinguish a changed helper from
an unrelated declaration. Missing mandatory facts never masquerade as complete context. Module inventories
name entrypoints; unmaterialized templates and dynamic targets remain explicit gaps.

`lobo author` takes that revision plus a strict root replacement request, reserves a **new draft directory**,
synchronizes identities using the established author and checks the copied closure. Passing and invalid
candidates retain receipts, diagnostics and before/after paths. Original inputs are unchanged. Explicit
renames preserve IDs; implicit deletion/rename fails. Draft output cannot occupy any original source,
sidecar, lock or temporary metadata path, including currently absent slots. Agents can compile returned
ordinary Lobo sources directly. There is no hidden projection or automatic in-place adoption.

[The guide](../docs/agent-workflow.md) defines flags, schemas, error/recovery behavior and limits;
[decision0076](../decisions/0076-semantic-context-and-authoring.md) compares new drafts with in-place
journaling. Exclusive new drafts make original preservation inspectable without introducing a multi-file
rollback protocol. Failure after reservation can leave an incomplete directory; a final receipt marks a
completed attempt. An unchanged old receipt is not evidence about subsequently edited paths.

## Validation and failures

The initial six CLI tests failed because both commands were absent. The first implementation passed seven
of nine: checked AST calls were internally tagged, and the failed-draft stdout differed from its persisted
receipt. Both failures were repaired and retained. Expanded tests cover stale source/metadata bytes,
relocation, bounded diagnostics, required contracts, native actions, dynamic references, declared tests,
explicit rename, initialization, invalid edits/repair, concurrent output reservation and original bytes.
Two final regressions caught an absent metadata path becoming an output directory and an empty module
static-dependency footprint. Both reproduce before repair and pass afterward. The final CLI suite has22
tests. A verifier run copied the new module regression alongside the preceding implementation while that
repair was underway; its baseline correctly failed. That superseded run is retained, not counted as an
accepted final receipt.

The full compiler suite passes334 tests on the final implementation. The editor passes182 tests, and the
1.11.3 VSIX packages successfully. Core grammar/highlighting/navigation need no behavioral change; extension
versions and installation instructions follow the CLI release. Existing matched-study harness93 and
research15 tests pass. The native end-to-end fixture edits/syncs/checks, compiles through C and LLVM,
returns43 for input21, and produces the same checked artifact as the frozen1.11.2 binary.

The independent Conformance matrix compares a policy adapter with the real Rust CLI on eight scenarios.
The final strict receipt also executes two finite TLC models, nine deliberately broken model variants,
one Lean policy module and three broken-rule proof controls, a weakened-specification challenge, and
four compiled Rust implementation mutations. Each deliberate defect fails its intended test/property;
the weakened original-write clause demonstrates how a defective specification can misleadingly pass.
Model parsing/precedence mistakes and an initially over-narrow Lean negative-error recognizer are retained
as setup failures, alongside the corrected results. Tool absence or compile failure cannot count as a
killed Rust mutation.

Lean4.19.0 was missing and was prepared in a task-local cache from its official release. An impractically
slow streaming download was interrupted and retried with validated HTTP byte ranges. The official release
provided no published asset digest: the recorded archive/binary hashes identify observed bytes, without
claiming authenticated publisher checksums. Existing pinned TLC1.7.4 and native toolchains were reused.
Global PATH and LLVM tools were unchanged. See [tool pins](../verification/agent-workflow/toolchain.json).

## Scope of assurance

The models explore bounded abstract transitions; Lean proves policy functions, not a refinement of the Rust
filesystem or compiler. These checks do not establish crash durability, adversarial filesystem isolation,
general program correctness or execution evidence reuse. The filesystem, existing checker/identity author,
Lean kernel/stdlib and established sha2 library remain trusted dependencies. No runtime grants come from
actions/context; test links are explicitly unexecuted. Generic source templates, historical revision lookup,
a semantic daemon, dynamic target discovery and automatic adoption remain outside this slice.

No model participant was called and no tested skill was retuned. Fifty prior paper entry objects and195
file pins are preserved. The former400 protected comparison inputs are checked at task-start Git revision
bb827cae66495666f4a45b10f1e4330d722c2e6e; evolving CLI files are intentionally not claimed unchanged at the
new head. The frozen binary, reference graph, tested skills, registered trials, old results and pin objects
stay byte-identical. New documentation is additive because pinned historical guides describe the tested
version. [The verification result](../benchmarks/results/2026-12-28-agent-workflow-verification.json) links
fresh checks, exact source/build identities and the retained local archive; it is unsigned local evidence.
