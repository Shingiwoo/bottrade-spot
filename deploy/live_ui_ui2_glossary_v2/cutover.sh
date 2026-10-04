#!/usr/bin/env bash
set -Eeuo pipefail

[[ "$(id -u)" -eq 0 ]] || { echo "ROOT_REQUIRED"; echo "Run: sudo bash $0 <exact_git_sha>"; exit 77; }
[[ "$#" -eq 1 ]] || { echo "EXACT_GIT_SHA_REQUIRED"; exit 78; }
SHA="$1"
[[ "$SHA" =~ ^[0-9a-f]{40}$ ]] || { echo "EXACT_GIT_SHA_REQUIRED"; exit 78; }

# Resolve the checked-out repository path without invoking Git first. When this
# script is run via sudo, the worktree remains owned by the SentinelX user and
# modern Git correctly rejects it as dubious unless this exact path is trusted.
# Use process-local Git config only; do not mutate root's global config.
REPO="$(cd "$(dirname "$0")/../.." && pwd -P)"
export GIT_CONFIG_COUNT=1
export GIT_CONFIG_KEY_0=safe.directory
export GIT_CONFIG_VALUE_0="$REPO"
[[ "$(git -C "$REPO" rev-parse --show-toplevel)" == "$REPO" ]] || { echo "SOURCE_REPO_MISMATCH"; exit 79; }
[[ "$(git -C "$REPO" rev-parse HEAD)" == "$SHA" ]] || { echo "SOURCE_HEAD_MISMATCH"; exit 79; }
git -C "$REPO" diff --quiet
git -C "$REPO" diff --cached --quiet

BASE=/home/coin_screener_v4_0_0_rc1_1
PY=/home/market-intelligence-research/fresh-rotation-ui-venv/bin/python
PRES="$BASE/presentation"
RELEASE="$PRES/releases/$SHA"
CURRENT="$PRES/current"
CUSTOM_CURRENT="$BASE/custom_signal/current"
MACRO_ROOT="$BASE/research/spot_v4_weekly_macro_context_v1"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
SHORT="${SHA:0:8}"
DEPLOY_DIR="$BASE/research/frix_ops/deployments/SPOT_V4_LIVE_UI_UI2_GLOSSARY_V2-$SHORT-$STAMP"
RECEIPT="$DEPLOY_DIR/deploy.receipt.txt"
ROLLBACK_SCRIPT="$DEPLOY_DIR/rollback.sh"
STAGE="/mnt/spot/ext/tmp/spot_v4_live_ui_ui2_glossary_v2_${SHORT}_${STAMP}"
OLD_PRESENTATION="$(readlink -f "$CURRENT" || true)"
OLD_CUSTOM="$(readlink -f "$CUSTOM_CURRENT" || true)"
CUTOVER_STARTED=0

mkdir -p "$DEPLOY_DIR"
: > "$RECEIPT"
exec > >(tee -a "$RECEIPT") 2>&1

wait_health() {
  for _ in $(seq 1 30); do
    curl -fsS --max-time 3 http://127.0.0.1:8877/health >/dev/null 2>&1 && return 0
    sleep 1
  done
  return 1
}

rollback() {
  rc=$?
  trap - ERR INT TERM
  set +e
  if [[ "$CUTOVER_STARTED" -eq 1 && -n "$OLD_PRESENTATION" && -d "$OLD_PRESENTATION" ]]; then
    echo "=== AUTO ROLLBACK ==="
    ln -sfn "$OLD_PRESENTATION" "$CURRENT.rollback"
    mv -Tf "$CURRENT.rollback" "$CURRENT"
    systemctl restart fresh-rotation-web.service
    wait_health || true
    echo "FINAL_STATUS=FAIL_LIVE_UI_UI2_GLOSSARY_V2_ROLLED_BACK"
    echo "RESTORED_PRESENTATION=$OLD_PRESENTATION"
  else
    echo "FINAL_STATUS=FAIL_LIVE_UI_UI2_GLOSSARY_V2_PRECUTOVER_NO_RUNTIME_CHANGE"
    echo "CURRENT_PRESENTATION=$OLD_PRESENTATION"
  fi
  echo "FAILED_RC=$rc"
  rm -rf "$STAGE"
  exit "$rc"
}
trap rollback ERR INT TERM

echo "SPOT_V4_LIVE_UI_UI2_GLOSSARY_V2_EXACT_SHA_CUTOVER"
echo "DEPLOY_SHA=$SHA"
echo "STARTED_AT=$STAMP"
echo "OLD_PRESENTATION=$OLD_PRESENTATION"
echo "NEW_PRESENTATION=$RELEASE"
echo "CUSTOM_SIGNAL_RELEASE_BEFORE=$OLD_CUSTOM"
echo "CHANGE_TYPE=PRESENTATION_ONLY"

