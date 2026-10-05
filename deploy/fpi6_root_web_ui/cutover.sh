#!/usr/bin/env bash
set -euo pipefail
umask 0022

EXPECTED_SHA="$1"
[[ -n "$EXPECTED_SHA" ]] || { echo "usage: cutover.sh <exact-git-sha>"; exit 64; }

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel)"
ACTUAL_SHA="$(git -C "$REPO_ROOT" rev-parse HEAD)"
[[ "$ACTUAL_SHA" == "$EXPECTED_SHA" ]] || { echo "ERROR=SHA_MISMATCH actual=$ACTUAL_SHA expected=$EXPECTED_SHA"; exit 64; }

if [[ "${FPI6_PREFLIGHT_ONLY:-0}" == "1" ]]; then
  echo "FINAL_STATUS=PASS_FPI6_CUTOVER_PREFLIGHT"
  echo "SCRIPT_DIR=$SCRIPT_DIR"
  echo "REPO_ROOT=$REPO_ROOT"
  echo "DEPLOY_SHA=$ACTUAL_SHA"
  exit 0
fi

ROOT=/home/coin_screener_v4_0_0_rc1_1
PRESENT="$ROOT/presentation"
PREV="$(readlink -f "$PRESENT/current")"
SHORT="$(printf %.12s "$EXPECTED_SHA")"
RELEASE="$PRESENT/releases/fpi6-root-web-ui-$EXPECTED_SHA"
BACK="/mnt/spot/backup/fpi6-root-web-ui/$EXPECTED_SHA"
RECEIPT_DIR="$ROOT/research/sentinelx/deployments/SPOT_V4_FPI6_ROOT_WEB_UI-$SHORT"
RECEIPT="$RECEIPT_DIR/deploy.receipt.txt"
STATE_ROOT="$ROOT/research/spot_v4_focused_position_intelligence_v1"

rollback() {
  rc=$?
  echo "CUTOVER_FAILED_RC=$rc" >&2
  if [[ -d "$PREV" ]]; then
    ln -sfn "$PREV" "$PRESENT/current" || true
    systemctl restart fresh-rotation-web.service || true
  fi
  exit "$rc"
}
trap rollback ERR

[[ -d "$PREV/spot_v4_web" ]] || { echo "ERROR=PREVIOUS_PRESENTATION_INVALID:$PREV"; exit 65; }
systemctl is-active fresh-rotation-web.service >/dev/null

mkdir -p "$BACK" "$RECEIPT_DIR" "$STATE_ROOT"
printf '%s
' "$PREV" > "$BACK/previous-presentation-target.txt"
curl -fsS http://127.0.0.1:8877/api/v3/live-root > "$BACK/live-root-before.json"
curl -fsS 'http://127.0.0.1:8877/api/v2/custom-signal/feed?limit=20' > "$BACK/live-alert-before.json"

rm -rf "$RELEASE"
cp -a "$PREV" "$RELEASE"

stage_file() {
  rel="$1"
  src="$REPO_ROOT/$rel"
  dst="$RELEASE/$rel"
  [[ -f "$src" ]] || { echo "ERROR=SOURCE_FILE_MISSING:$rel"; exit 66; }
  mkdir -p "$(dirname "$dst")"
  install -m 0644 "$src" "$dst"
}

stage_file spot_v4_web/app.py
stage_file spot_v4_web/focused_position_store.py
stage_file spot_v4_web/static/index.html
stage_file spot_v4_web/static/app.js
stage_file spot_v4_web/static/app.css

python3 - "$PREV" "$RELEASE" <<'PY'
from pathlib import Path
import hashlib,sys
prev=Path(sys.argv[1]); release=Path(sys.argv[2])
allowed={
 "spot_v4_web/app.py",
 "spot_v4_web/focused_position_store.py",
 "spot_v4_web/static/index.html",
 "spot_v4_web/static/app.js",
 "spot_v4_web/static/app.css",
}
def files(root):
    out={}
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        rel=str(p.relative_to(root))
        if "__pycache__" in rel or rel.endswith((".pyc",".pyo")):
            continue
        out[rel]=hashlib.sha256(p.read_bytes()).hexdigest()
    return out
a=files(prev); b=files(release)
changed=sorted(k for k in set(a)|set(b) if a.get(k)!=b.get(k))
unexpected=[k for k in changed if k not in allowed]
print("CHANGED_FILES="+",".join(changed))
if unexpected:
    raise SystemExit("UNEXPECTED_PRESENTATION_DIFF:"+",".join(unexpected))
for rel in allowed:
    if rel not in b:
        raise SystemExit("STAGED_FILE_MISSING:"+rel)
PY

