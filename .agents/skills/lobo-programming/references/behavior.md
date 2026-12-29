# Optional behavior preview for compiler 1.11.3

Use [the standalone preview](../../../../verification/behavior/README.md) only in a checkout that provides it.
Run the [order](../../../../verification/behavior/order.lobo) machine with verify and the
[account](../../../../verification/behavior/account.lobo) example with prove, using their matching policy files.
Keep approved pins independent of candidate edits. Record negative and inconclusive results. Replay a
reachable counterexample on the exact failed version, then verify the repaired version in a fresh directory.
The frozen compiler has no machine keyword or built-in verify command. Lean and TLC are external.
