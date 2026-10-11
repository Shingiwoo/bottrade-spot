#!/usr/bin/env python3
"""S8 G3 post-rehearsal root-only READ-ONLY proof. Never authorizes PAPER/LIVE cutover.
No arbitrary environment values, auth secrets or protected payload are printed.
"""
from __future__ import annotations

from datetime import UTC, datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Any

SHA = "db63782bb5658ef19440df016475489493fd12c3"
RELEASE = Path("/opt/bottrade-spot/releases") / SHA
APP = RELEASE / "app"
PROVENANCE = RELEASE / "source_provenance.txt"
G3 = Path("/root/spot_s8_g3_db637_single_owner_rehearsal_receipt.json")
G3_SHA256 = "2de389e7d57d759b39d861cf56ddbeb460d710f9f0d195631b00022f3b394351"
PROTECTED = Path("/opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1")
UNITS = (
    "spot-v4-unified-bs-v1.service",
    "spot-v4-canonical-signal-dev-paper-v1.service",
)
TIMER = "spot-v4-canonical-signal-dev-paper-v1.timer"
SAFE_RUNTIME_KEYS = {
    "SPOT_V4_FAST_STRENGTH_FIRST_MODE": "PAPER_ENFORCE",
    "SPOT_V4_FAST_REQUIRE_SONAR_ACTIONABLE": "true",
    "SPOT_V4_FAST_FAIL_CLOSED_ON_DECISION_MISSING": "true",
    "SPOT_V4_FAST_DECISION_MAX_AGE_SECONDS": "120",
}
LEGACY = "/home/coin_screener_v4_0_0_rc1_1"


def run(*command: str) -> str | None:
    try:
        result = subprocess.run(command, capture_output=True, text=True,
                                timeout=5, check=False)
        return result.stdout if result.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def prop(unit: str, key: str) -> str:
    return (run("systemctl", "show", unit, "-p", key, "--value",
                "--no-pager") or "").strip()


def receipt() -> dict[str, Any]:
    result: dict[str, Any] = {"status": "BLOCKED_UNVERIFIED"}
    try:
        raw = G3.read_bytes()
        if hashlib.sha256(raw).hexdigest() != G3_SHA256:
            return {"status": "BLOCKED_RECEIPT_HASH_DRIFT"}
        data = json.loads(raw)
        samples = data["samples"]
        if (data["release"] != SHA or
                data["result"] != "PASS_TWO_UID980_NATURAL_PUBLIC_MICRO_TO_ISOLATED_FAST_SAMPLES" or
                data["candidate_natural_scheduler"] != "NOT_PROVEN" or
                data["paper_ready_be_live_change"] is not False or
                len(samples) != 2):
            return result
        times = []
        for i, row in enumerate(samples, start=1):
            if row["round"] != i or not 0 <= float(row["source_age_sec"]) <= 180:
                return result
            m = datetime.fromisoformat(row["micro_utc"])
            f = datetime.fromisoformat(row["fast_utc"])
            if m.tzinfo is None or f.tzinfo is None or f < m:
                return result
            if len(row["micro_sha256"]) != 64 or int(row["micro_rows"]) <= 0:
                return result
            times.append(m)
        if times[1] <= times[0] or samples[0]["micro_sha256"] == samples[1]["micro_sha256"]:
            return result
        return {"status": "PASS_TWO_SAMPLES_RECEIPT_INTACT", "sha256": G3_SHA256,
                "micro_1_utc": times[0].isoformat(), "micro_2_utc": times[1].isoformat(),
                "fast_age_1_sec": samples[0]["source_age_sec"],
                "fast_age_2_sec": samples[1]["source_age_sec"]}
    except (OSError, ValueError, TypeError, KeyError):
        return result


def declared_entrypoints() -> dict[str, Any]:
    p = APP / "scripts/spot_v4_s8_root_env_attestation_readonly_v1.py"
    try:
        if not p.is_file() or p.is_symlink() or p.stat().st_uid != 0:
            return {"status": "BLOCKED_ATTESTER_TRUST"}
        spec = importlib.util.spec_from_file_location("_trusted_s8_env_attester", p)
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        data = module.inspect()
        return {
            "status": data["verdict"],
            "root_authorized": data["root_authorized"],
            "units": [{"unit": row["unit"], "result": row["unit_result"],
                       "key_checks": row["key_checks"]}
                      for row in data["units"]],
            "exchange_order_capability": "NOT_ATTESTED",
        }
    except (OSError, KeyError, RuntimeError, AssertionError):
        return {"status": "BLOCKED_ENTRYPOINT_ATTESTER_ERROR"}


