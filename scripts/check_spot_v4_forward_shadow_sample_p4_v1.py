#!/usr/bin/env python3
from __future__ import annotations

"""Forensic verifier for one frozen P4 forward sample.

Research-only. Reads immutable frozen/settlement JSON and checks lineage,
canonical geometry, P2/P3 freeze invariants, hash linkage, cutover/freshness,
and settlement boundary semantics. Never writes P4 state.
"""

import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
import sys
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screener_v33.spot_v4.forward_shadow import COHORT_PROVENANCE  # noqa: E402
from screener_v33.spot_v4.lifecycle_v2 import POLICIES  # noqa: E402

MODEL = "SPOT_V4_FORWARD_SHADOW_SAMPLE_FORENSIC_P4_V1"
EXECUTION_EFFECT = "NONE"


def _load(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"JSON_READ_FAILED:{path}:{type(exc).__name__}") from exc
    if not isinstance(payload, dict):
        raise RuntimeError(f"JSON_ROOT_NOT_OBJECT:{path}")
    return payload


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    text = str(value).strip().replace("Z", "+00:00")
    try:
        stamp = datetime.fromisoformat(text)
    except ValueError:
        return None
    return stamp.astimezone(UTC) if stamp.tzinfo else stamp.replace(tzinfo=UTC)


