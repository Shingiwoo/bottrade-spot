#!/usr/bin/env bash
# P8-WEB-R03: prepare immutable Web-only release + root-owned Python venv.
# No active service, current symlink, scheduler, or trading mutation.
set -Eeuo pipefail
umask 022

REVIEW_SHA=193178f394036911d61d45efb8ad2b256afa468c
WEB_SOURCE_SHA=8e553e033dcb0517f5e972d06f08b60e27e37ccf
OLD_SHA=b6d970054fa7012ebe23d7b2bb9a1a2232fb5277
TAR=/mnt/spot/ext/tmp/spot-p8-web-r02-20261010/web_only_8e553e033dcb.tar
TAR_SHA=c768ef3f8caff60a8add3e04e63647da612b6ee9806d308573d9fe187be415bc
BASE=/home/coin_screener_v4_0_0_rc1_1/presentation
RELEASE="$BASE/releases/$REVIEW_SHA"
VENV="$BASE/trusted-web-venvs/$REVIEW_SHA"

if [[ "$EUID" != 0 ]]; then
  echo "BLOCKED: run as root via operator-approved command" >&2
  exit 10
fi
if [[ "$(readlink -f "$BASE/current")" != "$BASE/releases/$OLD_SHA" ]]; then
  echo "BLOCKED: Web current release no longer equals rollback baseline" >&2
  exit 11
fi
if [[ ! -f "$TAR" || ! -d "$BASE/releases/$OLD_SHA/spot_v4_web" ]]; then
  echo "BLOCKED: package or baseline unavailable" >&2
  exit 12
fi
if [[ -e "$RELEASE" || -e "$VENV" ]]; then
  echo "BLOCKED: staging final path already exists; inspect before retrying" >&2
  exit 13
fi
echo "$TAR_SHA  $TAR" | sha256sum -c -
if [[ "$(systemctl show fresh-rotation-web.service -p User --value)" != "" ]]; then
  echo "BLOCKED: changed service identity; re-audit before staging" >&2
  exit 14
fi

install -d -o root -g root -m 0755 "$BASE/trusted-web-venvs"
REL_TMP="$(mktemp -d "$BASE/releases/.p8-web-r03-release.XXXXXXXX")"
VENV_TMP="$(mktemp -d "$BASE/trusted-web-venvs/.p8-web-r03-venv.XXXXXXXX")"
echo "PREP_STAGE_RELEASE=$REL_TMP"
echo "PREP_STAGE_VENV=$VENV_TMP"
# On failure these root-owned, unused temporary paths are retained for forensic review.
# No symlink or service is changed, and no unverified stage receives the final name.

/usr/bin/python3 - "$BASE/releases/$OLD_SHA/spot_v4_web" "$TAR" "$REL_TMP" "$REVIEW_SHA" "$WEB_SOURCE_SHA" "$TAR_SHA" <<'PY'
import hashlib, json, os, pathlib, sys, tarfile
old, archive, target = map(pathlib.Path, sys.argv[1:4])
review_sha, source_sha, tar_sha = sys.argv[4:]
expected = {
"app.py":"5f3a99981cd6262fb023eaad5fdbd6a54f7c11e6026126c2e8dfc8731db7d357",
"candidate_reconciliation.py":"98ef41a9eab53ba58dada8f6931e927291fcfb90f31aa78e8270ef98cf806108",
"static/app.css":"4f1f58e1f4b56a14bfe28a519baf7007d8f056909f21cac5ab60f37119423ac9",
"static/app.js":"fbcace11945aa53e23128b9c3ef56b5cde31f832bffd48d7d357e1d7d2bba18d",
"static/candidate-workspace.css":"f049aa76eb02b0f95b18b202cc70c8dcd97417ff05fa40796b7a3c0c3fe88197",
"static/candidate-workspace.js":"1dab1a38392f9dc7f37afe2169e7b72b6f4d58ceb5e32e3e6eb0b452d43ab1bb",
"static/candidate.html":"5e2255f5c342802d6d5c68c28f0365446a18060c6a2a35f33c1b05387a4709c2",
"static/index.html":"0799d739875e6b69f530722489823a1a546c58a90a671ffd3c42be463b0ab74d",
}
digest = lambda b: hashlib.sha256(b).hexdigest()
old_files = {
 str(p.relative_to(old)): digest(p.read_bytes())
 for p in old.rglob("*") if p.is_file() and "__pycache__" not in p.parts
}
new_files, payload = {}, {}
with tarfile.open(archive, "r:") as tar:
 for m in tar:
  name = pathlib.PurePosixPath(m.name)
  if name.is_absolute() or ".." in name.parts or name.parts[0] != "spot_v4_web":
   raise SystemExit("BLOCKED: unsafe archive path")
  if not (m.isfile() or m.isdir()):
   raise SystemExit("BLOCKED: archive contains links or special files")
  if m.isfile():
   relative = name.relative_to("spot_v4_web")
   if not relative.parts or str(relative) in new_files:
    raise SystemExit("BLOCKED: duplicate or root archive member")
   data = tar.extractfile(m).read()
   new_files[str(relative)] = digest(data)
   payload[str(relative)] = data
if len(new_files) != 53 or old_files.keys() != new_files.keys():
 raise SystemExit("BLOCKED: Web closure file set differs from R02")
changed = {p for p in new_files if old_files[p] != new_files[p]}
if changed != set(expected):
 raise SystemExit(f"BLOCKED: changed paths not exact Web eight: {sorted(changed)}")
