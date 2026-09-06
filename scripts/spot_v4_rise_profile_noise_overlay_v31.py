from __future__ import annotations

import argparse
from collections import Counter
from datetime import UTC, datetime
import json
import os
from pathlib import Path
from typing import Any, Mapping

from screener_v33.spot_v4.prod_ready_fact_extractor_v31 import (
    FactExtractionError,
    build_prod_ready_facts,
)
from screener_v33.spot_v4.rise_profile_noise_overlay_v31 import (
    EXECUTION_EFFECT,
    MODEL,
    SCHEMA_VERSION,
    classify_decision_profile_v31,
    noise_overlay_contract_v31,
)

OBSERVER_MODEL = "SPOT_V4_PROD_READY_NOISE_OVERLAY_FORWARD_V31"
OBSERVER_SCHEMA_VERSION = "1.0.0"


def _load(path: Path, default: Any) -> Any:
    try:
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return default


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    with tmp.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")
    os.replace(tmp, path)


def _parse_timestamp(value: Any) -> datetime | None:
    raw = str(value or "").strip()
    if not raw:
        return None
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None


def _utc_iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _locked_cutover(output_root: Path, now: datetime) -> datetime:
    path = output_root / "activation_manifest.json"
    existing = _load(path, {})
    if isinstance(existing, Mapping) and existing.get("cutover_at"):
        parsed = _parse_timestamp(existing.get("cutover_at"))
        if parsed is None:
            raise RuntimeError("V31_NOISE_OVERLAY_ACTIVATION_MANIFEST_INVALID")
        return parsed
    payload = {
        "model": OBSERVER_MODEL,
        "schema_version": OBSERVER_SCHEMA_VERSION,
        "overlay_model": MODEL,
        "overlay_schema_version": SCHEMA_VERSION,
        "cutover_at": _utc_iso(now),
        "source": "P4F_FORWARD_PRE_ENTRY_FROZEN_PROD_READY",
        "forward_only_registration": True,
        "historical_backfill": False,
        "prod_ready_authority": True,
        "execution_effect": EXECUTION_EFFECT,
        "hard_gate": False,
        "outcome_feedback": "FORBIDDEN",
    }
    _atomic_json(path, payload)
    return now


def _fail_open_decision(snapshot: Mapping[str, Any], reason: str) -> dict[str, Any]:
    # Deliberately route through the real overlay classifier with incomplete
    # point-in-time facts.  V2/V3 therefore freezes DATA_INCOMPLETE and V3.1
    # must fail open to INSUFFICIENT_EVIDENCE with hard_reject=False.
    facts = {
        "detection_id": f"PROD-{snapshot.get('snapshot_id')}",
        "symbol": str(snapshot.get("symbol") or "").upper(),
        "detection_at": snapshot.get("trigger_at"),
    }
    decision = classify_decision_profile_v31(facts, prod_ready=True)
    decision = dict(decision)
    decision["observer_fail_open_reason"] = reason
    return decision


def _freeze(
    *,
    output_root: Path,
    snapshot: Mapping[str, Any],
    facts: Mapping[str, Any] | None,
    provenance: Mapping[str, Any] | None,
    decision: Mapping[str, Any],
    observed_at: datetime,
    cutover: datetime,
    source_status: str,
) -> tuple[dict[str, Any], bool]:
    snapshot_id = str(snapshot.get("snapshot_id") or "")
    path = output_root / "registrations" / f"{snapshot_id}.json"
    existing = _load(path, {})
    if isinstance(existing, Mapping) and existing.get("snapshot_id"):
        return dict(existing), False
    payload = {
        "model": OBSERVER_MODEL,
        "schema_version": OBSERVER_SCHEMA_VERSION,
        "overlay_model": MODEL,
        "overlay_schema_version": SCHEMA_VERSION,
        "snapshot_id": snapshot_id,
        "signal_id": snapshot.get("signal_id"),
        "generation_id": snapshot.get("generation_id"),
        "symbol": snapshot.get("symbol"),
        "trigger_at": snapshot.get("trigger_at"),
        "entry_reference": snapshot.get("entry_reference"),
        "invalid_below": snapshot.get("invalid_below"),
        "source_status": source_status,
        "facts_at_ready": dict(facts) if isinstance(facts, Mapping) else None,
        "fact_provenance": dict(provenance) if isinstance(provenance, Mapping) else None,
        "decision": dict(decision),
        "cutover_at": _utc_iso(cutover),
        "frozen_at": _utc_iso(observed_at),
        "prod_ready_authority": True,
        "hard_reject": False,
        "execution_effect": EXECUTION_EFFECT,
        "historical_backfill": False,
        "outcome_read": False,
        "selection_uses_outcome": False,
        "ready_mutation": False,
        "strategy_mutation": False,
        "paper_mutation": False,
        "executor_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
    }
    _atomic_json(path, payload)
    return payload, True


