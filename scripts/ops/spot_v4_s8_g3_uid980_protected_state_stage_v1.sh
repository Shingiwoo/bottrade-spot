#!/usr/bin/env bash
# SPOT V4 S8 G3: root-owned protected Micro state staging only.
# Never touches active legacy Micro state, timers, READY/PAPER/BE/LIVE.
set -Eeuo pipefail
umask 077
ACTION=${G3_ACTION:-preflight}
SHA=be283fa96341a3cee5fc2bfcd6877699e547f0b3
BASE=/opt/bottrade-spot
RELEASE="$BASE/releases/$SHA"
TARGET="$BASE/state/spot_v4_micro_sonar_observer_v1"
SOURCE=/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_micro_sonar_observer_v1
FAIL=0
die(){ printf 'G3_BLOCKED=%s\n' "$1" >&2; exit 40; }
check_root_ancestor() {
  local p
  for p in /opt "$BASE" "$BASE/releases" "$RELEASE" "$RELEASE/app" "$RELEASE/venv"; do
    test -d "$p" && test ! -L "$p" || die "TRUSTED_ANCESTOR_MISSING_OR_LINKED:$p"
    test "$(stat -c '%u' "$p")" -eq 0 || die "TRUSTED_ANCESTOR_NOT_ROOT:$p"
    test -z "$(find "$p" -maxdepth 0 -perm /022 -print -quit)" || die "TRUSTED_ANCESTOR_GROUP_OR_WORLD_WRITE:$p"
    if getfacl -cp "$p" | grep -Eq '^(default:|user:[^:]+:|group:[^:]+:)'; then
      die "TRUSTED_ANCESTOR_NAMED_ACL:$p"
    fi
  done
  return 0
}
check_common() {
  test "$(id -u spotv4micro)" = 980 || die WRONG_UID
  test "$(id -g spotv4micro)" = 974 || die WRONG_GID
  check_root_ancestor
  test -d "$SOURCE" && test ! -L "$SOURCE" || die LEGACY_MICRO_SOURCE_MISSING_OR_LINKED
  test -f "$SOURCE/state.json" && test -f "$SOURCE/latest.json" || die LEGACY_PACKET_MISSING
  test ! -L "$SOURCE/state.json" && test ! -L "$SOURCE/latest.json" || die LEGACY_PACKET_SYMLINK
  test "$(stat -c '%u' "$SOURCE/state.json")" -eq 0 || die LEGACY_STATE_NOT_ROOT
  test "$(stat -c '%u' "$SOURCE/latest.json")" -eq 0 || die LEGACY_LATEST_NOT_ROOT
  grep -qx "SHA=$SHA" "$RELEASE/source_provenance.txt" || die WRONG_RELEASE_SHA
  test -x "$RELEASE/venv/bin/python" || die G2_MISSING
  test ! -L "$RELEASE/venv/bin/python" || die G2_INTERPRETER_SYMLINK
  # The active legacy service still owns current Micro state and MUST continue.
  local unit
  for unit in spot-v4-unified-bs-v1.service spot-v4-canonical-signal-dev-paper-v1.service; do
    systemctl show "$unit" -p ExecStart --no-pager | grep -Fq /home/coin_screener_v4_0_0_rc1_1/.venv/bin/python || die "LEGACY_UNIT_CHANGED:$unit"
  done
  # This parent is replaceable by UID994; never grant G3 trust to this legacy path.
  if ! getfacl -cp /home/coin_screener_v4_0_0_rc1_1/research | grep -Eq '^user:sentinelx:.*w'; then
    die LEGACY_PARENT_ACL_CHANGED_RECHECK
  fi
}
if [ "$ACTION" = preflight ];then
  check_common
  printf 'G3_PREFLIGHT=PASS\nLEGACY_MICRO_STATE_ACTIVE_AND_UNMODIFIED=YES\n'
  if [ -e "$TARGET" ];then echo 'PROTECTED_STAGING_ALREADY_EXISTS=YES';else echo 'PROTECTED_STAGING_ALREADY_EXISTS=NO';fi
  echo 'G3_APPLY=NOT_EXECUTED S8_OPTIN=NO'
  exit 0
