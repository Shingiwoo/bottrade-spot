#!/usr/bin/env bash
# R03 revision staging ONLY. Does not activate or restart Web.
set -Eeuo pipefail
umask 022
ROOT=/home/coin_screener_v4_0_0_rc1_1/presentation
PREV=b6d970054fa7012ebe23d7b2bb9a1a2232fb5277
BASE=193178f394036911d61d45efb8ad2b256afa468c
NEW=795a8f571ffe66ce267432ee8cd6cab103c1815b
SOURCE=/mnt/spot/ext/tmp/spot-p8-web-r03-20261010/source
APP_SHA=7e0c8255fba0cb25aa7f12d354902ae15ffb92571536784d87e7e0431061aa62
APP_BLOB=131c07c749d3c48e9aef98b6f55ce7022bc08a09
DEST="$ROOT/releases/$NEW"
VENV="$ROOT/trusted-web-venvs/$BASE"
[[ "$EUID" -eq 0 ]] || { echo "BLOCKED_NOT_ROOT"; exit 10; }
[[ "$(readlink -f "$ROOT/current")" == "$ROOT/releases/$PREV" ]] || { echo "BLOCKED_BASELINE_MOVED"; exit 11; }
[[ ! -e "$DEST" ]] || { echo "BLOCKED_STAGE_EXISTS"; exit 12; }
[[ -d "$ROOT/releases/$BASE/spot_v4_web" && -x "$VENV/bin/python" ]] || { echo "BLOCKED_TRUSTED_BASE_MISSING"; exit 13; }
# Never run Git as root against the nonroot-writable QA worktree.
# Source commit identity was checked unprivileged; root pins the actual bytes.
echo "$APP_SHA  $SOURCE/spot_v4_web/app.py" | sha256sum -c -
/usr/bin/python3 - "$SOURCE/spot_v4_web/app.py" "$APP_BLOB" <<'PY'
import hashlib,pathlib,sys
content=pathlib.Path(sys.argv[1]).read_bytes()
git_blob=hashlib.sha1(b"blob "+str(len(content)).encode()+b"\0"+content).hexdigest()
assert git_blob == sys.argv[2], "BLOCKED_GIT_BLOB_SHA"
print("PASS_PINNED_GIT_BLOB_BYTES")
PY
TMP="$(mktemp -d "$ROOT/releases/.p8-web-r03-fix.XXXXXXXX")"
echo "TEMP_ROOT_STAGE=$TMP"
cp -a "$ROOT/releases/$BASE/." "$TMP/"
/usr/bin/python3 - "$SOURCE/spot_v4_web" "$TMP/spot_v4_web" "$ROOT/releases/$BASE/WEB_R03_PREP_RECEIPT.json" "$APP_SHA" <<'PY'
import hashlib,json,pathlib,sys
src,dest,receipt=map(pathlib.Path,sys.argv[1:4]); new_app_sha=sys.argv[4]
baseline=json.loads(receipt.read_text())['full_web_sha256']
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
f=lambda root:{str(p.relative_to(root)):h(p) for p in root.rglob("*") if p.is_file()}
source,destination=f(src),f(dest)
assert len(baseline)==53, 'BASELINE_COUNT_MISMATCH'
assert set(source)==set(destination)==set(baseline), 'WEB_FILE_CLOSURE_DIFF'
diff={p for p in source if source[p]!=baseline[p]}
assert diff=={'app.py'},f'UNEXPECTED_WEB_CHANGE={diff}'
assert source['app.py']==new_app_sha
assert all(destination[p]==baseline[p] for p in destination), 'OLD_ROOT_STAGE_PARITY_FAIL'
print('PASS_REVISION_SOURCE_53_FILES_EXACTLY_1_CHANGED')
PY
install -o root -g root -m 0644 "$SOURCE/spot_v4_web/app.py" "$TMP/spot_v4_web/app.py"
# Verify bytes AFTER privileged copy: reject source replacement races.
echo "$APP_SHA  $TMP/spot_v4_web/app.py" | sha256sum -c -
rm -f "$TMP/WEB_R03_PREP_RECEIPT.json" "$TMP/R03_STAGE_STATUS.txt"
cat >"$TMP/R03_REVISED_SOURCE_RECEIPT.json" <<'JSON'
{
  "model": "SPOT_P8_WEB_R03_REVISED_ROOT_STAGE",
  "source_git_sha": "795a8f571ffe66ce267432ee8cd6cab103c1815b",
  "web_base_git_sha": "193178f394036911d61d45efb8ad2b256afa468c",
  "app_sha256": "7e0c8255fba0cb25aa7f12d354902ae15ffb92571536784d87e7e0431061aa62",
  "app_git_blob": "131c07c749d3c48e9aef98b6f55ce7022bc08a09",
  "total_web_files": 53,
  "change_vs_previously_staged_web": ["spot_v4_web/app.py"],
  "venv_from_trusted_stage": "193178f394036911d61d45efb8ad2b256afa468c",
  "rollback_release": "b6d970054fa7012ebe23d7b2bb9a1a2232fb5277",
  "web_cutover": false,
  "service_restart": false
}
JSON
chown -R root:root "$TMP"
find "$TMP" -type d -exec chmod 0755 {} +
find "$TMP" -type f -exec chmod 0644 {} +
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$TMP" "$VENV/bin/python" -B - <<'PY'
from spot_v4_web import app as ui
assert ui._p4_reconciliation_current_membership({'candidate_reconciliation':{'rows':[{'symbol':'MAGICUSDT'}]}},'MAGICUSDT') is True
assert ui.app is not None
print('PASS_REVISED_ROOT_STAGE_WEB_IMPORT')
PY
test "$(readlink -f "$ROOT/current")" = "$ROOT/releases/$PREV"
mv -T "$TMP" "$DEST"
echo "FINAL_STATUS=PASS_R03_REVISED_ROOT_STAGE_NO_CUTOVER"
echo "SOURCE_GIT_SHA=$NEW"
echo "RELEASE=$DEST"
echo "TRUSTED_PYTHON=$VENV/bin/python"
echo "CURRENT_PRODUCTION=$ROOT/releases/$PREV"
echo "DEPLOYMENT=NO"
