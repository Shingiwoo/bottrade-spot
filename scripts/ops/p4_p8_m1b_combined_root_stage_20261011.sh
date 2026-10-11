#!/usr/bin/env bash
# P4/P8 M1B Current Review + Sonar Modal Polish: ROOT STAGE ONLY.
set -Eeuo pipefail
umask 077
BASE=/home/coin_screener_v4_0_0_rc1_1/presentation
OLD=d664c3428b4a3a5be096d33f5d6ea4ae2ae645be
NEW=cee42cc16e7e41e54b0a9df23cf5c53f38c09354
SRC=/mnt/spot/ext/tmp/spot-p1-home-compact-trio-20261010/source/spot_v4_web
PY="$BASE/trusted-web-venvs/193178f394036911d61d45efb8ad2b256afa468c/bin/python"
RELEASE="$BASE/releases/$NEW"
SCRATCH=""
die(){ printf 'BLOCKED_P4_ROOT_STAGE=%s\n' "$*" >&2;exit 1; }
[[ "$EUID" -eq 0 ]] || die "ROOT_REQUIRED"
[[ "${1:-}" == "--stage-only" ]] || die "EXPLICIT_STAGE_ARGUMENT_REQUIRED"
exec 9>/run/lock/spot-v4-macro-p1-deploy.lock
flock -n 9 || die "MACRO_P1_DEPLOY_BUSY"
exec 8>/run/lock/spot-v4-macro-health-ui-v1.lock
flock -n 8 || die "MACRO_HEALTH_DEPLOY_BUSY"
exec 7>/run/lock/spot-v4-p4-web-stage.lock
flock -n 7 || die "P4_STAGE_BUSY"
[[ "$(readlink -f "$BASE/current")" == "$BASE/releases/$OLD" ]] || die "UNEXPECTED_PRODUCTION_RELEASE"
[[ ! -e "$RELEASE" && ! -L "$RELEASE" ]] || die "TARGET_ALREADY_EXISTS"
[[ -d "$BASE/releases/$OLD/spot_v4_web" && -x "$PY" ]] || die "PINNED_BASE_OR_PYTHON_MISSING"
[[ "$(stat -c %u "$BASE/releases/$OLD")" == 0 ]] || die "ACTIVE_BASE_NOT_ROOT_OWNED"
[[ "$(stat -c %u "$BASE/releases/$OLD/spot_v4_web/app.py")" == 0 ]] || die "ACTIVE_APP_NOT_ROOT_OWNED"
ACL_REPORT="$(getfacl -R -c "$BASE/releases/$OLD" 2>/dev/null)" || die "ACTIVE_BASE_ACL_READ_FAILED"
if grep -Eq '^(default:|user:sentinelx:|group:sentinelx:)' <<<"$ACL_REPORT"; then
  die "ACTIVE_BASE_HAS_SENTINELX_ACL"
fi