def run(
    *,
    frozen_root: Path,
    checkpoint_root: Path,
    output_root: Path,
    observed_at: datetime | None = None,
) -> dict[str, Any]:
    now = observed_at or datetime.now(UTC)
    output_root.mkdir(parents=True, exist_ok=True)
    cutover = _locked_cutover(output_root, now)

    state_counts: Counter[str] = Counter()
    base_profile_counts: Counter[str] = Counter()
    source_status_counts: Counter[str] = Counter()
    error_counts: Counter[str] = Counter()
    new_rows = 0
    eligible_source_rows = 0
    already_frozen = 0
    pre_cutover_skipped = 0
    invalid_snapshot_skipped = 0
    active_samples: list[dict[str, Any]] = []

    for path in sorted(frozen_root.glob("P4F-*.json")):
        snapshot = _load(path, {})
        if not isinstance(snapshot, Mapping):
            invalid_snapshot_skipped += 1
            continue
        snapshot_id = str(snapshot.get("snapshot_id") or "")
        trigger_at = _parse_timestamp(snapshot.get("trigger_at"))
        if not snapshot_id or trigger_at is None or snapshot.get("valid") is not True:
            invalid_snapshot_skipped += 1
            continue
        if trigger_at < cutover:
            pre_cutover_skipped += 1
            continue

        eligible_source_rows += 1
        existing = _load(output_root / "registrations" / f"{snapshot_id}.json", {})
        if isinstance(existing, Mapping) and existing.get("snapshot_id"):
            frozen = dict(existing)
            already_frozen += 1
        else:
            symbol = str(snapshot.get("symbol") or "").upper()
            checkpoint = _load(checkpoint_root / f"{symbol}.json", {})
            facts: dict[str, Any] | None = None
            provenance: dict[str, Any] | None = None
            source_status = "FACTS_COMPLETE"
            try:
                if not isinstance(checkpoint, Mapping) or not checkpoint:
                    raise FactExtractionError("GENERATION_CHECKPOINT_MISSING")
                facts, provenance = build_prod_ready_facts(snapshot, checkpoint)
                decision = classify_decision_profile_v31(facts, prod_ready=True)
            except FactExtractionError as exc:
                reason = str(exc)
                source_status = "INSUFFICIENT_EVIDENCE_FAIL_OPEN"
                error_counts[reason] += 1
                decision = _fail_open_decision(snapshot, reason)

            frozen, was_new = _freeze(
                output_root=output_root,
                snapshot=snapshot,
                facts=facts,
                provenance=provenance,
                decision=decision,
                observed_at=now,
                cutover=cutover,
                source_status=source_status,
            )
            if was_new:
                new_rows += 1

        decision = frozen.get("decision")
        decision = decision if isinstance(decision, Mapping) else {}
        state = str(decision.get("noise_overlay_state") or "UNKNOWN")
        base_profile = str(decision.get("primary_profile") or "UNKNOWN")
        source_status = str(frozen.get("source_status") or "UNKNOWN")
        state_counts[state] += 1
        base_profile_counts[base_profile] += 1
        source_status_counts[source_status] += 1
        active_samples.append(
            {
                "snapshot_id": snapshot_id,
                "symbol": snapshot.get("symbol"),
                "trigger_at": snapshot.get("trigger_at"),
                "base_profile": base_profile,
                "noise_overlay_state": state,
                "noise_candidate": bool(decision.get("noise_candidate")),
                "hard_reject": bool(decision.get("hard_reject")),
                "source_status": source_status,
            }
        )

    active_samples.sort(key=lambda row: str(row.get("trigger_at") or ""), reverse=True)
    summary = {
        "model": OBSERVER_MODEL,
        "schema_version": OBSERVER_SCHEMA_VERSION,
        "overlay_model": MODEL,
        "overlay_schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "observed_at": _utc_iso(now),
        "activation_cutover_at": _utc_iso(cutover),
        "source_contract": {
            "ready_source": "P4F_FORWARD_PRE_ENTRY_FROZEN",
            "generation_join": "EXACT_GENERATION_ID",
            "market_bar_cutoff": "CLOSE_TIME_STRICTLY_LT_TRIGGER_AT",
            "outcome": "NOT_READ",
            "fail_open": True,
        },
        "overlay_contract": noise_overlay_contract_v31(),
        "prod_ready_authority": True,
        "hard_gate": False,
        "historical_backfill": False,
        "forward_registration_is_immutable": True,
        "profile_assignment_uses_outcome": False,
        "outcome_feedback": "FORBIDDEN",
        "ready_mutation": False,
        "strategy_mutation": False,
        "paper_mutation": False,
        "executor_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "source_counts": {
            "eligible_forward_ready_rows": eligible_source_rows,
            "new_frozen_this_cycle": new_rows,
            "already_frozen": already_frozen,
            "pre_cutover_skipped": pre_cutover_skipped,
            "invalid_snapshot_skipped": invalid_snapshot_skipped,
        },
        "noise_overlay_state_counts": dict(sorted(state_counts.items())),
        "base_profile_counts": dict(sorted(base_profile_counts.items())),
        "source_status_counts": dict(sorted(source_status_counts.items())),
        "fact_extraction_error_counts": dict(sorted(error_counts.items())),
        "recent_forward_rows": active_samples[:30],
    }
    _atomic_json(output_root / "latest_summary.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--app-root", type=Path, default=Path("/home/coin_screener_v4_0_0_rc1_1"))
    parser.add_argument("--frozen-root", type=Path)
    parser.add_argument("--checkpoint-root", type=Path)
    parser.add_argument("--output-root", type=Path)
    args = parser.parse_args()

    summary = run(
        frozen_root=args.frozen_root or args.app_root / "paper" / "frozen",
        checkpoint_root=args.checkpoint_root
        or args.app_root / "research" / "spot_v4_incremental_generation_paper_owner_canary_v1" / "checkpoints",
        output_root=args.output_root
        or args.app_root / "research" / "spot_v4_rise_profile_noise_overlay_v31",
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
