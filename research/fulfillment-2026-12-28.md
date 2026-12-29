# What the frozen verifier catches in an order service

2026-12-28, America/Chicago. [Run the application](../verification/fulfillment/README.md),
[explore the observations](snapshots/2026-12-28-fulfillment/orders.html) or
[inspect the run index](../benchmarks/results/2026-12-28-fulfillment.json).

**The verified rules worked in both native builds. Seven out of eight deliberate faults left those
rules unchanged.** This is a deliberately selected set of defects. The fraction is not a population
estimate of formal verification coverage. It shows why we also need to check externally visible behavior.

## What was held fixed

Base 3ad7477 on experiment/behavioral-verification. Compiler 1.11.3, Core 1.11, the checked artifact,
HTTP, SQLite and JSON libraries, native runtime, VS Code extension, behavior tooling, order source and
reviewed policy are unchanged. The new application imports the two actual functions. We compare their
checked definitions and both variant declarations with the proof input by stable ID, and check the
[storage call edges](snapshots/2026-12-28-fulfillment/run1/inspect/context.json). This is a structural
link to a particular source bundle. It is not a proof of native lowering or of how every caller uses the result.

The unmodified preview [proved three Lean theorems](snapshots/2026-12-28-fulfillment/run1/proof/lean.log)
and [TLC exhausted 31 distinct states](snapshots/2026-12-28-fulfillment/run1/proof/tlc.log).
Lean establishes agreement with the separate policy on every finite event list in the generated model.
TLC checks conformance, terminal stability and eventual completion under weak fairness of state changes.
A real customer need never send the next request. There is no real-service completion guarantee.

## Native observations

A separate Python HTTP client contains its own expected transitions. For each of the six starting
states and five events it creates a fresh ID and reaches the starting state over real loopback HTTP.
It compares response status, JSON fields, version and history with the independent expectations.
A second, read-only SQLite connection compares all ordered rows in both tables against the expected
state. The 30 recorded state/event outcomes then have to agree with the model graph, including all
25 unchanged pairs. The five advances are distinct legal edges, not the total number of writes.

| Per optimized backend | C | LLVM |
| --- | ---: | ---: |
| Native Linux executable bytes | 1,469,424 | 1,428,472 |
| Passing scenarios | 11 | 11 |
| Accepted HTTP connections | 157 | 157 |
| Replies examined | 156 | 156 |
| Independent full database comparisons | 180 | 180 |
| Distinct pairs matched | 30 | 30 |

The complete normalized [C](snapshots/2026-12-28-fulfillment/run1/c/http.jsonl) and
[LLVM](snapshots/2026-12-28-fulfillment/run1/llvm/http.jsonl) observation logs are byte-identical.
One POST per backend deliberately closed the client without reading its reply. The retry returned
409, and one payment remained. Each backend observed 68 responses with status 200, 40 with 201,
11 with 404, three with 405, 29 with 409, one with 413 and four with 500.
Storage checks also run after setup and server exit. The 180 checks are repeated observations,
not 180 independent experiments.

The suite covers retries, multiple orders, terminal states, restarting the native process and
repeating setup, corrupt state, invalid IDs, rejected methods and bodies, HEAD, and insufficient
database grants. A temporary unique index forces the audit insert to fail after the order write.
A reader holding a shared transaction exercises lock contention. In both cases the operation returns
500, the prior state is still visible and the next valid request succeeds after the obstruction is removed.
The exact internal failure stage of the contention case is not instrumented. These runs do not simulate
power loss, arbitrary schedules, multiple concurrent servers or external payment processing.

## Broken implementations

Each [edit and named assertion](snapshots/2026-12-28-fulfillment/run1/results.json) changes one
source location in a separate candidate. Each one must build and fail its designated check. A build
error, timeout, unrelated assertion or missing result does not count. We first used emitted C at -O0,
then recompiled every faulty application with both optimized backends. The
[16 repetitions](snapshots/2026-12-28-fulfillment/repeat/results.json) match the respective initial
HTTP/SQLite traces byte for byte. They are repetitions of eight faults. Only the affected scenario
was run per negative build. The tests were written with knowledge of the intended faults.