[[ -f "$SRC/static/index.html" ]] || die "SOURCE_ASSETS_MISSING"
HEALTH="$(curl --noproxy '*' -fsS --max-time 20 http://127.0.0.1:8877/health)" || die "PRODUCTION_HEALTH_UNAVAILABLE"
[[ "$HEALTH" == *'"status":"FRESH"'* && "$HEALTH" == *'"decision_authority":"NONE"'* ]] || die "HEALTH_OR_AUTHORITY_MISMATCH"
PID0="$(systemctl show fresh-rotation-web.service -p MainPID --value)"
[[ "$PID0" =~ ^[1-9][0-9]*$ ]] || die "WEB_PID_INVALID"
[[ "$(systemctl show fresh-rotation-web.service -p ActiveState --value)" == active ]] || die "PRODUCTION_SERVICE_INACTIVE"
[[ ! -e /etc/systemd/system/fresh-rotation-web.service.d/99-p4-web-ui-release.conf ]] || die "UNEXPECTED_CUTOVER_DROPIN"
# Fixed source SHA list derived from the exact reviewed Git code commit, not
# the later docs-only head. No git execution as root in nonroot-owned worktree.
EXPECTED='{"static/app.css":"532f7e5ca88f21cc07b7bef74ba218d1c69ff728f091b349e9727253130b90a4","static/app.js":"80876656d54098ddf1b975c26f72f9f3c39aa2144d9803cd3eeffea9a774a3d0","static/candidate-workspace.css":"d4d5b1bced3715e42017979b660b04dd616386ce44b9d1056d6188b3f5b9fe00","static/candidate-workspace.js":"78822512305fe927a9257a6513150dbc5e1dc7a5be54518475d3c349912c1e84","static/candidate.html":"b8990ce134c617a18b2fbf7a263cec07825c8f448ec1385cdd6aac16a44203a9","static/index.html":"6c690673e227cab48ae8febacb9fa1eb8289211880946c7d8214f401c7053331"}'
export BASE OLD NEW SRC RELEASE EXPECTED
/usr/bin/python3 - <<'PY'
import os,hashlib,pathlib,json,sys
base=pathlib.Path(os.environ['BASE'])/'releases'/os.environ['OLD']/'spot_v4_web'
src=pathlib.Path(os.environ['SRC'])
expected=json.loads(os.environ['EXPECTED'])
def closure(root):
 return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest()
         for p in root.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
a,b=closure(base),closure(src)
assert len(a)==len(b)==53 and set(a)==set(b), 'WEB_CLOSURE_NOT_53_SAME_PATHS'
assert {p for p in a if a[p]!=b[p]}==set(expected),'UNREVIEWED_SOURCE_DELTA'
assert all(b[p]==sha for p,sha in expected.items()),'SOURCE_SHA_MISMATCH'
assert a['app.py']==b['app.py']=='2163e0c1e0a38649b05a72e3876ffc4b0c976878255375ec91eca3ecd88e9b3e','MACRO_P1_BACKEND_APP_MISMATCH'
pyc=base/'__pycache__/app.cpython-314.pyc'
assert hashlib.sha256(pyc.read_bytes()).hexdigest()=='92efefa8d9669aa8632972f3be71630f766b7b2ad9f2110a3e239c440cf142db'
assert [str(p.relative_to(base)) for p in base.rglob('*') if p.is_file() and '__pycache__' in p.parts]==['__pycache__/app.cpython-314.pyc']
print('PASS_P4_P8_M1B_SIX_PINNED_WEB_ASSETS_53_CLOSURE_BACKEND_UNCHANGED')
PY
SCRATCH="$(mktemp -d "$BASE/releases/.p4-p8-m1b-root-stage.XXXXXXXX")"
trap 'if [[ -n "$SCRATCH" && -d "$SCRATCH" ]]; then echo "NOTE_TEMP_STAGE_RETAINED=$SCRATCH" >&2;fi' EXIT
cp -a "$BASE/releases/$OLD/." "$SCRATCH/"
for name in static/app.css static/app.js static/candidate-workspace.css static/candidate-workspace.js static/candidate.html static/index.html;do
  install -o root -g root -m 0644 "$SRC/$name" "$SCRATCH/spot_v4_web/$name"
done
rm -f "$SCRATCH/R03_REVISED_SOURCE_RECEIPT.json" "$SCRATCH/P4_MACRO_P1_ROOT_STAGE_RECEIPT.json"  "$SCRATCH/P4_S4_ROOT_STAGE_RECEIPT.json" "$SCRATCH/P23_S5_ROOT_STAGE_RECEIPT.json" "$SCRATCH/P4_P8_S6_ROOT_STAGE_RECEIPT.json"
chown -R root:root "$SCRATCH"
setfacl -R -b "$SCRATCH"
setfacl -R -k "$SCRATCH"
chmod -R u+rwX,go+rX,go-w "$SCRATCH"
/usr/bin/python3 - "$SCRATCH" <<'PY'
import os,pathlib,hashlib,json,sys
dst=pathlib.Path(sys.argv[1])
src=pathlib.Path(os.environ['SRC'])
expected=json.loads(os.environ['EXPECTED'])
a={str(p.relative_to(dst/'spot_v4_web')):hashlib.sha256(p.read_bytes()).hexdigest()
   for p in (dst/'spot_v4_web').rglob('*') if p.is_file() and '__pycache__' not in p.parts}
