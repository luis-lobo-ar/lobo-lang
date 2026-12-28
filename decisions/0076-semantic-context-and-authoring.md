# 0076 — Semantic context and explicit draft authoring

Selected2026-12-28. Status: implemented; final verification recorded below. The user authorized semantic context queries and
one edit/sync/check command, TDD, stable identities, docs/ledger synchronization and preservation of the
frozen research baseline. This supersedes decision0075's feature freeze only for this tooling slice.
No language syntax, native ABI/provider, new model trial or unrelated feature is selected.

Use standard risk mode under agentic-engineering: a bounded local CLI with inspectable new drafts.
Compare (1) replacing original source/sidecars in place with rollback/journaling, and (2) reserving a new
draft directory containing candidate closure, original root, diagnostics and a completion receipt.
Choose2: a single CLI invocation still edits/syncs/checks; neither failed edits nor OS failures can overwrite
original work. Agents continue directly from returned ordinary .lobo files; no projection/new source mode.
Atomic directory creation refuses occupied outputs, including races. A finished receipt is the completion
marker; interrupted filesystem writes can leave an incomplete reserved directory requiring inspection.
No multi-file filesystem atomicity, crash-durability, native execution or automatic publication is claimed.

`context FILE --source ... --root ID [--base REV] [--include ...] [--max-bytes N] --json` reads an explicit
closure, compiles it through the existing checker, and emits stable IDs, checked signatures/actions/contracts,
resolved direct relationships, explicit unknown dynamic calls, requested optional bodies/types/test links,
revision/environment and omission counts. Root contracts/actions/signature cannot be silently dropped.
If they cannot fit, return incomplete without a partial root. Query responses stay within their byte budget.
A missing base discovers the exact captured input revision; a supplied base must match captured bytes.
This is source-snapshot lookup, not a persistent history server or general cached-evidence mechanism.

`author FILE --source ... --base REV --patch EDIT.json --out NEW_DIRECTORY --json` uses a versioned JSON
root-source replacement, with an optional explicit single declaration rename. It copies the explicit source
closure, preserves existing IDs, allocates IDs through the established identity author, and statically checks.
Passing and compile-failing edits retain inspectable drafts and JSON receipts; stale base, malformed request
or an occupied output cannot publish a checked draft. Removed/implicitly renamed IDs remain errors.
Original sources/metadata stay untouched. No arbitrary patch shell, dependency discovery or in-place apply.

Use locked sha2=0.10.9 for content identifiers rather than inventing a hash or requiring an external hashing
executable. The measured need is stable content-bound revision guards across process calls. Include exact
UTF8 source/sidecar bytes, ordered source slot/stem, optional declared-test manifest, compiler/tool protocol
and Core/checked versions. Paths are transport locations, not identities; byte-identical relocated bundles
retain revisions. Checks are static: action declarations are not runtime grants or execution evidence.

Rules: CTX-BASE (exact captured input), CTX-FACTS (checked mandatory facts), CTX-BUDGET (explicit omissions),
AUTHOR-ORIGINAL (no original writes), AUTHOR-ID (preserve or explicitly rename IDs), AUTHOR-CHECK (only
checked candidates advertise checked), AUTHOR-OUTPUT (exclusive new directory), AUTHOR-DRAFT (retain
failed edits and completed receipts). Model/check these rules with TLC, challenged specs, Lean policy proofs
and actual CLI regression tests. Record limits of correspondence and every failed/negative check.

Preserve the1.11.2 native binary, all old registered fixtures/packets/skills,50paper objects/195pins and
research commits. New compiler CLI1.11.3 retains Core1.11. Keep pinned README/spec/reference bytes;
new tooling documentation/CLI help explains current commands. No compiler-generation/backend changes.
Stop at these two commands; proposed cleanup, mutable locals, providers and codecs remain proposals.

The checked declaration and static dependency digests include implementation content and exact executable
identity. Module dependency traversal starts at named members; dynamic/unmaterialized gaps remain explicit.
Vacancy excludes every original source, sidecar, lock and temporary metadata path even when absent.
Real regressions caught both the absent-sidecar collision and the empty module footprint before release.

Final acceptance:334 compiler tests (22 new CLI),182 editor tests/package,93 matched harness and15research
tests; native C/LLVM43 and exact checked-artifact equivalence to the frozen compiler. The strict independent
matrix covers8 cases/2adapters; two correct TLC models, nine model faults, one Lean policy module, three
broken proof rules and four compiled Rust faults pass their expected positive/negative controls. All setup
failures and counterexamples are retained. See research/agent-workflow-2026-12-28.md and
benchmarks/results/2026-12-28-agent-workflow-verification.json for exact source/build keys and limits.
No mechanical Rust/OS refinement, signed provenance or measured LLM benefit is claimed. Append paper
local-051 without changing the earlier50entry objects/195pins. Keep old results and all frozen inputs.
