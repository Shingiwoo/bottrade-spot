"""Verify and optionally stage an inert full WATCH v1.1 app under /opt.

Preflight is read-only by default and HOLDs on actual VPS without independent
approval. stage-source-only is a separately approved root-only transaction:
exact snapshot -> newly allocated temp -> exclusive rename (RENAME_NOREPLACE).
NEVER creates a venv, changes systemd/bridge/ledger or executes trading.
"""
from __future__ import annotations

import argparse
import ctypes
import errno
import hashlib
import json
import os
import shutil
from pathlib import Path, PurePosixPath
import stat
import uuid

ACTIVE_ID = "ae933d84a15888a24151c02f83310042b1e15a3d"
CANDIDATE_ID = "b6834f67acda092a53fa57bb9180762a8ad8f3fa"
RELEASES = Path("/opt/bottrade-spot/releases")
ORIGINAL = RELEASES / ACTIVE_ID / "app"
DESTINATION = RELEASES / CANDIDATE_ID
SNAPSHOT = Path("/mnt/spot/research/ops_audit_receipts/root/staging/l0-s8-watch-v11-full-app-source-20261021T1859WIB")
APPROVAL = Path("/etc/bottrade-spot-s8/watch-v11-source-only-approval.json")
MANIFEST_SHA = "30137c769fdc34a525c9aa67f8fa1c74f6a22b94897cc395d624e9f3cb60e6d0"
ORIGINAL_TREE_SHA = "39ceda87e8e2d7d806750c68220b094558a1d330b426fb81fd19830c08490982"
WATCH = "screener_v33/spot_v4/native_pattern_lane_watch_source_v1.py"
WATCH_V10 = "cd01a7bc1840d77dcbad3eeff99fa3e0689dfa056e5abc8e1e148112d6c36c20"
WATCH_V11 = "23612687888b6337fcb365c793fcae9e221993f30a0a5b9af9a9a99f1d791f7e"
COUNT = 2958
MAX_FILE_BYTES = 8_000_000
STAGING_PREFIX = ".s8-watch-v11-source-only-"
RENAME_NOREPLACE = 1
AT_FDCWD = -100


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def protected_dir(path: Path) -> None:
    if not path.is_absolute():
        raise ValueError("ABSOLUTE_ROOT_PATH_REQUIRED")
    for part in [*reversed(path.parents), path]:
        entry = part.lstat()
        if (not stat.S_ISDIR(entry.st_mode) or entry.st_uid != 0
            or entry.st_mode & 0o022):
            raise ValueError("UNTRUSTED_ROOT_DIRECTORY")


def guarded_file(path: Path, *, max_bytes=MAX_FILE_BYTES, private=False) -> bytes:
    st = path.lstat()
    if (not stat.S_ISREG(st.st_mode) or st.st_uid != 0
        or st.st_nlink != 1 or st.st_mode & 0o022
        or private and st.st_mode & 0o077
        or st.st_size > max_bytes or st.st_size < 0):
        raise ValueError("UNTRUSTED_SOURCE_OR_MANIFEST_FILE")
    with path.open("rb") as f:
        body = f.read(max_bytes + 1)
    after = path.lstat()
    if (len(body) != st.st_size or
        (after.st_ino, after.st_ctime_ns, after.st_mtime_ns, after.st_size) !=
        (st.st_ino, st.st_ctime_ns, st.st_mtime_ns, st.st_size)):
        raise ValueError("SOURCE_FILE_CHANGED_DURING_AUDIT")
    return body


def safe_rel(name: str) -> Path:
    if not name or "\x00" in name or "\\" in name:
        raise ValueError("BAD_SOURCE_MANIFEST_RELATIVE_PATH")
    pure = PurePosixPath(name)
    if (pure.is_absolute() or
        any(x in ("..", ".", "") for x in name.split("/"))):
        raise ValueError("BAD_SOURCE_MANIFEST_RELATIVE_PATH")
    return Path(name)


def collect(root: Path) -> dict[str, tuple[str, int]]:
    protected_dir(root)
    found = {}
    for folder, dirs, files in os.walk(root, followlinks=False):
        for d in dirs:
            p = Path(folder)/d
            meta = p.lstat()
            if (not stat.S_ISDIR(meta.st_mode) or meta.st_uid != 0 or
                meta.st_mode & 0o022):
                raise ValueError("UNTRUSTED_APP_SOURCE_DIRECTORY")
        for name in files:
            path = Path(folder)/name
            rel = path.relative_to(root).as_posix()
            safe_rel(rel)
            if rel in found or len(found) >= COUNT:
                raise ValueError("EXTRA_OR_DUPLICATE_SOURCE_ENTRY")
            body = guarded_file(path)
            found[rel] = (sha(body), stat.S_IMODE(path.lstat().st_mode))
    return found


def fingerprint(rows: dict[str, tuple[str, int]]) -> str:
    triple = sorted((name, digest, mode) for name,(digest,mode) in rows.items())
    return sha(json.dumps(triple, separators=(",", ":"), ensure_ascii=True).encode())


