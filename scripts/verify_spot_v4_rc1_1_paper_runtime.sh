#!/usr/bin/env bash
set -uo pipefail

OLD_RUNTIME="${SPOT_V4_RC1_RUNTIME:-/home/coin_screener_v4_0_0_rc1}"
RUNTIME="${SPOT_V4_RUNTIME_ROOT:-/home/coin_screener_v4_0_0_rc1_1}"
APP="$RUNTIME/app"
PY="$RUNTIME/.venv/bin/python"
RUNTIME_VERSION="4.0.0-rc1.1-paper"
STRATEGY_VERSION="4.0.0-rc1-paper"
PRESENTATION_CONTRACT="INDONESIAN_SIMPLE_V5_MONITORING_CONTEXT_WITH_STRICT_FIREWALL_V5_R1"
PRESENTATION_VERSION="SPOT_V4_TELEGRAM_MONITORING_CONTEXT_V5"
BASE_PRESENTATION_VERSION="HM_TELEGRAM_INDONESIAN_SIMPLE_V4"
FIREWALL_VERSION="HM_TELEGRAM_STRICT_SIMPLE_V5_R1"
EXPECTED_DISC="*/15 * * * * SPOT_V4_RUNTIME_ROOT=$RUNTIME SPOT_V4_APP_ROOT=$APP /usr/bin/bash $APP/scripts/run_spot_v4_discovery_rc1.sh"
EXPECTED_REARM="*/5 * * * * SPOT_V4_RUNTIME_ROOT=$RUNTIME SPOT_V4_APP_ROOT=$APP /usr/bin/bash $APP/scripts/run_spot_v4_paper_rearm_rc1_1.sh"

fail_count=0
pass_gate(){ echo "$1=PASS"; }
fail_gate(){ echo "$1=FAIL"; fail_count=$((fail_count + 1)); }

[[ -s "$RUNTIME/VERSION" && "$(cat "$RUNTIME/VERSION")" == "$RUNTIME_VERSION" ]] && pass_gate RUNTIME_VERSION_CONTRACT || fail_gate RUNTIME_VERSION_CONTRACT
[[ -s "$RUNTIME/STRATEGY_VERSION" && "$(cat "$RUNTIME/STRATEGY_VERSION")" == "$STRATEGY_VERSION" ]] && pass_gate STRATEGY_VERSION_UNCHANGED || fail_gate STRATEGY_VERSION_UNCHANGED
[[ -s "$RUNTIME/CUTOVER_AT" && -s "$OLD_RUNTIME/CUTOVER_AT" && "$(cat "$RUNTIME/CUTOVER_AT")" == "$(cat "$OLD_RUNTIME/CUTOVER_AT")" ]] && pass_gate COHORT_CUTOVER_CONTINUITY || fail_gate COHORT_CUTOVER_CONTINUITY
[[ -s "$RUNTIME/PRESENTATION_CUTOVER_AT" ]] && pass_gate PRESENTATION_CUTOVER_PRESENT || fail_gate PRESENTATION_CUTOVER_PRESENT
[[ -s "$RUNTIME/ACTIVE_OWNER.json" ]] && pass_gate ACTIVE_OWNER_PRESENT || fail_gate ACTIVE_OWNER_PRESENT
[[ -x "$PY" ]] && pass_gate V4_PYTHON || fail_gate V4_PYTHON
[[ -s "$RUNTIME/APP_MANIFEST.sha256" ]] && pass_gate APP_MANIFEST_PRESENT || fail_gate APP_MANIFEST_PRESENT
[[ -s "$RUNTIME/SOURCE_GIT_SHA" ]] && pass_gate SOURCE_GIT_SHA_PRESENT || fail_gate SOURCE_GIT_SHA_PRESENT

if [[ -d "$APP" && -s "$RUNTIME/APP_MANIFEST.sha256" ]] && (cd "$APP" && sha256sum -c "$RUNTIME/APP_MANIFEST.sha256" >/dev/null 2>&1); then
  pass_gate APP_SNAPSHOT_INTEGRITY
else
  fail_gate APP_SNAPSHOT_INTEGRITY
fi

