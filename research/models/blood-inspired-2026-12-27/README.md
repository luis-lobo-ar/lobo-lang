# Abstract models for Blood-inspired Lobo proposals

These are **proposal models**, not implemented Lobo semantics or proofs of compiler/native behavior.
They accompany the [design alternatives](../../blood-inspired-lobo-design-2026-12-27.md).

Run with the already installed, pinned TLA tools1.7.4 jar; no automatic download:

```sh
python3 research/models/blood-inspired-2026-12-27/check.py --jar /path/to/tla2tools.jar --out NEW_DIRECTORY
```

The runner checks SHA256936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88,
uses one TLC worker/256MB heap, and removes only its disposable TLC state directory after recording
logs/commands. Any unexpected result or45s timeout fails the run. Correct models must finish without
errors and with zero queued states. A deliberate defect must violate its named rule with a trace;
parse errors, runtime exceptions and incomplete searches do not count as killed defects.

| Model / obligation | Bound and assumptions | Intended observation / forbidden neighbor |
| --- | --- | --- |
| ResourceScope / normal-exit cleanup | At most2 acquisitions; acquire/register atomic; no manual close; terminating body/closers; synchronous typed returns | Drain attempts once in LIFO order on success and typed errors; skip-on-error and FIFO must fail |
| ProviderAuthority / explicit authority | Two permission atoms, all root/request/declaration subsets, one native-call attempt | Permit eligible calls; never mint grant bits or call outside declared/root bits; always-deny must fail |
| EvidenceBase / receipt and request identity | Two revisions/definitions,2 environments, pure/actionful checks; A changes, B stays unchanged; optional branch advance | Permit unaffected pure reuse; reject stale hash/environment, wrong requested base and always-reject; finish conflict rather than block |

Each correct model checks weakly fair eventual completion as well as safety. Fairness assumes its enabled
local transition is eventually taken; it does not prove a real scheduler/OS/model server makes progress.
Evidence's hashes are abstract dependency fingerprints, not cryptographic algorithms; correctness assumes
a complete collision-free semantic key supplied by the future compiler. No cryptographic hardness claim.

State fields map to proposed compiler obligations: pending/attempted to cleanup lowering; root/requested/
declared/grant to explicit permission checks; base/branch/receiptBase to explicit query base and CAS;
subject/environment/actionful to evidence-footprint eligibility. This is a correspondence table, **not a
mechanical refinement relation**. No product code is modified and no new native guarantees are inferred.
The cleanup model records attempts, not observed OS release after failed close. Provider dispatch/mock
fidelity, concurrency, budgets/fatal termination, alias ownership, partial context and distributed recovery
remain outside the models. No Lean tool/theorem was available or run.

The [verified results and counterexamples](../../snapshots/2026-12-27-blood-study/proposal-models/results.json)
contain all12 checks: three correct models complete (25/384/72 distinct states), nine defects violate
exactly the named rule. Correct models have zero queued states and pass eventual completion. Mutants
include skip cleanup on body error, FIFO cleanup, minted grant bits, undeclared native calls, always-deny,
stale implementation/environment, wrong receipt base and always-reject reuse. Deliberate traces are
expected evidence, not agent-comparison failures.

Two authoring failures remain preserved: mixed string/integer result tags initially caused a TLC runtime
exception, not a valid check; after consistent tags, EvidenceBase exposed a real progress defect in the
model. Missing parentheses accidentally guarded Publish on branch=base, so a moved branch left a
resolved request stuck. Correcting the boolean assignment allows completion with published=false;
no property was removed or weakened. B is independent of the edited A in the final abstract footprint.
These checks are finite counterexample searches with TLC fingerprint collision risk, not inductive proofs.
