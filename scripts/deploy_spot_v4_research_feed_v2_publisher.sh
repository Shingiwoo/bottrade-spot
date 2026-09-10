#!/usr/bin/env bash
set -Eeuo pipefail

EXPECTED_SHA="${1:-}"
[[ -n "$EXPECTED_SHA" ]] || { echo "USAGE=$0 <exact-merged-git-sha>" >&2; exit 64; }
[[ "$(id -u)" -eq 0 ]] || { echo "DEPLOY_FATAL=ROOT_REQUIRED" >&2; exit 77; }

ROOT="$(git rev-parse --show-toplevel)"
HEAD="$(git -C "$ROOT" rev-parse HEAD)"
[[ "$HEAD" == "$EXPECTED_SHA" ]] || { echo "DEPLOY_FATAL=EXACT_SHA_MISMATCH HEAD=$HEAD EXPECTED=$EXPECTED_SHA" >&2; exit 2; }

PUBLISHER_SRC="$ROOT/scripts/spot_v4_research_signal_feed_v2.py"
SERVICE_SRC="$ROOT/ops/systemd/spot-v4-research-feed-v2.service"
TIMER_SRC="$ROOT/ops/systemd/spot-v4-research-feed-v2.timer"
[[ -f "$PUBLISHER_SRC" && -f "$SERVICE_SRC" && -f "$TIMER_SRC" ]] || { echo "DEPLOY_FATAL=SOURCE_FILE_MISSING" >&2; exit 2; }

FROZEN_DIR="/home/coin_screener_v4_0_0_rc1_1/paper/frozen"
[[ -d "$FROZEN_DIR" ]] || { echo "DEPLOY_FATAL=FROZEN_DIR_MISSING:$FROZEN_DIR" >&2; exit 2; }

CUTOVER="2026-09-09T05:52:09.803520Z"
BASE="/mnt/spot/research"
PUB="$BASE/publisher"
CONTRACTS="$BASE/contracts"
DEPLOYS="$BASE/deployments"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
RECEIPT="$DEPLOYS/research-feed-v2-${STAMP}.receipt.txt"

mkdir -p "$PUB" "$CONTRACTS" "$DEPLOYS"
chmod 0755 "$BASE" "$CONTRACTS" "$DEPLOYS"
# Stable public research contract: BE needs traverse-only access to /mnt/spot.
# Do not relax /mnt/spot globally and do not grant BE write access anywhere here.
if id bottrade-execute >/dev/null 2>&1; then
  setfacl -m u:bottrade-execute:--x /mnt/spot
fi
install -m 0644 "$PUBLISHER_SRC" "$PUB/spot_v4_research_signal_feed_v2.py"
cat >"$PUB/source.env.tmp" <<EOF
BS_FROZEN_DIR=$FROZEN_DIR
RESEARCH_FORWARD_CUTOVER_AT=$CUTOVER
PUBLISHER_GIT_SHA=$EXPECTED_SHA
EOF
chmod 0644 "$PUB/source.env.tmp"
mv -f "$PUB/source.env.tmp" "$PUB/source.env"

install -m 0644 "$SERVICE_SRC" /etc/systemd/system/spot-v4-research-feed-v2.service
install -m 0644 "$TIMER_SRC" /etc/systemd/system/spot-v4-research-feed-v2.timer
systemctl daemon-reload
systemctl start spot-v4-research-feed-v2.service

python3 - "$CONTRACTS/spot_v4_research_signal_feed_v2.json" "$EXPECTED_SHA" "$CUTOVER" <<'PY'
import json, sys
from pathlib import Path
feed_path, expected_sha, cutover = sys.argv[1:]
d = json.loads(Path(feed_path).read_text())
assert d["model"] == "SPOT_V4_RESEARCH_SIGNAL_FEED_V2"
assert d["schema_version"] == "2.0.0"
assert d["adapter_version"] == "SPOT_V4_RESEARCH_SIGNAL_ADAPTER_V2"
assert d["producer_git_sha"] == expected_sha
assert d["cutover_at"] == cutover
assert d["signal_plane"] == "RESEARCH"
assert d["execution_mode_eligibility"] == ["SIMULATE"]
assert d["execution_effect"] == "NONE"
assert d["canonical_execution_eligible"] is False
forbidden = {"outcome","terminal_reason","highest_tp_hit","first_unreached_tp","mfe_pct","mae_pct","future_candles","settlement","last_checked_at","terminal_at"}
def walk(v):
    if isinstance(v, dict):
        for k, child in v.items():
            assert k not in forbidden, k
            walk(child)
    elif isinstance(v, list):
        for child in v: walk(child)
walk(d)
ids=[r["source_signal_id"] for r in d["rows"]]
assert len(ids)==len(set(ids))
assert "V4R1-dec3d2e2aa0f08b158" in ids
print(f"SOURCE_SIGNAL_COUNT={len(ids)}")
print(f"SAHARA_EXACTLY_ONCE={ids.count('V4R1-dec3d2e2aa0f08b158') == 1}")
PY

systemctl enable --now spot-v4-research-feed-v2.timer >/dev/null

PUBLISHER_SHA256="$(sha256sum "$PUB/spot_v4_research_signal_feed_v2.py" | awk '{print $1}')"
FEED_SHA256="$(sha256sum "$CONTRACTS/spot_v4_research_signal_feed_v2.json" | awk '{print $1}')"
TIMER_ACTIVE="$(systemctl is-active spot-v4-research-feed-v2.timer)"

cat >"$RECEIPT" <<EOF
SPOT_V4_RESEARCH_FEED_V2_DEPLOY
DEPLOYED_AT=$STAMP
DEPLOY_GIT_SHA=$EXPECTED_SHA
PUBLISHER_SHA256=$PUBLISHER_SHA256
FROZEN_DIR=$FROZEN_DIR
CUTOVER_AT=$CUTOVER
CONTRACT_PATH=$CONTRACTS/spot_v4_research_signal_feed_v2.json
FEED_SHA256=$FEED_SHA256
TIMER_ACTIVE=$TIMER_ACTIVE
SIGNAL_PLANE=RESEARCH
EXECUTION_MODE=SIMULATE
EXECUTION_EFFECT=NONE
CANONICAL_EXECUTION_ELIGIBLE=false
CONSUMER_TRAVERSE_ACL=bottrade-execute:--x:/mnt/spot
STRATEGY_CHANGE=NO
READY_MUTATION=NO
CANONICAL_READY_MUTATION=NO
BINANCE_API_CALL=NO
ORDER_ACTIVATION=NO
LIVE_ORDER_CHANGE=NO
FUTURES_CHANGE=NO
EOF
chmod 0644 "$RECEIPT"

printf '%s\n' \
  "FINAL_STATUS=DEPLOYED" \
  "DEPLOY_GIT_SHA=$EXPECTED_SHA" \
  "CONTRACT_PATH=$CONTRACTS/spot_v4_research_signal_feed_v2.json" \
  "TIMER_ACTIVE=$TIMER_ACTIVE" \
  "RECEIPT=$RECEIPT" \
  "EXECUTION_EFFECT=NONE" \
  "LIVE_ORDER_CHANGE=NO" \
  "FUTURES_CHANGE=NO"
