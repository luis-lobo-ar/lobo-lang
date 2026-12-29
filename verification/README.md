# Verification in Lobo

The [behavioral verification preview](behavior/README.md) generates external Lean 4 proofs,
TLA+ models and interactive state diagrams from supported native Lobo programs. Download the
[order explorer](../research/snapshots/2026-12-28-behavior/order/explorer.html) and open it locally.

The [order fulfillment application](fulfillment/README.md) exercises that same model through an HTTP
server and SQLite. Use the preview for transition rules. Use independent requests and database observations
to check the real application.

Separate checks cover [native resource ownership](native/README.md),
[SQLite lifecycle rules](sqlite/README.md) and [agent tools](agent-workflow/README.md).