cron="$(crontab -l 2>/dev/null || true)"
[[ "$(grep -Fc '# BEGIN SPOT_V4_RC1_1_NATIVE_DISCOVERY' <<<"$cron")" == 1 ]] && pass_gate RC1_1_DISCOVERY_CRON_SINGLE || fail_gate RC1_1_DISCOVERY_CRON_SINGLE
[[ "$(grep -Fc '# BEGIN SPOT_V4_RC1_1_PAPER_REARM' <<<"$cron")" == 1 ]] && pass_gate RC1_1_REARM_CRON_SINGLE || fail_gate RC1_1_REARM_CRON_SINGLE
[[ "$(grep -Fxc "$EXPECTED_DISC" <<<"$cron")" == 1 ]] && pass_gate RC1_1_DISCOVERY_CRON_FROZEN_APP || fail_gate RC1_1_DISCOVERY_CRON_FROZEN_APP
[[ "$(grep -Fxc "$EXPECTED_REARM" <<<"$cron")" == 1 ]] && pass_gate RC1_1_REARM_CRON_FROZEN_APP || fail_gate RC1_1_REARM_CRON_FROZEN_APP
[[ "$(grep -Fc '# BEGIN SPOT_V4_RC1_NATIVE_DISCOVERY' <<<"$cron")" == 0 ]] && pass_gate NO_OLD_RC1_DISCOVERY_CRON || fail_gate NO_OLD_RC1_DISCOVERY_CRON
[[ "$(grep -Fc '# BEGIN SPOT_V4_RC1_PAPER_REARM' <<<"$cron")" == 0 ]] && pass_gate NO_OLD_RC1_REARM_CRON || fail_gate NO_OLD_RC1_REARM_CRON
[[ "$(grep -Fc '# BEGIN SPOT_FORWARD_READY_PRODUCER_V3335_V1' <<<"$cron")" == 0 ]] && pass_gate NO_V3335_FORWARD_CRON || fail_gate NO_V3335_FORWARD_CRON

hm_service="$(systemctl is-active coin-screener-hm-telegram.service 2>/dev/null || true)"
paper_service="$(systemctl is-active coin-screener-spot-paper-signal.service 2>/dev/null || true)"
[[ "$hm_service" != active ]] && pass_gate V3335_HM_SERVICE_INACTIVE || fail_gate V3335_HM_SERVICE_INACTIVE
[[ "$paper_service" != active ]] && pass_gate V3335_PAPER_SERVICE_INACTIVE || fail_gate V3335_PAPER_SERVICE_INACTIVE

if pgrep -af 'spot_v4_paper_rearm_rc1.py|/home/coin_screener_v4_0_0_rc1/app/scripts/run_spot_v4_' >/dev/null 2>&1; then
  fail_gate NO_OLD_RC1_INFLIGHT_JOB
else
  pass_gate NO_OLD_RC1_INFLIGHT_JOB
fi

if [[ -x "$PY" ]]; then
  if (cd "$APP" && "$PY" - "$RUNTIME" "$OLD_RUNTIME" "$RUNTIME_VERSION" "$STRATEGY_VERSION" "$PRESENTATION_CONTRACT" "$PRESENTATION_VERSION" "$BASE_PRESENTATION_VERSION" "$FIREWALL_VERSION" <<'PY'
import json,sys
from pathlib import Path
root=Path(sys.argv[1]); old=Path(sys.argv[2])
runtime_version,strategy_version,contract,pv,base_pv,fw=sys.argv[3:9]
owner=json.loads((root/'ACTIVE_OWNER.json').read_text(encoding='utf-8'))
status=json.loads((root/'paper'/'stream_status.json').read_text(encoding='utf-8'))
tracker=json.loads((root/'state'/'forward_high_mover_v4.json').read_text(encoding='utf-8'))
from screener_v33 import high_mover_telegram as hm
from screener_v33.spot_v4 import telegram_presentation as p
p.assert_canonical_contract()
expected_journal=str(root/'state'/'forward_high_mover_v4.jsonl')
checks={
 'owner_runtime_version': owner.get('runtime_version')==runtime_version,
 'owner_strategy_version': owner.get('strategy_version')==strategy_version,
 'owner_contract': owner.get('presentation_contract')==contract,
 'owner_presentation_version': owner.get('presentation_version')==pv,
 'owner_firewall': owner.get('strict_firewall_version')==fw,
 'owner_no_cohort_reset': owner.get('cohort_reset') is False,
 'owner_no_strategy_change': owner.get('strategy_semantics_changed') is False,
 'owner_live_disabled': owner.get('live_order_enabled') is False,
 'status_contract': status.get('telegram_presentation_contract')==contract,
 'status_presentation_version': status.get('telegram_presentation_version')==pv,
 'status_firewall': status.get('telegram_strict_firewall_version')==fw,
 'adapter_contract': p.PRESENTATION_CONTRACT==contract,
 'adapter_presentation_version': p.PRESENTATION_VERSION==pv,
 'adapter_base_presentation_version': p.BASE_PRESENTATION_VERSION==base_pv,
 'hm_base_presentation_unchanged': getattr(hm,'HM_TELEGRAM_PRESENTATION_VERSION',None)==base_pv,
 'tracker_journal_relocated': tracker.get('journal_path')==expected_journal,
 'cohort_cutover_equal': (root/'CUTOVER_AT').read_text().strip()==(old/'CUTOVER_AT').read_text().strip(),
}
if not all(checks.values()):
    print('RC1_1_METADATA_CHECKS='+json.dumps(checks,sort_keys=True))
    raise SystemExit(3)
print('TELEGRAM_PRESENTATION_CONTRACT='+p.PRESENTATION_CONTRACT)
print('TELEGRAM_PRESENTATION_VERSION='+p.PRESENTATION_VERSION)
print('TELEGRAM_BASE_PRESENTATION_VERSION='+p.BASE_PRESENTATION_VERSION)
PY
  ); then
    pass_gate RC1_1_METADATA_AND_PRESENTATION_CONTRACT
  else
    fail_gate RC1_1_METADATA_AND_PRESENTATION_CONTRACT
  fi
