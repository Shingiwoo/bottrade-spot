#!/usr/bin/env bash
# Native WATCH ledger restore drill (runbook v2) — SANDBOX ONLY.
#
# Copies a ledger into a sandbox, damages the copy, runs the v2 restore
# procedure (per-file native swap, re-seal with the RUNNING release copy,
# anchor compare/advance), proves non-native state is untouched, appends
# through the real writer API, rolls back, and finally exercises the
# shorter-than-anchor case (L5).
#
# It NEVER takes a production path as --live/--stage: those are derived
# below the --work directory. --source is only read (rsync read side).
#
# Usage:
#   native_ledger_restore_drill.sh \
#     --source /var/lib/bottrade-spot-s8/bs/research/spot_v4_unified_opportunity_v1 \
#     --release /opt/bottrade-spot/releases/eb93c4885e8cd2b136fc2916d23448a85446ea60 \
#     [--work /var/tmp/ledger_drill_<ts>] [--keep]
set -uo pipefail

SOURCE=""
RELEASE=""
WORK=""
KEEP=0
FROM_REMOTE=0
while [ $# -gt 0 ]; do
  case "$1" in
    --source) SOURCE="$2"; shift 2 ;;
    --release) RELEASE="$2"; shift 2 ;;
    --work) WORK="$2"; shift 2 ;;
    --from-remote) FROM_REMOTE=1; shift ;;
    --keep) KEEP=1; shift ;;
    *) echo "unknown arg: $1" >&2; exit 64 ;;
  esac
