#!/usr/bin/env bash
# Root-only hardening of ALREADY-ACTIVE dc44 Macro P1 Web release.
# No code changes, no symlink flip, no service restart, no backend modification.
set -Eeuo pipefail
umask 077
PRES=/home/coin_screener_v4_0_0_rc1_1/presentation
EXPECTED=dc44f6c469858cfd9b3bde4f53fbb198f5c7beae
R03=795a8f571ffe66ce267432ee8cd6cab103c1815b
TARGET="$PRES/releases/$EXPECTED"
BASELINE="$PRES/releases/$R03/spot_v4_web"
ACTIVE="$TARGET/spot_v4_web"
fail() { echo "BLOCKED_MACRO_P1_DC44_TRUST=$1" >&2; exit 1; }
[[ "$EUID" -eq 0 ]] || fail "ROOT_REQUIRED"
[[ "${1:-}" == "--harden-current-dc44" ]] || fail "EXPLICIT_MODE_REQUIRED"
[[ -d "$ACTIVE" && -d "$BASELINE" ]] || fail "PINNED_RELEASE_MISSING"
exec 9>/run/lock/spot-v4-macro-p1-deploy.lock
flock -n 9 || fail "MACRO_P1_DEPLOY_BUSY"
exec 8>/run/lock/spot-v4-macro-health-ui-v1.lock
flock -n 8 || fail "MACRO_HEALTH_DEPLOY_BUSY"
[[ "$(readlink -f "$PRES/current")" == "$TARGET" ]] || fail "PRODUCTION_TARGET_CHANGED"
[[ "$(systemctl show fresh-rotation-web.service -p ActiveState --value)" == active ]] || fail "WEB_SERVICE_NOT_ACTIVE"
[[ -z "$(systemctl show fresh-rotation-web.service -p User --value)" ]] || fail "UNEXPECTED_SERVICE_USER"
PID0="$(systemctl show fresh-rotation-web.service -p MainPID --value)"
[[ "$PID0" =~ ^[1-9][0-9]*$ ]] || fail "WEB_PID_INVALID"
[[ "$(stat -c %u "$BASELINE/app.py")" == 0 ]] || fail "TRUSTED_R03_BASELINE_NOT_ROOT_OWNED"
[[ "$(stat -c %u "$PRES/releases/$R03")" == 0 ]] || fail "TRUSTED_R03_RELEASE_NOT_ROOT_OWNED"
export BASELINE ACTIVE TARGET
/usr/bin/python3 - <<'PY'
import os,hashlib,pathlib
root=pathlib.Path(os.environ["ACTIVE"])
base=pathlib.Path(os.environ["BASELINE"])
target=pathlib.Path(os.environ["TARGET"])
expected={
"app.py":"2163e0c1e0a38649b05a72e3876ffc4b0c976878255375ec91eca3ecd88e9b3e",
"static/app.css":"293160d38fe95ca9236757f4106c7e34489f6cf2231f2a25471168d6b2fabef9",
"static/app.js":"3d823d83838b55f181b38a2ab41e52edb39bcd043f7d3fbb1167c36a314a20a9",
"static/index.html":"4f43c43100d9309827d7535579a380c3eac07ebf597f61a1fde585c4e4909d6e"
}
bytecode="92efefa8d9669aa8632972f3be71630f766b7b2ad9f2110a3e239c440cf142db"
def closure(parent):
    return {str(p.relative_to(parent)):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in parent.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
a,b=closure(base),closure(root)
assert len(a)==len(b)==53 and set(a)==set(b),"WEB_FILE_CLOSURE_MISMATCH"
assert {k for k in a if a[k]!=b[k]}==set(expected),"UNEXPECTED_WEB_CODE_DELTA"
assert all(b[k]==h for k,h in expected.items()),"WEB_SOURCE_SHA_PIN_MISMATCH"
extras=[p for p in root.rglob("*") if p.is_file() and "__pycache__" in p.parts]
assert len(extras)==1 and str(extras[0].relative_to(root))=="__pycache__/app.cpython-314.pyc","UNEXPECTED_BYTECODE_PATH"
assert hashlib.sha256(extras[0].read_bytes()).hexdigest()==bytecode,"BYTECODE_SHA_PIN_MISMATCH"
assert not any(p.is_symlink() for p in (target,*target.rglob("*"))),"RELEASE_SYMLINK_FORBIDDEN"
print("PASS_MACRO_P1_DC44_53_SOURCE_FILES_AND_PINNED_BYTECODE")
print("PASS_MACRO_P1_DC44_FOUR_SOURCE_HASHES_MATCH_STAGE")
PY
[[ "$(readlink -f "$PRES/current")" == "$TARGET" ]] || fail "TARGET_CHANGED_BEFORE_ROOT_MUTATION"
echo "PRE_HARDEN_OWNER=$(stat -c %U:%G "$TARGET")"
# Existing app code remains byte-for-byte unchanged; normalize source trust
# from sentinelx ownership/ACL to root-owned read-only-to-unprivileged.
chown -R root:root "$TARGET"
setfacl -R -b "$TARGET"
setfacl -R -k "$TARGET"
chmod -R u+rwX,go+rX,go-w "$TARGET"
/usr/bin/python3 - <<'PY'
import os, pathlib,stat
target=pathlib.Path(os.environ["TARGET"])
for p in (target,*target.rglob("*")):
 if p.is_symlink():raise SystemExit("SYMLINK_AFTER_HARDEN:"+str(p))
 st=p.stat()
 if st.st_uid!=0 or st.st_gid!=0 or st.st_mode & 0o022:
  raise SystemExit("ROOT_TRUST_FAILED:"+str(p))
print("PASS_MACRO_P1_DC44_ALL_RELEASE_FILES_ROOT_OWNED_NO_GROUP_OTHER_WRITE")
PY
ACL_LIST="$(getfacl -R -c "$TARGET")" || fail "POST_ACL_AUDIT_FAILED"
if grep -Eq '^(default:|user:sentinelx:|group:sentinelx:)' <<<"$ACL_LIST"; then
  fail "POST_ACL_INHERITANCE_OR_SENTINELX_ENTRY"
fi
[[ "$(readlink -f "$PRES/current")" == "$TARGET" ]] || fail "TARGET_CHANGED_AFTER_HARDEN"
[[ "$(systemctl show fresh-rotation-web.service -p MainPID --value)" == "$PID0" ]] || fail "WEB_PID_CHANGED_AFTER_HARDEN"
BODY="$(curl --noproxy '*' -fsS --max-time 25 http://127.0.0.1:8877/health)" || fail "HEALTH_UNAVAILABLE"
[[ "$BODY" == *'"status":"FRESH"'* && "$BODY" == *'"decision_authority":"NONE"'* ]] || fail "HEALTH_OR_AUTHORITY_UNVERIFIED"
/usr/bin/python3 - <<'PY'
import os,hashlib,pathlib
a=pathlib.Path(os.environ["BASELINE"])
b=pathlib.Path(os.environ["ACTIVE"])
e={
"app.py":"2163e0c1e0a38649b05a72e3876ffc4b0c976878255375ec91eca3ecd88e9b3e",
"static/app.css":"293160d38fe95ca9236757f4106c7e34489f6cf2231f2a25471168d6b2fabef9",
"static/app.js":"3d823d83838b55f181b38a2ab41e52edb39bcd043f7d3fbb1167c36a314a20a9",
"static/index.html":"4f43c43100d9309827d7535579a380c3eac07ebf597f61a1fde585c4e4909d6e"}
def data(root):
 return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest()
         for p in root.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
x,y=data(a),data(b)
assert len(x)==len(y)==53 and set(x)==set(y)
assert {k for k in x if x[k]!=y[k]}==set(e)
assert all(y[k]==h for k,h in e.items())
p=b/"__pycache__/app.cpython-314.pyc"
assert hashlib.sha256(p.read_bytes()).hexdigest()=="92efefa8d9669aa8632972f3be71630f766b7b2ad9f2110a3e239c440cf142db"
print("PASS_POST_HARDEN_CODE_AND_BYTECODE_SHA_UNCHANGED")
PY
echo "FINAL_STATUS=PASS_MACRO_P1_DC44_ROOT_TRUST_HARDENED_NO_CUTOVER"
echo "PRODUCTION_RELEASE=$TARGET"
echo "SERVICE_PID=$PID0"
echo "DEPLOYMENT=NO"
echo "SERVICE_RESTART=NO"
echo "BACKEND_MODIFICATION=NO"