def review_source() -> dict:
    protected_dir(RELEASES)
    protected_dir(SNAPSHOT)
    protected_dir(ORIGINAL)
    if DESTINATION.exists() or DESTINATION.is_symlink():
        raise ValueError("CANDIDATE_RELEASE_ALREADY_EXISTS")
    original = collect(ORIGINAL)
    if len(original) != COUNT or fingerprint(original) != ORIGINAL_TREE_SHA:
        raise ValueError("IMMUTABLE_ORIGINAL_SOURCE_ROOT_CHANGED")
    raw = guarded_file(SNAPSHOT/"S8_FULL_APP_FILES.sha256.json", max_bytes=550_000, private=True)
    if sha(raw) != MANIFEST_SHA:
        raise ValueError("FULL_SOURCE_MANIFEST_SHA_MISMATCH")
    manifest = json.loads(raw)
    if (not isinstance(manifest,dict) or
        manifest.get("scope") != "FULL_APP_SOURCE_ONLY" or
        not isinstance(manifest.get("files"),dict)):
        raise ValueError("UNAPPROVED_FULL_SOURCE_MANIFEST")
    files = manifest["files"]
    if len(files) != COUNT or set(files) != set(original):
        raise ValueError("FULL_SOURCE_SET_NOT_IDENTICAL")
    receipt = json.loads(guarded_file(SNAPSHOT/"S8_INERT_APP_SNAPSHOT_RECEIPT.json",private=True))
    if (not isinstance(receipt,dict) or
        receipt.get("status") != "PASS_ISOLATED_COMPLETE_SOURCE_SNAPSHOT_ONLY"
        or receipt.get("deployment_authorized") is not False
        or receipt.get("no_venv") is not True
        or receipt.get("original_app_source_fingerprint_sha256") != ORIGINAL_TREE_SHA
        or receipt.get("changed_paths") != [WATCH]
        or receipt.get("candidate_app_file_count") != COUNT):
        raise ValueError("INERT_SNAPSHOT_PROVENANCE_INVALID")
    original_modes = receipt.get("file_modes_of_original_release")
    if (not isinstance(original_modes,dict)
        or original_modes != {name: mode for name,(_,mode) in original.items()}):
        raise ValueError("ORIGINAL_APP_FILE_MODES_DIFFER")
    snapshot = collect(SNAPSHOT/"app")
    if set(snapshot) != set(files):
        raise ValueError("PRIVATE_SNAPSHOT_HAS_EXTRA_OR_MISSING_FILES")
    expected_deltas=[]
    for name, digest in files.items():
        safe_rel(name)
        if not isinstance(digest,str) or len(digest)!=64 or not all(x in "0123456789abcdef" for x in digest):
            raise ValueError("INVALID_SOURCE_MANIFEST_DIGEST")
        if snapshot[name][0]!=digest:
            raise ValueError("STAGED_SOURCE_BYTES_MISMATCH_MANIFEST")
        if digest != original[name][0]:
            expected_deltas.append(name)
        if snapshot[name][1] != 0o600:
            raise ValueError("INERT_STAGE_MUST_HAVE_PRIVATE_NONEXECUTABLE_MODES")
    if expected_deltas != [WATCH] or original[WATCH][0] != WATCH_V10 or files[WATCH] != WATCH_V11:
        raise ValueError("NOT_ONE_REVIEWED_WATCH_DELTA")
    return {
        "source_status":"PASS_EXACT_FULL_SOURCE_MATCH",
        "files":COUNT,"unchanged":COUNT-1,
        "changed_paths":expected_deltas,
        "manifest_sha256":MANIFEST_SHA,
        "original_fingerprint":ORIGINAL_TREE_SHA,
        "candidate_release":str(DESTINATION),
        "mode_restore":original_modes,
        "manifest":raw,
    }


def approved(source: dict) -> bool:
    try:
        protected_dir(APPROVAL.parent)
        data = json.loads(guarded_file(APPROVAL,max_bytes=10_000,private=True))
        if not isinstance(data,dict):
            return False
    except (OSError,ValueError,TypeError):
        return False
    return (
        data.get("scope") == "ONLY_STAGE_NEW_INERT_FULL_APP_SOURCE_NO_VENV"
        and data.get("candidate_release_id") == CANDIDATE_ID
        and data.get("original_release_id") == ACTIVE_ID
        and data.get("manifest_sha256") == source["manifest_sha256"]
        and data.get("original_source_fingerprint") == ORIGINAL_TREE_SHA
        and data.get("allow_source_stage_only") is True
        and data.get("allow_venv") is False
        and data.get("allow_cutover") is False
        and data.get("allow_live_orders") is False
        and isinstance(data.get("independent_review_reference"),str)
        and len(data["independent_review_reference"].strip()) > 8
    )


