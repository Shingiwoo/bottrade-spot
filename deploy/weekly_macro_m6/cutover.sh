#!/usr/bin/env bash
set -Eeuo pipefail
[[ "$(id -u)" -eq 0 ]] || { echo ROOT_REQUIRED; exit 77; }
[[ "$#" -eq 1 && "$1" =~ ^[0-9a-f]{40}$ ]] || { echo EXACT_GIT_SHA_REQUIRED; exit 78; }
SHA="$1"
REPO="$(cd "$(dirname "$0")/../.." && pwd -P)"
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0="$REPO"
[[ "$(git -C "$REPO" rev-parse --show-toplevel)" == "$REPO" ]]
[[ "$(git -C "$REPO" rev-parse HEAD)" == "$SHA" ]] || { echo SOURCE_HEAD_MISMATCH; exit 79; }
git -C "$REPO" diff --quiet
git -C "$REPO" diff --cached --quiet

BASE=/home/coin_screener_v4_0_0_rc1_1
PY="$BASE/.venv/bin/python"
CUSTOM="$BASE/custom_signal"
CURRENT="$CUSTOM/current"
RELEASE="$CUSTOM/releases/$SHA"
STATE="$BASE/research/spot_v4_custom_signal_v1"
PRESENTATION="$BASE/presentation/current"
MACRO_ROOT="$BASE/research/spot_v4_weekly_macro_context_v1"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
SHORT="${SHA:0:8}"
DEP="$BASE/research/frix_ops/deployments/SPOT_V4_WEEKLY_MACRO_M6-$SHORT-$STAMP"
RECEIPT="$DEP/deploy.receipt.txt"
STAGE="/mnt/spot/ext/tmp/spot_v4_macro_m6_${SHORT}_${STAMP}"
OLD="$(readlink -f "$CURRENT")"
OLD_PRESENTATION="$(readlink -f "$PRESENTATION")"
CUTOVER=0
mkdir -p "$DEP"; : > "$RECEIPT"; exec > >(tee -a "$RECEIPT") 2>&1

eval_at() {
  "$PY" - "$STATE/latest_summary.json" <<'PY'
import json,sys
from pathlib import Path
try: print(json.loads(Path(sys.argv[1]).read_text()).get("evaluated_at") or "")
except Exception: print("")
PY
}
rollback() {
  rc=$?; trap - ERR INT TERM; set +e
  if [[ "$CUTOVER" -eq 1 && -d "$OLD" ]]; then
    ln -sfn "$OLD" "$CURRENT.rollback"; mv -Tf "$CURRENT.rollback" "$CURRENT"
    echo FINAL_STATUS=FAIL_MACRO_M6_ROLLED_BACK
  else
    echo FINAL_STATUS=FAIL_MACRO_M6_PRECUTOVER_NO_RUNTIME_CHANGE
  fi
  echo FAILED_RC="$rc"; rm -rf "$STAGE"; exit "$rc"
}
trap rollback ERR INT TERM

echo SPOT_V4_WEEKLY_MACRO_M6_EXACT_SHA_CUTOVER
echo DEPLOY_SHA="$SHA"
echo OLD_CUSTOM_SIGNAL="$OLD"
echo NEW_CUSTOM_SIGNAL="$RELEASE"
echo PRESENTATION_BEFORE="$OLD_PRESENTATION"

[[ "$(systemctl is-active spot-v4-custom-signal-v1.timer)" == active ]]
[[ "$(systemctl is-enabled spot-v4-custom-signal-v1.timer)" == enabled ]]
[[ "$(systemctl is-active spot-v4-unified-bs-v1.timer)" == active ]]
[[ "$(systemctl is-enabled spot-v4-unified-bs-v1.timer)" == enabled ]]
[[ "$(systemctl is-active spot-v4-macro-context-shadow-v1.timer 2>/dev/null || true)" != active ]]
BEFORE="$(eval_at)"

rm -rf "$STAGE"; mkdir -p "$STAGE"
FILES=(scripts/spot_v4_custom_signal_topic_setup_v1.py scripts/spot_v4_custom_signal_tracker_v1.py)
git -C "$REPO" archive "$SHA" "${FILES[@]}" | tar -x -C "$STAGE"
for rel in "${FILES[@]}"; do
  [[ "$(git -C "$REPO" show "$SHA:$rel" | sha256sum | awk '{print $1}')" == "$(sha256sum "$STAGE/$rel" | awk '{print $1}')" ]]
done
echo STAGE_PARITY=2/2_PASS

PYTHONDONTWRITEBYTECODE=1 "$PY" - "$STAGE/scripts/spot_v4_custom_signal_tracker_v1.py" <<'PY'
from datetime import UTC,datetime,timedelta
from pathlib import Path
import importlib.util,json,tempfile,sys
spec=importlib.util.spec_from_file_location("m6",sys.argv[1]); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
now=datetime.now(UTC)
with tempfile.TemporaryDirectory() as td:
 p=Path(td)/"umc.json"; t=now-timedelta(seconds=10)
 p.write_text(json.dumps({"observed_at":m._iso(t),"current_macro_context":{"schema":"SPOT_V4_CURRENT_MACRO_CONTEXT_V1","schema_version":"1.0.0","macro_context_id":"CMC-M6-SMOKE","status":"AVAILABLE","as_of_timestamp":m._iso(t),"as_of_wib":"2026-10-04T07:00:00+07:00","event_risk":"HIGH","next_event_name":"CPI","minutes_to_event":60,"source_complete":True,"degraded_sources":[],"decision_authority":"NONE","ready_effect":"NONE","execution_effect":"NONE"}}))
 c=m._macro_alert_context(now=now,source_path=p); assert c["trigger_authority"]=="NONE" and c["event_risk"]=="HIGH"
 a={"trigger_count":0}; assert not m._bind_macro_context_after_trigger(a,prior_trigger_count=0,now=now,source_path=p)
 b={"trigger_count":1}; assert m._bind_macro_context_after_trigger(b,prior_trigger_count=0,now=now,source_path=p)
