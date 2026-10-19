#!/usr/bin/env python3
"""Read-only verification of root-only source + wheelhouse + offline venv.

Never launches Micro Sonar, touches original app/venv or makes network requests.
A clean offline match cannot authorize original service integration or G1B
shared IP request budget. Receipt is written only to protected staging.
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
from typing import Any, Mapping

from scripts.ops.spot_v4_p2a_g1b_micro_offline_candidate_stage_v1 import (
    EXPECTED, EXPECTED_TREE, LOCK, digest, trusted_destination,
)

MODEL = "SPOT_V4_P2A_G1B_MICRO_OFFLINE_CANDIDATE_VERIFY_V1"
EXTRA_ALLOWED = frozenset({"iniconfig","packaging","pip","pluggy","pygments"})
EXPECTED_SOURCE_COUNT = 426
EXPECTED_WHEEL_COUNT = 18


def parse_lock(content: bytes) -> dict[str, str]:
    result = {}
    for raw in content.decode("utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if not re.fullmatch(r"[A-Za-z0-9_.-]+==[A-Za-z0-9.!+_-]+", line):
            raise ValueError("UNSUPPORTED_LOCK_SPECIFIER")
        k,v=line.split("==",1)
        k=k.lower().replace("_","-").replace(".","-")
        if k in result:
            raise ValueError("DUPLICATE_LOCK_DEPENDENCY")
        result[k]=v
    if not result:
        raise ValueError("LOCK_EMPTY")
    return result


def verify_pin_set(locked: Mapping[str, str], installed: Mapping[str, str],
                   prefix_matches: bool, pip_check_pass: bool) -> dict[str, Any]:
    missing=sorted(set(locked)-set(installed))
    mismatch=sorted((k,locked[k],installed[k]) for k in locked if k in installed and locked[k]!=installed[k])
    extra=sorted(set(installed)-set(locked))
    pinned_ok=(not missing and not mismatch and prefix_matches and pip_check_pass
               and set(extra).issubset(EXTRA_ALLOWED) and len(locked)==13)
    return {
        "lock_pin_count":len(locked), "installed_distribution_count":len(installed),
        "missing":missing, "version_mismatches":mismatch,
        "extra_runtime_packages":extra,
        "all_13_lock_pins_exact":not missing and not mismatch and len(locked)==13,
        "isolated_prefix_verified":prefix_matches,
        "offline_pip_check_pass":pip_check_pass,
        "dependency_validation_pass":pinned_ok,
        "production_execution_approved":False,
        "can_enable_observer":False,
        "new_binance_requests":0,
        "shared_ip_new_budget":0,
    }


def guarded_file(root: Path, relative: str, sha: str) -> None:
    p=root/relative
    if p.is_symlink() or not p.is_file() or not p.resolve().is_relative_to(root.resolve()):
        raise ValueError("STAGE_SYMLINK_OR_FILE_MISSING")
    if p.stat().st_uid != 0 or p.stat().st_mode & 0o077:
        raise ValueError("STAGED_BYTES_NOT_ROOT_PRIVATE")
    if digest(p.read_bytes())!=sha:
        raise ValueError("STAGED_BYTES_SHA_DRIFT")


def _subprocess(command: list[str]) -> bytes:
    proc=subprocess.run(
        command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        check=False, timeout=25, env={
            "PATH":"/usr/bin:/bin","HOME":"/root","PYTHONNOUSERSITE":"1",
            "PIP_CONFIG_FILE":"/dev/null","PIP_NO_INDEX":"1",
            "PIP_DISABLE_PIP_VERSION_CHECK":"1","PYTHONDONTWRITEBYTECODE":"1",
        })
    if proc.returncode or len(proc.stdout)>500_000:
        raise ValueError("OFFLINE_VENV_VALIDATION_FAILED")
    return proc.stdout


def verify(stage: Path) -> dict[str, Any]:
    # Read-only; never creates a new root or accepts a path outside staging.
    if not re.fullmatch(r"p2a_g1b_micro_candidate_20[0-9]{6}T[0-9]{6}Z", stage.name):
        raise ValueError("STAGE_NAME_INVALID")
    expected_root=Path("/mnt/spot/research/ops_audit_receipts/root/staging")
    if stage.parent.resolve()!=expected_root.resolve():
        raise ValueError("STAGE_OUTSIDE_PROTECTED_ROOT")
    if stage.is_symlink() or not stage.is_dir() or stage.stat().st_uid!=0:
        raise ValueError("STAGE_NOT_ROOT_DIRECTORY")
    if stage.stat().st_mode & 0o077:
        raise ValueError("STAGE_PRIVACY_MISSING")
    manifest=json.loads((stage/"source_manifest.json").read_text())
    if (manifest.get("model")!="SPOT_V4_P2A_G1B_MICRO_OFFLINE_SOURCE_AND_WHEEL_STAGE_V1"
            or manifest.get("pinned_micro_commit")!=EXPECTED
            or manifest.get("pinned_micro_tree")!=EXPECTED_TREE
            or not manifest.get("micro_source_git_clean")):
        raise ValueError("SOURCE_MANIFEST_UNTRUSTED")
    source=manifest.get("source_sha256")
    wheels=manifest.get("wheel_sha256")
    if (not isinstance(source,dict) or not isinstance(wheels,dict)
            or len(source)!=EXPECTED_SOURCE_COUNT or len(wheels)!=EXPECTED_WHEEL_COUNT):
        raise ValueError("MANIFEST_COUNTS_UNEXPECTED")
    for rel,sha in source.items():
        guarded_file(stage/"source",rel,sha)
    for rel,sha in wheels.items():
        guarded_file(stage/"wheels",rel,sha)
    for directory in ("source","source/scripts","source/screener_v33","wheels"):
        p=stage/directory
        if p.is_symlink() or not p.is_dir() or p.stat().st_uid!=0 or p.stat().st_mode & 0o077:
            raise ValueError("ROOT_PRIVATE_SOURCE_DIRECTORY_INVALID")
    # Pure code compilation, NO module import or side effects.
    compiled=0
    for relative in source:
        if relative.endswith(".py"):
            compile((stage/"source"/relative).read_bytes(),relative,"exec")
            compiled+=1
    if compiled==0:
        raise ValueError("PYTHON_SOURCE_UNVERIFIED")
    venv=stage/"venv"
    if venv.is_symlink() or not (venv/"pyvenv.cfg").is_file():
        raise ValueError("ISOLATED_VENV_MISSING")
    py=venv/"bin/python"
    code=(
        "import json,sys,importlib.metadata as m;"
        "print(json.dumps({'prefix':sys.prefix,'base_prefix':sys.base_prefix,"
        "'installed':{d.metadata.get('Name','').lower().replace('_','-').replace('.','-'):d.version "
        "for d in m.distributions()}},sort_keys=True))"
    )
    metadata=json.loads(_subprocess([str(py),"-I","-B","-c",code]))
    prefix=metadata.get("prefix")
    installed=metadata.get("installed")
    if not isinstance(installed,dict):
        raise ValueError("INVALID_INSTALLED_METADATA")
    check=_subprocess([str(py),"-I","-B","-m","pip","check"])
    locked=parse_lock((stage/"source"/LOCK).read_bytes())
    validation=verify_pin_set(locked,installed,
                              prefix==str(venv) and metadata["base_prefix"]!=prefix,
                              b"No broken requirements found" in check)
    if not validation["dependency_validation_pass"]:
        raise ValueError("OFFLINE_DEPENDENCY_VALIDATION_HOLD")
    return {
        "model":MODEL,"status":"PASS_OFFLINE_SOURCE_AND_DEPENDENCIES_HOLD_PRODUCTION",
        "source_manifest_sha256":digest((stage/"source_manifest.json").read_bytes()),
        "source_count":len(source),"compiled_python_files":compiled,
        "wheel_count":len(wheels),"dependency":validation,
        "root_private_stage":True,
        "wheel_origin_signed_or_supply_chain_verified":False,
        "runtime_data_and_external_side_effects_verified":False,
        "source_has_kernel_immutable_attribute":False,
        "production_source_root_switched":False,
        "production_venv_untouched":True,
        "g1b_shared_ip_budget_approved":False,
        "live_canary_authorized":False,
        "new_ip":False,"new_binance_requests":0,
        "four_coin_pilot_authorized":False,
        "decision_authority":"NONE",
        "ready_mutation":False,"paper_mutation":False,
        "be_mutation":False,"live_order_change":False,
    }


def main() -> int:
    parser=argparse.ArgumentParser()
    parser.add_argument("--stage",type=Path,required=True)
    args=parser.parse_args()
    try:
        result=verify(args.stage)
        receipt=args.stage/"offline_verification.json"
        fd=os.open(receipt,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,"w") as out:
            json.dump(result,out,sort_keys=True,indent=2)
            out.write("\n")
            out.flush()
            os.fsync(out.fileno())
    except (OSError,ValueError,KeyError,TypeError,SyntaxError,subprocess.TimeoutExpired) as exc:
        print(json.dumps({"model":MODEL,"status":"HOLD_OFFLINE_ATTESTATION_INVALID",
                          "error_class":type(exc).__name__,
                          "live_canary_authorized":False,"new_binance_requests":0}))
        return 2
    print(json.dumps({"model":MODEL,"status":result["status"],
                      "compiled_source":result["compiled_python_files"],
                      "pin_count":result["dependency"]["lock_pin_count"],
                      "installed_count":result["dependency"]["installed_distribution_count"],
                      "extra":result["dependency"]["extra_runtime_packages"],
                      "receipt_sha256":digest(receipt.read_bytes()),
                      "live_canary_authorized":False,"new_binance_requests":0},sort_keys=True))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
