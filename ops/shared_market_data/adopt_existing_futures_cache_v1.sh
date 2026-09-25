#!/usr/bin/env bash
set -Eeuo pipefail

CONTRACT_ID="H2_1_EXISTING_FUTURES_CACHE_ADOPTION_V1"
SHARED_ROOT="/mnt/bottrade-data"
BF_ROOT="/mnt/future/research/bf_production_parity_replay_20260906_15_v1"
SRC_A="$BF_ROOT/cache"
SRC_B="$BF_ROOT/cache_character_train_v1"
DEST_BASE="$SHARED_ROOT/market/binance/futures/usdm/imported/bf_production_parity_replay_20260906_15_v1"
DEST_A="$DEST_BASE/cache"
DEST_B="$DEST_BASE/cache_character_train_v1"
GROUP="bottrade-data"
MANIFEST="$SHARED_ROOT/metadata/manifests/futures_usdm_existing_cache_adoption_v1.json"
BUDGET_BYTES=64424509440
MIN_FREE_BYTES=128849018880

if [[ "${EUID}" -ne 0 ]]; then
  echo "ERROR=ROOT_REQUIRED" >&2
  exit 77
fi

for p in "$SHARED_ROOT" "$SRC_A" "$SRC_B"; do
  [[ -d "$p" ]] || { echo "ERROR=MISSING_REQUIRED_PATH:$p" >&2; exit 78; }
done

getent group "$GROUP" >/dev/null || { echo "ERROR=MISSING_GROUP:$GROUP" >&2; exit 79; }

dev_shared=$(stat -c '%d' "$SHARED_ROOT")
for src in "$SRC_A" "$SRC_B"; do
  dev_src=$(stat -c '%d' "$src")
  [[ "$dev_src" == "$dev_shared" ]] || {
    echo "ERROR=CROSS_FILESYSTEM_HARDLINK_UNSAFE:$src" >&2
    exit 80
  }
done

mkdir -p "$DEST_BASE"
chown root:"$GROUP" "$SHARED_ROOT/market/binance/futures"   "$SHARED_ROOT/market/binance/futures/usdm"   "$SHARED_ROOT/market/binance/futures/usdm/imported"   "$DEST_BASE"
chmod 2750 "$SHARED_ROOT/market/binance/futures"   "$SHARED_ROOT/market/binance/futures/usdm"   "$SHARED_ROOT/market/binance/futures/usdm/imported"   "$DEST_BASE"

adopt_one() {
  local src="$1"
  local dest="$2"
  if [[ -e "$dest" ]]; then
    echo "ADOPT_SKIP_EXISTING=$dest"
    return 0
  fi
  local tmp="${dest}.tmp.$$"
  rm -rf "$tmp"
  cp -al -- "$src" "$tmp"
  # Directory metadata is independent; hardlinked file metadata is intentionally untouched.
  find "$tmp" -type d -exec chown root:"$GROUP" {} +
  find "$tmp" -type d -exec chmod 2750 {} +
  mv "$tmp" "$dest"
}

adopt_one "$SRC_A" "$DEST_A"
adopt_one "$SRC_B" "$DEST_B"

python3 - "$SRC_A" "$DEST_A" "$SRC_B" "$DEST_B" "$MANIFEST" <<'PY'
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import sys

pairs=[(Path(sys.argv[1]),Path(sys.argv[2])),(Path(sys.argv[3]),Path(sys.argv[4]))]
manifest_path=Path(sys.argv[5])

def inventory(root: Path):
    files=[]
    total=0
    for p in sorted(root.rglob("*")):
        if p.is_file():
            st=p.stat()
            rel=str(p.relative_to(root))
            files.append((rel,st.st_dev,st.st_ino,st.st_size,st.st_mode & 0o7777))
            total+=st.st_size
    return files,total

sources=[]
all_ok=True
for src,dst in pairs:
    a,abytes=inventory(src)
    b,bbytes=inventory(dst)
    amap={r[0]:r[1:] for r in a}
    bmap={r[0]:r[1:] for r in b}
    missing=sorted(set(amap)-set(bmap))
    extra=sorted(set(bmap)-set(amap))
    inode_mismatch=[]
    size_mismatch=[]
    for rel in sorted(set(amap)&set(bmap)):
        adev,aino,asize,amode=amap[rel]
        bdev,bino,bsize,bmode=bmap[rel]
        if (adev,aino)!=(bdev,bino):
            inode_mismatch.append(rel)
        if asize!=bsize:
            size_mismatch.append(rel)
    ok=not missing and not extra and not inode_mismatch and not size_mismatch and abytes==bbytes
    all_ok=all_ok and ok
    sources.append({
        "source_path":str(src),
        "shared_path":str(dst),
        "file_count":len(a),
        "logical_bytes":abytes,
        "hardlink_inode_parity":ok,
        "missing_count":len(missing),
        "extra_count":len(extra),
        "inode_mismatch_count":len(inode_mismatch),
        "size_mismatch_count":len(size_mismatch),
        "legacy_path_preserved":True,
    })

payload={
    "manifest_id":"FUTURES_USDM_EXISTING_CACHE_ADOPTION_V1",
    "schema_version":"1.0.0",
    "created_at":dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00","Z"),
    "provider":"BINANCE",
    "product":"USD_M_FUTURES",
    "source_endpoint_family":"https://fapi.binance.com/fapi/v1",
    "adoption_mode":"HARDLINK_ZERO_COPY",
    "physical_duplicate_bytes_expected":0,
    "shared_root":"/mnt/bottrade-data",
    "source_project":"bottradefuture",
    "source_dataset":"BF_PRODUCTION_PARITY_REPLAY_20260906_15_V1",
    "sources":sources,
    "all_hardlink_inode_parity":all_ok,
    "legacy_paths_preserved":True,
    "legacy_consumers_must_continue_to_work":True,
    "canonical_ready_mutation":False,
    "paper_mutation":False,
    "be_mutation":False,
    "live_order_change":False,
}
manifest_path.parent.mkdir(parents=True,exist_ok=True)
tmp=manifest_path.with_suffix(".tmp")
tmp.write_text(json.dumps(payload,indent=2,sort_keys=True)+"\n",encoding="utf-8")
os.replace(tmp,manifest_path)
os.chown(manifest_path,0,os.stat("/mnt/bottrade-data").st_gid)
os.chmod(manifest_path,0o640)
print(json.dumps(payload,sort_keys=True))
if not all_ok:
    raise SystemExit(81)
PY

used=$(du -sb "$SHARED_ROOT" | awk '{print $1}')
free=$(df -B1 --output=avail "$SHARED_ROOT" | tail -1 | xargs)
[[ "$used" -le "$BUDGET_BYTES" ]] || { echo "ERROR=SHARED_BUDGET_EXCEEDED"; exit 82; }
[[ "$free" -ge "$MIN_FREE_BYTES" ]] || { echo "ERROR=MIN_FREE_GUARD_FAILED"; exit 83; }

echo "CONTRACT_ID=$CONTRACT_ID"
echo "ADOPTION_MODE=HARDLINK_ZERO_COPY"
echo "LEGACY_PATHS_PRESERVED=YES"
echo "SHARED_USED_BYTES=$used"
echo "FILESYSTEM_FREE_BYTES=$free"
echo "MANIFEST=$MANIFEST"
echo "SERVICE_RESTART=NO"
echo "READY_MUTATION=NO"
echo "PAPER_MUTATION=NO"
echo "BE_MUTATION=NO"
echo "LIVE_ORDER_CHANGE=NO"
echo "FINAL_STATUS=PASS_H2_1_EXISTING_FUTURES_CACHE_ADOPTION"
