#!/usr/bin/env bash
set -Eeuo pipefail

EXPECTED_SHA="${1:-}"
[[ -n "$EXPECTED_SHA" ]] || { echo "USAGE=$0 <exact-merged-git-sha>" >&2; exit 64; }
[[ "$(id -u)" -eq 0 ]] || { echo "DEPLOY_FATAL=ROOT_REQUIRED" >&2; exit 77; }

ROOT="$(git rev-parse --show-toplevel)"
HEAD="$(git -C "$ROOT" rev-parse HEAD)"
[[ "$HEAD" == "$EXPECTED_SHA" ]] || { echo "DEPLOY_FATAL=EXACT_SHA_MISMATCH HEAD=$HEAD EXPECTED=$EXPECTED_SHA" >&2; exit 2; }

PUBLISHER_SRC="$ROOT/scripts/spot_v4_research_settlement_feed_v1.py"
SERVICE_SRC="$ROOT/ops/systemd/spot-v4-research-settlement-feed-v1.service"
TIMER_SRC="$ROOT/ops/systemd/spot-v4-research-settlement-feed-v1.timer"
[[ -f "$PUBLISHER_SRC" && -f "$SERVICE_SRC" && -f "$TIMER_SRC" ]] || { echo "DEPLOY_FATAL=SOURCE_FILE_MISSING" >&2; exit 2; }

FROZEN_DIR="/home/coin_screener_v4_0_0_rc1_1/paper/frozen"
SETTLEMENTS_DIR="/home/coin_screener_v4_0_0_rc1_1/paper/settlements"
[[ -d "$FROZEN_DIR" ]] || { echo "DEPLOY_FATAL=FROZEN_DIR_MISSING:$FROZEN_DIR" >&2; exit 2; }
[[ -d "$SETTLEMENTS_DIR" ]] || { echo "DEPLOY_FATAL=SETTLEMENTS_DIR_MISSING:$SETTLEMENTS_DIR" >&2; exit 2; }

CUTOVER="2026-09-09T05:52:09.803520Z"
BASE="/mnt/spot/research"
PUB="$BASE/publisher"
CONTRACTS="$BASE/contracts"
DEPLOYS="$BASE/deployments"
PREENTRY="$CONTRACTS/spot_v4_research_signal_feed_v2.json"
OUTPUT="$CONTRACTS/spot_v4_research_settlement_feed_v1.json"
SUMMARY="$CONTRACTS/spot_v4_research_settlement_feed_v1.summary.json"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
RECEIPT="$DEPLOYS/research-settlement-feed-v1-${STAMP}.receipt.txt"

[[ -f "$PREENTRY" ]] || { echo "DEPLOY_FATAL=PREENTRY_V2_MISSING:$PREENTRY" >&2; exit 2; }
PREENTRY_SHA_BEFORE="$(sha256sum "$PREENTRY" | awk '{print $1}')"

mkdir -p "$PUB" "$CONTRACTS" "$DEPLOYS"
chmod 0755 "$BASE" "$CONTRACTS" "$DEPLOYS"
if id bottrade-execute >/dev/null 2>&1; then
  setfacl -m u:bottrade-execute:--x /mnt/spot
fi

install -m 0644 "$PUBLISHER_SRC" "$PUB/spot_v4_research_settlement_feed_v1.py"
cat >"$PUB/settlement.env.tmp" <<EOF
BS_FROZEN_DIR=$FROZEN_DIR
BS_SETTLEMENTS_DIR=$SETTLEMENTS_DIR
RESEARCH_FORWARD_CUTOVER_AT=$CUTOVER
PUBLISHER_GIT_SHA=$EXPECTED_SHA
EOF
chmod 0644 "$PUB/settlement.env.tmp"
mv -f "$PUB/settlement.env.tmp" "$PUB/settlement.env"

install -m 0644 "$SERVICE_SRC" /etc/systemd/system/spot-v4-research-settlement-feed-v1.service
install -m 0644 "$TIMER_SRC" /etc/systemd/system/spot-v4-research-settlement-feed-v1.timer
systemctl daemon-reload
systemctl start spot-v4-research-settlement-feed-v1.service