echo "=== 1. EXACT SHA / SOURCE PROVENANCE ==="
git -C "$REPO" cat-file -e "$SHA^{commit}"
[[ "$(git -C "$REPO" rev-parse HEAD)" == "$SHA" ]]
echo "EXACT_SHA_SOURCE=PASS"

echo "=== 2. SAFETY BOUNDARY BEFORE ==="
[[ "$(systemctl is-active fresh-rotation-web.service)" == active ]]
[[ "$(systemctl is-active spot-v4-unified-bs-v1.timer)" == active ]]
[[ "$(systemctl is-enabled spot-v4-unified-bs-v1.timer)" == enabled ]]
[[ "$(systemctl is-active spot-v4-custom-signal-v1.timer)" == active ]]
[[ "$(systemctl is-enabled spot-v4-custom-signal-v1.timer)" == enabled ]]
[[ "$(systemctl is-active spot-v4-macro-context-shadow-v1.timer 2>/dev/null || true)" != active ]]
curl -fsS --max-time 5 http://127.0.0.1:8877/api/v3/live-root > "$DEPLOY_DIR/live-root.before.json"

echo "=== 3. STAGE EXACT GIT BLOBS ==="
rm -rf "$STAGE"; mkdir -p "$STAGE"
git -C "$REPO" archive "$SHA" spot_v4_web | tar -x -C "$STAGE"
STAGE_PASS=0; STAGE_TOTAL=0
while IFS= read -r rel; do
  STAGE_TOTAL=$((STAGE_TOTAL+1))
  exp="$(git -C "$REPO" show "$SHA:$rel" | sha256sum | awk '{print $1}')"
  got="$(sha256sum "$STAGE/$rel" | awk '{print $1}')"
  [[ "$exp" == "$got" ]]
  STAGE_PASS=$((STAGE_PASS+1))
done < <(git -C "$REPO" ls-tree -r --name-only "$SHA" -- spot_v4_web)
[[ "$STAGE_PASS" -eq "$STAGE_TOTAL" && "$STAGE_TOTAL" -gt 0 ]]
echo "STAGE_PARITY=$STAGE_PASS/$STAGE_TOTAL PASS"

echo "=== 4. READ-ONLY UI2 PREFLIGHT ==="
cd "$STAGE"
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$STAGE" "$PY" - <<'PY'
import json
from spot_v4_web.app import live_root
root=live_root()
assert root["ui"]["root_read_model"]=="SPOT_V4_LIVE_ROOT_COMPACT_V1"
assert root["ui"]["decision_authority"]=="NONE"
assert root["ui"]["execution_effect"]=="NONE"
macro=root.get("current_macro_context") or {}
assert macro.get("decision_authority")=="NONE", macro
assert macro.get("ready_effect")=="NONE", macro
assert macro.get("execution_effect")=="NONE", macro
assert macro.get("presentation_only") is True, macro
selection=(root.get("candidate_reconciliation") or {}).get("selection") or {}
assert "macro" not in json.dumps(selection, sort_keys=True).lower()
size=len(json.dumps(root,separators=(",",":")).encode())
assert size < 500000, size
print("READ_ONLY_UI2_PREFLIGHT=PASS")
print("MACRO_STATUS="+str(macro.get("status")))
print("ROOT_COMPACT_BYTES="+str(size))
PY
grep -q 'id="windowMacroState"' "$STAGE/spot_v4_web/static/index.html"
grep -q '/static/app.js?v=glossary2a1' "$STAGE/spot_v4_web/static/index.html"
grep -q '/static/app.css?v=glossary2a1' "$STAGE/spot_v4_web/static/index.html"
grep -q 'function macroPresentationContext(payload)' "$STAGE/spot_v4_web/static/app.js"
grep -q 'function formatWibDateTime(iso' "$STAGE/spot_v4_web/static/app.js"
grep -q 'function compactMacroRegime(value, limit = 2)' "$STAGE/spot_v4_web/static/app.js"
grep -q 'const GLOSSARY_SECTORS = \[' "$STAGE/spot_v4_web/static/app.js"
grep -q 'key: "MARKET_CONTEXT"' "$STAGE/spot_v4_web/static/app.js"
grep -q 'key: "BE_HANDOFF"' "$STAGE/spot_v4_web/static/app.js"
grep -q 'Weekly Macro Baseline (M1)' "$STAGE/spot_v4_web/static/app.js"
grep -q 'Macro Automation (M9)' "$STAGE/spot_v4_web/static/app.js"
grep -q 'id="glossarySearch"' "$STAGE/spot_v4_web/static/index.html"
grep -q 'id="glossarySectorNav"' "$STAGE/spot_v4_web/static/index.html"
! grep -q 'String(macro.next_event_at_wib' "$STAGE/spot_v4_web/static/app.js"
! grep -q 'String(macro.weekly_regime)' "$STAGE/spot_v4_web/static/app.js"
node --check "$STAGE/spot_v4_web/static/app.js"
echo "UI2_GLOSSARY_STATIC_CONTRACT=PASS"

