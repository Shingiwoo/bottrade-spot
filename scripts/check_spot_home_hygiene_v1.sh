#!/usr/bin/env bash
set -euo pipefail

HOME_ROOT="${SPOT_HOME_ROOT:-/home}"
ACTIVE_RUNTIME="${SPOT_ACTIVE_RUNTIME:-/home/coin_screener_v3_3_35_package}"
GIT_WORKSPACE="${SPOT_GIT_WORKSPACE:-/home/bottrade-spot-sync}"

violations=0
matches=0

echo "SPOT_HOME_HYGIENE_V1"
echo "HOME_ROOT=$HOME_ROOT"
echo "ACTIVE_RUNTIME=$ACTIVE_RUNTIME"
echo "GIT_WORKSPACE=$GIT_WORKSPACE"

while IFS= read -r -d '' path; do
  matches=$((matches + 1))
  case "$path" in
    "$ACTIVE_RUNTIME"|"$GIT_WORKSPACE")
      echo "KEEP=$path"
      ;;
    *)
      echo "UNCLASSIFIED_OR_OBSOLETE=$path"
      violations=$((violations + 1))
      ;;
  esac
done < <(
  find "$HOME_ROOT" -mindepth 1 -maxdepth 1 \
    \( \
      -name 'coin_screener_v3_3_*' -o \
      -name 'coin_screener_v3335_*' -o \
      -name 'bottrade-spot*' -o \
      -name 'spot_hm_*' -o \
      -name 'spot_paper_*' -o \
      -name 'hm_telegram_*' -o \
      -name 'audit_ready_bottleneck*' \
    \) \
    -print0 2>/dev/null | sort -z
)

echo "SPOT_LIKE_TOP_LEVEL_COUNT=$matches"
echo "VIOLATION_COUNT=$violations"

if (( violations > 0 )); then
  echo "HOME_HYGIENE_STATUS=FAIL"
  exit 2
fi

echo "HOME_HYGIENE_STATUS=PASS"
