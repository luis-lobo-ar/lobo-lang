# Lobo behavioral verification preview

Start with [an order](order.lobo) or [two account operations](account.lobo).
Both are executable Core 1.11 programs. The experimental [lobo-verify](lobo-verify) command reads
the compiler's checked artifact. It runs Lean 4 and TLC externally. Native applications need neither.
[Decision 0078](../../decisions/0078-behavioral-verification.md) records the design and remaining chapters.

![State transitions generated from order.lobo](../../research/snapshots/2026-12-28-behavior/order/states.svg)

**Try the [standalone explorer](../../research/snapshots/2026-12-28-behavior/order/explorer.html)** by downloading
the HTML file and opening it locally. Start with Ship. The order stays pending. Choose Pay, Ship and Deliver.
Undo steps through the trace. The transition table includes all unchanged cases.
The browser simulates the generated table. Native comparisons run separately.

## Run it

From the repository root, use Python 3.10+, the Lobo 1.11.3 compiler and a fresh output directory per command.
Set `LOBO_COMPILER` to the compiler executable if it is outside `dist/lobo-1.11.3/lobo`.
To use an installed compiler set `export LOBO_COMPILER="$(command -v lobo)"`. A source checkout can
build it with the [compiler workflow](../../docs/compiler-development-workflow.md) and use
`export LOBO_COMPILER="$PWD/target/release/lobo"` after a release build.
Graphviz `dot` enables SVG diagrams in the offline explorer and is required for the full tests.

```sh
v=verification/behavior
"$v/lobo-verify" emit "$v/order.lobo" "$v/order.policy.json" --out target/order-views
"$v/lobo-verify" explore "$v/order.lobo" "$v/order.policy.json" --out target/order-search
"$v/lobo-verify" inspect examples/native/snapshot.lobo \
  --source libraries/native/native.lobo --source libraries/native/permissions.lobo \
  --out target/snapshot-views
```

Open `target/order-views/explorer.html`. The output also includes Mermaid state, type, sequence,
requirement, dependency, action, permission and verification diagrams. The sequence follows a longest
among the shortest paths to reachable states. The JSON graph includes every edge and a shortest path to
each reachable state. `inspect` accepts explicit bundles and produces context, contract and dependency
views without executing the application. Direct calls, references, callback invocation counts, native bindings,
declared action bounds and syntactic mentions of the standard Permission variant are separate.
A mention does not establish a grant or a path taken at runtime.

For full checks, install the [native backend prerequisites](../../docs/native-development.md),
Lean 4.19.0 and Java with TLA+ tools 1.7.4. This preview uses exact [Linux tool hashes](../agent-workflow/toolchain.json).
Set `LOBO_LEAN` to the Lean executable and `LOBO_TLA2TOOLS` to the JAR. Without overrides it checks the
existing caches under `~/.cache/lobo-workflow-verification/lean-4.19.0-linux/bin/lean` and
`~/.cache/nubing-verification/tla2tools-1.7.4.jar`. No tool is downloaded.
The Lean binary hash is the previously observed hash, without a publisher attestation.

```sh
v=verification/behavior
"$v/lobo-verify" verify "$v/order.lobo" "$v/order.policy.json" --out target/order-proof
"$v/lobo-verify" prove "$v/account.lobo" "$v/account.policy.json" --out target/account-proof
"$v/demo.sh" target/behavior-demo
python3 -B -m unittest discover -s verification/behavior -v
```

VS Code **Tasks → Run Task** offers **Lobo: verify order machine** and **Lobo: prove account contracts**.
Choose a new destination for each invocation. These [workspace tasks](../../.vscode/tasks.json) pin the sample
obligations. Existing syntax highlighting and definition navigation apply. No new editor extension is required.

## What gets checked

### Machines

The [policy](order.policy.json) names two declarations by stable ID. The compiler checks their types.
Use one pure function `initial() -> S` and one pure function `step(S, E) -> S`. Both domains must be
distinct nominal variants with 1–16 payload-free cases named with ASCII letters, digits or underscores,
starting with a letter. Only these two functions may be present. Use names, constructors, exhaustive
matches, equality, inequality and if expressions. Bindings, calls, actions and runtime contracts in this
subset are rejected. Even a dead arm must translate.

The policy lists independently reviewed changes by rule ID. Every omitted pair must preserve state.
Terminal states cannot have outgoing changes. All states must be reachable and each nonterminal must
have a required outgoing change. State preservation does not distinguish a rejection from a successful no-op.

