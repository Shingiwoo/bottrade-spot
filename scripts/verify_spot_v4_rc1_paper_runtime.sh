#!/usr/bin/env bash
set -uo pipefail

RUNTIME_ROOT="${SPOT_V4_RUNTIME_ROOT:-/home/coin_screener_v4_0_0_rc1}"
APP_ROOT="$RUNTIME_ROOT/app"
VERSION="4.0.0-rc1-paper"
PY="$RUNTIME_ROOT/.venv/bin/python"
STATUS="$RUNTIME_ROOT/paper/stream_status.json"
DISC_STATUS="$RUNTIME_ROOT/state/discovery_status.json"
PREPARED="$RUNTIME_ROOT/PREPARED.json"
ACTIVE_OWNER="$RUNTIME_ROOT/ACTIVE_OWNER.json"
APP_MANIFEST="$RUNTIME_ROOT/APP_MANIFEST.sha256"
SOURCE_SHA="$RUNTIME_ROOT/SOURCE_GIT_SHA"
SOURCE_TREE="$RUNTIME_ROOT/SOURCE_TREE_SHA"
EXPECTED_DISC="*/15 * * * * /usr/bin/bash $APP_ROOT/scripts/run_spot_v4_discovery_rc1.sh"
EXPECTED_REARM="*/5 * * * * /usr/bin/bash $APP_ROOT/scripts/run_spot_v4_paper_rearm_rc1.sh"
OLD_JOB_PATTERN='spot_forward_ready_producer_v3335_v1|spot_v4_forward_shadow_collector_p4_v1'

fail_count=0
pass_gate(){ echo "$1=PASS"; }
fail_gate(){ echo "$1=FAIL"; fail_count=$((fail_count + 1)); }

[[ -s "$RUNTIME_ROOT/VERSION" && "$(cat "$RUNTIME_ROOT/VERSION")" == "$VERSION" ]] && pass_gate VERSION_CONTRACT || fail_gate VERSION_CONTRACT
[[ -s "$RUNTIME_ROOT/CUTOVER_AT" ]] && pass_gate CUTOVER_PRESENT || fail_gate CUTOVER_PRESENT
[[ -s "$ACTIVE_OWNER" ]] && pass_gate ACTIVE_OWNER_PRESENT || fail_gate ACTIVE_OWNER_PRESENT
[[ -x "$PY" ]] && pass_gate V4_PYTHON || fail_gate V4_PYTHON
[[ -d "$APP_ROOT" ]] && pass_gate APP_SNAPSHOT_PRESENT || fail_gate APP_SNAPSHOT_PRESENT
[[ -s "$APP_MANIFEST" ]] && pass_gate APP_MANIFEST_PRESENT || fail_gate APP_MANIFEST_PRESENT
[[ -s "$SOURCE_SHA" ]] && pass_gate SOURCE_GIT_SHA_PRESENT || fail_gate SOURCE_GIT_SHA_PRESENT
[[ -s "$SOURCE_TREE" ]] && pass_gate SOURCE_TREE_SHA_PRESENT || fail_gate SOURCE_TREE_SHA_PRESENT
[[ -s "$RUNTIME_ROOT/state/DISCOVERY_READY.json" ]] && pass_gate DISCOVERY_MARKER || fail_gate DISCOVERY_MARKER
[[ -s "$DISC_STATUS" ]] && pass_gate DISCOVERY_STATUS_PRESENT || fail_gate DISCOVERY_STATUS_PRESENT
[[ -s "$STATUS" ]] && pass_gate PAPER_STATUS_PRESENT || fail_gate PAPER_STATUS_PRESENT

if [[ -d "$APP_ROOT" && -s "$APP_MANIFEST" ]] && (cd "$APP_ROOT" && sha256sum -c "$APP_MANIFEST" >/dev/null 2>&1); then
  pass_gate APP_SNAPSHOT_INTEGRITY
else
  fail_gate APP_SNAPSHOT_INTEGRITY
fi