def inspect() -> dict:
    status={"model":"SPOT_V4_L0_S8_WATCH_V11_INERT_SOURCE_ADMISSION_V1",
            "result":"HOLD_FULL_APP_SOURCE_ADMISSION_NOT_APPROVED",
            "source_verified":False,"operator_approval_verified":False,
            "source_stage_executed":False,"venv_created":False,
            "production_service_modified":False,"order_activity":False,
            "s8_release_approved":False,"deployment_authorized":False}
    if os.geteuid() != 0:
        status["result"]="HOLD_ROOT_REQUIRED"
        return status
    try:
        proof=review_source()
        status["source_verified"]=True
        status["source_file_count"]=proof["files"]
        status["unchanged_file_count"]=proof["unchanged"]
        status["one_changed_path"]=proof["changed_paths"]
        status["full_app_manifest_sha256"]=proof["manifest_sha256"]
        status["operator_approval_verified"]=approved(proof)
        status["result"]=(
            "PASS_INERT_SOURCE_ADMISSION_PREFLIGHT_ONLY"
            if status["operator_approval_verified"]
            else "HOLD_SEPARATE_ROOT_OPERATOR_APPROVAL_ABSENT"
        )
    except (OSError,ValueError,TypeError,json.JSONDecodeError) as error:
        status["result"]="HOLD_FULL_SOURCE_TRUST_OR_IDENTITY"
        status["blocker_code"]=str(error).split(":",1)[0][:85] if isinstance(error,ValueError) else type(error).__name__
    return status


def exclusive_publish(source: Path, destination: Path) -> None:
    """Linux renameat2 no-replace. Never silently overwrite an existing release."""
    libc = ctypes.CDLL(None, use_errno=True)
    try:
        method = libc.renameat2
    except AttributeError as error:
        raise OSError(errno.ENOSYS,"RENAME_NOREPLACE_UNAVAILABLE") from error
    method.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint]
    method.restype=ctypes.c_int
    status=method(AT_FDCWD,os.fsencode(source),AT_FDCWD,os.fsencode(destination),RENAME_NOREPLACE)
    if status != 0:
        err=ctypes.get_errno()
        raise OSError(err,os.strerror(err))


def stage_source_only() -> dict:
    report=inspect()
    if report["result"] != "PASS_INERT_SOURCE_ADMISSION_PREFLIGHT_ONLY":
        return report
    # Deliberately no fallback to unchecked rename or copytree into /opt.
    original = review_source()
    source_hashes = json.loads(original["manifest"])["files"]
    if not approved(original):
        raise ValueError("APPROVAL_CHANGED_BEFORE_SOURCE_STAGE")
    tmp=RELEASES/(STAGING_PREFIX+uuid.uuid4().hex)
    tmp.mkdir(mode=0o700)
    published=False
    try:
        out=tmp/"app"
        out.mkdir(mode=0o700)
        for rel, expected in sorted(original["mode_restore"].items()):
            safe_rel(rel)
            dest=out/rel
            dest.parent.mkdir(parents=True,exist_ok=True,mode=0o755)
            source_file=SNAPSHOT/"app"/rel
            body=guarded_file(source_file)
            if sha(body) != source_hashes[rel]:
                raise ValueError("SNAPSHOT_CHANGED_DURING_STAGE")
            fd=os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
            with os.fdopen(fd,"wb") as handle:
                handle.write(body)
            os.chmod(dest,expected)
        dst=tmp/"S8_FULL_APP_FILES.sha256.json"
        fd=os.open(dst,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,"wb") as handle:
            handle.write(original["manifest"])
        proof={"scope":"INERT_SOURCE_ONLY_NO_RUNTIME_CUTOVER",
               "candidate_release_id":CANDIDATE_ID,
               "source_manifest_sha256":MANIFEST_SHA,
               "rollback_exercised":False,
               "venv_created":False,"deployment_authorized":False}
        fd=os.open(tmp/"S8_INERT_SOURCE_ADMISSION.json",
                   os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,"w") as handle:
            json.dump(proof,handle,sort_keys=True)
            handle.write("\n")
        # Verify full file set and the intended original mode restoration.
        actual=collect(out)
        expected_files=source_hashes
        if len(actual)!=COUNT or any(
            actual[name]!=(digest,original["mode_restore"][name])
            for name,digest in expected_files.items()
        ):
            raise ValueError("RESTORED_SOURCE_BYTES_OR_MODES_MISMATCH")
        os.chmod(out,0o755)
        os.chmod(tmp,0o755)
        exclusive_publish(tmp,DESTINATION)
        published=True
        report["result"]="PASS_INERT_FULL_SOURCE_ONLY_STAGED_NO_CUTOVER"
        report["source_stage_executed"]=True
        return report
    finally:
        if not published and tmp.is_dir() and not tmp.is_symlink():
            # Fresh random path created exclusively in this transaction.
            shutil.rmtree(tmp)


def main() -> int:
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mode", choices=("preflight","stage-source-only"),
                   default="preflight")
    a=p.parse_args()
    result = inspect() if a.mode=="preflight" else stage_source_only()
    print(json.dumps(result,sort_keys=True))
    return 0 if result["result"].startswith("PASS_") else 2


if __name__=="__main__":
    raise SystemExit(main())
