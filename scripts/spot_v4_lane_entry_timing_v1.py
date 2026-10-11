#!/usr/bin/env python3
from __future__ import annotations

import argparse
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import tempfile
import time
from typing import Any

from screener_v33.spot_v4.lane_entry_timing_v1 import (
    CANONICAL_CONSUMER_GATE,
    CANONICAL_DEPENDENCY,
    build_lane_entry_timing_registry,
    build_swing_holdout_preregistrations,
)


APP_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_QUALIFICATION_STATE = (
    APP_ROOT / "research" / "spot_v4_unified_final_qualification_v1" / "latest.json"
)
DEFAULT_EVIDENCE_STATE = (
    APP_ROOT / "research" / "spot_v4_final_qualification_inputs_v1" / "latest.json"
)
DEFAULT_PARENT_STATE = (
    APP_ROOT / "research" / "spot_v4_lane_parent_thesis_lifecycle_v1" / "latest.json"
)
DEFAULT_STATE_ROOT = (
    APP_ROOT / "research" / "spot_v4_lane_entry_timing_v1"
)


def _read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return value


def _atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, delete=False
    ) as tmp:
        json.dump(payload, tmp, indent=2, sort_keys=True)
        tmp.write("\n")
        temp = Path(tmp.name)
    os.replace(temp, path)
    path.chmod(0o644)


@contextmanager
def _exclusive_state_lock(state_root: Path):
    state_root.mkdir(parents=True, exist_ok=True)
    lock_path = state_root / ".runner.lock"
    with lock_path.open("a+", encoding="utf-8") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield lock_path
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def _append_only_preregistrations(path: Path, registrations: list[dict[str, Any]]) -> dict[str, int]:
    """Append exact-ID frozen research cohort under the existing runner lock.

    The first snapshot wins. A changed hash for the same identity is NOT
    overwritten/re-registered; later bar/outcome changes cannot rewrite cohort.
    """
    existing: dict[str, str] = {}
    if path.exists():
        for raw in path.read_text(encoding="utf-8").splitlines():
            if not raw.strip():
                continue
            old = json.loads(raw)
            key = str(old.get("registration_id") or "")
            fingerprint = str(old.get("input_sha256") or "")
            if not key or not fingerprint or (key in existing and existing[key] != fingerprint):
                raise ValueError("SWING_HOLDOUT_LEDGER_INTEGRITY_ERROR")
            existing[key] = fingerprint

    pending = []
    for record in registrations:
        key = record["registration_id"]
        if key in existing:
            # Exact generation is registered only once, before its outcomes.
            continue
        if any(row["registration_id"] == key for row in pending):
            raise ValueError("SWING_HOLDOUT_DUPLICATE_NEW_REGISTRATION")
        pending.append(record)

    if pending:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as out:
            for row in pending:
                out.write(json.dumps(row, sort_keys=True, allow_nan=False) + "\n")
            out.flush()
            os.fsync(out.fileno())
    return {"new": len(pending), "already_registered": len(registrations) - len(pending)}


def _run_once(args) -> int:
    started = time.monotonic()
    qualification = _read_json(args.qualification_state)
    evidence = _read_json(args.evidence_state)
    parent = _read_json(args.parent_state)

    current = build_lane_entry_timing_registry(
        qualification_state=qualification,
        qualification_evidence_state=evidence,
        parent_thesis_state=parent,
        upstream_max_age_minutes=args.upstream_max_age_min,
    )
    # Opt-in only. No new scheduled job/observer, no entry permission changes.
    holdout = None
    if getattr(args, "preregister_swing_cohort", False):
        freeze = build_swing_holdout_preregistrations(
            qualification_state=qualification,
            qualification_evidence_state=evidence,
            parent_thesis_state=parent,
            upstream_max_age_minutes=args.upstream_max_age_min,
        )
        ledger = args.holdout_output or (
            args.state_root / "swing_optional_15m_preregistrations_c1.jsonl"
        )
        holdout = _append_only_preregistrations(ledger, freeze["registrations"])
    _atomic_json(args.state_root / "latest.json", current)

    summary = {
        "model": current["model"],
        "schema_version": current["schema_version"],
        "evaluated_at": current["evaluated_at"],
        "counts": current["counts"],
        "authority_contract": current["authority_contract"],
        "parent_contract": current["parent_contract"],
        "legacy_timing_contract": current["legacy_timing_contract"],
        "canonical_dependency": CANONICAL_DEPENDENCY,
        "canonical_consumer_gate": CANONICAL_CONSUMER_GATE,
        "runtime_seconds": round(time.monotonic() - started, 6),
        "runner_lock": "EXCLUSIVE_FLOCK",
        "market_fetch": False,
        "historical_reconstruction": False,
        "decision_authority": current["decision_authority"],
        "execution_effect": current["execution_effect"],
        "shadow_only": current["shadow_only"],
        "ready_mutation": current["ready_mutation"],
        "paper_mutation": current["paper_mutation"],
        "telegram_mutation": current["telegram_mutation"],
        "be_mutation": current["be_mutation"],
        "live_order_change": current["live_order_change"],
    }
    if holdout is not None:
        summary["swing_optional_15m_research_preregistration"] = holdout
    _atomic_json(args.state_root / "latest_summary.json", summary)
    print(json.dumps(summary, sort_keys=True))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--qualification-state", type=Path, default=DEFAULT_QUALIFICATION_STATE)
    parser.add_argument("--evidence-state", type=Path, default=DEFAULT_EVIDENCE_STATE)
    parser.add_argument("--parent-state", type=Path, default=DEFAULT_PARENT_STATE)
    parser.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    parser.add_argument("--upstream-max-age-min", type=float, default=15.0)
    parser.add_argument("--preregister-swing-cohort", action="store_true", default=False)
    parser.add_argument("--holdout-output", type=Path, default=None)
    args = parser.parse_args()
    with _exclusive_state_lock(args.state_root):
        return _run_once(args)


if __name__ == "__main__":
    raise SystemExit(main())