print("READ_ONLY_M6_PREFLIGHT=PASS")
PY
"$PY" -m py_compile "$STAGE/scripts/spot_v4_custom_signal_tracker_v1.py"

if [[ -e "$RELEASE" ]]; then
  diff -qr --exclude=__pycache__ "$STAGE/scripts" "$RELEASE/scripts"
else
  mkdir -p "$RELEASE"; cp -a "$STAGE/scripts" "$RELEASE/"
fi
chown -R root:root "$RELEASE"
find "$RELEASE" -type d -exec chmod 0755 {} +
find "$RELEASE" -type f -exec chmod 0644 {} +
for rel in "${FILES[@]}"; do
  [[ "$(git -C "$REPO" show "$SHA:$rel" | sha256sum | awk '{print $1}')" == "$(sha256sum "$RELEASE/$rel" | awk '{print $1}')" ]]
done
echo RELEASE_PARITY=2/2_PASS

CUTOVER=1
ln -sfn "$RELEASE" "$CURRENT.new"; mv -Tf "$CURRENT.new" "$CURRENT"
[[ "$(readlink -f "$CURRENT")" == "$RELEASE" ]]
echo SERVICE_RESTART=NO

for _ in $(seq 1 60); do
  NOW="$(eval_at)"
  [[ -n "$NOW" && "$NOW" != "$BEFORE" ]] && break
  sleep 2
done
[[ -n "${NOW:-}" && "$NOW" != "$BEFORE" ]] || { echo NATURAL_TIMER_TIMEOUT; false; }
[[ "$(systemctl show spot-v4-custom-signal-v1.service -p Result --value)" == success ]]
[[ "$(systemctl show spot-v4-custom-signal-v1.service -p ExecMainStatus --value)" == 0 ]]

"$PY" - "$STATE/latest_summary.json" "$STATE/latest_feed.json" <<'PY'
import json,sys
from pathlib import Path
s=json.loads(Path(sys.argv[1]).read_text()); f=json.loads(Path(sys.argv[2]).read_text())
assert s.get("decision_authority")=="NONE" and s.get("execution_effect")=="NONE"
assert s.get("canonical_bs_mutation") is False and s.get("canonical_signal_dev_mutation") is False
assert s.get("be_mutation") is False and s.get("live_order_change") is False
assert f.get("decision_authority")=="NONE" and f.get("execution_effect")=="NONE"
for r in f.get("rows") or []:
 c=r.get("macro_context_at_trigger")
 if c is not None:
  assert int(r.get("trigger_count") or 0)>0 and r.get("triggered_at")
  assert c.get("decision_authority")=="NONE" and c.get("ready_effect")=="NONE"
  assert c.get("execution_effect")=="NONE" and c.get("trigger_authority")=="NONE"
print("NATURAL_M6_ACCEPTANCE=PASS")
PY

[[ "$(readlink -f "$PRESENTATION")" == "$OLD_PRESENTATION" ]]
[[ "$(systemctl is-active spot-v4-custom-signal-v1.timer)" == active ]]
[[ "$(systemctl is-enabled spot-v4-custom-signal-v1.timer)" == enabled ]]
[[ "$(systemctl is-active spot-v4-unified-bs-v1.timer)" == active ]]
[[ "$(systemctl is-enabled spot-v4-unified-bs-v1.timer)" == enabled ]]
[[ "$(systemctl is-active spot-v4-macro-context-shadow-v1.timer 2>/dev/null || true)" != active ]]
for path in /api/v3/live-root /candidate /api/v2/custom-signal/feed; do
 [[ "$(curl -sS --max-time 5 -o /dev/null -w '%{http_code}' "http://127.0.0.1:8877$path")" == 200 ]]
done

echo CUSTOM_SIGNAL_HASH_PARITY=2/2_PASS
echo SECOND_ALERT_ENGINE=NO
echo NEW_SERVICE=NO
echo NEW_TIMER=NO
echo SERVICE_RESTART=NO
echo MACRO_TRIGGER_AUTHORITY=NONE
echo MACRO_CONTEXT_BINDING=POST_TRIGGER_ONLY
echo MACRO_ONLY_TELEGRAM_SEND=NO
echo MACRO_ONLY_TELEGRAM_EDIT=NO
echo EXISTING_ALERT_BACKFILL=NO
echo CANONICAL_TELEGRAM_SIGNAL_MUTATION=NO
echo READY_MUTATION=NO
echo PAPER_MUTATION=NO
echo BE_MUTATION=NO
echo LIVE_ORDER_CHANGE=NO
echo PRESENTATION_RELEASE_UNCHANGED=YES
echo FINAL_STATUS=PASS_MACRO_M6_ALERT_CONTEXT_CUTOVER

mkdir -p "$MACRO_ROOT"; cp "$RECEIPT" "$MACRO_ROOT/m6.deploy.receipt.txt"
rm -rf "$STAGE"; trap - ERR INT TERM
