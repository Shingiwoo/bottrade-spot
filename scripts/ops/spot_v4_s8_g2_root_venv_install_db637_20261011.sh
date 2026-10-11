#!/usr/bin/env bash
# ROOT-OPERATOR-PASTE-ONLY: verified wheel-hashed isolated VENV, no systemd cutover.
# Execute only a private root copy AFTER verifying this script's SHA256.
set -Eeuo pipefail
umask 077
SHA=db63782bb5658ef19440df016475489493fd12c3
ROOT=/opt/bottrade-spot/releases
BASE=$ROOT/$SHA
APP=$BASE/app
DEST=$BASE/venv
SOURCE_SHA=49fc1344495e562e03483d78e57a85a601e9cfafaeb65c9feb76fa8273e15277
ACTION=$(printenv S8_VENV_ACTION 2>/dev/null || printf install)
LOCK_SHA=b03cc94bb9425cce98bb2d7ec76f881d918c69b7712b25ae8a87117dcaecdff1
test "$(id -u)" -eq 0
test -d "$APP" && test ! -L "$BASE" && test ! -L "$APP"
test "$(stat -c %u "$BASE")" -eq 0
grep -qx "SHA=$SHA" "$BASE/source_provenance.txt"
grep -qx "ARCHIVE_SHA256=$SOURCE_SHA" "$BASE/source_provenance.txt"
(cd "$BASE" && sha256sum -c app_files.sha256 >/dev/null)
[ -z "$(find "$BASE/app" -perm /022 -print -quit)" ]
if [ "$ACTION" = rollback ]; then
  if [ ! -e "$DEST" ]; then echo ROOT_VENV_ALREADY_ABSENT; exit 0; fi
  test ! -L "$DEST" && test "$(stat -c %u "$DEST")" -eq 0
  grep -qx "SOURCE_SHA=$SHA" "$DEST/s8_venv_provenance.txt"
  grep -qx "WHEEL_LOCK_SHA256=$LOCK_SHA" "$DEST/s8_venv_provenance.txt"
  for unit in spot-v4-unified-bs-v1.service spot-v4-canonical-signal-dev-paper-v1.service; do
    if systemctl show "$unit" -p ExecStart -p WorkingDirectory -p Environment -p EnvironmentFiles --no-pager | grep -Fq "$DEST";then
      echo "BLOCKED_VENV_REFERENCED_BY_UNIT=$unit"; exit 45
    fi
  done
  for exe in /proc/[0-9]*/exe; do
    path=$(readlink "$exe" 2>/dev/null || true)
    case "$path" in "$DEST"|"$DEST"/*) echo "BLOCKED_RUNNING_VENV_PROCESS"; exit 46;; esac
  done
  quarantine=$BASE/.quarantined-venv-$(date -u +%Y%m%dT%H%M%SZ)
  test ! -e "$quarantine"
  mv -T "$DEST" "$quarantine"
  echo "VENV_ONLY_QUARANTINE_ROLLBACK=$quarantine"
  echo "SOURCE_APP_UNCHANGED=YES S8_OPTIN=NO"
  exit 0
fi
[ "$ACTION" = install ] || { echo UNKNOWN_ACTION; exit 47; }
if [ -e "$DEST" ]; then
  test ! -L "$DEST" && test "$(stat -c %u "$DEST")" -eq 0
  grep -qx "SOURCE_SHA=$SHA" "$DEST/s8_venv_provenance.txt"
  grep -qx "WHEEL_LOCK_SHA256=$LOCK_SHA" "$DEST/s8_venv_provenance.txt"
  env -i PATH=/usr/bin:/bin HOME=/nonexistent LANG=C.UTF-8 PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 \
    "$DEST/bin/python" -m pip check
  echo "ROOT_VENV_ALREADY_PRESENT_ATTESTED=$DEST"
  echo "S8_OPTIN=NO SYSTEMD_CHANGE=NO"
  exit 0
fi
test ! -e "$DEST"
NEW=0
cleanup() {
  if [ "$NEW" = 1 ] && [ -d "$DEST" ]; then
    failed=$BASE/.failed-venv-$(date -u +%Y%m%dT%H%M%SZ)
    if [ ! -e "$failed" ]; then mv -T "$DEST" "$failed"; echo "FAILED_VENV_QUARANTINED=$failed"; fi
  fi
}
trap cleanup EXIT
install -d -o root -g root -m 0700 "$DEST"
NEW=1
/usr/bin/python3.14 -m venv --copies "$DEST"
# CPython --copies creates a lib64 -> lib convenience symlink. Remove only this
# verified internal alias; binary interpreter copies and imports were QA-tested.
if [ -L "$DEST/lib64" ]; then
  test "$(readlink "$DEST/lib64")" = lib
  rm "$DEST/lib64"
fi
# Lock metadata is embedded in the vetted script; no executable or wheel read
# from SentinelX/UID994 QA stage is passed to the privileged Python process.
cat > "$DEST/s8_wheels.require_hashes.txt" <<'S8_WHEEL_LOCK'
# Generated QA wheel-hash lock for isolated S8 root environment; source tree is unchanged.
# PyPI binary wheels for CPython 3.14 x86_64, pinned and SHA256-checked.
# Merged code SHA: db63782bb5658ef19440df016475489493fd12c3
# Additional declared requirements.txt package: websocket-client==1.9.2.
# Includes explicit pytest transitive pins. Install only with --no-deps --require-hashes.
certifi==2026.6.17 --hash=sha256:2227dcbaafe0d2f59279d1762ddddc37783ed4354594f194ffc31d20f41fc3db
charset-normalizer==3.4.9 --hash=sha256:c25fe15c70c59eb7c5ce8c06a1f3fa1da0ecc5ea1e7a5922c40fd2fa9b0d5046
idna==3.18 --hash=sha256:7f952cbe720b688055e3f87de14f5c3e5fdaa8bc3928985c4077ca689de849a2
iniconfig==2.3.1 --hash=sha256:9121e2c1fdb355232495be3194c8dfe87ccc2d5dee45947b78e68f499790d7a7
numpy==2.5.1 --hash=sha256:54ad769f17bc2d833b620851989f62054fb9ab93c969d9e1dc3c8e3d56beea21
packaging==26.3 --hash=sha256:d7193f7c8e4e93f444fde0262bf90af30e16fa0ad0ad44cb553c87339b23cd1c
pandas==2.3.3 --hash=sha256:ee67acbbf05014ea6c763beb097e03cd629961c8a632075eeb34247120abcb4b
pluggy==1.6.0 --hash=sha256:e920276dd6813095e9377c0bc5566d94c932c33b27a3e3945d8389c374dd4746
pygments==2.21.0 --hash=sha256:2363c69b61c4a97c838da3b130dcd6468f4848992b21a82f2a63ec34377137d9
pytest==9.1.1 --hash=sha256:37a86b45efb9a47a61a36449063e8e18d0cab3161329fc099eb21783169c4f0c
python-dateutil==2.9.0.post0 --hash=sha256:a8b2bc7bffae282281c8140a97d3aa9c14da0b136dfe83f850eea9a5f7470427
pytz==2026.2 --hash=sha256:04156e608bee23d3792fd45c94ae47fae1036688e75032eea2e3bf0323d1f126
requests==2.34.2 --hash=sha256:2a0d60c172f83ac6ab31e4554906c0f3b3588d37b5cb939b1c061f4907e278e0
six==1.17.0 --hash=sha256:4721f391ed90541fddacab5acf947aa0d3dc7d27b2e1e8eda2be8970586c3274
tabulate==0.10.0 --hash=sha256:f0b0622e567335c8fabaaa659f1b33bcb6ddfe2e496071b743aa113f8774f2d3
tzdata==2026.3 --hash=sha256:dc096730c87af6cab1b171c9d532be840741ff5d459015e7f6947bd7d7e54931
urllib3==2.7.0 --hash=sha256:9fb4c81ebbb1ce9531cce37674bbc6f1360472bc18ca9a553ede278ef7276897
websocket-client==1.9.2 --hash=sha256:e1a673830a9c7bfa47b1cd3d5e4178f4c9651d80a4eab02c9c23a1c3ec6250ce
S8_WHEEL_LOCK
echo "$LOCK_SHA  $DEST/s8_wheels.require_hashes.txt" | sha256sum -c --status
env -i PATH=/usr/bin:/bin HOME=/root LANG=C.UTF-8 \
  PIP_CONFIG_FILE=/dev/null PIP_DISABLE_PIP_VERSION_CHECK=1 \
  PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 \
  "$DEST/bin/python" -m pip install --no-deps --require-hashes --no-cache-dir \
    --only-binary=:all: --index-url https://pypi.org/simple \
    --timeout 12 --retries 1 --no-compile \
    -r "$DEST/s8_wheels.require_hashes.txt"
env -i PATH=/usr/bin:/bin HOME=/nonexistent LANG=C.UTF-8 PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 \
  "$DEST/bin/python" -m pip check
# Independently verify exact installed versions, module origins, malicious .pth,
# and that no Python native module mapped from legacy mutable runtime.
env -i PATH=/usr/bin:/bin HOME=/nonexistent LANG=C.UTF-8 \
  PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$APP" \
  "$DEST/bin/python" - "$DEST" "$APP" <<'PY_VERIFY'
from pathlib import Path
from importlib import metadata as md
import inspect,sys,site,os
dest,app=map(lambda p:Path(p).resolve(),sys.argv[1:])
lock=dest/'s8_wheels.require_hashes.txt'
pins={}
for line in lock.read_text().splitlines():
    if line.strip() and not line.lstrip().startswith('#') and '==' in line:
        name,after=line.split('==',1)
        pins[name.lower()]=after.split()[0]
assert len(pins)==18
for name,expected in pins.items():
    dist=md.distribution(name)
    assert dist.version==expected,(name,dist.version,expected)
    root=Path(dist.locate_file('')).resolve()
    assert root.is_relative_to(dest),('package escaped',name,root)
    assert dist.read_text('RECORD'),('RECORD missing',name)
for sitepath in site.getsitepackages():
    d=Path(sitepath)
    if d.is_relative_to(dest) and d.exists():
        for name in ('sitecustomize.py','usercustomize.py'):
            assert not (d/name).exists(),('startup override',name)
        for p in d.glob('*.pth'):
            assert not any(line.strip() and not line.lstrip().startswith('#')
                for line in p.read_text().splitlines()),('active .pth',p.name)
from screener_v33.client import BinancePublicClient
from screener_v33.spot_v4.micro_sonar_observer_v1 import build_live_snapshot
from screener_v33.spot_v4.fast_strength_ingress_v1 import build_fast_strength_ingress
from screener_v33.spot_v4.sonar_generation_request_v1 import build_generation_request_registry
from screener_v33.spot_v4.unified_generation_requalification_v1 import build_generation_registry
from screener_v33.spot_v4.canonical_bs_plan_ready_v1 import build_ready_feed
from screener_v33.spot_v4.fast_strength_first_admission_v1 import evaluate_fast_admission
import pandas,numpy,requests,websocket
for fn in (BinancePublicClient,build_live_snapshot,build_fast_strength_ingress,build_generation_request_registry,build_generation_registry,build_ready_feed,evaluate_fast_admission):
    origin=Path(inspect.getfile(fn)).resolve()
    assert origin.is_relative_to(app),('source origin mismatch',origin)
assert (pandas.__version__,numpy.__version__,requests.__version__,websocket.__version__)==('2.3.3','2.5.1','2.34.2','1.9.2')
assert not any('/home/coin_screener_v4_0_0_rc1_1' in line or '/mnt/spot' in line for line in Path('/proc/self/maps').read_text().splitlines())
print('ROOT_VENV_IMPORT_ORIGIN_AND_PIN_CONSISTENCY=PASS')
print('ROOT_VENV_INSTALLED_MODULES=18')
print('ROOT_VENV_APPLICATION_MODULES=7')
print('NATIVE_LEGACY_MAPS=NONE')
PY_VERIFY
printf 'SOURCE_SHA=%s\nWHEEL_LOCK_SHA256=%s\nPYTHON=%s\nINSTALL_MODE=PYPI_BINARY_WHEEL_HASHES\nACTIVATED=NO\n' \
  "$SHA" "$LOCK_SHA" 3.14.4 > "$DEST/s8_venv_provenance.txt"
chmod -R u+rwX,go+rX,go-w "$DEST"
find "$DEST" -type d -exec chmod 0755 {} +
test -z "$(find "$DEST" -perm /022 -print -quit)"
test -z "$(find "$DEST" ! -user root -print -quit)"
test -z "$(find "$DEST" -type l -print -quit)"
NEW=0
echo "ROOT_VENV_PROVISIONED=$DEST"
echo "SOURCE_SHA=$SHA"
echo "WHEEL_LOCK_SHA256=$LOCK_SHA"
echo "S8_OPTIN=NO SYSTEMD_CHANGE=NO UID980_ACL_CHANGE=NO"
echo "FROZEN_S7_GATE=NOT_ATTESTED_IN_THIS_SCRIPT"
