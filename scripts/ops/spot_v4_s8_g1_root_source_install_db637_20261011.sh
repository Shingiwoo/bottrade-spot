#!/usr/bin/env bash
# ROOT-OPERATOR-PASTE-ONLY. Do not execute UID994-writable script as root.
# Installs ONLY merged exact Git source. NEVER changes production services or ACL.
set -Eeuo pipefail
umask 077
SHA=db63782bb5658ef19440df016475489493fd12c3
TREE=11908d25028884a3f06e904004f54435e2f275a6
ARCHIVE_SHA=49fc1344495e562e03483d78e57a85a601e9cfafaeb65c9feb76fa8273e15277
COUNT=2703
BASE=/opt/bottrade-spot/releases
DEST=$BASE/$SHA
test "$(id -u)" = 0
ACTION=$(printenv S8_SOURCE_ACTION 2>/dev/null || printf install)
if [ "$ACTION" = rollback ]; then
    if [ ! -e "$DEST" ]; then echo "SOURCE_ROLLBACK_ALREADY_ABSENT"; exit 0; fi
  test ! -e "$DEST/venv" || { echo "SOURCE_ROLLBACK_BLOCKED_VENV_EXISTS"; exit 48; }
    [ ! -L "$DEST" ] && [ "$(stat -c %u "$DEST")" = 0 ] || exit 41
    grep -qx "SHA=$SHA" "$DEST/source_provenance.txt"
    ( cd "$DEST" && sha256sum -c app_files.sha256 >/dev/null )
    for unit in spot-v4-unified-bs-v1.service spot-v4-canonical-signal-dev-paper-v1.service; do
        if systemctl show "$unit" -p ExecStart -p WorkingDirectory -p EnvironmentFiles -p Environment --no-pager | grep -Fq "$DEST"; then
            echo "ROLLBACK_BLOCKED_SERVICE_REFERENCES_SOURCE=$unit"; exit 42
        fi
    done
    # This is only an inert source-stage rollback; reject if any process runs in it.
    for cwd in /proc/[0-9]*/cwd; do
        target=$(readlink "$cwd" 2>/dev/null || true)
        case "$target" in "$DEST"|"$DEST"/*) echo "ROLLBACK_BLOCKED_RUNNING_PROCESS"; exit 43;; esac
    done
    quarantine=$BASE/.quarantine-$SHA-$(date -u +%Y%m%dT%H%M%SZ)
    test ! -e "$quarantine"
    mv -T "$DEST" "$quarantine"
    echo "SOURCE_ONLY_ROLLBACK_QUARANTINED=$quarantine"
    echo "SERVICES_CHANGED=NO"
    exit 0
fi
[ "$ACTION" = install ] || { echo "UNKNOWN_ACTION"; exit 44; }
for p in /opt /opt/bottrade-spot "$BASE"; do
    if [ -e "$p" ]; then
        [ ! -L "$p" ] || { echo "FAIL_SYMLINK_PARENT $p"; exit 15; }
        [ "$(stat -c '%u' "$p")" = 0 ] || { echo "FAIL_NONROOT_OWNER $p"; exit 16; }
        [ -z "$(find "$p" -maxdepth 0 -perm /022 -print)" ] || { echo "FAIL_WRITABLE_PARENT $p"; exit 17; }
    fi
done
install -d -o root -g root -m 0755 /opt/bottrade-spot "$BASE"
if [ -e "$DEST" ]; then
    [ ! -L "$DEST" ] && [ "$(stat -c %u "$DEST")" = 0 ] || exit 19
    grep -qx "SHA=$SHA" "$DEST/source_provenance.txt"
    grep -qx "TREE=$TREE" "$DEST/source_provenance.txt"
    grep -qx "ARCHIVE_SHA256=$ARCHIVE_SHA" "$DEST/source_provenance.txt"
    ( cd "$DEST" && sha256sum -c app_files.sha256 >/dev/null )
    echo "SOURCE_ALREADY_PRESENT_PARITY_PASS=$DEST"
    echo "RUNTIME_DEPLOYMENT=NO"
    exit 0
fi
WORK=$(mktemp -d /root/.spot-s8-verified-git-XXXXXXXX)
STAGE=$(mktemp -d "$BASE/.stage-$SHA-XXXXXXXX")
cleanup() {
    if [ -n "$WORK" ]; then rm -rf -- "$WORK"; fi
    if [ -n "$STAGE" ]; then rm -rf -- "$STAGE"; fi
}
trap cleanup EXIT
GIT_TERMINAL_PROMPT=0 GIT_CONFIG_NOSYSTEM=1 git clone -q --no-checkout https://github.com/Shingiwoo/bottrade-spot.git "$WORK/repo"
REPO=$WORK/repo
test "$(git -C "$REPO" remote get-url origin)" = https://github.com/Shingiwoo/bottrade-spot.git
git -C "$REPO" cat-file -e "$SHA^{commit}"
git -C "$REPO" merge-base --is-ancestor "$SHA" origin/main
test "$(git -C "$REPO" rev-parse "$SHA^{tree}")" = "$TREE"
test "$(git -C "$REPO" ls-tree -r "$SHA" | wc -l)" = "$COUNT"
test -z "$(git -C "$REPO" ls-tree -r "$SHA" | awk '$1!="100644" && $1!="100755" { print; exit }')"
git -C "$REPO" archive --format=tar --prefix=app/ "$SHA" > "$WORK/source.tar"
echo "$ARCHIVE_SHA  $WORK/source.tar" | sha256sum -c --status
tar --no-same-owner --no-same-permissions -xf "$WORK/source.tar" -C "$STAGE"
test "$(find "$STAGE/app" -type f | wc -l)" = "$COUNT"
test -z "$(find "$STAGE/app" ! -type d ! -type f -print -quit)"
chown -R root:root "$STAGE"
chmod -R u+rwX,go+rX,go-w "$STAGE/app"
find "$STAGE/app" -type d -exec chmod 0755 {} +
test -z "$(find "$STAGE/app" -perm /022 -print -quit)"
( cd "$STAGE" && find app -type f -print0 | sort -z | xargs -0 sha256sum > app_files.sha256 )
( cd "$STAGE" && sha256sum -c app_files.sha256 >/dev/null )
printf 'SHA=%s\nTREE=%s\nARCHIVE_SHA256=%s\nBLOBS=%s\nSOURCE_ONLY=YES\nACTIVATED=NO\n' \
    "$SHA" "$TREE" "$ARCHIVE_SHA" "$COUNT" > "$STAGE/source_provenance.txt"
chmod 0644 "$STAGE/source_provenance.txt" "$STAGE/app_files.sha256"
chmod 0755 "$STAGE"
test ! -e "$DEST"
mv -T "$STAGE" "$DEST"
STAGE=
echo "ROOT_SOURCE_INSTALL_PASS=$DEST"
echo "SOURCE_SHA=$SHA"
echo "PYTHON_DEPENDENCY_TRUST=NOT_ATTESTED"
echo "SYSTEMD_PAPER_LIVE_ENV=NOT_ATTESTED"
echo "UID980_STATE_ACL_HANDOFF=NOT_DONE"
echo "CUTOVER=NO"
echo "ROLLBACK=Only quarantine exact inactive release after checking all unit refs"
