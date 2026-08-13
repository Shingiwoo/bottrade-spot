#!/usr/bin/env bash
set -euo pipefail

# Idempotent 5-minute installer for SPOT_V4_LIVE_REARM_SHADOW_V1.
# Storage policy: active state stays under the Spot runtime; temporary cron
# staging stays under /mnt/spot/ext/tmp; retained config backup stays under
# /mnt/spot/backup/config.  No /tmp or /root artifacts are created.

TARGET="${SPOT_V4_TARGET:-/home/coin_screener_v3_3_35_package}"
GIT_ROOT="${SPOT_V4_GIT_ROOT:-/home/bottrade-spot-sync}"
STATE_DIR="${SPOT_V4_LIVE_STATE_DIR:-$TARGET/research/spot_v4_live_rearm_shadow_v1}"
CUTOVER_FILE="$STATE_DIR/CUTOVER_AT"
BACKUP_DIR="/mnt/spot/backup/config"
STAGE_DIR="/mnt/spot/ext/tmp"
MARK_BEGIN="# BEGIN SPOT_V4_LIVE_REARM_SHADOW_V1"
MARK_END="# END SPOT_V4_LIVE_REARM_SHADOW_V1"
CRON_LINE="*/5 * * * * /usr/bin/bash $GIT_ROOT/scripts/run_spot_v4_live_rearm_shadow_v1.sh"

mkdir -p "$STATE_DIR" "$BACKUP_DIR" "$STAGE_DIR"

if [[ ! -s "$CUTOVER_FILE" ]]; then
  date -u +%Y-%m-%dT%H:%M:%SZ >"$CUTOVER_FILE"
  chmod 600 "$CUTOVER_FILE"
  echo "CUTOVER_CREATED=$(cat "$CUTOVER_FILE")"
else
  echo "CUTOVER_PRESERVED=$(cat "$CUTOVER_FILE")"
fi

stamp="$(date -u +%Y%m%dT%H%M%SZ)"
backup="$BACKUP_DIR/crontab_before_spot_v4_live_rearm_shadow_v1_${stamp}.txt"
current="$STAGE_DIR/crontab_spot_v4_live_current_$$.txt"
next="$STAGE_DIR/crontab_spot_v4_live_next_$$.txt"
trap 'rm -f "$current" "$next"' EXIT

crontab -l >"$current" 2>/dev/null || :
cp -f "$current" "$backup"
chmod 600 "$backup"

awk -v begin="$MARK_BEGIN" -v end="$MARK_END" '
  $0 == begin {skip=1; next}
  $0 == end {skip=0; next}
  !skip {print}
' "$current" >"$next"

{
  cat "$next"
  echo "$MARK_BEGIN"
  echo "$CRON_LINE"
  echo "$MARK_END"
} >"$current"

crontab "$current"

echo "SPOT_V4_LIVE_REARM_SHADOW_CRON_INSTALLED=TRUE"
echo "STATE_DIR=$STATE_DIR"
echo "CUTOVER_FILE=$CUTOVER_FILE"
echo "CRONTAB_BACKUP=$backup"
echo "CRON_LINE=$CRON_LINE"
echo "PRODUCTION_GATE_CHANGE=NO"
