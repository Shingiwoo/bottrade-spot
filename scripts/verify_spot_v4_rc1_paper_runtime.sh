#!/usr/bin/env bash
set -euo pipefail

GIT_ROOT="${SPOT_V4_GIT_ROOT:-/home/bottrade-spot-sync}"
RUNTIME_ROOT="${SPOT_V4_RUNTIME_ROOT:-/home/coin_screener_v4_0_0_rc1}"
VERSION="4.0.0-rc1-paper"
PY="$RUNTIME_ROOT/.venv/bin/python"
STATUS="$RUNTIME_ROOT/paper/stream_status.json"
DISC_STATUS="$RUNTIME_ROOT/state/discovery_status.json"

fail=0
pass(){ echo "$1=PASS"; }
fail(){ echo "$1=FAIL"; fail=1; }

[[ -s "$RUNTIME_ROOT/VERSION" && "$(cat "$RUNTIME_ROOT/VERSION")" == "$VERSION" ]] && pass VERSION_CONTRACT || fail VERSION_CONTRACT
[[ -s "$RUNTIME_ROOT/CUTOVER_AT" ]] && pass CUTOVER_PRESENT || fail CUTOVER_PRESENT
[[ -x "$PY" ]] && pass V4_PYTHON || fail V4_PYTHON
[[ -s "$RUNTIME_ROOT/state/DISCOVERY_READY.json" ]] && pass DISCOVERY_MARKER || fail DISCOVERY_MARKER
[[ -s "$DISC_STATUS" ]] && pass DISCOVERY_STATUS_PRESENT || fail DISCOVERY_STATUS_PRESENT
[[ -s "$STATUS" ]] && pass PAPER_STATUS_PRESENT || fail PAPER_STATUS_PRESENT

cron="$(crontab -l 2>/dev/null || true)"
[[ "$(grep -Fc '# BEGIN SPOT_V4_RC1_NATIVE_DISCOVERY' <<<"$cron")" == 1 ]] && pass V4_DISCOVERY_CRON_SINGLE || fail V4_DISCOVERY_CRON_SINGLE
[[ "$(grep -Fc '# BEGIN SPOT_V4_RC1_PAPER_REARM' <<<"$cron")" == 1 ]] && pass V4_REARM_CRON_SINGLE || fail V4_REARM_CRON_SINGLE
[[ "$(grep -Fc '# BEGIN SPOT_FORWARD_READY_PRODUCER_V3335_V1' <<<"$cron")" == 0 ]] && pass NO_V3335_FORWARD_PRODUCER_CRON || fail NO_V3335_FORWARD_PRODUCER_CRON
[[ "$(grep -Fc '# BEGIN SPOT_V4_P4_FORWARD_SHADOW_COLLECTOR' <<<"$cron")" == 0 ]] && pass NO_OLD_P4_COLLECTOR_CRON || fail NO_OLD_P4_COLLECTOR_CRON
[[ "$(grep -Fc '# BEGIN SPOT_V4_LIVE_REARM_SHADOW_V1' <<<"$cron")" == 0 ]] && pass NO_OLD_V4_SHADOW_CRON || fail NO_OLD_V4_SHADOW_CRON

hm="$(systemctl is-active coin-screener-hm-telegram.service 2>/dev/null || true)"
paper="$(systemctl is-active coin-screener-spot-paper-signal.service 2>/dev/null || true)"
[[ "$hm" != active ]] && pass V3335_HM_SERVICE_INACTIVE || fail V3335_HM_SERVICE_INACTIVE
[[ "$paper" != active ]] && pass V3335_PAPER_SERVICE_INACTIVE || fail V3335_PAPER_SERVICE_INACTIVE

if [[ -s "$DISC_STATUS" && -s "$STATUS" ]]; then
  "$PY" - "$DISC_STATUS" "$STATUS" "$RUNTIME_ROOT" "$GIT_ROOT" <<'PY'
import json,sys
from pathlib import Path
D=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
P=json.loads(Path(sys.argv[2]).read_text(encoding='utf-8'))
root=str(Path(sys.argv[3]).resolve())
git=str(Path(sys.argv[4]).resolve())
checks={
 'DISCOVERY_CYCLE_PASS': D.get('cycle_status')=='PASS',
 'DISCOVERY_V4_TRACKER_OWNED': D.get('v4_tracker_owned') is True,
 'DISCOVERY_NO_V3335_BOOTSTRAP': D.get('v3335_runtime_state_bootstrapped') is False,
 'DISCOVERY_NO_V3335_TRACKER': D.get('v3335_forward_tracker_consumed') is False,
 'PAPER_OWNER_TRUE': P.get('paper_owner') is True,
 'PAPER_NO_V3335_DEPENDENCY': (P.get('safety') or {}).get('v3335_runtime_dependency') is False,
 'PAPER_V4_NATIVE_DISCOVERY': (P.get('safety') or {}).get('v4_native_discovery_owned') is True,
 'PAPER_V4_READY_OWNER': (P.get('safety') or {}).get('v4_paper_canonical_ready_owner') is True,
 'PAPER_LIVE_ORDER_DISABLED': (P.get('safety') or {}).get('live_order_enabled') is False,
 'PAPER_RUNTIME_ROOT_MATCH': str(P.get('runtime_root') or '')==root,
 'TRACKER_NOT_V3335_RUNTIME': '/forward_runtime_v3335/' not in str(P.get('tracker') or ''),
}
for key,value in checks.items():
    print(f'{key}={"PASS" if value else "FAIL"}')
if not all(checks.values()):
    raise SystemExit(3)
PY
  rc=$?
  [[ "$rc" == 0 ]] || fail=1
fi

if [[ -f "$RUNTIME_ROOT/.env" ]]; then
  grep -Eq '^LIVE_TRADING=(false|0)$' "$RUNTIME_ROOT/.env" && pass LIVE_TRADING_FALSE || fail LIVE_TRADING_FALSE
  grep -Eq '^BLOCK_LIVE_ORDER=(true|1)$' "$RUNTIME_ROOT/.env" && pass BLOCK_LIVE_ORDER_TRUE || fail BLOCK_LIVE_ORDER_TRUE
else
  fail V4_ENV_PRESENT
fi

echo "VERIFY_SINGLE_V4_SIGNAL_OWNER=$([[ "$fail" == 0 ]] && echo PASS || echo FAIL)"
echo "LIVE_ORDER_CHANGE=NO"
[[ "$fail" == 0 ]]