for rel in   spot_v4_web/app.py   spot_v4_web/focused_position_store.py   spot_v4_web/static/index.html   spot_v4_web/static/app.js   spot_v4_web/static/app.css
do
  src_sha="$(sha256sum "$REPO_ROOT/$rel" | awk '{print $1}')"
  dst_sha="$(sha256sum "$RELEASE/$rel" | awk '{print $1}')"
  [[ "$src_sha" == "$dst_sha" ]] || { echo "ERROR=RUNTIME_PARITY_FAIL:$rel"; exit 67; }
done

find "$RELEASE" -type d -exec chmod 0755 {} +
find "$RELEASE" -type f -exec chmod 0644 {} +

ln -sfn "$RELEASE" "$PRESENT/current"
systemctl restart fresh-rotation-web.service
sleep 2
systemctl is-active fresh-rotation-web.service >/dev/null

curl -fsS http://127.0.0.1:8877/ > "$BACK/root-after.html"
curl -fsS http://127.0.0.1:8877/api/v2/focused-positions > "$BACK/focused-after.json"
curl -fsS 'http://127.0.0.1:8877/api/v2/custom-signal/feed?limit=20' > "$BACK/live-alert-after.json"
curl -fsS http://127.0.0.1:8877/api/v3/live-root > "$BACK/live-root-after.json"

python3 - "$BACK/root-after.html" "$BACK/focused-after.json" "$BACK/live-alert-before.json" "$BACK/live-alert-after.json" "$BACK/live-root-before.json" "$BACK/live-root-after.json" <<'PY'
from pathlib import Path
import json,sys
html=Path(sys.argv[1]).read_text()
focused=json.load(open(sys.argv[2]))
alert_before=json.load(open(sys.argv[3]))
alert_after=json.load(open(sys.argv[4]))
root_before=json.load(open(sys.argv[5]))
root_after=json.load(open(sys.argv[6]))
live=html.index("<h2>Live Alert / Signal Notifications</h2>")
fpos=html.index("<h2>Focused Positions</h2>")
priority=html.index("<h2>Four Priority Candidates</h2>")
assert live < fpos < priority
assert html.count("<h2>Live Alert / Signal Notifications</h2>")==1
assert html.count("<h2>Focused Positions</h2>")==1
assert "/static/app.js?v=fpi6a1" in html
assert "/static/app.css?v=fpi6a1" in html
assert focused["model"]=="SPOT_V4_FOCUSED_POSITION_LIST_V1"
assert focused["decision_authority"]=="MANUAL_ADVISORY"
assert focused["execution_effect"]=="NONE"
assert focused["deep_evidence_loaded"] is False
assert focused["browser_binance_connections"]==0
assert focused["canonical_ready_mutation"] is False
assert focused["paper_mutation"] is False
assert focused["be_mutation"] is False
assert focused["live_order_change"] is False
assert alert_after.get("model")==alert_before.get("model")
assert root_after.get("model")==root_before.get("model")
def open_count(payload):
    for key in ("active_signals","open_positions"):
        rows=payload.get(key)
        if isinstance(rows,list):
            return len(rows)
    return None
before=open_count(root_before); after=open_count(root_after)
if before is not None and after is not None:
    assert before==after
print("HTTP_ACCEPTANCE=PASS")
print("OPEN_PAPER_COUNT_BEFORE=",before)
print("OPEN_PAPER_COUNT_AFTER=",after)
print("FOCUSED_ACTIVE_COUNT=",focused.get("active_count"))
PY

CURRENT="$(readlink -f "$PRESENT/current")"
[[ "$CURRENT" == "$RELEASE" ]] || { echo "ERROR=CURRENT_RELEASE_MISMATCH:$CURRENT"; exit 68; }

{
  echo "FINAL_STATUS=PASS_FPI6_ROOT_WEB_UI_CUTOVER"
  echo "DEPLOY_SHA=$EXPECTED_SHA"
  echo "PREVIOUS_PRESENTATION=$PREV"
  echo "CURRENT_PRESENTATION=$CURRENT"
  echo "WEB_SERVICE_ACTIVE=$(systemctl is-active fresh-rotation-web.service)"
  echo "ROOT_ORDER=LIVE_ALERT__FOCUSED_POSITIONS__FOUR_PRIORITY"
  echo "FOCUSED_API=PASS"
  echo "FOCUSED_DEEP_EVIDENCE_INITIAL_LOAD=NO"
  echo "BROWSER_BINANCE_CONNECTIONS=0"
  echo "READY_MUTATION=NO"
  echo "PAPER_MUTATION=NO"
  echo "CANONICAL_TELEGRAM_MUTATION=NO"
  echo "BE_MUTATION=NO"
  echo "LIVE_ORDER_CHANGE=NO"
  echo "ROLLBACK_TARGET=$PREV"
  echo "BACKUP=$BACK"
} > "$RECEIPT"

trap - ERR
cat "$RECEIPT"
