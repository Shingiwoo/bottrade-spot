#!/usr/bin/env bash
set -euo pipefail
umask 0077
if [[ "$EUID" -ne 0 ]]; then echo 'ERROR: run with sudo/root' >&2; exit 2; fi
ROOT=${SPOT_V4_RUNTIME_ROOT:-/home/coin_screener_v4_0_0_rc1_1}
PY=$ROOT/.venv/bin/python
A2_WRAP=$ROOT/app/ops/run_spot_v4_binance_account_current_snapshot_v1.sh
A31_WRAP=$ROOT/app/ops/run_spot_v4_binance_account_cashflow_ledger_v1.sh
A32_WRAP=$ROOT/app/ops/run_spot_v4_binance_account_trade_fill_ledger_v1.sh
RUN=$ROOT/app/scripts/spot_v4_binance_account_performance_v1.py
A2_JSON=$ROOT/research/spot_v4_binance_account_current_snapshot_v1/latest.json
A32_JSON=$ROOT/research/spot_v4_binance_account_trade_fill_ledger_v1/latest.json
MAX_A32_RUNS=${SPOT_V4_A32_MAX_RUNS:-5}
DAY_MS=86400000
LOOKBACK_DAYS=29
for path in "$PY" "$A2_WRAP" "$A31_WRAP" "$A32_WRAP"; do [[ -x "$path" ]] || { echo "ERROR: required executable missing: $path" >&2; exit 3; }; done
[[ -f "$RUN" ]] || { echo "ERROR: performance runner missing: $RUN" >&2; exit 3; }
echo STAGE=A2_CURRENT_SNAPSHOT
"$A2_WRAP"
read -r END_MS START_MS < <(
  "$PY" - "$A2_JSON" "$DAY_MS" "$LOOKBACK_DAYS" <<'PY'
import json,sys
from datetime import datetime,UTC
path,day_ms,days=sys.argv[1],int(sys.argv[2]),int(sys.argv[3])
d=json.load(open(path))
if d.get('status')!='PASS_A2_CURRENT_SPOT_AND_FLEXIBLE_EARN_NAV': raise SystemExit('A2_NOT_PASS')
s=str(d.get('evaluated_at') or '')
if s.endswith('Z'): s=s[:-1]+'+00:00'
dt=datetime.fromisoformat(s)
if dt.tzinfo is None: raise SystemExit('A2_EVALUATED_AT_NAIVE')
end_ms=int(dt.astimezone(UTC).timestamp()*1000)
print(end_ms,end_ms-days*day_ms)
PY
)
echo PERFORMANCE_END_MS=$END_MS
echo STAGE=A3_1_ALIGNED_CASHFLOW
"$A31_WRAP" --start-ms "$START_MS" --end-ms "$END_MS"
echo STAGE=A3_2_ALIGNED_TRADE_LEDGER_INITIAL
"$A32_WRAP" --reset-progress --start-ms "$START_MS" --end-ms "$END_MS"
run=1
while true; do
  status=$("$PY" - "$A32_JSON" <<'PY'
import json,sys
print(json.load(open(sys.argv[1])).get('status',''))
PY
)
  if [[ "$status" == PASS_A3_2_ACCOUNT_TRADE_FILL_LEDGER ]]; then break; fi
  if [[ "$status" != PARTIAL_A3_2_SYMBOL_BACKLOG ]]; then echo "ERROR: A3.2 unexpected status: $status" >&2; exit 4; fi
  if (( run >= MAX_A32_RUNS )); then echo "ERROR: A3.2 remained partial after $MAX_A32_RUNS runs" >&2; exit 5; fi
  run=$((run+1))
  echo STAGE=A3_2_ALIGNED_TRADE_LEDGER_RESUME RUN=$run
  "$A32_WRAP"
done
echo A3_2_RUNS=$run
echo STAGE=ACCOUNT_PERFORMANCE_V1
ENV_FILE=/data/binance/account-intelligence.env
[[ -f "$ENV_FILE" ]] || { echo 'ERROR: credential env missing' >&2; exit 6; }
set -a; source "$ENV_FILE"; set +a
set +e; "$PY" "$RUN" "$@"; rc=$?; set -e
unset BINANCE_ACCOUNT_INTELLIGENCE_API_KEY BINANCE_ACCOUNT_INTELLIGENCE_SECRET_KEY BINANCE_ACCOUNT_INTELLIGENCE_AUTH_SCHEME
if [[ "$rc" -eq 0 ]]; then echo FINAL_STATUS=PASS_ACCOUNT_PERFORMANCE_V1; else echo FINAL_STATUS=FAIL_ACCOUNT_PERFORMANCE_V1; fi
exit "$rc"
