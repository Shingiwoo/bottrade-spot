#!/usr/bin/env bash
set -euo pipefail

ROOT="${SPOT_STORAGE_ROOT:-/mnt/spot}"
EXT="$ROOT/ext"
BACKUP="$ROOT/backup"

install -d -m 0750 "$ROOT"
install -d -m 0750 \
  "$EXT" \
  "$EXT/extract" \
  "$EXT/packages" \
  "$EXT/replay" \
  "$EXT/tmp"
install -d -m 0700 \
  "$BACKUP" \
  "$BACKUP/acceptance" \
  "$BACKUP/evidence" \
  "$BACKUP/release" \
  "$BACKUP/config" \
  "$BACKUP/legacy"

home_source="$(findmnt -n -o SOURCE -T /home 2>/dev/null || true)"
root_source="$(findmnt -n -o SOURCE -T / 2>/dev/null || true)"
mnt_source="$(findmnt -n -o SOURCE -T "$ROOT" 2>/dev/null || true)"
home_fstype="$(findmnt -n -o FSTYPE -T /home 2>/dev/null || true)"
mnt_fstype="$(findmnt -n -o FSTYPE -T "$ROOT" 2>/dev/null || true)"

same_fs="UNKNOWN"
if [[ -n "$home_source" && -n "$mnt_source" ]]; then
  if [[ "$home_source" == "$mnt_source" ]]; then
    same_fs="TRUE"
  else
    same_fs="FALSE"
  fi
fi

echo "SPOT_STORAGE_LAYOUT_V1"
echo "ROOT=$ROOT"
echo "EXT=$EXT"
echo "BACKUP=$BACKUP"
echo "ROOT_SOURCE=${root_source:-UNKNOWN}"
echo "HOME_SOURCE=${home_source:-UNKNOWN}"
echo "HOME_FSTYPE=${home_fstype:-UNKNOWN}"
echo "MNT_SOURCE=${mnt_source:-UNKNOWN}"
echo "MNT_FSTYPE=${mnt_fstype:-UNKNOWN}"
echo "HOME_AND_MNT_SAME_FILESYSTEM=$same_fs"

if [[ "$same_fs" == "TRUE" ]]; then
  echo "CAPACITY_NOTE=MOVING_HOME_TO_MNT_ORGANIZES_PATHS_BUT_DOES_NOT_FREE_ROOT_FILESYSTEM"
else
  echo "CAPACITY_NOTE=MNT_APPEARS_SEPARATE_OR_COULD_NOT_BE_CONFIRMED_AS_SAME"
fi

echo "LAYOUT_STATUS=PASS"