echo "=== 5. BUILD IMMUTABLE RELEASE ==="
if [[ -e "$RELEASE" ]]; then
  diff -qr --exclude=__pycache__ "$STAGE/spot_v4_web" "$RELEASE/spot_v4_web"
else
  mkdir -p "$RELEASE"; cp -a "$STAGE/spot_v4_web" "$RELEASE/"
fi
chown -R root:root "$RELEASE"
find "$RELEASE" -type d -exec chmod 0755 {} +
find "$RELEASE" -type f -exec chmod 0644 {} +
RELEASE_PASS=0; RELEASE_TOTAL=0
while IFS= read -r rel; do
  RELEASE_TOTAL=$((RELEASE_TOTAL+1))
  exp="$(git -C "$REPO" show "$SHA:$rel" | sha256sum | awk '{print $1}')"
  got="$(sha256sum "$RELEASE/$rel" | awk '{print $1}')"
  [[ "$exp" == "$got" ]]
  RELEASE_PASS=$((RELEASE_PASS+1))
done < <(git -C "$REPO" ls-tree -r --name-only "$SHA" -- spot_v4_web)
[[ "$RELEASE_PASS" -eq "$RELEASE_TOTAL" && "$RELEASE_TOTAL" -eq "$STAGE_TOTAL" ]]
echo "RELEASE_PARITY=$RELEASE_PASS/$RELEASE_TOTAL PASS"

cat > "$ROLLBACK_SCRIPT" <<EOF
#!/usr/bin/env bash
set -euo pipefail
[[ "\$(id -u)" -eq 0 ]] || exit 77
OLD="$OLD_PRESENTATION"
CURRENT="$CURRENT"
[[ -d "\$OLD" ]]
ln -sfn "\$OLD" "\$CURRENT.rollback"
mv -Tf "\$CURRENT.rollback" "\$CURRENT"
systemctl restart fresh-rotation-web.service
for _ in \$(seq 1 30); do
  curl -fsS --max-time 3 http://127.0.0.1:8877/health >/dev/null 2>&1 && break
  sleep 1
done
[[ "\$(systemctl is-active fresh-rotation-web.service)" == active ]]
[[ "\$(readlink -f "\$CURRENT")" == "\$OLD" ]]
echo "ROLLBACK_LIVE_UI_UI2_GLOSSARY_V2=PASS"
EOF
chmod 0700 "$ROLLBACK_SCRIPT"

echo "=== 6. ATOMIC PRESENTATION CUTOVER ==="
CUTOVER_STARTED=1
ln -sfn "$RELEASE" "$CURRENT.new"
mv -Tf "$CURRENT.new" "$CURRENT"
systemctl restart fresh-rotation-web.service
wait_health
[[ "$(systemctl is-active fresh-rotation-web.service)" == active ]]
[[ "$(systemctl show fresh-rotation-web.service -p Result --value)" == success ]]
[[ "$(readlink -f "$CURRENT")" == "$RELEASE" ]]

