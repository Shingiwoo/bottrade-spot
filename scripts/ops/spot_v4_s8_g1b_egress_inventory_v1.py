#!/usr/bin/env python3
"""G1B established outbound TCP inventory, read-only and ALWAYS fail closed.

This is a *sample*, not complete same-IP owner attestation or an admission
governor. Does not resolve hosts, fetch Binance, log IP addresses, inspect
process arguments or mutate any file. Run manually with root visibility.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
from typing import Callable

MODEL = "SPOT_V4_S8_G1B_OUTBOUND_EGRESS_INVENTORY_V1"
APPROVED = {
    ("spot-s8-public-market-bs.service", 977): "S8_BS_PUBLIC_BROKER",
    ("spot-s8-public-market-paper.service", 977): "S8_PAPER_PUBLIC_BROKER",
}
PROCESS_PATTERN = re.compile(r"\bpid=(\d+)\b")
OUTBOUND_PORTS = frozenset({80, 443, 9443})
MAX_RECORDS = 500


def parse_outbound_pids(snapshot: str) -> set[tuple[int | None, int]]:
    """Parse ss -H -tnp established; no remote IPs leave this function."""
    records: set[tuple[int | None, int]] = set()
    for line in snapshot.splitlines():
        values = line.split(maxsplit=5)
        if len(values) < 4:
            continue
        # ss -H -tnp state established: Recv-Q Send-Q Local Peer Process
        peer = values[3]
        try:
            port = int(peer.rsplit(":", 1)[-1])
        except ValueError:
            continue
        if port not in OUTBOUND_PORTS:
            continue
        pids = {int(x) for x in PROCESS_PATTERN.findall(values[4] if len(values) > 4 else "")}
        for pid in pids or {None}:
            records.add((pid, port))
        if len(records) > MAX_RECORDS:
            raise ValueError("unbounded established connections")
    return records


def owner_info(pid: int, *, proc: Path = Path("/proc")) -> tuple[int, str]:
    """Read only kernel-owned uid+cgroup, never command line or credentials."""
    root = proc / str(pid)
    status = (root / "status").read_text(errors="replace")
    match = re.search(r"^Uid:\s*(\d+)\b", status, re.M)
    if match is None:
        raise ValueError("untrusted process uid")
    uid = int(match.group(1))
    cgroups = (root / "cgroup").read_text(errors="replace")
    units = re.findall(r"(?:(?:^|/))([A-Za-z0-9_.@-]+\.service)(?:/|$)", cgroups, re.M)
    if len(units) != 1:
        return uid, "UNKNOWN_UNIT"
    return uid, units[0]


def attested_active_broker_units() -> list[str]:
    """Independent service activity attestation; NOT a market send receipt."""
    confirmed = []
    for unit, expected_uid in APPROVED:
        outcome = subprocess.run(
            ["/usr/bin/systemctl", "show", unit,
             "-p", "MainPID", "-p", "ActiveState", "--no-pager"],
            check=True, capture_output=True, text=True, timeout=4,
            env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
        )
        fields = dict(
            line.split("=", 1) for line in outcome.stdout.splitlines()
            if "=" in line
        )
        if fields.get("ActiveState") != "active":
            continue
        try:
            pid = int(fields.get("MainPID", "0"))
            if pid <= 0:
                continue
            uid, cgroup = owner_info(pid)
            if uid == expected_uid and cgroup == unit:
                confirmed.append(unit)
        except (OSError, ValueError):
            continue
    return sorted(confirmed)


def assess(
    *,
    collect: Callable[[], str] | None = None,
    identify: Callable[[int], tuple[int, str]] = owner_info,
    attest: Callable[[], list[str]] = attested_active_broker_units,
) -> dict:
    result = {
        "model": MODEL,
        "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_effect": "NONE",
        "decision_authority": "NONE",
        "mode": "READ_ONLY_SOCKET_SAMPLE",
        "snapshot_complete": False,
        "same_ip_tenants_attested": False,
        "live_ip_admission": False,
        "market_requests": 0,
        "state_mutations": 0,
        "trading_mutations": 0,
        "status": "HOLD_INVENTORY_UNVERIFIED",
        "outbound_socket_count": 0,
        "attributed_broker_socket_count": 0,
        "unattributed_socket_count": 0,
        "active_broker_services_attested": [],
        "active_broker_service_count": 0,
        "owner_groups": [],
    }
    if os.geteuid() != 0:
        result["status"] = "BLOCK_REQUIRES_READONLY_ROOT_PROC_VIEW"
        return result

    if collect is None:
        def collect() -> str:
            observed = subprocess.run(
                ["/usr/bin/ss", "-H", "-tnp", "state", "established"],
                check=True, capture_output=True, text=True, timeout=8,
                env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
            )
            if len(observed.stdout) > 250_000:
                raise ValueError("oversized socket snapshot")
            return observed.stdout

    try:
        attested = attest()
        if (not isinstance(attested, list)
                or any(u not in [unit for unit, _uid in APPROVED] for u in attested)
                or len(set(attested)) != len(attested)):
            raise ValueError("invalid broker attestation")
        result["active_broker_services_attested"] = attested
        result["active_broker_service_count"] = len(attested)
        records = parse_outbound_pids(collect())
        groups: dict[tuple[str, int | None], int] = {}
        attributed = 0
        for pid, port in records:
            if pid is None:
                key = ("UNKNOWN_PROCESS", None)
            else:
                try:
                    uid, unit = identify(pid)
                    key = (APPROVED.get((unit, uid), "OTHER:" + unit), uid)
                except (ValueError, OSError, PermissionError):
                    key = ("UNKNOWN_PROCESS", None)
            groups[key] = groups.get(key, 0) + 1
            if key[0] in APPROVED.values():
                attributed += 1

        result["outbound_socket_count"] = len(records)
        result["attributed_broker_socket_count"] = attributed
        result["unattributed_socket_count"] = len(records) - attributed
        result["owner_groups"] = [
            {"group": key[0], "uid": key[1], "connections": count}
            for key, count in sorted(groups.items())
        ]
        result["status"] = (
            "HOLD_BROKER_SERVICE_ATTESTATION_INCOMPLETE"
            if len(attested) != len(APPROVED)
            else ("HOLD_ADDITIONAL_EGRESS_OWNERS_OBSERVED"
                  if len(records) - attributed
                  else "HOLD_SNAPSHOT_CANNOT_ATTEST_ALL_TENANTS")
        )
    except (subprocess.SubprocessError, OSError, ValueError):
        result["status"] = "BLOCK_EGRESS_INVENTORY_UNAVAILABLE"
    return result


def main() -> int:
    outcome = assess()
    print(json.dumps(outcome, sort_keys=True, separators=(",", ":")), flush=True)
    return 0 if outcome["status"].startswith("HOLD_") else 4


if __name__ == "__main__":
    raise SystemExit(main())