| Change | First decisive evidence |
| --- | --- |
| [Skip shipment](snapshots/2026-12-28-fulfillment/run1/skip_shipment/proof/failure.json) | Pay then Ship reaches Delivered. Lean leaves the step goal unproved. TLC violates Conforms. Both standalone native replay and HTTP expose the wrong state. |
| [Route Pay to Cancel](snapshots/2026-12-28-fulfillment/run1/wrong_event/tests.log) | HTTP returns Cancelled when payment must produce Paid. |
| [Return an old version](snapshots/2026-12-28-fulfillment/run1/wrong_version/tests.log) | Response shows version 0 after payment instead of 1. |
| [Update other IDs](snapshots/2026-12-28-fulfillment/run1/cross_order/tests.log) | Cancelling order 1 also cancels paid order 2. |
| [Omit payment history](snapshots/2026-12-28-fulfillment/run1/no_history/http.jsonl) | Response and order row look right, but only the creation row exists in history. |
| [Commit on error](snapshots/2026-12-28-fulfillment/run1/commit_on_error/http.jsonl) | After the forced insert error, HTTP returns the expected 500 but order 7 is Paid at version 1. The original must remain Pending at version 0. |
| [Accept duplicate payment](snapshots/2026-12-28-fulfillment/run1/duplicate_write/tests.log) | Second Pay returns 200 and advances the version instead of rejecting with 409. |
| [Erase orders during setup](snapshots/2026-12-28-fulfillment/run1/destructive_setup/tests.log) | A second schema initialization removes a previously paid order. |

Only the first edit changes the proved domain. The other seven reuse the same domain evidence after
checking the embedded definitions. It would be misleading to claim seven separate successful
whole-application proof runs. The tests caught a natural HTTP defect as well. The first version of the
adapter sent a resource-level Allow header for event routes. Two red tests showed GET and HEAD advertised
where only POST works. The corrected application distinguishes the two routes.

## Process and retained results

- Test-first HTTP suite initially failed all seven cases on the absent application. A metadata helper
  initially looked up Response in the server module instead of its owning helpers module. An early
  command-generation quoting error produced no C source. Both were corrected before the initial
  [seven passing tests](snapshots/2026-12-28-fulfillment/fast.log). The expanded suite then
  [failed two of eleven](snapshots/2026-12-28-fulfillment/expanded.log) and
  [passed after the Allow fix](snapshots/2026-12-28-fulfillment/fixed.log).
- Preliminary optimized builds passed all eleven scenarios each. The final campaign strengthened
  the read-grant test by explicitly granting the network and captured the compared database row
  directly. Only that final campaign supplies the counts above. A separate five-request
  [curl smoke](snapshots/2026-12-28-fulfillment/manual.log) and all preliminary runs are excluded.
- The runner test initially resolved an unrelated system module named validate. Renaming it to campaign
  produced the intended missing-module failure. After implementation both tests passed. Two more tests
  preceded the view module and one preceded optimized repetitions. All five now pass. The first and
  final Chrome layouts passed every choice at widths 390 and 1200. The final version formats mobile JSON
  on separate lines. The browser uses stored data. The graphic cannot originate a business transaction.
- The [research failure](snapshots/2026-12-28-fulfillment/research.log) revealed that the preview
  promotion in the prior commit changed a README pinned by the 1.11.2 reference after the previous
  green check. That earlier receipt did not validate the final README. Moving the promotion to
  [verification](../verification/README.md) restored the original pinned bytes. The unchanged suite
  [passes again](snapshots/2026-12-28-fulfillment/research2.log). No earlier evidence was rewritten.
- Use [the reproduction commands](../verification/fulfillment/README.md) and inspect the new run index
  for exact hashes, limits and checks. Public evidence contains both baseline traces, per-fault traces
  and assertion logs, proof records and the repeated trace hashes. Local raw runs are retained under
  target/fulfillment-evidence, outside Git. Disposable build products and test databases are removed.
  No agent trial, performance benchmark, production payment operation or language change was performed.

**Design decision.** Keep checked identity, transitions and obligations as the shared semantics.
Generate the picture in tooling. The [decision](../decisions/0079-fulfillment-validation.md)
distinguishes model behavior from recorded outcomes. The next research question is whether showing
these disagreements improves repair success on unseen tasks under a fixed budget.
