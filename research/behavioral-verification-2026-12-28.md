# From checked Lobo to Lean 4 and TLA+

Local date 2026-12-28, America/Chicago. This is engineering evidence on public examples.
There were no participant calls or new matched comparisons. Start with the
[guide](../verification/behavior/README.md), [decision](../decisions/0078-behavioral-verification.md)
and [run index](../benchmarks/results/2026-12-28-behavior.json).

## What the engines found

The order program implements the transitions. A separate policy supplies expected behavior.
The two finite tables are independently populated but share a loader and renderer. The proof tests
agreement with that policy. A policy that omits a required behavior can still pass.

| Input | Observation | Interpretation |
| --- | --- | --- |
| [Order](snapshots/2026-12-28-behavior/order/report.json) | 6 reachable states, 5 events, 30 pairs. Lean checks 3 theorems. TLC generates 156 states, finds 31 distinct triples and empties its queue. Both backends agree on 31 observations each. | Agreement for all finite event lists in the generated model. Permanent completion under weak fairness of state changes in this finite model. |
| [Skip shipment](snapshots/2026-12-28-behavior/skip/failure.json) | Pay then Ship returns Delivered. Lean fails on Paid and Ship. TLC violates Conforms. [Native replay](snapshots/2026-12-28-behavior/replay/report.json) reproduces Pending, Paid, Delivered. | The shortest witness comes from breadth-first search and agrees with the independent TLC trace. Both native backends implement the faulty rule. |
| [Allowed refund loop](snapshots/2026-12-28-behavior/cycle/tlc.log) | Both implementation and policy return to Pending on refund. Lean proves trace agreement. TLC exhibits repeated Pay and Refund. | Local agreement allows an infinite nonterminal behavior. Fairness of some change does not require choosing a particular event. |
| [Account](snapshots/2026-12-28-behavior/account/report.json) | Both I64 functions discharge all five obligations each. Both native witnesses return 7 for withdrawal and 12 for deposit on both backends. | Int arithmetic with explicit checked bounds. The theorem does not model runtime fuel, allocation or the compiler. |
| [Intermediate overflow](snapshots/2026-12-28-behavior/overflow/lean.log) | Replacing the sum by (sum + 1) − 1 leaves the mathematical result unchanged. Lean cannot discharge the deposit body range. | A failed proof alone is inconclusive about the fault. [Execution](snapshots/2026-12-28-behavior/overflow-control.log) independently confirms it. |
| [Native snapshot inspection](snapshots/2026-12-28-behavior/snapshot/context.json) | The root mentions ClockRead and RandomRead. Context also records the native capability operation. | Static edges and permission mentions describe the checked bundle. No host access is inferred. |

For the overflow witness run the compiler's `run` command on the original account and the saved
[mutant](snapshots/2026-12-28-behavior/overflow/input.lobo) with
`--entry bank.deposit --arg I64:9223372036854775806 --arg I64:1`, first with `--backend c`,
then `--backend llvm`. Both original results are 9223372036854775807. Both mutants fault at runtime.

## Reproduction and limits

Run [demo.sh](../verification/behavior/demo.sh) against a new output directory. It keeps seven reports.
The public snapshot retains selected outputs and the complete per-run file hashes. Omitted generated
views and checked artifacts can be regenerated. Local receipts, raw attempts and first-failure logs
are under `target/behavior-evidence/` and are not backed up by Git. Test scratch directories and temporary
native binaries are released. Exact times, local paths, tool logs, native object hashes and process IDs can vary.
The TLC log contains a GC tuning suggestion. Lean reports unused premises in some arithmetic goals.
The successful machine proofs report no axioms. Arithmetic proofs use only the reviewed standard axiom set.
Any sorryAx entries in failed controls are rejected evidence, never accepted proofs.

The [test log](snapshots/2026-12-28-behavior/final.log) records the initial 24 tests. The [combined run](snapshots/2026-12-28-behavior/all.log) adds four
phase-typed caller tests. Three initially failed on the missing sample. The completed wrapper rejects
shipping before payment statically, runs the legal path on both backends, and rejects a manually
inconsistent marker at runtime. Reusing an already shipped paid value still type-checks. This last
control documents a limitation of the marker encoding. Early stages and corrections:

- Nine red tests failed on the missing command. Eight then passed. The first valid run stopped at
  the axiom audit because a function-extensionality proof used Quot.sound. Replacing it with
  induction on events removed that dependency. Nine tests passed. The next stage passed 11 of
  12 before the required policy pin existed. The contract tests first rejected the unknown prove
  command, then all 18 passed.
- Missing explorer, inspection and bundle support produced red tests. All 21 tests subsequently passed.
  The remaining gates first exposed missing contract pinning and evidence views. Both 24-test runs passed.
  A wrong JAR is inconclusive. Unsupported expressions and duplicate rules fail closed.
- Browser checks used [test-explorer.cjs](../verification/behavior/test-explorer.cjs) with local Playwright
  and Chrome. The original smoke passed but the 390px labels were tiny. A new minimum-height assertion
  failed. The portrait graph and immediate highlight then passed at [390px](snapshots/2026-12-28-behavior/order-390.png)
  and [1200px](snapshots/2026-12-28-behavior/order-1200.png). The VS Code task commands were executed
  after variable substitution. The extension runtime is unchanged and the Tasks UI was not exercised.
- Initial probes needed the .loboc suffix and explicit module dependencies. A skill smoke used plain
  text instead of the required hex and stopped at the JSON example. The corrected smoke executed all
  eight native reference examples. No historical skill bytes changed.
- The first cargo run ended with status 143 during native tests. Preserve its log separately. A fresh
  detached run and the other gate results are recorded in the run index. Lint and formatting fixes
  preceded the final runs. All seeded defects are controls, not naturally discovered product defects.

The experimental branch adds a standalone preview. There is no new Core grammar, single-use typestate,
automatic requirement approval, domain-general translation, verified lowering or concurrency proof.
A later controlled study should measure the repair of unseen requirements under matched budgets, with
environment isolation checked before any participant starts. These observations alone establish no
agent speed, comprehension, cost or correctness advantage.
