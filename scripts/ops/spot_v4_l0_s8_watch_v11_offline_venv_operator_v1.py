"""Opt-in root operator VENV-ONLY installer for a separately staged FULL release.

The existing 21-Python-file WATCH overlay is NOT a complete executable app.
No service/bridge/Web cutover is implemented. On current VPS --preflight HOLD.
Never invoke --execute-venv-only until independent L0/S8 release-specific root
source and operator approval artefacts have been reviewed/created.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import time

RELEASES = Path("/opt/bottrade-spot/releases")
PLAN = Path("/mnt/spot/research/ops_audit_receipts/root/staging/"
            "l0-s8-watch-v11-install-plan-20261021T1710WIB")
WHEELS = Path("/mnt/spot/research/ops_audit_receipts/root/staging/"
              "p2a_g1b_micro_candidate_20261019T101000Z/wheels")
APPROVAL = Path("/etc/bottrade-spot-s8/watch-v11-venv-only-approval.json")
BASE_PYTHON = Path("/usr/bin/python3.14")
BASE_PYTHON_SHA = "52e0a13e60a981d8c4b6478be2ba5176f69da07948a056bf49cf6f077e30cb41"
PLAN_SHA = "9826991850c5d9943b5253b3cc5d74139dfb5f2596ab1d9a2e163e8cd6076367"
LOCK_SHA = "23349bddfed5ded94158d7887417f47ecd2dc43a5fd9f81c9f46c689bd3ff921"
RELEASE_ID = "b6834f67acda092a53fa57bb9180762a8ad8f3fa"
ACTIVE_RELEASE_ID = "ae933d84a15888a24151c02f83310042b1e15a3d"
NATIVE_WATCH = "screener_v33/spot_v4/native_pattern_lane_watch_source_v1.py"
WATCH_SHA = "23612687888b6337fcb365c793fcae9e221993f30a0a5b9af9a9a99f1d791f7e"
HEX = re.compile(r"[a-f0-9]{64}\Z")
MAX_SOURCE_FILES = 6000
MIN_SOURCE_FILES = 2500
MAX_SOURCE_SIZE = 50_000_000


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _reg(path: Path, *, limit=MAX_SOURCE_SIZE, private=False) -> bytes:
    st = path.lstat()
    if (not stat.S_ISREG(st.st_mode) or st.st_uid != 0 or st.st_nlink != 1
        or st.st_mode & 0o022 or st.st_size > limit
        or (private and st.st_mode & 0o077)):
        raise ValueError("UNTRUSTED_OPERATOR_INPUT")
    data=path.read_bytes()
    if len(data) != st.st_size:
        raise ValueError("OPERATOR_INPUT_RACE")
    return data


def _root_dir(path: Path, *, private=False) -> None:
    if not path.is_absolute():
        raise ValueError("ABSOLUTE_TRUSTED_RELEASE_DIR_REQUIRED")
    for directory in list(path.parents)[::-1] + [path]:
        st=directory.lstat()
        if (not stat.S_ISDIR(st.st_mode) or st.st_uid != 0
            or st.st_mode & 0o022
            or (private and directory == path and st.st_mode & 0o077)):
            raise ValueError("UNTRUSTED_RELEASE_DIRECTORY_ANCESTOR")


def _safe_app_rel(raw: str) -> Path:
    if not raw or "\x00" in raw or "\\" in raw:
        raise ValueError("UNSAFE_SOURCE_MANIFEST_PATH")
    rel=Path(raw)
    if rel.is_absolute() or any(x in ("", ".", "..") for x in raw.split("/")):
        raise ValueError("UNSAFE_SOURCE_MANIFEST_PATH")
    return rel


def _full_app_manifest(app: Path) -> str:
    """Attest all source bytes, not only 21 overlay imports."""
    manifest_path=app.parent / "S8_FULL_APP_FILES.sha256.json"
    content=_reg(manifest_path, limit=800_000, private=True)
    obj=json.loads(content)
    if not isinstance(obj,dict) or obj.get("scope") != "FULL_APP_SOURCE_ONLY":
        raise ValueError("UNREVIEWED_FULL_APP_MANIFEST")
    rows=obj.get("files")
    if not isinstance(rows,dict) or not MIN_SOURCE_FILES <= len(rows) <= MAX_SOURCE_FILES:
        raise ValueError("INCOMPLETE_FULL_APP_SOURCE_TREE")
    paths=set()
    for name,expected in rows.items():
        rel=_safe_app_rel(name)
        if not isinstance(expected,str) or not HEX.fullmatch(expected):
            raise ValueError("BAD_FULL_APP_FILE_HASH")
        file=app / rel
        if _sha(_reg(file)) != expected:
            raise ValueError("SOURCE_FILE_HASH_MISMATCH")
        paths.add(name)
    found=set()
    for folder,subdirs,files in os.walk(app,followlinks=False):
        for d in subdirs:
            st=(Path(folder)/d).lstat()
            if not stat.S_ISDIR(st.st_mode) or st.st_uid != 0 or st.st_mode & 0o022:
                raise ValueError("UNTRUSTED_APP_SUBDIR")
        for f in files:
            relative=str((Path(folder)/f).relative_to(app))
            found.add(relative)
    if found != paths:
        raise ValueError("UNDECLARED_OR_MISSING_FULL_APP_FILES")
    return _sha(content)


def _plan_and_wheel_input() -> dict:
    _root_dir(PLAN,private=True)
    _root_dir(WHEELS,private=True)
    data=_reg(PLAN/"S8_SOURCE_ONLY_INSTALLER_PLAN.json",private=True)
    req=_reg(PLAN/"s8-wheel-requirements.hashes.txt",private=True)
    if _sha(data) != PLAN_SHA or _sha(req) != LOCK_SHA:
        raise ValueError("PLANNED_INSTALLER_INPUT_HASH_MISMATCH")
    plan=json.loads(data)
    if (plan.get("status") != "PASS_OFFLINE_INSTALLER_PLAN_ONLY_NO_EXECUTABLE_RELEASE"
        or plan.get("candidate_release_id") != RELEASE_ID
        or plan.get("candidate_final_release_path") != str(RELEASES/RELEASE_ID)
        or plan.get("deployment_authorized") is not False
        or plan.get("pip_executed") is not False
        or plan.get("venv_created") is not False
        or plan.get("watch_v11_sha256") != WATCH_SHA
        or plan.get("wheel_file_count") != 18
        or plan.get("wheel_hash_requirements_sha256") != LOCK_SHA):
        raise ValueError("UNTRUSTED_PLAN_OR_RELEASE_IDENTITY")
    wheel_hashes=plan.get("wheel_sha256_by_filename",{})
    if not isinstance(wheel_hashes,dict) or len(wheel_hashes) != 18:
        raise ValueError("WRONG_WHEEL_SET")
    wheel_set={p.name for p in WHEELS.iterdir()}
    if wheel_set != set(wheel_hashes):
        raise ValueError("MISSING_OR_EXTRA_WHEEL")
    for name,expected in wheel_hashes.items():
        _safe_app_rel(name)
        if not HEX.fullmatch(str(expected)) or _sha(_reg(WHEELS/name)) != expected:
            raise ValueError("PINNED_WHEEL_BINARY_CHANGED")
    return plan


def _approval(manifest_sha: str) -> None:
    _root_dir(APPROVAL.parent)
    raw=_reg(APPROVAL,private=True)
    data=json.loads(raw)
    if (data.get("scope") != "ONLY_CREATE_NEW_VENV_NO_RUNTIME_CUTOVER"
        or data.get("release_id") != RELEASE_ID
        or data.get("original_release_id") != ACTIVE_RELEASE_ID
        or data.get("full_app_manifest_sha256") != manifest_sha
        or data.get("offline_plan_sha256") != PLAN_SHA
        or data.get("wheel_lock_sha256") != LOCK_SHA
        or data.get("allow_create_venv_only") is not True
        or data.get("allow_trading") is not False
        or data.get("allow_systemd_cutover") is not False
        or not data.get("independent_review_reference")):
        raise ValueError("INDEPENDENT_VENV_ONLY_APPROVAL_NOT_VERIFIED")


def inspect(*, target: Path = RELEASES/RELEASE_ID,
            need_approval: bool = True) -> dict:
    report={"model":"SPOT_V4_L0_S8_WATCH_V11_OFFLINE_VENV_OPERATOR_V1",
            "result":"HOLD_FULL_EXECUTABLE_SOURCE_OR_APPROVAL_MISSING",
            "target_release":str(target),
            "venv_installed":False,"production_cutover":False,
            "orders":0,"deployment_authorized":False}
    if os.geteuid()!=0:
        report["result"]="HOLD_ROOT_OPERATOR_REQUIRED"
        return report
    try:
        if target != RELEASES/RELEASE_ID:
            raise ValueError("TARGET_MUST_BE_NEW_PINNED_IMMUTABLE_RELEASE")
        _root_dir(RELEASES)
        _plan_and_wheel_input()
        if _sha(_reg(BASE_PYTHON)) != BASE_PYTHON_SHA:
            raise ValueError("UNREVIEWED_PYTHON_INTERPRETER")
        _root_dir(target)
        _root_dir(target/"app")
        manifest_sha=_full_app_manifest(target/"app")
        if _sha(_reg(target/"app"/NATIVE_WATCH)) != WATCH_SHA:
            raise ValueError("REVIEWED_WATCH_BUILDER_NOT_PRESENT")
        if (target/"venv").exists() or (target/"venv").is_symlink():
            raise ValueError("VENV_ALREADY_EXISTS_NO_OVERWRITE")
        if need_approval:
            _approval(manifest_sha)
        report["result"]="PASS_VENV_ONLY_OPERATOR_PREFLIGHT_NOT_DEPLOYMENT_AUTHORITY"
        report["full_app_manifest_sha256"]=manifest_sha
    except (OSError,ValueError,KeyError,TypeError,json.JSONDecodeError) as err:
        report["result"]="HOLD_NEW_FULL_SOURCE_OR_INDEPENDENT_OPERATOR_APPROVAL"
        report["blocker_code"]=str(err).split(":",1)[0][:90] if isinstance(err,ValueError) else type(err).__name__
    return report


def _run(argv: list[str],env:dict[str,str],*,timeout:int) -> None:
    result=subprocess.run(argv,env=env,check=False,timeout=timeout,
                          stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    if result.returncode != 0:
        raise RuntimeError("OFFLINE_INSTALL_SUBPROCESS_FAILED")


def install_venv_only() -> dict:
    state=inspect()
    if state["result"]!="PASS_VENV_ONLY_OPERATOR_PREFLIGHT_NOT_DEPLOYMENT_AUTHORITY":
        return state
    target=RELEASES/RELEASE_ID
    venv=target/"venv"
    env={"PATH":"/usr/bin:/bin","HOME":"/nonexistent","LANG":"C.UTF-8",
         "PIP_CONFIG_FILE":"/dev/null","PIP_NO_INDEX":"1",
         "PIP_DISABLE_PIP_VERSION_CHECK":"1",
         "PYTHONNOUSERSITE":"1","PYTHONDONTWRITEBYTECODE":"1"}
    # Single-purpose mutation ONLY after independent authorization and exact
    # full-app source + offline wheel hash validation; never bridge/service.
    if venv.exists() or venv.is_symlink():
        raise ValueError("VENV_ALREADY_EXISTS")
    try:
        _run([str(BASE_PYTHON),"-I","-m","venv","--copies",str(venv)],
             env,timeout=100)
        if (venv/"lib64").is_symlink():
            if os.readlink(venv/"lib64") != "lib":
                raise ValueError("UNEXPECTED_VENV_INTERNAL_ALIAS")
            (venv/"lib64").unlink()
        _run([str(venv/"bin/python"),"-I","-m","pip","--isolated","install",
              "--no-index","--find-links",str(WHEELS),
              "--only-binary=:all:","--require-hashes","--no-deps",
              "--no-cache-dir","--no-compile","-r",
              str(PLAN/"s8-wheel-requirements.hashes.txt")],
             env,timeout=180)
        _run([str(venv/"bin/python"),"-I","-m","pip","--isolated","check"],
             env,timeout=40)
        if (venv/"pyvenv.cfg").read_text().lower().find(
                "include-system-site-packages = true") >= 0:
            raise ValueError("SYSTEM_SITE_PACKAGES_FORBIDDEN")
        wrong=[]
        for f in (venv/"bin").iterdir():
            if f.is_file():
                with f.open("rb") as fp:
                    first=fp.readline(400)
                if first.startswith(b"#!") and not first[2:].strip().decode(
                        "utf-8","replace").startswith(str(venv/"bin")+"/"):
                    wrong.append(f.name)
        if wrong:
            raise ValueError("NEW_VENV_HAS_STALE_WRAPPERS")
        provenance=venv/"S8_VENV_ONLY_INSTALL_PROVENANCE.json"
        provenance.write_text(json.dumps({
            "scope":"VENV_ONLY_NEVER_PRODUCTION_CUTOVER",
            "release_id":RELEASE_ID,"wheel_lock_sha256":LOCK_SHA,
            "plan_sha256":PLAN_SHA,"base_python_sha256":BASE_PYTHON_SHA,
            "verified_wrapper_count":"all_detected","systemd_cutover":False,
            "s8_release_approved":False},sort_keys=True)+"\n")
        provenance.chmod(0o600)
        state["result"]="PASS_VENV_ONLY_INSTALLED_STILL_NO_S8_DEPLOYMENT_AUTHORITY"
        state["venv_installed"]=True
        return state
    except BaseException:
        if venv.is_dir() and not venv.is_symlink():
            failed=target/(".failed-venv-"+str(int(time.time())))
            if not failed.exists():
                venv.rename(failed)  # forensic quarantine; never purge source
        raise


def main() -> int:
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mode",choices=("preflight","execute-venv-only"),
                   default="preflight")
    a=p.parse_args()
    result=inspect() if a.mode=="preflight" else install_venv_only()
    print(json.dumps(result,sort_keys=True))
    return 0 if result["result"].startswith("PASS_") else 2


if __name__ == "__main__":
    raise SystemExit(main())
