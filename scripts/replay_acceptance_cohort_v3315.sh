#!/usr/bin/env bash
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT" || exit 1

PASS_COUNT=0
FAIL_COUNT=0
TOTAL_COUNT=0

run_case() {
  local symbol="$1"
  local as_of="$2"
  local hours="$3"
  local lane_flag="$4"
  local out="acceptance_v3315_${symbol}"

  TOTAL_COUNT=$((TOTAL_COUNT + 1))
  rm -rf "$out"

  echo
  echo "=== ${symbol} as_of=${as_of} replay=${hours}h ==="
  if ! python coin_screener_v3_3.py \
      --symbol "$symbol" \
      --as-of "$as_of" \
      --replay-hours "$hours" \
      $lane_flag \
      --output-dir "$out" \
      --log-level INFO; then
    echo "CASE_RESULT=${symbol}:FAIL_RUNTIME"
    FAIL_COUNT=$((FAIL_COUNT + 1))
    return
  fi

  if python scripts/validate_historical_ready.py \
      "$out/hasil_historical_replay_v3_3.json"; then
    echo "CASE_RESULT=${symbol}:PASS_HISTORICAL_READY"
    PASS_COUNT=$((PASS_COUNT + 1))
  else
    echo "CASE_RESULT=${symbol}:FAIL_HISTORICAL_READY"
    FAIL_COUNT=$((FAIL_COUNT + 1))
  fi
}

run_case MIRAUSDT "2026-07-21T22:47:40Z" 12 "--pump-only"
run_case MITOUSDT "2026-07-22T04:31:46Z" 24 "--no-pump"
run_case ADAUSDT "2026-07-22T04:31:46Z" 24 "--no-pump"
run_case OPUSDT "2026-07-22T04:31:46Z" 24 "--no-pump"
run_case LINKUSDT "2026-07-22T04:31:46Z" 24 "--pump-only"
run_case CTSIUSDT "2026-07-23T01:03:42Z" 24 "--pump-only"
run_case EDUUSDT "2026-07-23T01:03:42Z" 24 "--pump-only"

echo
echo "COHORT_TOTAL=${TOTAL_COUNT}"
echo "COHORT_PASS=${PASS_COUNT}"
echo "COHORT_FAIL=${FAIL_COUNT}"

if (( PASS_COUNT <= 0 )); then
  echo "FAIL_NO_READY_SIGNAL_PRODUCED"
  exit 1
fi

echo "PASS_HISTORICAL_READY_SIGNAL_ACCEPTANCE"
