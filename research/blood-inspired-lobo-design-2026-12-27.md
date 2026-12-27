# Candidate Lobo improvements informed by Blood

Design models, 2026-12-27 UTC. **None of the proposed syntax or commands below is implemented.**
Lobo1.11.2/Core1.11, its editor, libraries, skills and study inputs stay frozen. The separate
[matched pilot](blood-matched-study-2026-12-27.md) evaluates existing languages; it cannot establish
that adding these features improves Lobo. This document models mechanisms and selection gates.

My recommendation is to improve the feedback loop first: give agents precise, bounded semantic context
and diagnostics, then test scoped cleanup and simpler local state separately. Do not copy Blood's entire
feature list. Provider abstractions should follow an application that needs more than today's explicit
context and action-bounded callbacks. This respects the earlier decision to stop language expansion at
a sufficient core and measure construction, comprehension and maintenance, rather than token brevity alone.

## Evidence and distinctions

The pinned [Blood source review](blood-comparison-2026-12-27.md) documents implemented semantic-store
indexes, definition queries, compact agent output, service/provider substitution, defer/errdefer,
mutable locals, derived codecs and property/shrinking/replay tools. Its reviewed dev revision is distinct
from the pilot's0.0.25 release. Primary references include
[language](https://github.com/anomalyco/blood/blob/fbdba9430def73bc6dbebe93411939c080f4e462/docs/guide/language.md),
[services](https://github.com/anomalyco/blood/blob/fbdba9430def73bc6dbebe93411939c080f4e462/docs/guide/effects.md),
[verification](https://github.com/anomalyco/blood/blob/fbdba9430def73bc6dbebe93411939c080f4e462/docs/guide/testing.md),
[store model](https://github.com/anomalyco/blood/blob/fbdba9430def73bc6dbebe93411939c080f4e462/compiler/store_v2/model.blood),
and [agent output handling](https://github.com/anomalyco/blood/blob/fbdba9430def73bc6dbebe93411939c080f4e462/compiler/drive/scalpel_cli.blood).
These are artifact evidence, not proof of agent gains or invention priority.

Lobo already has persistent declaration identities, native compilation, typed permissions, declared actions,
contextual constructors/callbacks, prefix try, JSON literals, HTTP lifetime helpers and a selective pure-test
session/replay prototype. Its full persistent workspace/context/evidence protocol is still proposed.
Blood makes several of those ambitions concrete in a broader toolchain; it does not erase Lobo's existing
prototype, and a persistent store alone does not establish the entire proposed protocol.

Earlier Lobo studies found correct timeout candidates, repeated inspections/checks, JSON-order mistakes,
invalid conditional statement forms, and branches mixing unwrapped Bool with Ok(true). The
[v3 study](v3-skill-study-2026-11-26.md) hit a budget floor; documentation and prompt changes produced
mixed results. These observations justify hypotheses about feedback and complexity, not attribution of
all failures to language design. New pilot failures must be reported separately, without changing its arms.

| Candidate | Layer | Plausible benefit | Main cost / selection gate |
| --- | --- | --- | --- |
| Revision-bound semantic queries and precise diagnostics | Tooling | Less source search, fewer stale assumptions, quicker error repair | Complete dependency/environment keys and bounded omissions; measure independently of new syntax |
| Scoped cleanup on typed exits | Language, with library alternative | Avoid capturing an outcome solely to ensure close after error | Explicit error precedence, action checking and quota/alias boundaries; first compare library helpers |
| Mutable locals lowered to explicit loop state | Language | Fewer cursor records and full-record rebuilds for iterative algorithms | Preserve pure functions, typed joins and visible mutation; test comprehension as well as construction |
| Explicit service/provider wiring | Library first; possible language construct | Replace native dependencies with deterministic test providers | No ambient capability, exact interface action bounds, provider identity in evidence; require multiple real consumers |
| Generated typed codecs and integrated property/replay workflows | Library/tooling first | Less repetitive serialization, smaller reproducible failures | Wire compatibility, independent oracles and native final integration; no generic derive syntax initially |

## 1. Semantic context and diagnostics without new syntax

Today an agent often opens source files, follows names manually, then checks or compiles the whole bundle.
Stable IDs already support an inspectable relationship graph, but the complete context service remains design.
A Blood-inspired interface would make the needed facts directly addressable. These are **proposed CLI forms**:

```text
lobo context --base REV --root ID --include signature,actions,contracts,callers,tests --max-bytes 8192 --json
lobo explain --base REV --diagnostic DIAG --json
lobo test --base REV --changed ID --reuse-from RECEIPT --json
```

A second **proposed authoring command** could combine source edits, explicit identity synchronization
and checking under one requested base, returning a diff/diagnostic receipt. It must preserve existing IDs
and leave failed edits as an inspectable draft. This is an explicit write operation; ordinary check stays
read-only. A small wrapper could be evaluated before implementing a complete semantic store:

```text
lobo author --base REV --patch change.patch --sync-identities --check --json
```

A context result should include requested base, subject IDs, checked content/dependency hashes, toolchain,
provider/configuration identities, obligations, omitted categories and expansion handles. Mandatory action,
capability and precondition facts must survive truncation; otherwise return incomplete. Never silently resolve
an explicit old base to the moving branch head. A late answer remains an answer about its original request.
Publishing changes uses compare-and-set against the declared base, returning conflict rather than hanging.
Reuse requires a complete semantic footprint, environment/policy match and a permitted pure check. An ID is
identity, not proof that its implementation stayed unchanged. Actionful/native observations need fresh evidence
or an explicitly identified replay environment; the existing prototype already rejects general actionful reuse.

For the observed type error, a proposed diagnostic should say: expected Bool in the other branch because
try unwraps IoResult<Bool>; found Result-like Ok(true). Show the relevant signature and the nearest source
span. A fix is to return true in that branch or wrap both branches consistently. More inference must not turn
an actual branch-type mismatch into accepted code. For rejected conditional statement spelling, state the
current valid binding form explicitly, rather than suggesting an unimplemented grammar.

Acceptance: exact-base late replies, stale implementation with unchanged ID, changed toolchain/provider,
unrelated pure-definition edits, actionful checks, failed builds and truncated context. Tests must reject stale
receipts and still reuse an unaffected pure check. Measure retrieval commands, first diagnostic repair,
whole-task acceptance, requirement coverage and comprehension; report token/time costs for failures too.

## 2. Scoped cleanup while preserving existing error behavior

This is actual current code from [SQL query_raw](../libraries/sql/sql.lobo):

```lobo
fn query_raw(db:Native::Database,sql:Text,parameters:List<Cell>)->RawResult<List<Row>>
actions {db.execute,db.read,db.close} {
  let statement=try Native::sqlite_prepare(db,sql);
  let outcome=run_query(statement,parameters);
  try Native::sqlite_finalize(statement);
  outcome
}
```

It deliberately captures the body outcome before finalize: a body Err must not bypass cleanup; a finalize
Err takes precedence. A **proposed defer spelling**, inspired by Blood, could express the same rule:

```lobo
// PROPOSAL ONLY: not accepted by the frozen compiler.
fn query_raw(db:Native::Database,sql:Text,parameters:List<Cell>)->RawResult<List<Row>>
actions {db.execute,db.read,db.close} {
  let statement=try Native::sqlite_prepare(db,sql);
  defer try Native::sqlite_finalize(statement);
  run_query(statement,parameters)
}
```

Define the semantics before accepting syntax: register only after successful acquisition, capture the handle
value, run registered cleanup in reverse order on normal fallthrough/return/propagated Err, and compute the
body result before cleanup. Continue outer cleanup after an inner cleanup Err. The last failing cleanup in
unwind order overrides the pending result, matching nested existing capture/finalize idioms. Requires/ensures
and action checks remain active, including actions inside cleanup; postconditions observe the final result.
A closer returning a different error type must use an explicit conversion, not automatic widening.

This is **not ownership or leak-freedom**. Aliases, manual duplicate close, returning a soon-closed handle,
closer failure, fatal fuel/quota termination, process death and OS shutdown need separate rules. The finite
model assumes at most two acquired obligations, atomic acquire/register, terminating body/closers and no
manual closer outside the registered sequence. It proves attempt ordering/draining only in that abstraction;
a close attempt need not imply OS release. Existing native invocation cleanup remains a separate fallback.
No uncharged native call or authority may be introduced to make cleanup appear infallible.

Compare against an explicit action-bounded with_statement helper first. Named callbacks plus context can
already centralize a repeated lifetime; a new general closure/ownership system is not justified by this example.
Choose defer only if several lifetimes remain materially simpler and its implementation passes early-error,
close-error precedence, nesting, alias and native quota tests on both C/LLVM and editor paths. No such
implementation has been selected or tested here.

## 3. Simpler local iterative state, still pure at the function boundary

Current Lobo expresses iterative state explicitly with fold/while values. Cursor/State records and spread
updates make data flow precise, but can add scaffolding. A schematic current-style helper is:

```lobo
// Current-style fragment; illustrative, not an executable study fixture.
record Count { pending:List<I64>, total:I64 }
fn sum(values:List<I64>)->I64 {
  let final=fold(i in List::length(values), state:Count=Count {pending:values,total:0}) {
    Count {pending:List::tail(state.pending),total:state.total+List::head(state.pending)}
  };
  final.total
}
```

A **proposed**, narrower alternative to Blood's broadly mutable let is an explicit var binding:

```lobo
// PROPOSAL ONLY.
fn sum(values:List<I64>)->I64 {
  var total:I64=0;
  for value in values { total=total+value; }
  total
}
```

Lower local updates to typed SSA/loop-carried values in the checked representation. An ordinary let remains
immutable. Mutation is lexical and cannot introduce shared/global state, closure captures, native authority
or concurrency. Joins/backedges must agree on types; initialized expected types resolve constructors by
existing rules. Pure local updates do not become external actions. Preserve traversal order, overflow/fuel
behavior and pre/postconditions. Variable renames retain declaration identities; generated phi nodes get
reproducible internal identities, not user-visible churn.

The tiny before/after is not a token-performance measurement. The construct may increase state-tracking
burden in comprehension, and complex aliasing or hidden mutation would defeat the goal. Test equivalent
nested loops, early returns, actionful calls, shadowing, generic values and errors. Compare construction,
change correctness and exact output prediction with and without the syntax on fresh tasks at equal budgets.
Do not add compound assignment, general borrowing, traits and concurrency as a package deal.

## 4. Explicit providers, with actions and authority kept separate

Today's context plus named callbacks is already a useful dependency-injection mechanism:

```lobo
// Current-style signature fragment, with application User/Error types omitted.
fn load<C>(context:C,id:I64,
  lookup:Fn(C,I64) actions {db.execute,db.read,db.close}->UserResult)->UserResult
  actions {db.execute,db.read,db.close} {
  lookup(context,id)
}
```

Start with a library provider record and explicit context for clock/random/network/database test seams.
Only if recurring multi-operation interfaces become cumbersome, consider **proposed service syntax**:

```lobo
// DESIGN SKETCH ONLY; interface and binding syntax are not implemented.
service Clock {
  fn now(cap:Native::Capability)->Native::I64Result actions {clock.read};
}
fn read_time(clock:Clock,cap:Native::Capability)->Native::I64Result
  actions {clock.read} {
  clock.now(cap)
}
// The entry explicitly supplies a live or deterministic Clock provider.
```

No default global provider, implicit root capability, string-based runtime lookup or hidden mutation.
Provider choice is explicit input/context and appears in the checked dependency graph and evidence key.
Each method has a stable ID and an exact declared signature/action bound; a provider body can use fewer
actions than its declared bound, as existing functions can. Calling through the interface still requires
that declared bound. A real native operation still needs an explicit valid capability containing its bit,
resource scope and remaining quota. A deterministic mock may return a value without OS access; that does
not mint a capability usable by another real operation. Tests using a mock establish behavior under that
provider, not integration with the real service. Native tests remain required.

A mock does not make an action-bearing signature pure. The current selective test-session prototype
still cannot reuse an actionful check merely because its provider happens to be deterministic. Native
compiled tests or an explicitly identified future replay/provider harness must exercise that configuration.
Provider replacement must preserve native quotas and audit identity; it cannot reset budgets or relabel
real native IO as a pure observation.

The authority model covers the real native-call branch with two permission atoms. It checks subset-only
binding and declared/authorized native calls, and has a positive-service obligation to reject an always-deny
"safe" design. It does not model provider dispatch, generics, mock fidelity, OS sandboxing, rate-limit races,
FFI, native budgets or whole-program enforcement. Lobo's existing typed permissions and callback bounds
must be retained, rather than replaced with a service annotation mistaken for runtime authorization.

## 5. Codecs, properties and replay as libraries/tooling first

Blood's derives and integrated property workflows suggest improving generated work, not merely shortening
source. Lobo JSON literals already insert object/field builders automatically; preserve that convenience.
The next possible codec interface is a generated library function such as encode_user(user) and a matching
validated decoder, generated from a pinned schema with stable field IDs and explicit wire names. Do not
introduce a generic @derive grammar before a library generator demonstrates the missing abstraction.
Keep JSON ordering, escaping, UTF-8, number bounds, unknown fields, missing/null distinctions and versioning
in an explicit wire contract. A changed record with unchanged nominal ID must still invalidate its codec.

Extend the existing test-session/replay prototype toward first-class generators, deterministic seeds,
shrinking and minimal structured counterexamples. Replay receipts must bind generator/test versions,
subject/dependencies, environment/provider, limits and seed. A property that only reimplements the same
algorithm can agree on the same bug; keep independent boundary/standard vectors and mutants. Native final
checks are required even if fast internal/VM checks exist. No unmeasured claim that a semantic cache,
shrinker or generator automatically improves agent success.

## Bounded semantic checks and selection limit

Three [TLA+ models](models/blood-inspired-2026-12-27/README.md) check the cleanup, provider-authority
and evidence rules. Results and counterexamples are documented there. They are proposed contracts, not a
change to Lobo or a refinement proof. No Lean theorem or compiler implementation is supplied.

The finite shortlist is five candidates, with at most three possible language additions: scoped cleanup,
local mutation and explicit service interfaces. Tooling/codecs/properties should be attempted without new
syntax first. Select one change at a time only after its gate, keep the other candidates proposed, and stop
if a library/helper addresses the measured problem. Use preregistered fresh tasks to compare each change;
keep all failures and avoid selecting tasks from the exact examples used to design the feature.
The goal remains better software construction, comprehension and changes under fair budgets. Reduced
tokens are a secondary cost outcome, never a substitute for correctness or evidence freshness.

Any subsequently selected syntax change must begin with failing conformance/behavior tests and update
parsing, checking, native C/LLVM paths, checked-artifact validation, VS Code highlighting/navigation,
reference/skill documentation and the decision ledger together. Preserve stable IDs and frozen research
fixtures. These are future acceptance gates, not work performed or authorized by this proposal.

A post-registration documentation lesson from this pilot is also relevant to agent-facing APIs: derive
machine-readable argument bounds and response schemas from one contract, and keep schema metadata out
of payload examples. The new shared prose omitted the scheduler validator's24-entry dependency ceiling;
one Python response copied a keys metadata member from the response description while getting all
content items right. Inputs and primary grading were preserved. These observations motivate a schema
consistency check and concrete payload examples; they do not prove a language or documentation cause.

In the completed pilot, all six Lobo development candidates pass, while Lobo uses a median7 command
items per development task versus Blood5, Rust4 and Python4. Identity synchronization/inspection is a
candidate source of extra tool turns, not evidence that stable IDs should be removed. Three recovered
Blood diagnostics give concrete examples of actionable feedback (literal typing, unhandled Vec.pop
failure, i64/u64 conversion); Lobo had no visible compile errors in this cohort. These are observations,
not a causal diagnostic or authoring-wrapper experiment. They strengthen the case for testing tooling
before adding syntax; no core expressiveness failure was observed on the selected small tasks.
