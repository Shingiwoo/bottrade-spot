#!/usr/bin/env bash
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT" || exit 1
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"

RUNTIME_FAILURES=0
TOTAL_COUNT=0

run_case() {
  local symbol="$1"
  local as_of="$2"
  local hours="$3"
  local lane_flag="$4"
  local out="acceptance_v3329_${symbol}"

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
    echo "CASE_RUNTIME=${symbol}:FAIL"
    RUNTIME_FAILURES=$((RUNTIME_FAILURES + 1))
    return
  fi

  if [[ "$symbol" == "MITOUSDT" ]]; then
    python scripts/extract_mito_forensics_v3329.py \
      "$out/hasil_historical_replay_v3_3.json" \
      --output "$out/mito_forensics_v3329.json" || true
  fi
  echo "CASE_RUNTIME=${symbol}:PASS"
}

# Positive controls: must remain early TARGET_FIRST.
run_case MIRAUSDT "2026-07-21T22:47:40Z" 12 "--pump-only"
run_case MITOUSDT "2026-07-22T04:31:46Z" 36 "--no-pump"

# Negative controls from v3.3.25: all were late READY + STOP_FIRST and must
# now be rejected instead of being counted as missing positive signals.
run_case ADAUSDT "2026-07-22T04:31:46Z" 36 "--no-pump"
run_case OPUSDT "2026-07-22T04:31:46Z" 36 "--no-pump"
run_case LINKUSDT "2026-07-22T04:31:46Z" 36 "--pump-only"
run_case CTSIUSDT "2026-07-23T01:03:42Z" 24 "--pump-only"
run_case EDUUSDT "2026-07-23T01:03:42Z" 24 "--pump-only"
run_case CELRUSDT "2026-07-23T05:21:28Z" 24 "--pump-only"

echo
echo "QUALITY_COHORT_TOTAL=${TOTAL_COUNT}"
echo "QUALITY_COHORT_RUNTIME_FAILURES=${RUNTIME_FAILURES}"

python scripts/build_stop_first_forensics_v3320.py \
  acceptance_v3329_* --output-dir forensics_v3329 || true

if (( RUNTIME_FAILURES > 0 )); then
  echo "FAIL_V3329_QUALITY_COHORT_RUNTIME"
  exit 10
fi

python scripts/validate_quality_cohort_v3329.py --root "$ROOT"
exit $?