| Check | Exact scope |
| --- | --- |
| Explore | Breadth-first reachability and all state/event pairs, including unreachable sources. Shortest reachable mismatch by event count. |
| Lean | Initial state and every transition agree with the policy. Induction establishes agreement for every finite list of events. All three theorems must report no axioms. |
| TLC | Conformance, terminal stability and eventual permanent completion over reachable triples of previous state, event and current state. Weak fairness assumes a continuously available state change eventually occurs. No fairness per event. |
| Native | Invoke each C and LLVM binary for the initial state and every pair. Compare the actual nominal result with the lowered table. |

A passing safety proof can coexist with a failed progress check. The demo's cycle allows Pay and Refund to
repeat indefinitely. Read `cycle/tlc.log` for the loop. The policy change is deliberate in this control.

### Phase-typed callers

[typed-order.lobo](typed-order.lobo) wraps the same order machine using existing generic records.
Run it with `lobo run verification/behavior/typed-order.lobo --source verification/behavior/order.lobo --entry shop.typed.main`.
The signatures reject `ship(create())` at compile time. The valid path `ship(pay(create()))` produces
Shipped. The caller can construct records directly, so a runtime contract checks that the phase and actual
order state agree. Two calls to `ship(paid)` still type-check. A marker is not evidence of exclusive
ownership, payment authorization or durable idempotency. The proof applies to the underlying machine.
The wrapper itself has separate compiler and native tests.

### I64 contracts

`prove` accepts a pure expression per function, at least one I64 parameter, an I64 return type, one
requires expression and one ensures expression. Use parameters, result, I64 literals, addition,
subtraction, comparisons and short-circuit Boolean conjunction/disjunction. No calls, loops, multiplication or
binding blocks. The [witnesses](account.policy.json) supply one concrete input per stable function ID.

The generator emits five obligations per function. The witness satisfies the precondition. Evaluating
the precondition is safe for all I64 inputs. Given that precondition, the body and postcondition each
stay in range at every evaluated arithmetic operation, and the postcondition holds. Guarded checks
respect short-circuit evaluation. Lean uses mathematical Int with explicit machine limits. The axiom
audit permits propext, Classical.choice and Quot.sound for these proofs. Successful proofs also trigger
native execution of the supplied witnesses on both backends. This finite comparison does not establish
equivalence for every machine input. An unsuccessful tactic leaves a goal unproven.

## Agent workflow

1. Review the independent policy and the checked signatures and contracts in `contracts.json`. Keep
   trusted expected hashes outside the candidate change. Pass `--policy-sha256` and optionally
   `--contracts-sha256` on later runs. The latter excludes bodies and includes parameter names.
   Changing the pins themselves needs separate review. Without supplied pins the tool checks current inputs.
2. Read the JSON verdict and per-engine outcomes. Exit 0 means the requested operation succeeded.
   Emission and inspection do not run proofs. Exit 1 reports violated, unproven or reproduced.
   Exit 2 indicates invocation error or inconclusive evidence. Subprocess timeout is 60 seconds per launch.
   Missing tools, unknown policy fields or unsupported syntax cannot yield a successful verification.
3. For a reachable mismatch, run the following after the demo. Reproduction intentionally exits 1.

```sh
d=target/behavior-demo
verification/behavior/lobo-verify replay "$d/fixtures/skip.lobo" verification/behavior/order.policy.json \
  --trace "$d/skip/failure.json" --out target/replayed
```

The replay checks the base and recomputes the violation before running both binaries. The base binds
captured source, sidecars, policy, compiler and generator files. The report records input and artifact hashes
and the proof tool identities when used. Each new run has a distinct directory. No automatic proof reuse.
A stale replay is rejected. For a repair, run verification again on the new version and compare the same rule.
An unreachable state or infinite temporal loop has no finite failing prefix to replay this way.

## Boundaries

The checker, translations, local filesystem, installed tools and execution environment remain trusted.
These are reproducibility receipts, not signed attestations. Keep the working tree and tools stable during a run.
One atomic event has no internal scheduling, storage, network or crash semantics. The checks do not prove
the compiler, native runtime, external services, resource budgets or arbitrary Lobo programs correct.
The machine policies cover only the declared domain. An independent review still needs to ask whether
that domain and the rules capture the business requirement.