done
[ -n "$SOURCE" ] && [ -n "$RELEASE" ] || { echo "need --source and --release" >&2; exit 64; }
[ -d "$SOURCE" ] && [ -d "$RELEASE" ] || { echo "source/release missing" >&2; exit 64; }
case "$SOURCE" in
  /var/lib/bottrade-spot-s8/*) ;;
  *) echo "refusing: --source must be the production ledger path (read-only copy source)" >&2; exit 64 ;;
esac
[ -n "$WORK" ] || WORK="/var/tmp/ledger_drill_$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$WORK" || exit 64
WORK=$(cd "$WORK" && pwd)
case "$WORK" in
  /var/lib/bottrade-spot-s8/*) echo "refusing: work dir inside production state" >&2; exit 64 ;;
esac

LIVE="$WORK/live"
BACKUP="$WORK/backup"
ANCHOR="$WORK/anchor"
TOOLS="$WORK/tools"
LOGS="$WORK/logs"
OUT="$WORK/drill-result.json"
mkdir -p "$TOOLS" "$LOGS"
PY="$RELEASE/venv/bin/python"
SCRUB="$RELEASE/app/scripts/ops/spot_v4_native_ledger_scrub_v1.py"
export PYTHONPATH="$RELEASE/app"
RESULT="$LOGS/steps.jsonl"
: > "$RESULT"

step() { printf '%s\n' "$1" >> "$RESULT"; }
now() { date +%s%N; }
dur() { python3 -c "print(round(($2-$1)/1e9,3))"; }

# ---------------------------------------------------------------- helpers
cat > "$TOOLS/snapshot.py" <<'PY'
import hashlib, json, os, stat, sys
root = os.path.abspath(sys.argv[1]); out = sys.argv[2]
files = {}
for base, dirs, names in os.walk(root):
    for name in names:
        p = os.path.join(base, name)
        rel = os.path.relpath(p, root)
        st = os.lstat(p)
        if stat.S_ISLNK(st.st_mode):
            files[rel] = {"symlink": os.readlink(p)}
            continue
        h = hashlib.sha256()
        with open(p, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        files[rel] = {"size": st.st_size, "mtime_ns": st.st_mtime_ns,
                      "inode": st.st_ino, "mode": oct(stat.S_IMODE(st.st_mode)),
                      "uid": st.st_uid, "gid": st.st_gid, "sha256": h.hexdigest()}
st = os.stat(root)
doc = {"root": root, "dir": {"mode": oct(stat.S_IMODE(st.st_mode)),
                            "uid": st.st_uid, "gid": st.st_gid},
       "files": files}
json.dump(doc, open(out, "w"), indent=1, sort_keys=True)
PY

cat > "$TOOLS/compare.py" <<'PY'
import json, sys
a = json.load(open(sys.argv[1])); b = json.load(open(sys.argv[2]))
only = sys.argv[3] if len(sys.argv) > 3 else "all"   # all|nonnative|files
NATIVE_PREFIXES = ("native_pattern_lane_watch_receipts.part-",
                   "native_pattern_lane_watch_receipts.jsonl",
                   "native_ledger_meta/")
def is_native(rel):
    return rel.startswith(NATIVE_PREFIXES)
keys = set(a["files"]) | set(b["files"])
diffs = []
for k in sorted(keys):
    if only == "nonnative" and is_native(k):
        continue
    fa, fb = a["files"].get(k), b["files"].get(k)
    if fa != fb:
        diffs.append({"path": k, "before": fa, "after": fb})
print(json.dumps({"mode": only, "dir_equal": a["dir"] == b["dir"],
                  "before_dir": a["dir"], "after_dir": b["dir"],
                  "n_before": len(a["files"]), "n_after": len(b["files"]),
                  "diff_count": len(diffs), "diffs": diffs[:20]}, sort_keys=True))
PY

cat > "$TOOLS/verify_backup.py" <<'PY'
import hashlib, json, sys
from pathlib import Path
backup = Path(sys.argv[1]); manifest = json.load(open(sys.argv[2]))
entries = manifest["segments"]; root_active = backup / "native_pattern_lane_watch_receipts.jsonl"
problems = []; total = 0
for i, e in enumerate(entries, 1):
    p = backup / f"native_pattern_lane_watch_receipts.part-{i:06d}.jsonl"
    if not p.exists():
        problems.append(f"MISSING:{i:06d}"); continue
    h = hashlib.sha256(p.read_bytes()).hexdigest()
    if h != e.get("sha256"):
        problems.append(f"SHA:{i:06d}")
    total += int(e.get("record_count") or 0)
seq = []
for p in backup.glob("native_pattern_lane_watch_receipts.part-*.jsonl"):
    seq.append(int(p.name.split("part-")[1].split(".")[0]))
seq.sort()
if seq != list(range(1, len(seq) + 1)):
    problems.append("SEQUENCE")
print(json.dumps({"segment_count": len(entries), "sealed_record_count": total,
                  "active_present": root_active.exists(),
                  "problems": problems}, sort_keys=True))
PY

cat > "$TOOLS/append_test.py" <<'PY'
"""Append through the real writer API under the existing owner flock."""
import fcntl, json, os, sys
from pathlib import Path
root = Path(sys.argv[1])
from screener_v33.spot_v4 import native_watch_ledger_rotation_v1 as rotation
lock = root / ".stage_provenance.lock"
fd = os.open(lock, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
def receipt(seq):
    body = {"model": "SPOT_V4_NATIVE_PATTERN_LANE_WATCH_SOURCE_V1",
            "status": "PASS_NATIVE_PATTERN_LANE_WATCH_ONLY", "symbol": "DRILLUSDT",
            "sequence": seq, "decision_authority": "NONE",
            "ready_mutation": False, "live_order_change": False}
    return dict(body, receipt_id=rotation._digest(body))
with os.fdopen(fd, "a+") as fh:
    fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
    one = receipt(900001); two = receipt(900002)
    first = rotation.append_native_receipt(root, one)
    second = rotation.append_native_receipt(root, two)
    duplicate = rotation.append_native_receipt(root, one)
    occurrences = 0
    for p in root.glob("native_pattern_lane_watch_receipts*.jsonl"):
        occurrences += p.read_bytes().count(one["receipt_id"].encode())
print(json.dumps({"first": first, "second": second, "duplicate": duplicate,
                  "receipt_id_occurrences": occurrences}, sort_keys=True))
PY

snapshot() { "$PY" -B "$TOOLS/snapshot.py" "$1" "$2"; }
scrub() { "$PY" -B "$SCRUB" --root "$1" "${@:2}"; }

# ------------------------------------------------------------------- L1
echo "== L1 replica =="
T0=$(now)
rsync -aAX --delete "$SOURCE"/ "$LIVE"/
T1=$(now)
step "{\"step\":\"L1_rsync_replica\",\"seconds\":$(dur $T0 $T1)}"

# A copied manifest pins the old inode/mtime and is therefore invalid for
# the replica; --init-manifest only re-seals when the manifest is absent.
rm -f "$LIVE/native_ledger_meta/segment_manifest.json" "$LIVE/native_ledger_meta/receipt_index.sqlite3"
T0=$(now)
scrub "$LIVE" --init-manifest --anchor-dir "$ANCHOR" > "$LOGS/l1_reseal.json"
RC1=$?
T1=$(now); step "{\"step\":\"L1_reseal\",\"rc\":$RC1,\"seconds\":$(dur $T0 $T1)}"
[ "$RC1" -eq 0 ] || { echo "L1 reseal failed rc=$RC1" >&2; cat "$LOGS/l1_reseal.json" >&2; exit 3; }
scrub "$LIVE" --anchor-dir "$ANCHOR" > "$LOGS/l1_scrub.json"; RC2=$?
step "{\"step\":\"L1_scrub\",\"rc\":$RC2}"
# Restore source: local snapshot tree, or the off-host copy fetched with the
# READ key through the versioned tool (runbook v3). The tool stages, re-seals
# and scrubs the fetched copy; it never touches production.
if [ "$FROM_REMOTE" = 1 ]; then
  REMOTE_TOOL="$RELEASE/app/scripts/ops/spot_v4_restore_from_remote_v1.py"
  if [ ! -f "$REMOTE_TOOL" ]; then
    echo "refusing: --from-remote needs $REMOTE_TOOL (restore tool not in release)" >&2
    exit 64
  fi
  "$PY" -B "$REMOTE_TOOL" --work "$WORK/remote" --release-root "$RELEASE" \
    > "$LOGS/remote_restore.json"
  RCR=$?
  step "{\"step\":\"remote_restore_fetch\",\"rc\":$RCR}"
  [ "$RCR" -eq 0 ] || { echo "remote restore fetch/verify/scrub failed rc=$RCR" >&2; exit 3; }
  BACKUP="$WORK/remote/staging"
else
  rsync -aAX --delete "$LIVE"/ "$BACKUP"/
fi
getfacl -p "$LIVE" > "$LOGS/live_dir_acl.before"
find "$LIVE" -maxdepth 1 -printf '%f|%y|%s|%T@|%i|%m|%u|%g\n' | sort > "$LOGS/live_dir_listing.before"

# Backup must not be shorter than the anchor (B4).
BACKUP_SEGS=$("$PY" -B -c "import json;print(len(json.load(open('$BACKUP/native_ledger_meta/segment_manifest.json'))['segments']))")
ANCHOR_SEGS=$("$PY" -B -c "import json;print(json.load(open('$ANCHOR/native-ledger-manifest-anchor.json'))['segment_count'])")
BACKUP_SEGS=${BACKUP_SEGS:-0}; ANCHOR_SEGS=${ANCHOR_SEGS:-0}
step "{\"step\":\"L1_b4_check\",\"backup_segments\":$BACKUP_SEGS,\"anchor_segments\":$ANCHOR_SEGS}"
if [ "$BACKUP_SEGS" -lt "$ANCHOR_SEGS" ]; then
  echo "B4: backup shorter than anchor — drill would stop here" >&2
  "$PY" -B -c "import json;json.dump({'status':'STOPPED_B4','backup_segments':$BACKUP_SEGS,'anchor_segments':$ANCHOR_SEGS},open('$OUT','w'),indent=1)"
  exit 2
fi

# ------------------------------------------------------------------- L2
echo "== L2 damage =="
rm -f "$LIVE/native_pattern_lane_watch_receipts.part-000080.jsonl" \
      "$LIVE/native_pattern_lane_watch_receipts.part-000081.jsonl"
"$PY" -B - "$LIVE/native_pattern_lane_watch_receipts.part-000010.jsonl" <<'PY'
import sys
p = sys.argv[1]; raw = bytearray(open(p, "rb").read())
i = raw.find(b'"symbol":"')
assert i > 0
j = i + len(b'"symbol":"')
raw[j] = ord("X") if raw[j] != ord("X") else ord("Y")
open(p, "wb").write(raw)
print("flipped byte at", j)
PY
rm -f "$LIVE/native_ledger_meta/segment_manifest.json" "$LIVE/native_ledger_meta/receipt_index.sqlite3"
getfacl -p "$LIVE" > "$LOGS/live_dir_acl.damaged"
snapshot "$LIVE" "$LOGS/live_damaged_snapshot.json"
step '{"step":"L2_damage","deleted_segments":["000080","000081"],"flipped":"000010","meta":"removed"}'

# ------------------------------------------------------------------- restore
echo "== restore (runbook v2) =="
STAGE="$WORK/.restore-$(date -u +%Y%m%dT%H%M%SZ)"
OLDNATIVE="$WORK/.restore-native-old-$(date -u +%Y%m%dT%H%M%SZ)"

T0=$(now)
"$PY" -B "$TOOLS/verify_backup.py" "$BACKUP" "$BACKUP/native_ledger_meta/segment_manifest.json" > "$LOGS/backup_verify.json"
T1=$(now); step "{\"step\":\"verify_backup\",\"seconds\":$(dur $T0 $T1)}"

T0=$(now)
mkdir -m 0750 "$STAGE" "$STAGE/native_ledger_meta"
rsync -a --no-links "$BACKUP"/native_pattern_lane_watch_receipts.part-*.jsonl "$STAGE"/
rsync -a --no-links "$BACKUP"/native_pattern_lane_watch_receipts.jsonl "$STAGE"/
chown spotv4bs:spotv4bs "$STAGE" "$STAGE"/*.jsonl
chmod 0750 "$STAGE"; chmod 0600 "$STAGE"/*.jsonl
T1=$(now); step "{\"step\":\"stage_copy\",\"seconds\":$(dur $T0 $T1)}"

T0=$(now)
scrub "$STAGE" --init-manifest > "$LOGS/stage_reseal.json"; RCS=$?
T1=$(now); step "{\"step\":\"stage_reseal\",\"rc\":$RCS,\"seconds\":$(dur $T0 $T1)}"
chown -R spotv4bs:spotv4bs "$STAGE/native_ledger_meta"
chmod 0700 "$STAGE/native_ledger_meta"; chmod 0600 "$STAGE/native_ledger_meta"/*
scrub "$STAGE" > "$LOGS/stage_scrub.json"; RCSS=$?
step "{\"step\":\"stage_scrub\",\"rc\":$RCSS}"

# per-file swap: natives out to OLDNATIVE, staged natives in
T0=$(now)
mkdir -m 0750 "$OLDNATIVE" "$OLDNATIVE/meta"
for f in "$LIVE"/native_pattern_lane_watch_receipts.part-*.jsonl "$LIVE"/native_pattern_lane_watch_receipts.jsonl; do
  [ -e "$f" ] || continue; mv "$f" "$OLDNATIVE"/
done
for f in segment_manifest.json receipt_index.sqlite3; do
  [ -e "$LIVE/native_ledger_meta/$f" ] && mv "$LIVE/native_ledger_meta/$f" "$OLDNATIVE/meta"/
done
for f in "$STAGE"/native_pattern_lane_watch_receipts.part-*.jsonl "$STAGE"/native_pattern_lane_watch_receipts.jsonl; do
  mv "$f" "$LIVE"/
done
mv "$STAGE/native_ledger_meta/segment_manifest.json" "$LIVE/native_ledger_meta"/
[ -e "$STAGE/native_ledger_meta/receipt_index.sqlite3" ] && mv "$STAGE/native_ledger_meta/receipt_index.sqlite3" "$LIVE/native_ledger_meta"/
chown spotv4bs:spotv4bs "$LIVE"/native_pattern_lane_watch_receipts*.jsonl "$LIVE/native_ledger_meta"/*
chmod 0600 "$LIVE"/native_pattern_lane_watch_receipts*.jsonl "$LIVE/native_ledger_meta"/*
T1=$(now); step "{\"step\":\"native_swap\",\"seconds\":$(dur $T0 $T1)}"

T0=$(now)
scrub "$LIVE" --anchor-dir "$ANCHOR" > "$LOGS/anchor_compare_before_advance.json"; RCA=$?
scrub "$LIVE" --anchor-dir "$ANCHOR" --advance-anchor > "$LOGS/anchor_advance.json"; RCB=$?
scrub "$LIVE" --anchor-dir "$ANCHOR" > "$LOGS/anchor_compare_final.json"; RCC=$?
T1=$(now); step "{\"step\":\"anchor_sequence\",\"compare_rc\":$RCA,\"advance_rc\":$RCB,\"final_rc\":$RCC,\"seconds\":$(dur $T0 $T1)}"

# ------------------------------------------------------------------- L3
echo "== L3 evidence =="
snapshot "$LIVE" "$LOGS/live_after_restore_snapshot.json"
"$PY" -B "$TOOLS/compare.py" "$LOGS/live_damaged_snapshot.json" "$LOGS/live_after_restore_snapshot.json" nonnative > "$LOGS/non_native_compare.json"
getfacl -p "$LIVE" > "$LOGS/live_dir_acl.after"
find "$LIVE" -maxdepth 1 -printf '%f|%y|%s|%T@|%i|%m|%u|%g\n' | sort > "$LOGS/live_dir_listing.after"

T0=$(now)
setpriv --reuid=spotv4bs --regid=spotv4bs --init-groups \
  env PYTHONPATH="$RELEASE/app" "$PY" -B "$TOOLS/append_test.py" "$LIVE" > "$LOGS/append_test.json"
RCAP=$?
T1=$(now); step "{\"step\":\"append_test\",\"rc\":$RCAP,\"seconds\":$(dur $T0 $T1)}"

# ------------------------------------------------------------------- L4
echo "== L4 rollback =="
FAILED="$WORK/.restore-failed-$(date -u +%Y%m%dT%H%M%SZ)"
T0=$(now)
mkdir -m 0750 "$FAILED" "$FAILED/meta"
for f in "$LIVE"/native_pattern_lane_watch_receipts.part-*.jsonl "$LIVE"/native_pattern_lane_watch_receipts.jsonl; do
  [ -e "$f" ] || continue; mv "$f" "$FAILED"/
done
for f in segment_manifest.json receipt_index.sqlite3; do
  [ -e "$LIVE/native_ledger_meta/$f" ] && mv "$LIVE/native_ledger_meta/$f" "$FAILED/meta"/
done
mv "$OLDNATIVE"/native_pattern_lane_watch_receipts*.jsonl "$LIVE"/
[ -e "$OLDNATIVE/meta/segment_manifest.json" ] && mv "$OLDNATIVE/meta/segment_manifest.json" "$LIVE/native_ledger_meta"/
[ -e "$OLDNATIVE/meta/receipt_index.sqlite3" ] && mv "$OLDNATIVE/meta/receipt_index.sqlite3" "$LIVE/native_ledger_meta"/
T1=$(now); step "{\"step\":\"rollback\",\"seconds\":$(dur $T0 $T1)}"
snapshot "$LIVE" "$LOGS/live_rolledback_snapshot.json"
"$PY" -B "$TOOLS/compare.py" "$LOGS/live_damaged_snapshot.json" "$LOGS/live_rolledback_snapshot.json" all > "$LOGS/rollback_compare.json"

# ------------------------------------------------------------------- L5
echo "== L5 shorter-than-anchor =="
L5="$WORK/l5"; L5A="$WORK/l5anchor"
rsync -aAX --delete "$BACKUP"/ "$L5"/
rm -f "$L5/native_ledger_meta/segment_manifest.json"
scrub "$L5" --init-manifest --anchor-dir "$L5A" > "$LOGS/l5_anchor_create.json"
rm -f "$L5/native_pattern_lane_watch_receipts.part-000081.jsonl" \
      "$L5/native_pattern_lane_watch_receipts.part-000082.jsonl"
rm -f "$L5/native_ledger_meta/segment_manifest.json" "$L5/native_ledger_meta/receipt_index.sqlite3"
scrub "$L5" --init-manifest > "$LOGS/l5_reseal_80.json"; RCL5I=$?
scrub "$L5" --anchor-dir "$L5A" > "$LOGS/l5_compare.json"; RCL5C=$?
scrub "$L5" --anchor-dir "$L5A" --advance-anchor > "$LOGS/l5_advance.json"; RCL5A=$?
scrub "$L5" --anchor-dir "$L5A" > "$LOGS/l5_compare_after.json"; RCL5F=$?
step "{\"step\":\"L5_shorter_than_anchor\",\"reseal_rc\":$RCL5I,\"compare_rc\":$RCL5C,\"advance_rc\":$RCL5A,\"final_rc\":$RCL5F}"

# ------------------------------------------------------------------- summary
"$PY" -B - "$WORK" <<'PY'
import json, os, sys
work = sys.argv[1]; logs = os.path.join(work, "logs")
def load(name):
    try: return json.load(open(os.path.join(logs, name)))
    except Exception as exc: return {"error": type(exc).__name__}
steps = [json.loads(l) for l in open(os.path.join(logs, "steps.jsonl")) if l.strip()]
summary = {
  "model": "SPOT_V4_NATIVE_LEDGER_RESTORE_DRILL_V2",
  "production_touched": False,
  "work": work,
  "steps": steps,
  "l1_reseal": load("l1_reseal.json"),
  "l1_scrub": load("l1_scrub.json"),
  "backup_verify": load("backup_verify.json"),
  "stage_reseal": load("stage_reseal.json"),
  "stage_scrub": load("stage_scrub.json"),
  "anchor_compare_before_advance": load("anchor_compare_before_advance.json"),
  "anchor_advance": load("anchor_advance.json"),
  "anchor_compare_final": load("anchor_compare_final.json"),
  "non_native_compare": load("non_native_compare.json"),
  "append_test": load("append_test.json"),
  "rollback_compare": load("rollback_compare.json"),
  "l5_reseal_80": load("l5_reseal_80.json"),
  "l5_compare": load("l5_compare.json"),
  "l5_advance": load("l5_advance.json"),
  "l5_compare_after": load("l5_compare_after.json"),
}
json.dump(summary, open(os.path.join(work, "drill-result.json"), "w"),
          indent=1, sort_keys=True)
print(json.dumps({k: summary[k] for k in
  ("non_native_compare", "append_test", "rollback_compare",
   "l5_compare", "l5_advance")}, indent=1, sort_keys=True))
PY

echo "== done: $OUT =="
if [ "$KEEP" -eq 0 ]; then echo "work kept at $WORK (remove manually)"; fi
exit 0