cron="$(crontab -l 2>/dev/null || true)"
[[ "$(grep -Fc '# BEGIN SPOT_V4_RC1_NATIVE_DISCOVERY' <<<"$cron")" == 1 ]] && pass_gate V4_DISCOVERY_CRON_SINGLE || fail_gate V4_DISCOVERY_CRON_SINGLE
[[ "$(grep -Fc '# BEGIN SPOT_V4_RC1_PAPER_REARM' <<<"$cron")" == 1 ]] && pass_gate V4_REARM_CRON_SINGLE || fail_gate V4_REARM_CRON_SINGLE
[[ "$(grep -Fxc "$EXPECTED_DISC" <<<"$cron")" == 1 ]] && pass_gate V4_DISCOVERY_CRON_FROZEN_APP || fail_gate V4_DISCOVERY_CRON_FROZEN_APP
[[ "$(grep -Fxc "$EXPECTED_REARM" <<<"$cron")" == 1 ]] && pass_gate V4_REARM_CRON_FROZEN_APP || fail_gate V4_REARM_CRON_FROZEN_APP
[[ "$(grep -Fc '# BEGIN SPOT_FORWARD_READY_PRODUCER_V3335_V1' <<<"$cron")" == 0 ]] && pass_gate NO_V3335_FORWARD_PRODUCER_CRON || fail_gate NO_V3335_FORWARD_PRODUCER_CRON
[[ "$(grep -Fc '# BEGIN SPOT_V4_P4_FORWARD_SHADOW_COLLECTOR' <<<"$cron")" == 0 ]] && pass_gate NO_OLD_P4_COLLECTOR_CRON || fail_gate NO_OLD_P4_COLLECTOR_CRON
[[ "$(grep -Fc '# BEGIN SPOT_V4_LIVE_REARM_SHADOW_V1' <<<"$cron")" == 0 ]] && pass_gate NO_OLD_V4_SHADOW_CRON || fail_gate NO_OLD_V4_SHADOW_CRON

hm="$(systemctl is-active coin-screener-hm-telegram.service 2>/dev/null || true)"
paper="$(systemctl is-active coin-screener-spot-paper-signal.service 2>/dev/null || true)"
[[ "$hm" != active ]] && pass_gate V3335_HM_SERVICE_INACTIVE || fail_gate V3335_HM_SERVICE_INACTIVE
[[ "$paper" != active ]] && pass_gate V3335_PAPER_SERVICE_INACTIVE || fail_gate V3335_PAPER_SERVICE_INACTIVE

if pgrep -af "$OLD_JOB_PATTERN" >/dev/null 2>&1; then
  fail_gate NO_V3335_INFLIGHT_PRODUCER_OR_COLLECTOR
else
  pass_gate NO_V3335_INFLIGHT_PRODUCER_OR_COLLECTOR
fi

if [[ -x "$PY" && -s "$PREPARED" && -s "$ACTIVE_OWNER" && -s "$SOURCE_SHA" && -s "$SOURCE_TREE" ]]; then
  if "$PY" - "$PREPARED" "$ACTIVE_OWNER" "$SOURCE_SHA" "$SOURCE_TREE" "$RUNTIME_ROOT" "$APP_ROOT" "$VERSION" <<'PY'
import json,sys,re
from pathlib import Path
prepared=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
owner=json.loads(Path(sys.argv[2]).read_text(encoding='utf-8'))
sha=Path(sys.argv[3]).read_text(encoding='utf-8').strip()
tree=Path(sys.argv[4]).read_text(encoding='utf-8').strip()
root=str(Path(sys.argv[5]).resolve())
app=str(Path(sys.argv[6]).resolve())
version=sys.argv[7]
checks={
 'sha_format': bool(re.fullmatch(r'[0-9a-f]{40}',sha)),
 'tree_format': bool(re.fullmatch(r'[0-9a-f]{40}',tree)),
 'prepared_version': prepared.get('version')==version,
 'prepared_sha': prepared.get('git_sha')==sha,
 'prepared_tree': prepared.get('tree_sha')==tree,
 'prepared_runtime': str(Path(prepared.get('runtime_root','')).resolve())==root,
 'prepared_app': str(Path(prepared.get('app_root','')).resolve())==app,
 'prepared_frozen': prepared.get('app_snapshot_frozen') is True,
 'prepared_paper': prepared.get('paper_owner') is True,
 'prepared_live_false': prepared.get('live_trading') is False,
 'owner_version': owner.get('version')==version,
 'owner_sha': owner.get('source_git_sha')==sha,
 'owner_app': str(Path(owner.get('app_root','')).resolve())==app,
 'owner_discovery': owner.get('discovery_owner')=='V4',
 'owner_ready': owner.get('paper_ready_owner')=='V4',
 'owner_telegram': owner.get('telegram_owner')=='V4',
 'owner_live_false': owner.get('live_order_enabled') is False,
}
if not all(checks.values()):
    print('METADATA_CHECKS='+json.dumps(checks,sort_keys=True))
    raise SystemExit(3)
PY
  then
    pass_gate FROZEN_SOURCE_METADATA_CONSISTENCY
  else
    fail_gate FROZEN_SOURCE_METADATA_CONSISTENCY
  fi
else
  fail_gate FROZEN_SOURCE_METADATA_CONSISTENCY
fi

if [[ -x "$PY" && -s "$DISC_STATUS" && -s "$STATUS" ]]; then
  if "$PY" - "$DISC_STATUS" "$STATUS" "$RUNTIME_ROOT" <<'PY'
