#!/usr/bin/env bash
# Keep every run separate, including rejected candidates.
set -euo pipefail
out=$(realpath -m "$1")
mkdir "$out"
cd "$(dirname "$0")"
mkdir "$out/fixtures"
./lobo-verify verify order.lobo order.policy.json --out "$out/order"
./lobo-verify prove account.lobo account.policy.json --out "$out/account"
./lobo-verify inspect ../../examples/native/snapshot.lobo \
  --source ../../libraries/native/native.lobo --source ../../libraries/native/permissions.lobo \
  --out "$out/snapshot"
expect_failure() {
  local status=0
  ./lobo-verify "$@" || status=$?
  test "$status" -eq 1
}
sed 's/{ Shipped }/{ Delivered }/' order.lobo > "$out/fixtures/skip.lobo"
expect_failure verify "$out/fixtures/skip.lobo" order.policy.json --out "$out/skip"
expect_failure replay "$out/fixtures/skip.lobo" order.policy.json \
  --trace "$out/skip/failure.json" --out "$out/replay"
sed -e 's/{ Refunded }/{ Pending }/' -e 's/Cancelled, Refunded/Cancelled/' \
  order.lobo > "$out/fixtures/cycle.lobo"
sed -e 's/"Refund", "Refunded"/"Refund", "Pending"/' -e 's/"Cancelled", "Refunded"/"Cancelled"/' \
  order.policy.json > "$out/fixtures/cycle.json"
expect_failure verify "$out/fixtures/cycle.lobo" "$out/fixtures/cycle.json" --out "$out/cycle"
sed 's/balance + amount/(balance + amount + 1) - 1/' account.lobo > "$out/fixtures/overflow.lobo"
expect_failure prove "$out/fixtures/overflow.lobo" account.policy.json --out "$out/overflow"
python3 - "$out" <<'PY'
import json, sys
from pathlib import Path
def report(run):
    return json.loads((Path(sys.argv[1])/run/'report.json').read_bytes())
def check(condition):
    if not condition:
        raise SystemExit("unexpected demo evidence")
check(report('order')['status']=='passed' and report('account')['status']=='passed')
check(report('skip')['tlc']=='violated' and report('skip')['lean']=='unproven')
check(report('replay')['observed']==['Pending','Paid','Delivered'])
check(report('cycle')['lean']=='proved' and report('cycle')['tlc']=='violated')
check(report('overflow')['obligations']['bank.deposit']['body_range']=='unproven')
PY
