#!/usr/bin/env bash
# Unprivileged pinned-Git runner, isolated from trading.
set -Eeuo pipefail
if [ "$#" -ne 1 ]; then echo "PINNED_SHA_REQUIRED" >&2; exit 64; fi
EXPECTED_SHA="$1"
WORKTREE="/home/sentinelx-bot-worktrees/spot-social-intel-radar-v1-20261013"
STATE_ROOT="/mnt/spot/ext/tmp/spot-social-source-radar-v1"
PY="/home/coin_screener_v4_0_0_rc1_1/.venv/bin/python"
if [ "$(id -un)" != "sentinelx" ]; then echo "SENTINELX_USER_REQUIRED"; exit 77; fi
if [ "$(git -C "$WORKTREE" rev-parse HEAD)" != "$EXPECTED_SHA" ];then echo "SOURCE_SHA_MISMATCH";exit 78;fi
if [ -n "$(git -C "$WORKTREE" status --porcelain -- screener_v33/spot_v4/public_social_source_radar_v1.py scripts/spot_v4_public_social_source_radar_v1.py)" ];then echo "SOURCE_WORKTREE_DIRTY";exit 79;fi
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$WORKTREE"
exec "$PY" "$WORKTREE/scripts/spot_v4_public_social_source_radar_v1.py" --state-root "$STATE_ROOT"