for p, sha in expected.items():
 if new_files[p] != sha: raise SystemExit(f"BLOCKED: Web source hash mismatch {p}")
web = target / "spot_v4_web"
web.mkdir(mode=0o755)
for relative, data in payload.items():
 destination = web / relative
 destination.parent.mkdir(parents=True, exist_ok=True, mode=0o755)
 with open(destination,"xb") as f:
  f.write(data)
 destination.chmod(0o644)
 web_rel = str(destination.relative_to(target))
 if digest(destination.read_bytes()) != new_files[relative]:
  raise SystemExit(f"BLOCKED: staged write mismatch {web_rel}")
(target/"WEB_R03_PREP_RECEIPT.json").write_text(json.dumps({
 "review_sha":review_sha,
 "web_source_sha":source_sha,
 "baseline_release":"b6d970054fa7012ebe23d7b2bb9a1a2232fb5277",
 "tar_sha256":tar_sha,
 "files":len(new_files),
 "changed_web_paths":sorted(changed),
 "full_web_sha256":new_files,
 "deployed":False,
 "service_restart":False,
 "runtime_trust":"PENDING_ROOT_VENV"
},indent=2,sort_keys=True)+"\n")
print("PASS_EXACT_WEB_53_FILES_EIGHT_CHANGED")
PY

# Venv creation and wheel-only exact version install; never read installed
# modules from the existing nonroot-writable production venv.
# Missing/offline/incompatible wheels fail closed without modifying production.
/usr/bin/python3 -m venv --copies "$VENV_TMP"
cat >"$VENV_TMP/requirements-pinned.txt" <<'REQ'
annotated-doc==0.0.5
annotated-types==0.8.0
anyio==4.15.1
click==8.5.0
fastapi==0.141.1
h11==0.16.0
httptools==0.8.0
idna==3.20
pip==26.2.1
pydantic==2.13.5
pydantic_core==2.46.5
python-dotenv==1.2.3
PyYAML==6.0.3
starlette==1.6.0
typing_extensions==4.16.0
typing-inspection==0.4.4
uvicorn==0.53.0
uvloop==0.22.1
watchfiles==1.2.0
websockets==17.1
REQ
"$VENV_TMP/bin/python" -m pip install --disable-pip-version-check --no-cache-dir --only-binary=:all: --no-deps -r "$VENV_TMP/requirements-pinned.txt"
"$VENV_TMP/bin/python" -m pip check
"$VENV_TMP/bin/python" -m pip freeze --all >"$VENV_TMP/requirements-installed.txt"
/usr/bin/python3 - "$VENV_TMP" <<'PY'
import pathlib, re, sys
root=pathlib.Path(sys.argv[1])
def normalized(lines):
 result=set()
 for line in lines:
  if not line.strip(): continue
  name, version = line.strip().split("==",1)
  result.add((re.sub(r"[-_.]+","-",name).lower(),version))
 return result
want=normalized((root/"requirements-pinned.txt").read_text().splitlines())
got=normalized((root/"requirements-installed.txt").read_text().splitlines())
if want != got:
 raise SystemExit(f"BLOCKED: installed wheels not identical to lock, missing={sorted(want-got)}, unexpected={sorted(got-want)}")
PY
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$REL_TMP" "$VENV_TMP/bin/python" -B - <<'PY'
import fastapi, uvicorn, websockets
from spot_v4_web.app import app
assert app is not None
print("PASS_TRUSTED_WEB_IMPORT")
PY
chown -R root:root "$REL_TMP" "$VENV_TMP"
find "$REL_TMP" "$VENV_TMP" -type d -exec chmod 0755 {} +
find "$REL_TMP" -type f -exec chmod 0644 {} +
# Venv executables keep creation-time permissions; do not chmod a system interpreter symlink.
# All code and library paths must be root-owned with no group/other write.
 /usr/bin/python3 - "$REL_TMP" "$VENV_TMP" <<'PY'
import os, pathlib, stat, sys
for root in map(pathlib.Path,sys.argv[1:]):
 for p in (root,*root.rglob("*")):
  s=p.lstat()
  if s.st_uid != 0:
   raise SystemExit(f"BLOCKED: nonroot-owned Web runtime path {p}")
  if stat.S_ISLNK(s.st_mode):
   resolved=p.resolve(strict=True)
   if not (resolved.is_relative_to(root) or resolved == pathlib.Path("/usr/bin/python3.14")):
    raise SystemExit(f"BLOCKED: Web symlink escapes trusted tree {p} => {resolved}")
   continue
  if s.st_mode & 0o022:
   raise SystemExit(f"BLOCKED: Web runtime path writable by nonroot group/other {p}")
print("PASS_ROOT_OWNERSHIP_NO_GROUP_OTHER_WRITE")
PY
printf 'R03_SOURCE_SHA=%s\nR03_WEB_SOURCE_SHA=%s\nR03_ENV_PROVISIONED=YES\nR03_DEPLOYED=NO\nR03_SERVICE_RESTART=NO\nR03_ROLLBACK=%s\n' "$REVIEW_SHA" "$WEB_SOURCE_SHA" "$OLD_SHA" > "$REL_TMP/R03_STAGE_STATUS.txt"
mv -T "$REL_TMP" "$RELEASE"
mv -T "$VENV_TMP" "$VENV"
echo "FINAL_STATUS=PASS_R03_ROOT_STAGED_NO_CUTOVER"
echo "RELEASE=$RELEASE"
echo "TRUSTED_PYTHON=$VENV/bin/python"
echo "DEPLOYMENT=NO"