import json,sys
from pathlib import Path
D=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
P=json.loads(Path(sys.argv[2]).read_text(encoding='utf-8'))
root=str(Path(sys.argv[3]).resolve())
safety=P.get('safety') or {}
checks={
 'discovery_cycle_pass': D.get('cycle_status')=='PASS',
 'discovery_v4_tracker_owned': D.get('v4_tracker_owned') is True,
 'discovery_no_v3335_bootstrap': D.get('v3335_runtime_state_bootstrapped') is False,
 'discovery_no_v3335_tracker': D.get('v3335_forward_tracker_consumed') is False,
 'discovery_legacy_ready_unused': D.get('legacy_ready_used_by_v4') is False,
 'paper_owner_true': P.get('paper_owner') is True,
 'paper_no_v3335_dependency': safety.get('v3335_runtime_dependency') is False,
 'paper_no_v3335_ready': safety.get('v3335_canonical_ready_used_for_v4_qualification') is False,
 'paper_no_v3335_blocker': safety.get('v3335_blocker_used_for_v4_qualification') is False,
 'paper_v4_native_discovery': safety.get('v4_native_discovery_owned') is True,
 'paper_v4_ready_owner': safety.get('v4_paper_canonical_ready_owner') is True,
 'paper_generation_rearm': safety.get('v4_generation_rearm_enabled') is True,
 'paper_live_order_disabled': safety.get('live_order_enabled') is False,
 'paper_runtime_root_match': str(P.get('runtime_root') or '')==root,
 'tracker_not_v3335_runtime': '/forward_runtime_v3335/' not in str(P.get('tracker') or ''),
}
if not all(checks.values()):
    print('RUNTIME_CHECKS='+json.dumps(checks,sort_keys=True))
    raise SystemExit(3)
PY
  then
    pass_gate V4_RUNTIME_OWNERSHIP_CONTRACT
  else
    fail_gate V4_RUNTIME_OWNERSHIP_CONTRACT
  fi
else
  fail_gate V4_RUNTIME_OWNERSHIP_CONTRACT
fi

if [[ -f "$RUNTIME_ROOT/.env" ]]; then
  grep -Eq '^LIVE_TRADING=(false|0)$' "$RUNTIME_ROOT/.env" && pass_gate LIVE_TRADING_FALSE || fail_gate LIVE_TRADING_FALSE
  grep -Eq '^BLOCK_LIVE_ORDER=(true|1)$' "$RUNTIME_ROOT/.env" && pass_gate BLOCK_LIVE_ORDER_TRUE || fail_gate BLOCK_LIVE_ORDER_TRUE
  grep -Eq '^PAPER_TRADING=(true|1)$' "$RUNTIME_ROOT/.env" && pass_gate PAPER_TRADING_TRUE || fail_gate PAPER_TRADING_TRUE
  grep -Eq '^SPOT_V4_PAPER_OWNER=(true|1)$' "$RUNTIME_ROOT/.env" && pass_gate V4_PAPER_OWNER_ENV_TRUE || fail_gate V4_PAPER_OWNER_ENV_TRUE
  grep -Eq '^SPOT_V4_SHADOW_TELEGRAM_ENABLED=(true|1)$' "$RUNTIME_ROOT/.env" && pass_gate V4_TELEGRAM_ENABLED || fail_gate V4_TELEGRAM_ENABLED
  set -a
  # shellcheck disable=SC1090
  source "$RUNTIME_ROOT/.env"
  set +a
  telegram_token="${SPOT_V4_SHADOW_TELEGRAM_BOT_TOKEN:-${TELEGRAM_BOT_TOKEN:-${TELEGRAM_SPOT_BOT_TOKEN:-${TELEGRAM_TOKEN:-}}}}"
  telegram_chat="${SPOT_V4_SHADOW_TELEGRAM_CHAT_ID:-${TELEGRAM_CHAT_HM_CONTINUATION:-${TELEGRAM_CHAT_HM_EARLY_WATCH:-${TELEGRAM_CHAT_ID:-${TELEGRAM_SPOT_CHAT_ID:-}}}}}"
  [[ -n "$telegram_token" && -n "$telegram_chat" ]] && pass_gate V4_TELEGRAM_ROUTE_CONFIGURED || fail_gate V4_TELEGRAM_ROUTE_CONFIGURED
else
  fail_gate V4_ENV_PRESENT
fi

echo "VERIFY_SINGLE_V4_SIGNAL_OWNER=$([[ "$fail_count" == 0 ]] && echo PASS || echo FAIL)"
echo "VERIFY_FROZEN_V4_APP=$([[ "$fail_count" == 0 ]] && echo PASS || echo FAIL)"
echo "LIVE_ORDER_CHANGE=NO"
[[ "$fail_count" == 0 ]]
