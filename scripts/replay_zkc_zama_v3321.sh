#!/usr/bin/env bash
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT" || exit 1

run_case() {
  local symbol="$1"
  local as_of="$2"
  local hours="$3"
  local lane_flag="$4"
  local output="$5"

  rm -rf "$output"
  echo
  echo "=== ${symbol} ${as_of} ==="
  python coin_screener_v3_3.py         --symbol "$symbol"         --as-of "$as_of"         --replay-hours "$hours"         $lane_flag         --output-dir "$output"         --log-level INFO
  return $?
}

# ZKC: checkpoint immediately before the explosive second leg.
run_case       ZKCUSDT       "2026-07-23T10:59:59Z"       8       "--no-pump"       "acceptance_v3321_ZKC"

# ZAMA: active continuation after the first advance and controlled base.
run_case       ZAMAUSDT       "2026-07-23T09:44:59Z"       8       "--no-pump"       "acceptance_v3321_ZAMA"

python scripts/validate_zkc_zama_v3321.py       acceptance_v3321_ZKC/hasil_historical_replay_v3_3.json       acceptance_v3321_ZAMA/hasil_historical_replay_v3_3.json