def _float(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _first_target_price(ladder: Mapping[str, Any]) -> float | None:
    targets = ladder.get("targets")
    if not isinstance(targets, list) or not targets:
        return None
    first = targets[0]
    return _float(first.get("price")) if isinstance(first, Mapping) else _float(first)


def _latest_snapshot_id(state_dir: Path) -> str:
    frozen = sorted((state_dir / "frozen").glob("P4F-*.json"), key=lambda p: p.stat().st_mtime)
    if not frozen:
        raise RuntimeError("NO_FROZEN_SNAPSHOT_FOUND")
    return frozen[-1].stem


def verify_sample(
    *,
    state_dir: Path,
    snapshot_id: str,
    max_freeze_latency_minutes: float = 10.0,
) -> dict[str, Any]:
    frozen = _load(state_dir / "frozen" / f"{snapshot_id}.json")
    settlement = _load(state_dir / "settlements" / f"{snapshot_id}.json")
    violations: list[str] = []

    def require(condition: bool, code: str) -> None:
        if not condition:
            violations.append(code)

    require(str(frozen.get("snapshot_id")) == snapshot_id, "FROZEN_SNAPSHOT_ID_MISMATCH")
    require(str(settlement.get("snapshot_id")) == snapshot_id, "SETTLEMENT_SNAPSHOT_ID_MISMATCH")
    require(bool(frozen.get("valid")), "FROZEN_VALID_REQUIRED")
    require(str(frozen.get("execution_effect")) == EXECUTION_EFFECT, "FROZEN_EXECUTION_EFFECT_NOT_NONE")
    require(str(settlement.get("execution_effect")) == EXECUTION_EFFECT, "SETTLEMENT_EXECUTION_EFFECT_NOT_NONE")
    require(str(frozen.get("cohort_provenance")) == COHORT_PROVENANCE, "FROZEN_PROVENANCE_INVALID")
    require(str(settlement.get("cohort_provenance")) == COHORT_PROVENANCE, "SETTLEMENT_PROVENANCE_INVALID")
    require(frozen.get("outcome_fields_present_at_freeze") == [], "OUTCOME_EVIDENCE_PRESENT_AT_FREEZE")
    require(frozen.get("p1_ranking_used") is False, "P1_RANKING_USED")
    require(frozen.get("ready_mutated") is False, "READY_MUTATED")
    require(frozen.get("canonical_tp1_mutated") is False, "CANONICAL_TP1_MUTATED")

    entry = _float(frozen.get("entry_reference"))
    invalid = _float(frozen.get("invalid_below"))
    tp1 = _float(frozen.get("canonical_tp1"))
    zone = frozen.get("entry_zone")
    require(
        entry is not None and invalid is not None and tp1 is not None and 0 < invalid < entry < tp1,
        "CANONICAL_GEOMETRY_INVALID",
    )
    require(isinstance(zone, list) and len(zone) == 2, "ENTRY_ZONE_INVALID")

    trigger = _ts(frozen.get("trigger_at"))
    frozen_at = _ts(frozen.get("frozen_at"))
    require(trigger is not None, "TRIGGER_AT_INVALID")
    require(frozen_at is not None, "FROZEN_AT_INVALID")
    freeze_latency_minutes = None
    if trigger and frozen_at:
        freeze_latency_minutes = (frozen_at - trigger).total_seconds() / 60.0
        require(freeze_latency_minutes >= -1.0 / 60.0, "FREEZE_BEFORE_TRIGGER")
        require(
            freeze_latency_minutes <= max(0.0, max_freeze_latency_minutes) + 1e-9,
            "FREEZE_LATENCY_EXCEEDS_FORWARD_WINDOW",
        )

    cutover_path = state_dir / "CUTOVER_AT"
    cutover = _ts(cutover_path.read_text(encoding="utf-8").strip()) if cutover_path.is_file() else None
    require(cutover is not None, "CUTOVER_INVALID")
    if cutover and trigger:
        require(trigger >= cutover, "TRIGGER_BEFORE_CUTOVER")

    ladder = frozen.get("p2_target_ladder") if isinstance(frozen.get("p2_target_ladder"), Mapping) else {}
    require(bool(ladder.get("valid")), "P2_LADDER_INVALID")
    require(bool(ladder.get("canonical_tp1_preserved")), "P2_CANONICAL_TP1_NOT_PRESERVED")
    require(ladder.get("p1_fields_used") == [], "P2_P1_FIELDS_USED")
    ladder_tp1 = _first_target_price(ladder)
    require(
        tp1 is not None
        and ladder_tp1 is not None
        and abs(tp1 - ladder_tp1) <= max(1e-12, abs(tp1) * 1e-12),
        "P2_TP1_VALUE_MISMATCH",
    )

    pack = frozen.get("policy_pack") if isinstance(frozen.get("policy_pack"), Mapping) else {}
    policies = [str(item) for item in pack.get("policies", [])]
    fraction = _float(pack.get("tp1_fraction"))
    fee_rate = _float(pack.get("fee_rate"))
    require(policies == list(POLICIES), "P3_POLICY_PACK_MISMATCH")
    require(fraction is not None and abs(fraction - 0.50) <= 1e-12, "P3_TP1_FRACTION_MISMATCH")
    require(fee_rate is not None and abs(fee_rate - 0.001) <= 1e-12, "P3_FEE_RATE_MISMATCH")

    require(settlement.get("policy_hash") == frozen.get("policy_hash"), "POLICY_HASH_LINK_MISMATCH")
    require(
        settlement.get("frozen_source_fingerprint") == frozen.get("source_fingerprint"),
        "SOURCE_FINGERPRINT_LINK_MISMATCH",
    )

    resolution = settlement.get("canonical_resolution") if isinstance(settlement.get("canonical_resolution"), Mapping) else {}
    resolution_state = str(resolution.get("state") or settlement.get("state") or "")
    finalized = bool(settlement.get("finalized"))
    scored = bool(settlement.get("scored"))
    settlement_state = str(settlement.get("state") or "")

    if resolution_state == "STOP_FIRST":
        items = settlement.get("policies") if isinstance(settlement.get("policies"), Mapping) else {}
        require(
            all(str((items.get(policy) or {}).get("state")) == "NOT_ACTIVATED_STOP_FIRST" for policy in policies),
            "STOP_FIRST_RUNNER_ACTIVATED",
        )
    if resolution_state == "TP1_FIRST" or settlement_state in {"RUNNER_OPEN", "FINALIZED"}:
        require(
            settlement.get("runner_bar_scope") == "STRICTLY_AFTER_CANONICAL_FILL_BAR",
            "RUNNER_BAR_SCOPE_INVALID",
        )
    if finalized:
        require(scored, "FINALIZED_NOT_SCORED")
    if scored:
        require(finalized, "SCORED_NOT_FINALIZED")

    report = {
        "model": MODEL,
        "read_only": True,
        "execution_effect": EXECUTION_EFFECT,
        "snapshot_id": snapshot_id,
        "symbol": frozen.get("symbol"),
        "signal_id": frozen.get("signal_id"),
        "generation_id": frozen.get("generation_id"),
        "trigger_at": frozen.get("trigger_at"),
        "frozen_at": frozen.get("frozen_at"),
        "freeze_latency_minutes": round(freeze_latency_minutes, 6) if freeze_latency_minutes is not None else None,
        "canonical_entry": entry,
        "canonical_invalid": invalid,
        "canonical_tp1": tp1,
        "p2_profile": (ladder.get("target_profile") or {}).get("profile") if isinstance(ladder.get("target_profile"), Mapping) else None,
        "p2_target_count": ladder.get("target_count"),
        "p2_runner_eligible_shadow": (ladder.get("runner") or {}).get("eligible_shadow") if isinstance(ladder.get("runner"), Mapping) else None,
        "p3_policies": policies,
        "tp1_fraction": fraction,
        "fee_rate": fee_rate,
        "canonical_resolution_state": resolution_state,
        "settlement_state": settlement_state,
        "filled": resolution.get("filled"),
        "fill_price_proxy": resolution.get("fill_price_proxy"),
        "finalized": finalized,
        "scored": scored,
        "horizon_complete": bool(settlement.get("horizon_complete")),
        "policy_hash_match": settlement.get("policy_hash") == frozen.get("policy_hash"),
        "source_fingerprint_match": settlement.get("frozen_source_fingerprint") == frozen.get("source_fingerprint"),
        "violations": violations,
        "forensic_status": "PASS" if not violations else "FAIL",
        "production_gate_change": "NO",
    }
    return report


def _print(report: Mapping[str, Any]) -> None:
    print(MODEL)
    print("READ_ONLY=TRUE")
    print(f"FORENSIC_STATUS={report.get('forensic_status')}")
    for key in (
        "snapshot_id", "symbol", "signal_id", "generation_id", "trigger_at", "frozen_at",
        "freeze_latency_minutes", "canonical_entry", "canonical_invalid", "canonical_tp1",
        "p2_profile", "p2_target_count", "p2_runner_eligible_shadow", "tp1_fraction", "fee_rate",
        "canonical_resolution_state", "settlement_state", "filled", "fill_price_proxy",
        "finalized", "scored", "horizon_complete", "policy_hash_match", "source_fingerprint_match",
    ):
        print(f"{key.upper()}={report.get(key)}")
    print("P3_POLICIES=" + json.dumps(report.get("p3_policies") or []))
    print("VIOLATIONS=" + json.dumps(report.get("violations") or []))
    print("PRODUCTION_GATE_CHANGE=NO")


def main() -> int:
    parser = argparse.ArgumentParser(description="Forensically verify one P4 frozen forward sample")
    parser.add_argument("--state-dir", required=True)
    parser.add_argument("--snapshot-id", default="")
    parser.add_argument("--max-freeze-latency-minutes", type=float, default=10.0)
    parser.add_argument("--json-out", default="")
    args = parser.parse_args()

    state_dir = Path(args.state_dir)
    snapshot_id = args.snapshot_id.strip() or _latest_snapshot_id(state_dir)
    report = verify_sample(
        state_dir=state_dir,
        snapshot_id=snapshot_id,
        max_freeze_latency_minutes=args.max_freeze_latency_minutes,
    )
    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
        print(f"FULL_REPORT={out}")
    _print(report)
    return 0 if report["forensic_status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
