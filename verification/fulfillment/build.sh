#!/usr/bin/env bash
# From any checkout directory, pass a new binary path and optionally c or llvm.
set -euo pipefail
output=$(realpath -m "${1:?usage: build.sh NEW_EXECUTABLE [c|llvm]}")
compiler=${LOBO_COMPILER:-}
if [[ -n "$compiler" ]]; then compiler=$(realpath "$compiler"); fi
cd "$(dirname "$0")/../.."
mapfile -t sources < <(jq -r '.[]' verification/fulfillment/sources.json)
args=()
for path in "${sources[@]:1}"; do args+=(--source "$path"); done
exec "${compiler:-dist/lobo-1.11.3/lobo}" compile "${sources[0]}" "${args[@]}" --backend "${2:-c}" -o "$output"
