#!/usr/bin/env bash
# P4/P1 combined existing Web: trusted root-only RELEASE STAGE, NO CUTOVER.
set -Eeuo pipefail
umask 077
BASE=/home/coin_screener_v4_0_0_rc1_1/presentation
OLD=432eacbc822874536bd362760de2504bab81b926
NEW=3d9b57a30be1c9c86ed4fea2ca84902da738ba4d
SRC=/mnt/spot/ext/tmp/spot-p1-home-compact-trio-20261010/source/spot_v4_web
PY="$BASE/trusted-web-venvs/193178f394036911d61d45efb8ad2b256afa468c/bin/python"
RELEASE="$BASE/releases/$NEW"
SCRATCH=""
die(){ printf 'BLOCKED_P4_ROOT_STAGE=%s\n' "$*" >&2;exit 1; }
[[ "$EUID" -eq 0 ]] || die "ROOT_REQUIRED"
[[ "${1:-}" == "--stage" ]] || die "EXPLICIT_STAGE_ARGUMENT_REQUIRED"
[[ "$(readlink -f "$BASE/current")" == "$BASE/releases/$OLD" ]] || die "UNEXPECTED_PRODUCTION_RELEASE"
[[ ! -e "$RELEASE" && ! -L "$RELEASE" ]] || die "TARGET_ALREADY_EXISTS"
[[ -d "$BASE/releases/$OLD/spot_v4_web" && -x "$PY" ]] || die "PINNED_BASE_OR_PYTHON_MISSING"
[[ "$(stat -c %u "$BASE/releases/$OLD")" == 0 ]] || die "ACTIVE_BASE_NOT_ROOT_OWNED"
[[ "$(stat -c %u "$BASE/releases/$OLD/spot_v4_web/app.py")" == 0 ]] || die "ACTIVE_APP_NOT_ROOT_OWNED"
ACL_REPORT="$(getfacl -R -c "$BASE/releases/$OLD" 2>/dev/null)" || die "ACTIVE_BASE_ACL_READ_FAILED"
if grep -Eq '^user:sentinelx:' <<<"$ACL_REPORT"; then
  die "ACTIVE_BASE_HAS_SENTINELX_ACL"
fi

[[ -f "$SRC/static/index.html" ]] || die "SOURCE_ASSETS_MISSING"
[[ "$(systemctl show fresh-rotation-web.service -p ActiveState --value)" == active ]] || die "PRODUCTION_SERVICE_INACTIVE"
[[ ! -e /etc/systemd/system/fresh-rotation-web.service.d/99-p4-web-ui-release.conf ]] || die "UNEXPECTED_CUTOVER_DROPIN"
# Fixed source SHA list derived from the exact reviewed Git code commit, not
# the later docs-only head. No git execution as root in nonroot-owned worktree.
EXPECTED='{"static/app.css":"3cc3859569ceb99f03e7de24e6269624d674ebf1ef9e3c87484bdad95fcde1ec","static/app.js":"68b07d1eea15e9770cb6cacbe21526c8eb0d8fbec77cacff098e544997fa9e3e","static/candidate-workspace.css":"1d858dee11e77fe3f3117a122147e994d70cae8ec24fbf491fc4f7a76e069dfa","static/candidate-workspace.js":"1f5796d9a19d508c82e23e404becd6be6e91e7e773afda44e6d1851dc3dcd2b2","static/candidate.html":"272249c1b27f5f67fa79fc4d24b4a85869b32805fa4e0c0de59005b66b39100e","static/index.html":"b74f725887249302c310f3d8c6943f6449a2cd9fa72a4ee32feb8c63adcec7c7"}'
export BASE OLD NEW SRC RELEASE EXPECTED
/usr/bin/python3 - <<'PY'
import os,hashlib,pathlib,json,sys
base=pathlib.Path(os.environ['BASE'])/'releases'/os.environ['OLD']/'spot_v4_web'
src=pathlib.Path(os.environ['SRC'])
expected=json.loads(os.environ['EXPECTED'])
def closure(root):
 return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest()
         for p in root.rglob('*') if p.is_file()}
