"""Read-only L0/S8 WATCH v1.1 source preapproval and recovery inventory.

No installer, stage-source-only, service restart, approval issuing, network,
secret reads, receipt mutation or rollback execution. PASS is not produced:
OS signed-order incapability and tested recovery are independent blockers.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess

from spot_v4_l0_s8_watch_v11_full_app_inert_release_admission_v1 import (
    review_source, approved,
    ACTIVE_ID, CANDIDATE_ID, DESTINATION,
)

ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
ORIGINAL = Path("/opt/bottrade-spot/releases") / ACTIVE_ID
LEDGER = ROOT / "research/spot_v4_unified_opportunity_v1/native_pattern_lane_watch_receipts.jsonl"
BRIDGE = ROOT / "app/screener_v33/spot_v4/native_watch_active_bs_bridge_v1.py"
WEB_READER = ROOT / "presentation/current/spot_v4_web/native_watch_read_model.py"
ORIGINAL_WATCH = ORIGINAL / "app/screener_v33/spot_v4/native_pattern_lane_watch_source_v1.py"
VENV_CONFIG = ORIGINAL / "venv/pyvenv.cfg"
VENV_PYTHON = ORIGINAL / "venv/bin/python"
BRIDGE_SHA = "72bebdbc852b51958e7cc8bd8be845ed2552f3e3da476cadf62c494a260eb542"
READER_SHA = "84c4b9d0d097120f73edcaafe58c8c07d20f89839f6917ad9f836c852283d1c8"
WRITER_V10_SHA = "cd01a7bc1840d77dcbad3eeff99fa3e0689dfa056e5abc8e1e148112d6c36c20"
UNITS = {
    "spot-v4-unified-bs-v1.timer": "timer",
    "spot-v4-canonical-signal-dev-paper-v1.timer": "timer",
    "fresh-rotation-web.service": "web",
    "webanalisa.service": "disabled",
    "spot-v4-unified-bs-v1.service": "writer",
}
FIELDS = (
    "ActiveState", "UnitFileState", "User", "NoNewPrivileges",
    "PrivateNetwork", "IPAddressDeny", "RestrictAddressFamilies",
    "FragmentPath", "DropInPaths",
)
MAX_LEDGER_BYTES = 25_000_000
OUTPUT_ROOT = Path("/mnt/spot/research/ops_audit_receipts/root")


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _root_file(path: Path, *, max_size=MAX_LEDGER_BYTES,
               private=False) -> tuple[str, bytes]:
    # Deliberately no .resolve(), which could hide symlink substitutions.
    st = path.lstat()
    if (not stat.S_ISREG(st.st_mode) or st.st_uid != 0 or st.st_nlink != 1
        or st.st_mode & 0o022 or (private and st.st_mode & 0o077)
        or not 0 < st.st_size <= max_size):
        raise ValueError("ROOT_TRUSTED_FILE_ATTESTATION_FAILED")
    data = path.read_bytes()
    after = path.lstat()
    if (len(data) != st.st_size or
        (st.st_ino, st.st_mtime_ns, st.st_ctime_ns, st.st_size) !=
        (after.st_ino, after.st_mtime_ns, after.st_ctime_ns, after.st_size)):
        raise ValueError("RECOVERY_INPUT_CHANGED_DURING_REVIEW")
    return _sha(data), data


def _unit(name: str) -> dict[str,str]:
    if name not in UNITS:
        raise ValueError("UNLISTED_SYSTEMD_UNIT")
    argv = ["systemctl", "show", name, "--no-pager"]
    for field in FIELDS:
        argv.extend(["-p", field])
    process = subprocess.run(
        argv, check=False, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        text=True, timeout=9,
    )
    if process.returncode != 0:
        raise ValueError("REQUIRED_SYSTEMD_METADATA_UNAVAILABLE")
    values={}
    for line in process.stdout.splitlines():
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key in FIELDS:
            values[key] = value
    required = {"ActiveState", "UnitFileState", "FragmentPath"}
    if name == "spot-v4-unified-bs-v1.service":
        required |= {
            "User", "NoNewPrivileges", "PrivateNetwork",
            "IPAddressDeny", "RestrictAddressFamilies",
        }
    if any(key not in values for key in required):
        raise ValueError("MISSING_REQUIRED_SYSTEMD_PROPERTY")
    # systemctl omits unsupported service properties for timer units.
    return {key: values.get(key, "") for key in FIELDS}


def _unit_inventory() -> tuple[dict[str,dict], list[str]]:
    inventory={}
    blockers=[]
    for name, kind in UNITS.items():
        props=_unit(name)
        if kind == "timer":
            if props["ActiveState"] != "active" or props["UnitFileState"] != "enabled":
                raise ValueError("LEGACY_TIMER_NOT_ACTIVE_ENABLED")
        elif kind == "web":
            if props["ActiveState"] != "active" or props["UnitFileState"] != "enabled":
                raise ValueError("BOTTRADE_WEB_RUNTIME_NOT_PRESERVED")
        elif kind == "disabled":
            if props["ActiveState"] != "inactive" or props["UnitFileState"] != "disabled":
                raise ValueError("WEBANALISA_MUST_REMAIN_OFF")
        elif kind == "writer":
            # Writer is timer-fired; transient "activating" is not a change.
            if props["UnitFileState"] != "static":
                raise ValueError("WRITER_SERVICE_UNIT_FILE_STATE_DRIFT")
            if props["User"] in ("", "root") or props["PrivateNetwork"] != "yes":
                blockers.append("ACTIVE_WRITER_HAS_NO_NONROOT_NETWORK_CAPABILITY_BOUNDARY")
            if props["NoNewPrivileges"] != "yes":
                blockers.append("ACTIVE_WRITER_NO_NEW_PRIVILEGES_NOT_ENABLED")
            if props["IPAddressDeny"] not in ("any",):
                blockers.append("ACTIVE_WRITER_IP_EGRESS_NOT_DENIED")
            if props["RestrictAddressFamilies"] != "AF_UNIX":
                blockers.append("ACTIVE_WRITER_AF_UNIX_ONLY_NOT_ENFORCED")
        path=Path(props["FragmentPath"])
        digest,_ = _root_file(path, max_size=100_000)
        drops=[]
        for drop in props["DropInPaths"].split():
            extra=Path(drop)
            drop_sha,_ = _root_file(extra, max_size=100_000)
            drops.append({"path":str(extra),"sha256":drop_sha})
        inventory[name] = {
            "fragment_path":str(path), "fragment_sha256":digest,
            "dropins": drops, "unit_state":props["UnitFileState"],
            "active_state":props["ActiveState"],
            # Sanitized explicit security metadata only; NEVER read EnvFile.
            "security": {
                k:props[k] for k in
                ("User","PrivateNetwork","NoNewPrivileges",
                 "IPAddressDeny","RestrictAddressFamilies")
                if kind == "writer"
            },
        }
    return inventory,blockers


def _recovery_artifacts() -> dict:
    if DESTINATION.exists() or DESTINATION.is_symlink():
        raise ValueError("NEW_CANDIDATE_EXISTS_REEVALUATE")
    bridge_sha,_ = _root_file(BRIDGE,max_size=300_000)
    writer_sha,_ = _root_file(ORIGINAL_WATCH,max_size=300_000)
    reader_sha,_ = _root_file(WEB_READER,max_size=300_000)
    if (bridge_sha != BRIDGE_SHA or writer_sha != WRITER_V10_SHA
        or reader_sha != READER_SHA):
        raise ValueError("ACTIVE_BRIDGE_WRITER_OR_READER_SHA_CHANGED")
    cfg_sha,cfg = _root_file(VENV_CONFIG,max_size=20000)
    if b"include-system-site-packages = true" in cfg.lower():
        raise ValueError("ACTIVE_RECOVERY_VENV_LEAKS_GLOBAL_PACKAGES")
    if not VENV_PYTHON.is_file():
        raise ValueError("ORIGINAL_RECOVERY_PYTHON_UNAVAILABLE")
    ledger_sha,raw = _root_file(LEDGER,private=True)
    if not raw.endswith(b"\n"):
        raise ValueError("INCOMPLETE_LEDGER_LAST_RECORD")
    last = raw.rstrip(b"\n").split(b"\n")[-1]
    row=json.loads(last)
    if (not isinstance(row,dict) or row.get("schema_version")!="1.0.0"
        or row.get("single_canonical_owner_preserved") is not True
        or not row.get("receipt_id") or not row.get("evaluated_at")):
        raise ValueError("LEGACY_NATIVE_WATCH_RECEIPT_CONTRACT_CHANGED")
    return {
        "active_release_id":ACTIVE_ID,
        "active_bridge_sha256":bridge_sha,
        "active_watch_builder_sha256":writer_sha,
        "active_native_web_reader_sha256":reader_sha,
        "original_venv_cfg_sha256":cfg_sha,
        "original_venv_python_exists":True,
        "signed_ledger_cryptographic_signature_verified":False,
        "native_watch_ledger_sha256":ledger_sha,
        "native_watch_ledger_bytes":len(raw),
        "latest_receipt_id":str(row["receipt_id"]),
        "latest_receipt_schema":row["schema_version"],
        "latest_receipt_evaluated_at":row["evaluated_at"],
        "native_ledger_restore_rehearsed":False,
        "original_service_restore_rehearsed":False,
    }


def review() -> dict:
    report={
        "model":"SPOT_V4_L0_S8_WATCH_V11_PREAPPROVAL_ROLLBACK_BOUNDARY_V1",
        "checked_at_utc":datetime.now(timezone.utc).isoformat(),
        "result":"HOLD_TRUST_OR_ROLLBACK_EVIDENCE_MISSING",
        "read_only":True,
        "source_integrity_verified":False,
        "recovery_inventory_verified":False,
        "operator_approval_present":False,
        "rollback_executed":False,
        "source_stage_executed":False,
        "venv_created":False,
        "service_mutated":False,
        "orders_created":False,
        "deployment_authorized":False,
        "s8_security_approved":False,
    }
    if os.geteuid()!=0:
        report["result"]="HOLD_ROOT_REQUIRED"
        return report
    try:
        source=review_source()
        report["source_integrity_verified"]=True
        report["source_manifest_sha256"]=source["manifest_sha256"]
        report["verified_source_files"]=source["files"]
        report["unchanged_source_files"]=source["unchanged"]
        report["operator_approval_present"]=approved(source)
        if report["operator_approval_present"]:
            raise ValueError("EXISTING_SOURCE_OPERATOR_APPROVAL_REQUIRES_REVIEW")
        units,blockers=_unit_inventory()
        report["unit_rollback_inventory"]=units
        report["recovery_artifacts"]=_recovery_artifacts()
        report["recovery_inventory_verified"]=True
        report["os_boundary_blockers"]=blockers
        report["rollback_blockers"]=[
            "ACTIVE_SERVICE_POINTER_RESTORE_NOT_REHEARSED",
            "SIGNED_NATIVE_WATCH_LEDGER_RESTORE_NOT_REHEARSED",
            "EXCHANGE_LIVE_ORDER_OS_CAPABILITY_NOT_ATTESTED",
        ]
        report["result"]="HOLD_OS_TRUST_BOUNDARY_AND_UNREHEARSED_ROLLBACK"
    except (OSError,ValueError,TypeError,KeyError,json.JSONDecodeError,
            subprocess.TimeoutExpired) as error:
        report["result"]="HOLD_TRUST_OR_ROLLBACK_EVIDENCE_MISSING"
        report["blocker_code"]=(str(error).split(":",1)[0][:100] if
                isinstance(error,ValueError) else type(error).__name__)
    return report


def main() -> int:
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",required=True,type=Path)
    args=p.parse_args()
    output=args.output
    if (output.parent != OUTPUT_ROOT or
        not output.name.startswith("l0_s8_watch_v11_preapproval_rollback_") or
        output.is_symlink() or not output.parent.is_dir()):
        p.error("ONLY_NEW_PRIVATE_ROOT_AUDIT_RECEIPT_ALLOWED")
    parent=output.parent
    meta=parent.lstat()
    if (not stat.S_ISDIR(meta.st_mode) or meta.st_uid!=0
        or meta.st_mode & 0o022):
        p.error("UNTRUSTED_OUTPUT_PARENT")
    report=review()
    fd=os.open(output,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"w") as f:
        json.dump(report,f,indent=2,sort_keys=True)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    print(json.dumps({
        "result":report["result"],
        "source_integrity":report["source_integrity_verified"],
        "recovery_inventory":report["recovery_inventory_verified"],
        "source_stage_executed":False,
        "deployment_authorized":False,
    },sort_keys=True))
    return 2


if __name__=="__main__":
    raise SystemExit(main())
