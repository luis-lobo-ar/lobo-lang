# Semantic-context and draft-authoring checks

[Decision0076](../../decisions/0076-semantic-context-and-authoring.md) selects this slice;
[the user guide](../../docs/agent-workflow.md) describes its actual CLI contract.
These are engineering checks, not a new matched agent study or proof of better model performance.

Rules and concrete checks:

| Rule | Observation / forbidden neighbor | Executable coverage | Model/proof |
| --- | --- | --- | --- |
| CTX-BASE | Exact bytes/toolchain; stale inputs cannot silently select new facts | stale-byte and sidecar/relocation tests; CTX scenarios | Context Base; Lean stale_cannot_publish covers the shared abstract guard |
| CTX-FACTS/BUDGET | Required facts survive or response is explicitly incomplete; bytes include newline | contracts/types/native/reference tests, byte/diagnostic bounds | Context Facts/Budget/Positive; context_has_complete_facts |
| AUTHOR-ORIGINAL | Source/sidecar bytes unchanged, including a failed edit | before/after CLI tests and AUTHOR scenarios | Workflow Original; originals_preserved |
| AUTHOR-ID | Existing IDs retained, additions allocated, explicit rename follows its ID | managed/inline/rename/initialization tests | Workflow Identity; checked_requires_identity_and_static_check |
| AUTHOR-CHECK | No failed candidate advertises checked | compile-failure/repair receipt tests | Workflow Checked; checked_requires_identity_and_static_check |
| AUTHOR-OUTPUT | Exclusive reservation preserves occupied output | occupied/symlink/two-writer tests | Workflow Output; occupied_cannot_publish |
| AUTHOR-DRAFT | Passing and invalid candidates retain receipts; matching requests make progress | native demo, failed-draft repair and matrix | Workflow Positive/Termination; matching_vacant_input_gets_a_receipt |

Run CLI tests with `cargo test --locked --test agent_workflow`. The new public pure binding lookup lives
in identities; tooling itself is CLI-private. Core parsing/checking/code generation is reused unchanged.
TDD's initial six tests fail on unknown commands, then implementation regressions reveal a missing checked
call edge and a receipt/stdout mismatch. Original logs are retained with final results.

Run the formal checks with explicitly installed pinned tools; the runner never downloads or substitutes them:

```sh
python3 verification/agent-workflow/check.py --out NEW_DIRECTORY \
  --jar /path/to/tla2tools-1.7.4.jar --lean /path/to/lean-4.19.0/bin/lean
```

[Tool identities](toolchain.json) record TLC's pinned digest and the official Lean4.19.0 release URL,
observed archive/binary SHA256 and missing published asset digest. This task prepared Lean in an isolated
verification cache, without changing global PATH or native LLVM tools. Lean stdlib/kernel, OS filesystem,
the existing checker/identity author and sha2 library are trusted dependencies. This is not an attestation.

Two correct finite TLA+ models check safety plus weakly fair termination/positive behavior. Workflow explores
all matching/occupied/valid boolean combinations; Context explores budgets1..3 and matching/nonmatching
bases. Nine deliberate defects must fail named invariants/progress. An isolated weakened Original clause
lets the write-original defect pass, while the independent witness still forbids it. Lean proves abstract
policy facts with an axiom audit (propext only where reported, no sorry/admit); three broken rules must fail
the unchanged proofs. There is **no mechanical refinement proof** of JSON serialization, filesystem code,
SHA computation, general program requirements, crash durability or native integration.

`mutate.py` compiles the actual CLI in an isolated source copy, checks its baseline, then requires real
regression failures for skipped revision guard, false checked flag, writing original source, and occupying
an original metadata namespace. Parser,
compiler/tool failure or a missing executable cannot count as killing a mutation. Temporary source copies
are removed; logs/diffs are retained and the task-owned build cache can be cleaned after verification.

The root [Conformance contract](../../agent-workflow.contract.json) registers independent policy/Rust-CLI
scenario adapters, the formal/mutation engine and strict observed-detail requirements. No sample contract
is claimed as coverage. Run after preparing installed tools:

```sh
LOBO_LEAN=/path/to/lean-4.19.0/bin/lean \
LOBO_TLA2TOOLS=/path/to/tla2tools-1.7.4.jar \
conformance verify --contract agent-workflow.contract.json --strict-details --json
```

The eight scenarios cover fresh/stale/bounded context, valid/invalid/stale drafts, occupied output and
absent-but-reserved original metadata slots.
The CLI adapter builds fresh; the policy adapter never reads candidate output or expected CSV columns.
Matrix agreement has finite scope, separate from proofs and mutations. Full compiler/editor checks and
baseline byte pins are reported separately. Engine logs live under target/agent-workflow-evidence.

`demo.py --compiler PATH --frozen PATH --out NEW_DIRECTORY` edits the public fixture into a new draft,
checks its program matches frozen1.11.2, and executes C/LLVM native binaries expecting43 for input21.
It changes neither original fixture bytes nor the old compiler. These fixtures are public tooling examples;
no frozen research fixture, old skill/reference packet or participant result is updated.

Output vacancy includes exclusion of every original source/sidecar/lock/temp pathname, including absent
metadata slots. That refinement is mapped by the absent-sidecar regression and protected-slot scenario;
the model vacancy boolean abstracts this guard, not just physical directory nonexistence.