fi
test "$(id -u)" = 0 || die ROOT_REQUIRED
command -v setfacl >/dev/null && command -v runuser >/dev/null || die ACL_OR_RUNUSER_UNAVAILABLE
check_common
if [ "$ACTION" = stage ];then
  if [ -e "$TARGET" ] || [ -L "$TARGET" ];then
    echo 'G3_BLOCKED=EXISTING_TARGET_DO_NOT_OVERWRITE';exit 42
  fi
  mkdir -p "$BASE/state"
  chown 0:0 "$BASE/state"
  chmod 0755 "$BASE/state"
  getfacl -cp "$BASE/state" | grep -Eq '^(default:|user:[^:]+:|group:[^:]+:)' && die UNTRUSTED_NEW_PARENT
  tmp=$(mktemp -d "$BASE/state/.micro-stage-XXXXXXXX")
  new_tmp=1
  cleanup() {
    if [ "${new_tmp:-0}" = 1 ] && [ -d "${tmp:-/nonexistent}" ];then
      mv -T "$tmp" "$BASE/state/.micro-failed-$(date -u +%Y%m%dT%H%M%SZ)-$$" || true
    fi
  }
  trap cleanup EXIT
  # Bootstrap data is untrusted: copy it as UID980, NEVER read a potentially
  # swapped UID994-owned pathname with root privileges (TOCTOU / symlink risk).
  setfacl -m u:spotv4micro:rwx,d:u:spotv4micro:rwx "$tmp"
  for f in state.json latest.json;do
    timeout 10s runuser -u spotv4micro -- /usr/bin/cp --no-preserve=ownership,mode "$SOURCE/$f" "$tmp/$f" || die "UID980_DATA_COPY_FAILED:$f"
    test -f "$tmp/$f" && test ! -L "$tmp/$f" || die "INVALID_BOOTSTRAP_PACKET:$f"
    chmod 0600 "$tmp/$f"
    setfacl -m u:spotv4micro:rw- "$tmp/$f"
    timeout 10s runuser -u spotv4micro -- /usr/bin/cmp -s "$SOURCE/$f" "$tmp/$f" || die "CHANGING_SOURCE_PACKET:$f"
  done
  # A second pass catches a partial pair if the live source advanced.
  for f in state.json latest.json;do
    timeout 10s runuser -u spotv4micro -- /usr/bin/cmp -s "$SOURCE/$f" "$tmp/$f" || die "TORN_MICRO_SNAPSHOT:$f"
  done
  chown 0:0 "$tmp" "$tmp/state.json" "$tmp/latest.json"
  chmod 0700 "$tmp"
  setfacl -m u:spotv4micro:rwx,d:u:spotv4micro:rwx "$tmp"
  setfacl -m u:spotv4micro:rw- "$tmp/state.json" "$tmp/latest.json"
  # Effective DAC: prove CREATE+UNLINK as UID980, not only access(2)'s
  # test -w result. The first root attempt returned a false/unknown denial
  # even though the quarantined ACL granted UID980 rwx; actual operations
  # remain mandatory and must still fail closed on any denial.
  local_probe="$tmp/.g3_uid980_permission_probe_$"
  if ! runuser -u spotv4micro -- /usr/bin/touch "$local_probe";then
    getfacl -cp "$tmp" >&2
    die UID980_ACTUAL_DIR_CREATE_DENIED
  fi
  runuser -u spotv4micro -- /usr/bin/rm -f -- "$local_probe" || die UID980_DIR_UNLINK_DENIED
  # Timestamp update on existing root-owned file requires effective write
  # permission, but never alters the JSON bytes.
  if ! runuser -u spotv4micro -- /usr/bin/touch "$tmp/state.json";then
    getfacl -cp "$tmp/state.json" >&2
    die UID980_ACTUAL_FILE_WRITE_DENIED
  fi
  # Negative control must try a real create, not only read the ACL text.
  if runuser -u sentinelx -- /usr/bin/touch "$tmp/.g3_uid994_permission_probe_$";then
    die UID994_ACTUAL_DIR_CREATE_ALLOWED
  fi
  if runuser -u sentinelx -- /usr/bin/touch "$tmp/state.json";then
    die UID994_ACTUAL_FILE_WRITE_ALLOWED
  fi
  # Exclude a symlink/mutable-source escape; no code is executed.
  test -z "$(find "$tmp" -type l -print -quit)" || die STAGE_SYMLINK
  (cd "$tmp" && sha256sum state.json latest.json > source_snapshot.sha256)
  chmod 0600 "$tmp/source_snapshot.sha256"
  echo "SOURCE_SHA=$SHA" > "$tmp/g3_stage_provenance.txt"
  echo "STATUS=STAGING_ONLY_NOT_ACTIVE" >> "$tmp/g3_stage_provenance.txt"
  chmod 0600 "$tmp/g3_stage_provenance.txt"
  # Recheck legacy ownership and no cutover before atomic promotion of staging.
  check_common
  test ! -e "$TARGET" && test ! -L "$TARGET" || die TARGET_RACE
  mv -T "$tmp" "$TARGET"
  new_tmp=0
  echo "G3_PROTECTED_STATE_STAGE=$TARGET"
  echo "G3_UID980_WRITE=YES G3_UID994_WRITE=NO"
  echo "LEGACY_MICRO_STATE_UNCHANGED=YES"
  echo "S8_OPTIN=NO SYSTEMD_CHANGE=NO NATURAL_MICRO_FAST=NOT_PROVEN"
  exit 0
fi
if [ "$ACTION" = rollback ];then
  test -d "$TARGET" && test ! -L "$TARGET" || die TARGET_NOT_STAGE
  grep -qx "SOURCE_SHA=$SHA" "$TARGET/g3_stage_provenance.txt" || die STAGE_PROVENANCE_MISMATCH
  grep -qx 'STATUS=STAGING_ONLY_NOT_ACTIVE' "$TARGET/g3_stage_provenance.txt" || die STAGE_NOT_DORMANT
  (cd "$TARGET" && sha256sum -c source_snapshot.sha256 >/dev/null) || die STAGED_STATE_HAS_CHANGED
  for unit in spot-v4-unified-bs-v1.service spot-v4-canonical-signal-dev-paper-v1.service;do
    if systemctl show "$unit" -p ExecStart -p WorkingDirectory -p Environment --no-pager | grep -Fq "$TARGET";then die "UNIT_REFERENCES_STAGE:$unit";fi
  done
  dest="$BASE/state/.micro-quarantined-$(date -u +%Y%m%dT%H%M%SZ)-$$"
  mv -T "$TARGET" "$dest"
  echo "G3_STAGE_QUARANTINED=$dest"
  echo "LEGACY_MICRO_UNCHANGED=YES S8_OPTIN=NO"
  exit 0
fi
die "UNKNOWN_ACTION:$ACTION"
