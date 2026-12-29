# Native order fulfillment

This is a sequential, loopback-only HTTP/1.1 application in Lobo with a real SQLite file.
It runs the [order machine](../behavior/order.lobo) unchanged. There is no Python or Rust
server. The Python programs are test clients and evidence tools. Payment is a state change
in a local example. No money moves.

[Download the standalone evidence explorer](../../research/snapshots/2026-12-28-fulfillment/orders.html)
and open it locally. Choose a state and event to see the saved HTTP response, policy rule and state
read back from SQLite for that test order. The controls never contact a live server.
The [validation report](../../research/fulfillment-2026-12-28.md) explains the seeded faults.

![Recorded request and SQLite readback](../../research/snapshots/2026-12-28-fulfillment/orders-1200.png)

## Run the example

Run from the repository root on Linux. Use the existing binary at `target/fulfillment/order-api`
if available. To build a new executable, supply Lobo 1.11.3 and the [native prerequisites](../../docs/native-development.md),
Bash and jq. The build script defaults to `dist/lobo-1.11.3/lobo`. Set `LOBO_COMPILER` to the path of
an installed compiler to override it. Use a new output name. Choose `llvm` in place of `c` for direct LLVM lowering.

```sh
mkdir -p target/fulfillment
verification/fulfillment/build.sh target/fulfillment/order-api c
```

In one terminal initialize a fresh database and accept five requests. Use a trusted local directory.
Bootstrap is a separate entry with schema permission. Serving needs only write access to the existing file,
the clock and a loopback listener. The database remains available after shutdown.

```sh
api=target/fulfillment/order-api
db="$(mktemp -d)/orders.sqlite"
echo "$db"
"$api" --entry fulfillment.setup --sqlite-file "$db" --sqlite-mode schema
"$api" --entry fulfillment.serve --arg I64:18878 --arg I64:5 \
  --sqlite-file "$db" --sqlite-mode write --sqlite-calls 65536 --sqlite-steps 1000000 \
  --native-clock true --native-listen 127.0.0.1:18878 --native-calls 65536 \
  --fuel 100000000 --heap-cells 16000000
```

In a second terminal create, pay, ship, deliver and read an order.

```sh
url=http://127.0.0.1:18878/orders/42
for path in "" /pay /ship /deliver; do
  curl --noproxy '*' -fsS -X POST "$url$path"
  echo
done
curl --noproxy '*' -fsS "$url"
```

The last response is `{"id":"42","state":"Delivered","version":"3"}`. A new process can serve the same
file by repeating just the serve command. Set the second I64 argument to the desired connection count
from 1 through 128. A browser may request extra resources and consume additional connections.

| Request | Behavior |
| --- | --- |
| POST /orders/42 | Create Pending, version 0. Return 201 or 409 if it already exists |
| GET or HEAD /orders/42 | Return 200 for an existing order. HEAD sends the same length without the body |
| POST /orders/42/pay | Pending to Paid |
| POST /orders/42/cancel | Pending to Cancelled |
| POST /orders/42/ship | Paid to Shipped |
| POST /orders/42/refund | Paid to Refunded |
| POST /orders/42/deliver | Shipped to Delivered |

Use decimal IDs 1 through 999999999 without leading zeros. POST requests have no body. A successful
transition returns 200, increments the version and appends exactly one history row. The order and history
are written in the same transaction. Unavailable transitions including duplicate requests return 409.
This protects state from duplicate changes but does not replay the original success response. Missing IDs
or unknown POST events return 404. A disallowed method returns 405. Nonempty declared bodies return 413.
Storage failures and unrecognized persisted states return 500. No authentication, TLS, queue, crash
recovery protocol, payment provider or concurrent web workers are included.

## How it fits together

- [app.lobo](app.lobo) uses the frozen transport's bounded accept, parsing, send and cleanup helpers.
  The application adapter handles per-request database lifetime, transaction actions and POST responses
  outside the shared read-only callback profile.
- [controller.lobo](controller.lobo) parses the path and method, maps to a command and returns JSON.
- [storage.lobo](storage.lobo) calls the exact initial and step functions in the frozen order model.
  It binds values, reads the current row and captures the operation result before cleanup.
  A failed operation rolls back. Closing the request's connection also cleans up a failed commit.
- [Fulfillment.code-workspace](Fulfillment.code-workspace) supplies the ten explicit sources to the
  existing VS Code extension. The code uses existing syntax, stable IDs and ordinary native compilation.

## Repeat the validation

Use Python 3.10+ with SQLite, Graphviz, Clang, the pinned compiler and the
[external verification tools](../behavior/README.md). The campaign checks the compiler hash, reviewed policy,
workspace source list and checked declarations. It uses fresh directories, temporary databases and real TCP.
Local runs of a single test suite can use other compatible builds but are separate from this frozen campaign.

```sh
v=verification/fulfillment
python3 -B "$v/test_service.py"
(cd "$v" && python3 -B -m unittest -v test_evidence test_view)
python3 -B "$v/campaign.py" target/orders-run
python3 -B "$v/repeat_faults.py" target/orders-run target/orders-optimized
python3 -B "$v/view.py" target/orders-run target/orders.html
```

Set `FULFILLMENT` to select a different executable for the first command. The campaign builds both
optimized backends and compiles each faulty source to C with Clang at -O0 for the first negative checks.
The repetition script runs four independent builds at once and requires each optimized failure trace
to match its named control. For the optional browser checks run
`node verification/fulfillment/test-view.cjs target/orders.html target` with Playwright available
through NODE_PATH and CHROME pointing to the local browser.

The independent expectations are in [test_service.py](test_service.py). Each state and event pair
starts from its own order, reached through HTTP. A separate Python SQLite reader compares **all**
current rows and **all** history rows after observed requests. Its logs retain counts and the last row
by ID. In the pair test the newest order has the highest ID. A deliberate unread response is checked
by retrying on a fresh connection and inspecting the stored state. The report links that evidence
to the proof. It does not make the HTTP adapter or SQLite a proved implementation.
