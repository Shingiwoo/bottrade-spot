#!/usr/bin/env python3
from __future__ import annotations

"""Canonical BS-only PAPER signal contract for Wave1 qualification.

Consumes SPOT_V4_FINAL_QUALIFICATION_V1 only. The output can declare a PAPER
signal canonical READY, but does not mutate an existing READY store, Telegram,
or any backend/exchange execution path. LIVE remains hard blocked.
"""

import argparse
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_FINAL_SIGNAL_CONTRACT_V2"
SCHEMA_VERSION = "2.0.0"
P12_MODEL = "SPOT_V4_FINAL_QUALIFICATION_V1"
WAVE1_CELLS = frozenset({"FAST_MOMENTUM", "MEDIUM_MOMENTUM"})


def _load(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, Mapping):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return dict(payload)


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def _sha(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _atomic_write(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def _immutable_write(path: Path, payload: Mapping[str, Any]) -> None:
    rendered = json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_text(encoding="utf-8") != rendered:
            raise RuntimeError(f"IMMUTABLE_SIGNAL_COLLISION:{path}")
        return
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(rendered, encoding="utf-8")
    tmp.replace(path)


def validate_source(p12: Mapping[str, Any]) -> list[str]:
    errors: list[str] = []
    if p12.get("model") != P12_MODEL:
        errors.append("P12_MODEL_MISMATCH")
    if p12.get("integrity") != "PASS":
        errors.append("P12_INTEGRITY_NOT_PASS")
    if p12.get("execution_effect") != "NONE":
        errors.append("P12_EXECUTION_EFFECT_UNSAFE")
    if p12.get("decision_effect") != "PAPER_QUALIFICATION_CONTRACT_ONLY":
        errors.append("P12_DECISION_EFFECT_MISMATCH")
    if p12.get("canonical_ready_paper_authority") is not True:
        errors.append("P12_CANONICAL_PAPER_AUTHORITY_MISSING")
    if p12.get("selection_uses_outcome") is not False:
        errors.append("P12_OUTCOME_SELECTION_UNSAFE")
    if p12.get("historical_backfill") is not False:
        errors.append("P12_HISTORICAL_BACKFILL_UNSAFE")
    for key in (
        "ready_mutation", "production_mutation", "strategy_mutation",
        "paper_execution_mutation", "telegram_mutation", "live_order_change",
    ):
        if p12.get(key) is not False:
            errors.append(f"P12_{key.upper()}_UNSAFE_OR_MISSING")
    if p12.get("live_execution") != "HARD_BLOCKED":
        errors.append("P12_LIVE_EXECUTION_NOT_HARD_BLOCKED")
    if not isinstance(p12.get("decisions"), list):
        errors.append("P12_DECISIONS_INVALID")
    return sorted(set(errors))


def _signal(decision: Mapping[str, Any], p12_snapshot_sha256: str) -> tuple[dict[str, Any] | None, list[str]]:
    if decision.get("state") != "TRADEABLE_PAPER" or decision.get("canonical_ready_paper") is not True:
        return None, []
    identity = decision.get("identity") if isinstance(decision.get("identity"), Mapping) else {}
    trade_plan = decision.get("trade_plan") if isinstance(decision.get("trade_plan"), Mapping) else {}
    rise = decision.get("rise_profile") if isinstance(decision.get("rise_profile"), Mapping) else {}
    errors: list[str] = []

    detection_id = str(identity.get("detection_id") or "")
    generation_id = str(identity.get("generation_id") or "")
    signal_id = str(identity.get("signal_id") or "")
    symbol = str(identity.get("symbol") or "").upper()
    cell = str(identity.get("primary_cell") or "").upper()
    provenance_sha256 = str(identity.get("provenance_sha256") or "")
    for name, value in (
        ("DETECTION_ID", detection_id), ("GENERATION_ID", generation_id),
        ("SIGNAL_ID", signal_id), ("SYMBOL", symbol),
        ("PRIMARY_CELL", cell), ("PROVENANCE_SHA256", provenance_sha256),
    ):
        if not value:
            errors.append(f"IDENTITY_{name}_MISSING")
    if generation_id != signal_id:
        errors.append("GENERATION_SIGNAL_ID_MISMATCH")
    if cell not in WAVE1_CELLS:
        errors.append(f"CELL_OUTSIDE_WAVE1:{cell}")
    if decision.get("current_generation_only") is not True or decision.get("fresh_generation_requalifiable") is not True:
        errors.append("GENERATION_SCOPE_CONTRACT_UNSAFE")
    if decision.get("symbol_blacklist_mutation") is not False:
        errors.append("SYMBOL_BLACKLIST_MUTATION_UNSAFE")
    if decision.get("execution_effect") != "NONE" or decision.get("live_execution") != "HARD_BLOCKED":
        errors.append("DECISION_EXECUTION_BOUNDARY_UNSAFE")

    entry_price = trade_plan.get("entry_price")
    invalidation = trade_plan.get("invalidation_price")
    targets = list(trade_plan.get("targets") or [])
    risk_pct = trade_plan.get("risk_pct")
    rr_to_tp1 = trade_plan.get("rr_to_tp1")
    if entry_price is None:
        errors.append("TRADE_PLAN_ENTRY_PRICE_MISSING")
    if invalidation is None:
        errors.append("TRADE_PLAN_INVALIDATION_MISSING")
    if not targets:
        errors.append("TRADE_PLAN_TARGETS_MISSING")
    if risk_pct is None:
        errors.append("TRADE_PLAN_RISK_PCT_MISSING")
    if rr_to_tp1 is None:
        errors.append("TRADE_PLAN_RR_TO_TP1_MISSING")
    if not rise.get("primary_profile") or str(rise.get("profile_confidence") or "").upper() not in {"MEDIUM", "HIGH"}:
        errors.append("RISE_PROFILE_NOT_CANONICAL_POSITIVE")
    if errors:
        return None, sorted(set(errors))

    stable_identity = {
        "detection_id": detection_id,
        "generation_id": generation_id,
        "signal_id": signal_id,
        "symbol": symbol,
        "primary_cell": cell,
        "provenance_sha256": provenance_sha256,
        "p12_snapshot_sha256": p12_snapshot_sha256,
    }
    contract_id = "FSC2-" + _sha(stable_identity)[:24]
    record: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "contract_id": contract_id,
        "canonical_status": "READY",
        "canonical_ready": True,
        "mode": "PAPER",
        "live_execution": "HARD_BLOCKED",
        "identity": dict(identity),
        "side": trade_plan.get("side") or "LONG",
        "strategy": {
            "lane": identity.get("primary_lane"),
            "family": identity.get("primary_strategy"),
            "cell": cell,
        },
        "entry_plan": {
            "entry_plan_id": trade_plan.get("entry_plan_id"),
            "entry_plan_state": trade_plan.get("entry_plan_state"),
            "plan_sha256": trade_plan.get("plan_sha256"),
            "entry_type": trade_plan.get("entry_type"),
            "entry_price": entry_price,
            "entry_zone_low": trade_plan.get("entry_zone_low"),
            "entry_zone_high": trade_plan.get("entry_zone_high"),
            "entry_condition": trade_plan.get("entry_condition"),
        },
        "invalidation": {
            "price": invalidation,
            "source": trade_plan.get("invalidation_source"),
            "risk_pct": risk_pct,
        },
        "targets": targets,
        "target_sources": list(trade_plan.get("target_sources") or []),
        "rr_to_tp1": rr_to_tp1,
        "remaining_room_pct": trade_plan.get("remaining_room_pct"),
        "rise_profile": dict(rise),
        "generation_policy": {
            "current_generation_only": True,
            "fresh_generation_requalifiable": True,
            "symbol_blacklist": False,
        },
        "source_p12_snapshot_sha256": p12_snapshot_sha256,
        "execution_effect": "NONE",
        "backend_execution_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "selection_uses_outcome": False,
    }
    record["contract_sha256"] = _sha({k: v for k, v in record.items() if k != "contract_sha256"})
    return record, []


def build(p12: Mapping[str, Any], *, observed_at: str | None = None) -> dict[str, Any]:
    errors = validate_source(p12)
    signals: list[dict[str, Any]] = []
    decision_errors: list[str] = []
    p12_sha = str(p12.get("snapshot_sha256") or "")
    if not p12_sha:
        errors.append("P12_SNAPSHOT_SHA256_MISSING")
    if not errors:
        for raw in p12.get("decisions") or []:
            if not isinstance(raw, Mapping):
                decision_errors.append("P12_DECISION_INVALID")
                continue
            signal, signal_errors = _signal(raw, p12_sha)
            decision_errors.extend(signal_errors)
            if signal is not None:
                signals.append(signal)

    integrity_errors = sorted(set(errors + decision_errors))
    if integrity_errors:
        status = "INTEGRITY_FAIL"
    elif signals:
        status = "CANONICAL_READY_PAPER_AVAILABLE"
    else:
        status = "WAIT_SAMPLE"

    result: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "observed_at": observed_at or datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "status": status,
        "integrity": "PASS" if not integrity_errors else "FAIL",
        "integrity_errors": integrity_errors,
        "source_p12_observed_at": p12.get("observed_at"),
        "source_p12_snapshot_sha256": p12_sha or None,
        "source_p12_status": p12.get("status"),
        "canonical_ready_paper_count": len(signals),
        "signals": signals,
        "canonical_layers": {
            "p8_rise_profile": "NATIVE_V3_EXACT_DETECTION_ID",
            "p12_final_qualification": P12_MODEL,
            "p13_signal_contract": MODEL,
            "p14_profile_specific_exit": "SEPARATE_FUTURE_POLICY_NOT_REQUIRED_FOR_WAVE1_ARMING",
        },
        "bs_authority": "CANONICAL_PAPER_SIGNAL_CONTRACT",
        "be_authority": "NO_CHANGE",
        "decision_effect": "CANONICAL_PAPER_CONTRACT_ONLY",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "production_mutation": False,
        "strategy_mutation": False,
        "paper_execution_mutation": False,
        "telegram_mutation": False,
        "actual_telegram_send_allowed": False,
        "live_order_change": False,
        "live_execution": "HARD_BLOCKED",
        "historical_backfill": False,
        "selection_uses_outcome": False,
    }
    result["snapshot_sha256"] = _sha({k: v for k, v in result.items() if k not in {"observed_at", "snapshot_sha256"}})
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Wave1 canonical BS-only PAPER final signal contract")
    parser.add_argument("--p12", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--signals-dir", type=Path)
    args = parser.parse_args()
    result = build(_load(args.p12))
    _atomic_write(args.output, result)
    if args.signals_dir and result.get("integrity") == "PASS":
        for signal in result.get("signals") or []:
            _immutable_write(args.signals_dir / f"{signal['contract_id']}.json", signal)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 2 if result["status"] == "INTEGRITY_FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
