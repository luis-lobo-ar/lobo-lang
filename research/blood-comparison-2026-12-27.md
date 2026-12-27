# Blood compared with frozen Lobo

Reviewed 2026-12-27 UTC. This is a documentation and selected-source comparison, not an executed
benchmark, compiler audit or new agent trial. Blood is pinned to
[`fbdba9430def73bc6dbebe93411939c080f4e462`](https://github.com/anomalyco/blood/tree/fbdba9430def73bc6dbebe93411939c080f4e462)
(default dev head at retrieval). Lobo is pinned to `525887355ce34d5ef9b4b3e7049f4527ed051f8e`,
compiler/extension1.11.2 and Core1.11. The [source manifest](blood-comparison-2026-12-27.json)
records exact source hashes, review scope and claim classifications.

Blood is a close research comparator, with a substantially broader implemented language/toolchain than
Lobo. It already implements parts of the store-backed, queryable development workflow envisioned for
Lobo. Lobo's current distinguishing work is its explicit agent-development experiments, bounded native
contracts and requirement/evidence prototype. This is an assessment of the inspected artifacts, not proof
that one language produces better software or uses fewer tokens.

## Current implementations and planned scope

| Area | Blood at the reviewed revision | Lobo at the frozen checkpoint |
| --- | --- | --- |
| Execution | Native executables and WebAssembly; VM also used for compile-time work and some tests | Native C/Clang and direct application LLVM backends; reference evaluator; WASM planned |
| Compiler | Written in Blood, with front end, ownership, BIR/IR, native/LLVM and store/query stages | Rust compiler; self-hosting planned |
| Language | Mutable locals, structs/enums, collections, traits, ownership/borrows and linear resources | Immutable records/variants/lists, generic functions/data, checked arithmetic, explicit state-carrying loops, named callbacks with action bounds |
| Dependencies/IO | Service interfaces, implementations wired with needs/layer/provide | Declared actions plus explicit capability handles and launch grants for the closed native catalog |
| Cleanup | defer/errdefer and ownership consumption rules | Explicit cleanup around captured results; try propagates without teardown; invocation exit performs provider cleanup |
| Developer tools | Store-backed lookup, compact/JSON output, integrated test/check/lint/build/package/LSP commands | Compiler/editor/identity tooling and separate lobo-test session prototype; full lobod workspace remains design |
| Tests | Selected tests, property generation/shrinking/replay, provider replacement, finite-model verification library | Independent native oracles, affected/full reuse with explicit conditions, replay/requirements, differential/mutation and bounded TLA+ provider models |
| Libraries | HTTP/SQL/UI and a broad package set | Maintained JSON/HTTP/OS/SQLite subset and examples; narrower ecosystem |

Blood's compiler source and pipeline are described in its
[compiler map](https://github.com/anomalyco/blood/blob/fbdba9430def73bc6dbebe93411939c080f4e462/compiler/README.md).
Its [language guide](https://github.com/anomalyco/blood/blob/fbdba9430def73bc6dbebe93411939c080f4e462/docs/guide/language.md)
and [ownership guide](https://github.com/anomalyco/blood/blob/fbdba9430def73bc6dbebe93411939c080f4e462/docs/guide/ownership.md)
supply the semantics in the table. These richer features add capability and learning surface; their effect
on an unfamiliar model is unmeasured here. Lobo's
[stable core](../spec/core-v1.0.md), [current callback rules](../spec/core-v1.11.md) and
[native contract](../spec/native-interface-v0.1.md) bound the other column. Historical spec sections retain
their checkpoint limits; later versions supersede them.

A VM used during development does not make either native output interpreted. The two projects support
native executables; test-engine choices must be stated when comparing feedback speed.

## Overlap with the original Lobo thesis

Blood's [skill](https://github.com/anomalyco/blood/blob/fbdba9430def73bc6dbebe93411939c080f4e462/skills/blood/SKILL.md)
describes a store-backed workflow, selective lookup and compact machine output. The
[store model](https://github.com/anomalyco/blood/blob/fbdba9430def73bc6dbebe93411939c080f4e462/compiler/store_v2/model.blood)
contains definition identities separate from content/name mappings, workspace images and secondary indexes.
The [history implementation](https://github.com/anomalyco/blood/blob/fbdba9430def73bc6dbebe93411939c080f4e462/compiler/store_v2/history.blood)
contains snapshots with parents/merge relationships and publication state. This is implementation evidence
for a persistent semantic substrate, not merely a proposed database.

I did not establish that Blood exposes all of Lobo's proposed agent-facing typed transactions, authority
approval, requirement obligations or context-omission records. Its documented edit loop still edits source
files and synchronizes the store. Internal store structures do not by themselves demonstrate an externally
stable semantic-edit protocol or guarantees about identity across arbitrary renames.

Lobo's [architecture](../docs/architecture.md) and [state/context model](../docs/state-and-context.md)
remain proposals for a broader revisioned workspace, attributable context, uncertainty and evidence
invalidation. Its [testing session](../spec/agent-testing-v0.1.md) implements a narrower explicit-base,
requirement-bound verification job. We should not describe the whole workspace design as already shipped.
The paper's novelty claim must compare concrete semantics/protocols and measured outcomes; “a language
for agents” or “semantic store” alone is insufficient differentiation against this artifact.

## Services, actions and authority

Blood's [service/error guide](https://github.com/anomalyco/blood/blob/fbdba9430def73bc6dbebe93411939c080f4e462/docs/guide/effects.md)
describes interfaces requested by needs and supplied by provide/layers. This can replace a filesystem or
clock in a test and wrap implementations for logging/policy. Lobo action sets instead declare conservative
operation bounds; handles/grants authorize its actual native calls. Lobo does not currently offer Blood's
general service-provider substitution mechanism. These are related designs, not interchangeable syntax.

Blood also documents runtime requires/ensures and cleanup on structured exits; traps bypass deferred cleanup.
Lobo contracts are runtime checks too, and action checking is not a proof of application correctness.
Neither project's contract syntax should be advertised as verifying arbitrary programs.

Blood's [package guide](https://github.com/anomalyco/blood/blob/fbdba9430def73bc6dbebe93411939c080f4e462/docs/guide/packages.md)
describes dependency grants and host-access limits. Its
[security policy](https://github.com/anomalyco/blood/blob/fbdba9430def73bc6dbebe93411939c080f4e462/.github/SECURITY.md)
explicitly limits those claims: native FFI is trusted, caps are not an OS sandbox, and the pre-alpha
ownership checker has known gaps. Lobo's closed provider limits its supported operations and grants;
it also is not a hostile same-user-process sandbox. No comparative security ranking or independent audit
is performed. Feature breadth and version numbers do not establish production readiness.

## Testing, feedback and the recent skill results

Blood's [testing guide](https://github.com/anomalyco/blood/blob/fbdba9430def73bc6dbebe93411939c080f4e462/docs/guide/testing.md)
documents property shrinking/replay, test providers, VM/native engines and finite-model verdicts, including
inconclusive results. Some Tape/fiber tests require its VM. Its verify library is not the same method as
Lobo's separately checked TLA+ models, and neither finite-model result proves arbitrary application behavior.

Lobo already has selective reuse: [lobo-test](../spec/agent-testing-v0.1.md) can reuse eligible pure checks
in a live explicit-base session, retains failure replay and reports pending/uncovered requirements.
Actionful checks conservatively disable that reuse, and the recent matched development harness rebuilt
native applications for checks. It would be inaccurate to claim Lobo has no incremental testing at all.

Blood integrates its lookup/test/cache workflow more broadly. Its
[compiler workflow](https://github.com/anomalyco/blood/blob/fbdba9430def73bc6dbebe93411939c080f4e462/docs/compiler-workflow.md)
keeps a store warm, selects tests reaching edited definitions and exposes signatures/callers instead of
requiring full-file reads. Its
[output implementation](https://github.com/anomalyco/blood/blob/fbdba9430def73bc6dbebe93411939c080f4e462/compiler/drive/scalpel_cli.blood)
explicitly detects agent environments and offers compact/plain/JSON modes. These are operational features
worth studying alongside instructions.

Our [v3 trial](v3-skill-study-2026-11-26.md) had20 timeouts,12 unchanged sources, three compile failures
and no usable scored token records. Blood's tighter feedback loop is therefore a relevant hypothesis for
Lobo's next workflow comparison. The causal benefit is unmeasured: no Blood trial ran here, and that older
study used different programs, contracts, engines and a full native build policy. Adding more skill prose
alone did not demonstrate a gain in our fixed setting; that is not evidence that every skill is useless.

## Ecosystem, performance and research interpretation

Blood's [README](https://github.com/anomalyco/blood/blob/fbdba9430def73bc6dbebe93411939c080f4e462/README.md)
shows service-based HTTP router/client generation, typed SQL mapping, native UI and additional libraries.
Lobo currently requires substantially more application-specific work for comparable breadth. Blood is
the stronger apparent practical platform at this snapshot; that judgment is based on documented features
and source layout, not installation, correctness testing or production use.

The same README reports about0.2s for one incremental compiler-function check in its own large repository,
and smaller compressed WebAssembly than a particular Rust version. Those are author-reported results,
not our measurements, no Lobo baseline, and not a general language-speed or token-efficiency ranking.
A cold Lobo SQLite build and a warm Blood incremental check are different operations. We have not measured
Blood binary sizes, cold/warm build times, runtime throughput, memory usage, agent correctness or tokens.

Blood belongs in our prior-art/comparison set. A future study should distinguish language-core semantics
from the complete language+library+tooling experience, match required behaviors, record cold/warm cache
state and VM/native engines, enforce the same final integration acceptance and retain all failures/cost
unknowns. Include construction, comprehension and requirement changes. Toolchain availability, skills and
new-language familiarity need their own controls. This is a proposal, not authorization for another run.

No compiler, library, editor, skill, previous study or old paper artifact was changed by this review.
The comparison and source records are appended as paper local-049; earlier48 entry objects/186 file pins
remain unchanged. Only repository research/documentation checks run; no Blood installer, build, test suite,
performance experiment or new agent trial is executed.