python3 - "$OUTPUT" "$EXPECTED_SHA" "$CUTOVER" <<'PY'
import json, sys
from pathlib import Path
feed_path, expected_sha, cutover = sys.argv[1:]
d = json.loads(Path(feed_path).read_text())
assert d["model"] == "SPOT_V4_RESEARCH_SETTLEMENT_FEED_V1"
assert d["schema_version"] == "1.0.0"
assert d["adapter_version"] == "SPOT_V4_RESEARCH_SETTLEMENT_ADAPTER_V1"
assert d["source_signal_feed_model"] == "SPOT_V4_RESEARCH_SIGNAL_FEED_V2"
assert d["producer_git_sha"] == expected_sha
assert d["cutover_at"] == cutover
assert d["execution_effect"] == "NONE"
assert d["canonical_execution_eligible"] is False
ids = [r["source_signal_id"] for r in d["rows"]]
assert len(ids) == len(set(ids))
for row in d["rows"]:
    assert row["settlement_status"] == "FINALIZED"
    assert row["canonical_outcome"] in {"TP1_FIRST", "STOP_FIRST"}
    assert row["outcome_class"] in {"TP1_PLUS", "STOP_BEFORE_TP1"}
    assert row["execution_effect"] == "NONE"
    assert row["canonical_execution_eligible"] is False
sahara = [r for r in d["rows"] if r["source_signal_id"] == "V4R1-dec3d2e2aa0f08b158"]
assert len(sahara) == 1
assert sahara[0]["canonical_outcome"] == "STOP_FIRST"
assert sahara[0]["outcome_class"] == "STOP_BEFORE_TP1"
assert sahara[0]["direct_sl"] is True
assert sahara[0]["reference_r"] == -1.0
print(f"SETTLED_SIGNAL_COUNT={len(ids)}")
print("SAHARA_SETTLEMENT_EXACTLY_ONCE=YES")
print("SAHARA_OUTCOME=STOP_BEFORE_TP1")
PY

PREENTRY_SHA_AFTER="$(sha256sum "$PREENTRY" | awk '{print $1}')"
[[ "$PREENTRY_SHA_AFTER" == "$PREENTRY_SHA_BEFORE" ]] || { echo "DEPLOY_FATAL=PREENTRY_V2_MUTATED" >&2; exit 3; }

systemctl enable --now spot-v4-research-settlement-feed-v1.timer >/dev/null
PUBLISHER_SHA256="$(sha256sum "$PUB/spot_v4_research_settlement_feed_v1.py" | awk '{print $1}')"
FEED_SHA256="$(sha256sum "$OUTPUT" | awk '{print $1}')"
TIMER_ACTIVE="$(systemctl is-active spot-v4-research-settlement-feed-v1.timer)"

cat >"$RECEIPT" <<EOF
SPOT_V4_RESEARCH_SETTLEMENT_FEED_V1_DEPLOY
DEPLOYED_AT=$STAMP
DEPLOY_GIT_SHA=$EXPECTED_SHA
PUBLISHER_SHA256=$PUBLISHER_SHA256
FROZEN_DIR=$FROZEN_DIR
SETTLEMENTS_DIR=$SETTLEMENTS_DIR
CUTOVER_AT=$CUTOVER
CONTRACT_PATH=$OUTPUT
FEED_SHA256=$FEED_SHA256
PREENTRY_V2_SHA256_BEFORE=$PREENTRY_SHA_BEFORE
PREENTRY_V2_SHA256_AFTER=$PREENTRY_SHA_AFTER
PREENTRY_V2_MUTATED=NO
TIMER_ACTIVE=$TIMER_ACTIVE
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
  "CONTRACT_PATH=$OUTPUT" \
  "TIMER_ACTIVE=$TIMER_ACTIVE" \
  "PREENTRY_V2_MUTATED=NO" \
  "RECEIPT=$RECEIPT" \
  "EXECUTION_EFFECT=NONE" \
  "LIVE_ORDER_CHANGE=NO" \
  "FUTURES_CHANGE=NO"