a,b=closure(base),closure(src)
assert len(a)==len(b)==53 and set(a)==set(b), 'WEB_CLOSURE_NOT_53_SAME_PATHS'
assert {p for p in a if a[p]!=b[p]}==set(expected),'UNREVIEWED_SOURCE_DELTA'
assert all(b[p]==sha for p,sha in expected.items()),'SOURCE_SHA_MISMATCH'
print('PASS_GIT_PINNED_SIX_ASSETS_53_CLOSURE_NO_BACKEND_CHANGE')
PY
SCRATCH="$(mktemp -d "$BASE/releases/.p4-web-s3-root-stage.XXXXXXXX")"
trap 'if [[ -n "$SCRATCH" && -d "$SCRATCH" ]]; then echo "NOTE_TEMP_STAGE_RETAINED=$SCRATCH" >&2;fi' EXIT
cp -a "$BASE/releases/$OLD/." "$SCRATCH/"
for name in static/app.css static/app.js static/candidate-workspace.css static/candidate-workspace.js static/candidate.html static/index.html;do
  install -o root -g root -m 0644 "$SRC/$name" "$SCRATCH/spot_v4_web/$name"
done
rm -f "$SCRATCH/R03_REVISED_SOURCE_RECEIPT.json"
chown -R root:root "$SCRATCH"
chmod -R u+rwX,go+rX,go-w "$SCRATCH"
/usr/bin/python3 - "$SCRATCH" <<'PY'
import os,pathlib,hashlib,json,sys
dst=pathlib.Path(sys.argv[1])
src=pathlib.Path(os.environ['SRC'])
expected=json.loads(os.environ['EXPECTED'])
a={str(p.relative_to(dst/'spot_v4_web')):hashlib.sha256(p.read_bytes()).hexdigest()
   for p in (dst/'spot_v4_web').rglob('*') if p.is_file()}
b={str(p.relative_to(src)):hashlib.sha256(p.read_bytes()).hexdigest()
   for p in src.rglob('*') if p.is_file()}
assert len(a)==len(b)==53 and a==b, 'NEW_RELEASE_CLOSURE_HASH_PARITY_FAILURE'
assert all(a[n]==sha for n,sha in expected.items())
for d in (dst,*dst.rglob('*')):
 if d.is_symlink():raise SystemExit('RELEASE_SYMLINK_FORBIDDEN:'+str(d))
 st=d.stat()
 if st.st_uid!=0 or st.st_gid!=0 or st.st_mode & 0o022:
  raise SystemExit('RELEASE_ROOT_TRUST_INVALID:'+str(d))
print('PASS_NEW_ROOT_RELEASE_53_FILES_EXACT_SHA_BYTE_PARITY')
(dst/'P4_S3_ROOT_STAGE_RECEIPT.json').write_text(json.dumps({
 'final_status':'PASS_P4_S3_ROOT_STAGED_NO_CUTOVER',
 'source_git_sha':os.environ['NEW'],
 'baseline_rollback_sha':os.environ['OLD'],
 'web_files':53,'changed_files':sorted(expected),
 'code_hashes':expected,'trusted_python':'193178f394036911d61d45efb8ad2b256afa468c',
 'production_cutover':False},indent=2)+'\n')
(dst/'P4_S3_ROOT_STAGE_RECEIPT.json').chmod(0o644)
PY
echo "PASS_STAGED_WEB_PYTHON_IMPORT"
/usr/bin/env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$SCRATCH" "$PY" -B - <<'PY'
from spot_v4_web.app import app
assert app is not None
print('PASS_WEB_IMPORT_TRUSTED_INTERPRETER')
PY
"$PY" -m pip check
[[ "$(readlink -f "$BASE/current")" == "$BASE/releases/$OLD" ]] || die "PRODUCTION_CHANGED_DURING_STAGING"
mv -T "$SCRATCH" "$RELEASE"
SCRATCH=""
echo 'FINAL_STATUS=PASS_P4_S3_ROOT_STAGED_NO_CUTOVER'
echo "SOURCE_GIT_SHA=$NEW"
echo "RELEASE=$RELEASE"
echo "PRODUCTION_STILL=$BASE/releases/$OLD"
echo "TRUSTED_PYTHON=$PY"
echo 'DEPLOYMENT=NO'
