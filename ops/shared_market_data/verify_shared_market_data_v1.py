#!/usr/bin/env python3
from __future__ import annotations

import argparse
import grp
import json
import os
from pathlib import Path
import pwd
import shutil
import stat
import sys

DEFAULT_CONTRACT = Path(__file__).with_name("shared_market_data_contract_v1.json")


def load_contract(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("CONTRACT_OBJECT_REQUIRED")
    return value


def verify(contract: dict, root_override: Path | None = None) -> dict:
    root = root_override or Path(contract["shared_root"])
    failures: list[str] = []
    required = [root / rel for rel in contract["required_directories"]]
    budget = int(contract["storage_guard"]["shared_dataset_budget_bytes"])
    min_free = int(contract["storage_guard"]["minimum_filesystem_free_bytes"])

    if not root.is_dir():
        return {
            "contract_id": contract["contract_id"],
            "shared_root": str(root),
            "status": "BOOTSTRAP_REQUIRED",
            "failures": ["SHARED_ROOT_MISSING"],
        }

    for path in required:
        if not path.is_dir():
            failures.append(f"REQUIRED_DIR_MISSING:{path.relative_to(root)}")

    try:
        expected_group = grp.getgrnam(contract["reader_group"])
        group_id = expected_group.gr_gid
    except KeyError:
        group_id = None
        failures.append("READER_GROUP_MISSING")

    st = root.stat()
    mode = stat.S_IMODE(st.st_mode)
    if stat.S_IMODE(mode) != 0o2750:
        failures.append(f"ROOT_MODE_MISMATCH:{oct(mode)}")
    if st.st_uid != 0:
        failures.append(f"ROOT_OWNER_UID_MISMATCH:{st.st_uid}")
    if group_id is not None and st.st_gid != group_id:
        failures.append(f"ROOT_GROUP_GID_MISMATCH:{st.st_gid}!={group_id}")

    if group_id is not None:
        members = set(expected_group.gr_mem)
        for user in contract["reader_accounts"]:
            try:
                pw = pwd.getpwnam(user)
            except KeyError:
                failures.append(f"READER_ACCOUNT_MISSING:{user}")
                continue
            if pw.pw_gid != group_id and user not in members:
                failures.append(f"READER_NOT_IN_GROUP:{user}")

    usage = 0
    for dirpath, _dirs, files in os.walk(root):
        for name in files:
            try:
                usage += (Path(dirpath) / name).stat().st_size
            except FileNotFoundError:
                pass
    if usage > budget:
        failures.append(f"DATASET_BUDGET_EXCEEDED:{usage}>{budget}")

    disk = shutil.disk_usage(root)
    if disk.free < min_free:
        failures.append(f"MIN_FREE_GUARD_FAILED:{disk.free}<{min_free}")

    manifest = contract.get("manifest_contract") or {}
    required_manifest_fields = manifest.get("required_fields") or []
    if len(required_manifest_fields) < 10:
        failures.append("MANIFEST_CONTRACT_TOO_WEAK")

    return {
        "contract_id": contract["contract_id"],
        "schema_version": contract["schema_version"],
        "shared_root": str(root),
        "status": "PASS" if not failures else "FAIL",
        "failures": failures,
        "usage_bytes": usage,
        "budget_bytes": budget,
        "filesystem_free_bytes": disk.free,
        "minimum_free_bytes": min_free,
        "reader_accounts": contract["reader_accounts"],
        "ready_mutation": False,
        "paper_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--contract", type=Path, default=DEFAULT_CONTRACT)
    parser.add_argument("--root", type=Path, default=None)
    args = parser.parse_args()
    result = verify(load_contract(args.contract), args.root)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