else
  fail_gate RC1_1_METADATA_AND_PRESENTATION_CONTRACT
fi

if [[ -f "$RUNTIME/.env" ]]; then
  grep -Eq '^LIVE_TRADING=(false|0)$' "$RUNTIME/.env" && pass_gate LIVE_TRADING_FALSE || fail_gate LIVE_TRADING_FALSE
  grep -Eq '^BLOCK_LIVE_ORDER=(true|1)$' "$RUNTIME/.env" && pass_gate BLOCK_LIVE_ORDER_TRUE || fail_gate BLOCK_LIVE_ORDER_TRUE
  grep -Eq '^PAPER_TRADING=(true|1)$' "$RUNTIME/.env" && pass_gate PAPER_TRADING_TRUE || fail_gate PAPER_TRADING_TRUE
  set -a
  # shellcheck disable=SC1090
  source "$RUNTIME/.env"
  set +a
  early_token="${TELEGRAM_BOT_TOKEN:-${TELEGRAM_SPOT_BOT_TOKEN:-${TELEGRAM_TOKEN:-}}}"
  early_chat="${TELEGRAM_CHAT_HM_EARLY_WATCH:-${TELEGRAM_CHAT_ID:-${TELEGRAM_SPOT_CHAT_ID:-}}}"
  early_thread="${TELEGRAM_THREAD_HM_EARLY_WATCH:-${TELEGRAM_HM_EARLY_WATCH_THREAD_ID:-}}"
  ready_chat="${TELEGRAM_CHAT_HM_SMC_CONFIRMED:-${TELEGRAM_CHAT_ID:-${TELEGRAM_SPOT_CHAT_ID:-}}}"
  ready_thread="${TELEGRAM_THREAD_HM_SMC_CONFIRMED:-${TELEGRAM_HM_SMC_CONFIRMED_THREAD_ID:-}}"
  [[ -n "$early_token" && -n "$early_chat" && -n "$early_thread" ]] && pass_gate EARLY_ROUTE_CONFIGURED || fail_gate EARLY_ROUTE_CONFIGURED
  [[ -n "$early_token" && -n "$ready_chat" && -n "$ready_thread" ]] && pass_gate READY_ROUTE_CONFIGURED || fail_gate READY_ROUTE_CONFIGURED
else
  fail_gate V4_ENV_PRESENT
fi

echo "VERIFY_SINGLE_V4_RC1_1_OWNER=$([[ "$fail_count" == 0 ]] && echo PASS || echo FAIL)"
echo "VERIFY_TELEGRAM_PRESENTATION_CONTRACT=$([[ "$fail_count" == 0 ]] && echo PASS || echo FAIL)"
echo "COHORT_RESET=NO"
echo "STRATEGY_CHANGE=NO"
echo "LIVE_ORDER_CHANGE=NO"
[[ "$fail_count" == 0 ]]