b={str(p.relative_to(src)):hashlib.sha256(p.read_bytes()).hexdigest()
   for p in src.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
assert len(a)==len(b)==53 and a==b, 'NEW_RELEASE_CLOSURE_HASH_PARITY_FAILURE'
assert all(a[n]==sha for n,sha in expected.items())
assert a['app.py']=='2163e0c1e0a38649b05a72e3876ffc4b0c976878255375ec91eca3ecd88e9b3e'
pyc=dst/'spot_v4_web/__pycache__/app.cpython-314.pyc'
assert hashlib.sha256(pyc.read_bytes()).hexdigest()=='92efefa8d9669aa8632972f3be71630f766b7b2ad9f2110a3e239c440cf142db'
for d in (dst,*dst.rglob('*')):
 if d.is_symlink():raise SystemExit('RELEASE_SYMLINK_FORBIDDEN:'+str(d))
 st=d.stat()
 if st.st_uid!=0 or st.st_gid!=0 or st.st_mode & 0o022:
  raise SystemExit('RELEASE_ROOT_TRUST_INVALID:'+str(d))
print('PASS_NEW_ROOT_RELEASE_53_FILES_EXACT_SHA_BYTE_PARITY')
(dst/'P4_P8_M1B_ROOT_STAGE_RECEIPT.json').write_text(json.dumps({
 'final_status':'PASS_P4_P8_M1B_ROOT_STAGED_NO_CUTOVER',
 'source_git_sha':os.environ['NEW'],
 'baseline_rollback_sha':os.environ['OLD'],
 'web_source_files':53,'bytecode_sha256':'92efefa8d9669aa8632972f3be71630f766b7b2ad9f2110a3e239c440cf142db','changed_files':sorted(expected),
 'code_hashes':expected,'trusted_python':'193178f394036911d61d45efb8ad2b256afa468c',
 'production_cutover':False},indent=2)+'\n')
(dst/'P4_P8_M1B_ROOT_STAGE_RECEIPT.json').chmod(0o644)
PY
echo "PASS_STAGED_WEB_PYTHON_IMPORT"
/usr/bin/env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$SCRATCH" "$PY" -B - <<'PY'
from spot_v4_web.app import app
assert app is not None
print('PASS_WEB_IMPORT_TRUSTED_INTERPRETER')
PY
"$PY" -m pip check
ACL_STAGE="$(getfacl -R -c "$SCRATCH" 2>/dev/null)" || die "STAGED_ACL_READ_FAILED"
if grep -Eq '^(default:|user:sentinelx:|group:sentinelx:)' <<<"$ACL_STAGE"; then die "STAGED_ACL_UNTRUSTED"; fi
[[ "$(readlink -f "$BASE/current")" == "$BASE/releases/$OLD" ]] || die "PRODUCTION_CHANGED_DURING_STAGING"
[[ "$(systemctl show fresh-rotation-web.service -p MainPID --value)" == "$PID0" ]] || die "SERVICE_PID_CHANGED_DURING_STAGE"
mv -T "$SCRATCH" "$RELEASE"
SCRATCH=""
echo 'FINAL_STATUS=PASS_P4_P8_M1B_ROOT_STAGED_NO_CUTOVER'
echo "SOURCE_GIT_SHA=$NEW"
echo "RELEASE=$RELEASE"
echo "PRODUCTION_STILL=$BASE/releases/$OLD"
echo "TRUSTED_PYTHON=$PY"
echo 'DEPLOYMENT=NO'
echo "SERVICE_RESTART=NO"
