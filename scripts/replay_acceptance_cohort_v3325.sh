#!/usr/bin/env bash
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT" || exit 1
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"

STRUCTURAL_PASS=0
TARGET_FIRST_PASS=0
CONFIRMED_FAIL=0
PENDING_COUNT=0
TOTAL_COUNT=0

run_case() {
  local symbol="$1"
  local as_of="$2"
  local hours="$3"
  local lane_flag="$4"
  local out="acceptance_v3325_${symbol}"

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
    CONFIRMED_FAIL=$((CONFIRMED_FAIL + 1))
    return
  fi

  if [[ "$symbol" == "MITOUSDT" ]]; then
    python scripts/extract_mito_forensics_v3325.py \
      "$out/hasil_historical_replay_v3_3.json" \
      --output "$out/mito_forensics_v3325.json" || true
  fi

  python scripts/validate_historical_ready.py \
    "$out/hasil_historical_replay_v3_3.json"
  local rc=$?

  if (( rc == 3 )); then
    echo "CASE_RESULT=${symbol}:PENDING_INCOMPLETE_WINDOW"
    PENDING_COUNT=$((PENDING_COUNT + 1))
    return
  fi
  if (( rc != 0 )); then
    echo "CASE_RESULT=${symbol}:CONFIRMED_FAIL"
    CONFIRMED_FAIL=$((CONFIRMED_FAIL + 1))
    return
  fi

  STRUCTURAL_PASS=$((STRUCTURAL_PASS + 1))
  echo "CASE_STRUCTURAL=${symbol}:PASS"

  python scripts/validate_historical_ready.py \
    --require-target-first \
    "$out/hasil_historical_replay_v3_3.json"
  local quality_rc=$?
  if (( quality_rc == 0 )); then
    TARGET_FIRST_PASS=$((TARGET_FIRST_PASS + 1))
    echo "CASE_OUTCOME_QUALITY=${symbol}:PASS_TARGET_FIRST"
  else
    echo "CASE_OUTCOME_QUALITY=${symbol}:FAIL_NO_TARGET_FIRST"
  fi
}

run_case MIRAUSDT "2026-07-21T22:47:40Z" 12 "--pump-only"
run_case MITOUSDT "2026-07-22T04:31:46Z" 36 "--no-pump"
run_case ADAUSDT "2026-07-22T04:31:46Z" 36 "--no-pump"
run_case OPUSDT "2026-07-22T04:31:46Z" 36 "--no-pump"
run_case LINKUSDT "2026-07-22T04:31:46Z" 36 "--pump-only"
run_case CTSIUSDT "2026-07-23T01:03:42Z" 24 "--pump-only"
run_case EDUUSDT "2026-07-23T01:03:42Z" 24 "--pump-only"
run_case CELRUSDT "2026-07-23T05:21:28Z" 24 "--pump-only"

echo
echo "COHORT_TOTAL=${TOTAL_COUNT}"
echo "COHORT_STRUCTURAL_PASS=${STRUCTURAL_PASS}"
echo "COHORT_TARGET_FIRST_PASS=${TARGET_FIRST_PASS}"
echo "COHORT_CONFIRMED_FAIL=${CONFIRMED_FAIL}"
echo "COHORT_PENDING=${PENDING_COUNT}"

python scripts/build_stop_first_forensics_v3320.py \
  acceptance_v3325_* --output-dir forensics_v3325

python scripts/classify_cohort_verdict_v3319.py \
  --total "$TOTAL_COUNT" \
  --structural-pass "$STRUCTURAL_PASS" \
  --target-first-pass "$TARGET_FIRST_PASS" \
  --confirmed-fail "$CONFIRMED_FAIL" \
  --pending "$PENDING_COUNT"
exit $?
