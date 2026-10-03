#!/usr/bin/env bash
set -euo pipefail
umask 0077

if [[ "$EUID" -ne 0 ]]; then
  echo "ERROR: run with sudo/root" >&2
  exit 2
fi

RUNTIME_ROOT=${SPOT_V4_RUNTIME_ROOT:-/home/coin_screener_v4_0_0_rc1_1}
PY=$RUNTIME_ROOT/.venv/bin/python
A2_WRAP=$RUNTIME_ROOT/app/ops/run_spot_v4_binance_account_current_snapshot_v1.sh
A31_WRAP=$RUNTIME_ROOT/app/ops/run_spot_v4_binance_account_cashflow_ledger_v1.sh
A32_WRAP=$RUNTIME_ROOT/app/ops/run_spot_v4_binance_account_trade_fill_ledger_v1.sh
A40_WRAP=$RUNTIME_ROOT/app/ops/run_spot_v4_binance_account_accounting_reconciliation_gate_v1.sh
A41_WRAP=$RUNTIME_ROOT/app/ops/run_spot_v4_binance_account_opening_basis_evidence_v1.sh
A2_JSON=$RUNTIME_ROOT/research/spot_v4_binance_account_current_snapshot_v1/latest.json
A32_JSON=$RUNTIME_ROOT/research/spot_v4_binance_account_trade_fill_ledger_v1/latest.json
A40_JSON=$RUNTIME_ROOT/research/spot_v4_binance_account_accounting_reconciliation_gate_v1/latest.json
A41_JSON=$RUNTIME_ROOT/research/spot_v4_binance_account_opening_basis_evidence_v1/latest.json
MAX_A32_RUNS=${SPOT_V4_A32_MAX_RUNS:-5}
DAY_MS=86400000
LOOKBACK_DAYS=29

for path in "$PY" "$A2_WRAP" "$A31_WRAP" "$A32_WRAP" "$A40_WRAP" "$A41_WRAP"; do
  if [[ ! -x "$path" ]]; then
    echo "ERROR: required executable missing: $path" >&2
    exit 3
  fi
done

echo STAGE=A2_CURRENT_SNAPSHOT
"$A2_WRAP"

read -r END_MS START_MS < <(
  "$PY" - "$A2_JSON" "$DAY_MS" "$LOOKBACK_DAYS" <<'PY'
import json, sys
from datetime import datetime, UTC
path, day_ms, days = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
d=json.load(open(path))
if d.get('status')!='PASS_A2_CURRENT_SPOT_AND_FLEXIBLE_EARN_NAV':
    raise SystemExit('A2_NOT_PASS')
s=str(d.get('evaluated_at') or '')
if s.endswith('Z'): s=s[:-1]+'+00:00'
dt=datetime.fromisoformat(s)
if dt.tzinfo is None: raise SystemExit('A2_EVALUATED_AT_NAIVE')
end_ms=int(dt.astimezone(UTC).timestamp()*1000)
start_ms=end_ms-days*day_ms
print(end_ms,start_ms)
PY
)

echo ALIGNED_END_MS=$END_MS
echo ALIGNED_LOOKBACK_DAYS=$LOOKBACK_DAYS

echo STAGE=A3_1_CASHFLOW_LEDGER
"$A31_WRAP" --start-ms "$START_MS" --end-ms "$END_MS"

echo STAGE=A3_2_TRADE_FILL_LEDGER_INITIAL
"$A32_WRAP" --reset-progress --start-ms "$START_MS" --end-ms "$END_MS"

run=1
while true; do
  status=$("$PY" - "$A32_JSON" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
print(d.get('status',''))
PY
)
  if [[ "$status" == PASS_A3_2_ACCOUNT_TRADE_FILL_LEDGER ]]; then break; fi
  if [[ "$status" != PARTIAL_A3_2_SYMBOL_BACKLOG ]]; then
    echo "ERROR: A3.2 unexpected status: $status" >&2
    exit 4
  fi
  if (( run >= MAX_A32_RUNS )); then
    echo "ERROR: A3.2 remained partial after $MAX_A32_RUNS runs" >&2
    exit 5
  fi
  run=$((run+1))
  echo STAGE=A3_2_TRADE_FILL_LEDGER_RESUME RUN=$run
  "$A32_WRAP"
done

echo A3_2_RUNS=$run
echo STAGE=A4_0_RECONCILIATION_GATE
"$A40_WRAP"

a40_status=$("$PY" - "$A40_JSON" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
print(d.get('status',''))
PY
)
if [[ "$a40_status" != PASS_A4_0_ACCOUNTING_RECONCILIATION_GATE ]]; then
  echo "ERROR: A4.0 did not pass: $a40_status" >&2
  exit 6
fi

echo STAGE=A4_1_OPENING_BASIS_EVIDENCE
"$A41_WRAP"

a41_status=$("$PY" - "$A41_JSON" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
print(d.get('status',''))
PY
)
if [[ "$a41_status" != PASS_A4_1_OPENING_BASIS_NONTRADE_EVIDENCE ]]; then
  echo "ERROR: A4.1 did not pass: $a41_status" >&2
  exit 7
fi

echo FINAL_STATUS=PASS_P6_A4_ALIGNED_ACCOUNTING_INPUT_REFRESH