echo "=== 7. HTTP / UI2 ACCEPTANCE ==="
curl -fsS --max-time 10 http://127.0.0.1:8877/ > "$DEPLOY_DIR/index.after.html"
curl -fsS --max-time 10 'http://127.0.0.1:8877/static/app.js?v=glossary2a1' > "$DEPLOY_DIR/app.after.js"
curl -fsS --max-time 10 http://127.0.0.1:8877/api/v3/live-root > "$DEPLOY_DIR/live-root.after.json"
grep -q 'id="windowMacroState"' "$DEPLOY_DIR/index.after.html"
grep -q 'app.js?v=glossary2a1' "$DEPLOY_DIR/index.after.html"
grep -q 'app.css?v=glossary2a1' "$DEPLOY_DIR/index.after.html"
grep -q 'function macroPresentationContext(payload)' "$DEPLOY_DIR/app.after.js"
grep -q 'function formatWibDateTime(iso' "$DEPLOY_DIR/app.after.js"
grep -q 'function compactMacroRegime(value, limit = 2)' "$DEPLOY_DIR/app.after.js"
grep -q 'const GLOSSARY_SECTORS = \[' "$DEPLOY_DIR/app.after.js"
grep -q 'Weekly Macro Baseline (M1)' "$DEPLOY_DIR/app.after.js"
grep -q 'Macro Automation (M9)' "$DEPLOY_DIR/app.after.js"
grep -q 'id="glossarySearch"' "$DEPLOY_DIR/index.after.html"
grep -q 'id="glossarySectorNav"' "$DEPLOY_DIR/index.after.html"
! grep -q 'String(macro.next_event_at_wib' "$DEPLOY_DIR/app.after.js"
! grep -q 'String(macro.weekly_regime)' "$DEPLOY_DIR/app.after.js"
for path in /api/v3/live-root /candidate /api/v2/custom-signal/feed; do
  code="$(curl -sS --max-time 5 -o /dev/null -w '%{http_code}' "http://127.0.0.1:8877$path")"
  [[ "$code" == 200 ]]
  echo "HTTP_${path//\//_}=200"
done

"$PY" - "$DEPLOY_DIR/live-root.after.json" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
m=d.get("current_macro_context") or {}
assert m.get("decision_authority")=="NONE",m
assert m.get("ready_effect")=="NONE",m
assert m.get("execution_effect")=="NONE",m
assert m.get("presentation_only") is True,m
sel=(d.get("candidate_reconciliation") or {}).get("selection") or {}
assert "macro" not in json.dumps(sel, sort_keys=True).lower()
rows=(d.get("candidate_reconciliation") or {}).get("rows") or []
selected=[r.get("symbol") for r in rows if r.get("included_in_primary_4") is True]
assert len(selected) <= 4
size=len(json.dumps(d,separators=(",",":")).encode())
assert size < 500000,size
print("AFTER_SELECTED_COUNT="+str(sel.get("selected_count")))
print("AFTER_PRIMARY_SYMBOLS="+",".join(str(x) for x in selected))
print("MACRO_STATUS="+str(m.get("status")))
print("ROOT_COMPACT_BYTES="+str(size))
PY

echo "=== 8. SAFETY BOUNDARY AFTER ==="
[[ "$(readlink -f "$CUSTOM_CURRENT")" == "$OLD_CUSTOM" ]]
[[ "$(systemctl is-active spot-v4-unified-bs-v1.timer)" == active ]]
[[ "$(systemctl is-enabled spot-v4-unified-bs-v1.timer)" == enabled ]]
[[ "$(systemctl is-active spot-v4-custom-signal-v1.timer)" == active ]]
[[ "$(systemctl is-enabled spot-v4-custom-signal-v1.timer)" == enabled ]]
[[ "$(systemctl is-active spot-v4-macro-context-shadow-v1.timer 2>/dev/null || true)" != active ]]
echo "CUSTOM_SIGNAL_RELEASE_UNCHANGED=YES"
echo "UNIFIED_BS_TIMER=ACTIVE_ENABLED"
echo "CUSTOM_SIGNAL_TIMER=ACTIVE_ENABLED"
echo "LEGACY_MACRO_SHADOW_ACTIVE=NO"

echo "=== FINAL ==="
echo "PRESENTATION_HASH_PARITY=$RELEASE_PASS/$RELEASE_TOTAL PASS"
echo "NEW_BROWSER_FETCH=NO"
echo "NEW_SERVICE=NO"
echo "NEW_TIMER=NO"
echo "PRIMARY4_SELECTION_AUTHORITY_CHANGE=NO"
echo "CANDIDATE_RANKING_CHANGE=NO"
echo "QUICK_LENS_MACRO_FILTER=NO"
echo "MACRO_BLOCKER_AUTHORITY=NO"
echo "ALERT_CONDITION_CHANGE=NO"
echo "READY_MUTATION=NO"
echo "PAPER_MUTATION=NO"
echo "TELEGRAM_MUTATION=NO"
echo "BE_MUTATION=NO"
echo "LIVE_ORDER_CHANGE=NO"
echo "FINAL_STATUS=PASS_LIVE_UI_UI2_GLOSSARY_V2_CUTOVER"

mkdir -p "$MACRO_ROOT"
cp "$RECEIPT" "$MACRO_ROOT/ui2_glossary_v2.deploy.receipt.txt"
rm -rf "$STAGE"
trap - ERR INT TERM
