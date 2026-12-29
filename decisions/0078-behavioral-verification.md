# 0078 — External proof engines and executable Lobo behavior

Accepted for an experiment on 2026-12-28. Base `8fbe73f`. Keep Core 1.11, compiler and editor 1.11.3,
tested skills and evaluation fixtures frozen. No new language grammar, runtime, package or store.

Use the existing checked program as a common input. Lower two deliberately small subsets into external
Lean 4 obligations and, for machines, TLA+ with a TLC configuration. Keep independently supplied expectations,
reviewable proofs, finite exploration, negative controls and concrete execution distinct. A single state
diagram cannot tell us whether its business rules are correct. Preserve a real counterexample and run native
observations even when a machine violates its specification. Retain diagnostics from the original engine.

This [experiment](../verification/behavior/README.md) uses a Python sidecar and the existing pinned tools.
Graphviz is optional for rendering, with a vertical mobile layout. No application links Lean or Java.
Use ordinary source and workspace tasks so existing syntax, navigation, stable IDs and native compilation
continue to work. The historical [illustrative transfer](../examples/transfer.lobo) remains illustrative.

| Chapter | Current evidence or remaining gate |
| --- | --- |
| Semantic representation | Reuse checked/1.0 with explicit Core version and captured source bytes |
| State machines | Finite, deterministic, payload-free variants and two pure functions |
| Diagrams | Generated views and offline event explorer. Editor-integrated graph navigation remains open |
| Invariants | Named transition rules, terminal stability and linear I64 contracts. No arbitrary temporal syntax |
| Property tests | Exhaustive finite pairs, shortest reachable mismatches and replay. General generators and shrinking remain open |
| TLA+ | External safety and weakly fair completion checks. Model concurrent actors separately before any concurrency claim |
| Lean | Generated trace theorem and checked integer obligations. More syntax requires translation tests first |
| Native conformance | Exhaustive machine steps and concrete arithmetic witnesses via both existing backends |
| Typestate | Generic marker example with runtime state guards. Exclusive consumption remains open |
| Evidence | Per-run receipts, pin checks and stable IDs. No automatic approval service |
| Agent repair | Machine-readable violations and reproducible traces. No autonomous change to requirements |
| Research | No agents scored. Before a new preregistration verify real isolation and instrument tool use, failure recovery and cost |

Keep the baseline and research controls independent. Extend syntax only if comparison against the same
behavior expressed with these existing constructs justifies the change. No agent productivity claim follows
from a proof or from catching seeded faults.
