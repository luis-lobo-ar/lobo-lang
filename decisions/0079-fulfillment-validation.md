# 0079 — Validate a frozen machine through HTTP and SQLite

Accepted 2026-12-28. The [application](../verification/fulfillment/README.md) extends the experiments
in [0078](0078-behavioral-verification.md) without changing Core 1.11, either compiler backend,
the libraries, the editor, the proof tools, the approved order policy or prior evaluation inputs.

Use the existing order functions directly in a native command handler. Compare those checked functions
and variants with the standalone proof input by stable ID. Verify that the storage code calls them.
Keep the expected routes, business outcomes, versions and history independent of the generated graph.
Observe the native application through both a network client and a separate database connection.
Only an intended semantic failure counts against a mutated candidate. A failed build, crash or timeout
is inconclusive.

The shared HTTP callback omits database transaction and open actions. Its wire format advertises
GET and HEAD and lacks order-specific status phrases. Keep those shared decisions frozen and use
a small application adapter over the existing connection helpers. A possible follow-up is to test
a reusable write-capable profile with a second consumer. No such library change was made.

## Should the diagram belong to Lobo?

The types, transitions, requirements and identities have semantic meaning. Make them addressable
through compiler output. Keep layout, colors, SVG, HTML and interactive navigation in interchangeable
tooling. Rendered diagrams are generated views. They must never silently become a second editable
definition of the business rules. Diagram edits, if introduced later, should propose a source change
that is rechecked like any other edit.

This run links each model edge to an observed request and database readback. The engine generates
the state graph as DOT, Graphviz lays it out as SVG, and a local HTML view highlights the selected
edge. JSON remains available for agents. Show an absent observation as missing evidence. Never infer
that an HTTP endpoint or transaction works from a graph edge alone.

Root README.md is a pinned input to the 1.11.2 language reference. Move the four-line preview promotion
added by 0078 to the [verification index](../verification/README.md) and restore the exact pinned text.
Keep both the earlier report and its corrections in the [new evidence](../research/fulfillment-2026-12-28.md).