def live_process(unit: str) -> dict[str, Any]:
    pid = prop(unit, "MainPID")
    result: dict[str, Any] = {"unit": unit, "result": "INCONCLUSIVE_PID_NOT_RUNNING",
                              "live_capability": "NOT_ATTESTED"}
    if not pid.isdecimal() or int(pid) <= 1:
        return result
    try:
        pp = Path("/proc") / pid
        argv = (pp / "cmdline").read_bytes().split(b"\0")
        envraw = (pp / "environ").read_bytes().split(b"\0")
        env: dict[str, str] = {}
        for item in envraw:
            if b"=" in item:
                key, value = item.split(b"=", 1)
                # Only four known non-secret policy keys leave this branch.
                if key.decode(errors="ignore") in SAFE_RUNTIME_KEYS:
                    env[key.decode()] = value.decode(errors="replace")
        status = {k: ("MATCH" if env.get(k, "").lower() == wanted.lower()
                      else "ABSENT_OR_MISMATCH") for k, wanted in SAFE_RUNTIME_KEYS.items()}
        proc_exe = (pp / "exe").resolve(strict=True)
        result.update({"result": "RUNTIME_FLAGS_READ",
                       "entrypoint_legacy": any(LEGACY.encode() in item for item in argv),
                       "entrypoint_candidate": any(str(APP).encode() in item for item in argv),
                       "interpreter_legacy": str(proc_exe).startswith(LEGACY),
                       "interpreter_candidate": proc_exe == (RELEASE / "venv/bin/python").resolve(),
                       "flag_checks": status})
        return result
    except (OSError, UnicodeError):
        return result


def main() -> int:
    if os.geteuid() != 0:
        print(json.dumps({"result": "BLOCKED_ROOT_REQUIRED",
                          "cutover_authorized": False}, sort_keys=True))
        return 40
    try:
        source = PROVENANCE.read_text()
        source_fields = dict(line.split("=", 1) for line in source.splitlines() if "=" in line)
        source_ok = (source_fields.get("SHA") == SHA and source_fields.get("ACTIVATED") == "NO" and
                     RELEASE.stat().st_uid == 0 and APP.stat().st_uid == 0)
    except OSError:
        source_ok = False
    units = {name: live_process(name) for name in UNITS}
    timer = prop(TIMER, "ActiveState")
    protected_stamp = "NOT_READABLE"
    try:
        raw = json.loads((PROTECTED / "latest.json").read_text())
        protected_stamp = str(raw["evaluated_at"])
    except (OSError, KeyError, ValueError, TypeError):
        pass
    report: dict[str, Any] = {
        "model": "SPOT_S8_G3_POST_REHEARSAL_PAPER_READONLY_GATE_V1",
        "evaluated_at_utc": datetime.now(UTC).isoformat(),
        "release_sha": SHA, "trusted_root_release_provenance": source_ok,
        "g3_two_round_root_receipt": receipt(),
        "legacy_signal_timer_active": timer == "active",
        "declared_entrypoint_flags": declared_entrypoints(),
        "runtime_process_flags": units,
        "protected_latest_evaluated_at_utc": protected_stamp,
        "protected_periodic_writer": "NOT_ATTESTED",
        "candidate_natural_request_to_paper": "NOT_ATTESTED",
        "transitive_exchange_live_order_capability": "NOT_ATTESTED",
        "rollback_cutover": "NOT_ATTESTED",
        "production_unit_files_changed": "NOT_CHECKED_BY_THIS_PROBE",
        "cutover_authorized": False,
        "verdict": "BLOCKED_NO_S8_PAPER_CUTOVER",
    }
    print(json.dumps(report, sort_keys=True, indent=2))
    return 4  # A read-only proof can never authorize deployment.


if __name__ == "__main__":
    raise SystemExit(main())
