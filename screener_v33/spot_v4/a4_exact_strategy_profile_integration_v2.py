from __future__ import annotations

"""P2/A4 exact Strategy/Profile integration research overlay.

Consumes already-frozen exact lineage/owner/profile evidence. It never
reclassifies Strategy/Profile, never feeds outcomes back into membership, and
never mutates canonical expected-move/target/exit behavior.
"""

from collections import Counter
from datetime import UTC, datetime
import hashlib
import json
from typing import Any, Mapping

MODEL = "SPOT_V4_A4_EXACT_STRATEGY_PROFILE_INTEGRATION_V2"
SCHEMA_VERSION = "2.0.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"

IDENTITY_FIELDS = (
    "signal_id",
    "opportunity_id",
    "generation_id",
    "generation_instance_id",
    "market_context_id",
    "entry_plan_id",
)

SAFETY = {
    "automatic_promotion": False,
    "production_mutation": False,
    "strategy_mutation": False,
    "profile_mutation": False,
    "expected_move_mode_change": False,
    "target_mutation": False,
    "exit_mutation": False,
    "ready_mutation": False,
    "paper_mutation": False,
    "telegram_mutation": False,
    "be_mutation": False,
    "live_order_change": False,
    "outcome_feedback_to_membership": False,
    "outcome_feedback_to_strategy": False,
    "outcome_feedback_to_profile": False,
    "new_scheduler": False,
    "new_market_request": False,
}


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _canonical(value: Any) -> str:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str
    )


def _sha(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _iso(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _verify_registration(reg: Mapping[str, Any]) -> list[str]:
    failures: list[str] = []
    if str(reg.get("model") or "") != "SPOT_V4_R4_1_TARGET_DEPTH_PROFILE_EVIDENCE_V1":
        failures.append("R41_MODEL_MISMATCH")
    if str(reg.get("status") or "") != "EXACT_EVALUATION_PLAN_FROZEN":
        failures.append("R41_STATUS_INVALID")
    stored = str(reg.get("registration_sha256") or "")
    check = dict(reg)
    check.pop("registration_sha256", None)
    if not stored or _sha(check) != stored:
        failures.append("R41_REGISTRATION_HASH_MISMATCH")
    for key in IDENTITY_FIELDS:
        if not str(reg.get(key) or ""):
            failures.append(f"IDENTITY_MISSING:{key}")
    return sorted(set(failures))


def _verify_r3_parity(reg: Mapping[str, Any], owner: Mapping[str, Any] | None) -> list[str]:
    failures: list[str] = []
    if not isinstance(owner, Mapping):
        return ["R3_EXACT_OWNER_MISSING"]
    for key in IDENTITY_FIELDS:
        if str(reg.get(key) or "") != str(owner.get(key) or ""):
            failures.append(f"R3_IDENTITY_MISMATCH:{key}")
    if str(reg.get("owner_cell") or "") != str(owner.get("owner_cell") or ""):
        failures.append("R3_OWNER_CELL_MISMATCH")
    if str(reg.get("origin_primary_strategy") or "") != str(
        owner.get("origin_primary_strategy") or ""
    ):
        failures.append("R3_STRATEGY_MISMATCH")
    if str(reg.get("owner_lane") or "") != str(owner.get("owner_lane") or ""):
        failures.append("R3_OWNER_LANE_MISMATCH")
    return sorted(set(failures))


def _cell_key(lane: Any, strategy: Any, profile: Any) -> str:
    return "|".join(
        [
            str(lane or "").upper(),
            str(strategy or "").upper(),
            str(profile or "").upper(),
        ]
    )


def select_expected_move_evidence(
    *,
    lane: str,
    strategy: str,
    profile_id: str | None,
    cell_calibration: Mapping[str, Mapping[str, Any]],
    lane_proxy: Mapping[str, Any],
) -> dict[str, Any]:
    key = _cell_key(lane, strategy, profile_id)
    exact = cell_calibration.get(key)
    if isinstance(exact, Mapping):
        cases = exact.get("calibrated_cases_pct")
        if isinstance(cases, Mapping) and cases:
            return {
                "selection_status": "EXACT_CELL_CASE_CONTRACT_RESEARCH_ONLY",
                "selection_key": key,
                "fallback_used": False,
                "case_contract_status": exact.get("case_contract_status"),
                "distribution_status": exact.get("distribution_status"),
                "support_tier": exact.get("support_tier"),
                "expected_window": exact.get("expected_window"),
                "endpoint_horizon": exact.get("endpoint_horizon"),
                "minimum_edge_pct": exact.get("minimum_edge_pct"),
                "calibrated_cases_pct": dict(cases),
                "forward_exact_monitor": dict(_map(exact.get("forward_exact_monitor"))),
                "promotion_allowed": False,
            }
        return {
            "selection_status": "EXACT_CELL_MONITOR_NO_CASE_CONTRACT",
            "selection_key": key,
            "fallback_used": False,
            "case_contract_status": exact.get("case_contract_status"),
            "distribution_status": exact.get("distribution_status"),
            "support_tier": exact.get("support_tier"),
            "expected_window": exact.get("expected_window"),
            "endpoint_horizon": exact.get("endpoint_horizon"),
            "minimum_edge_pct": exact.get("minimum_edge_pct"),
            "calibrated_cases_pct": None,
            "forward_exact_monitor": dict(_map(exact.get("forward_exact_monitor"))),
            "promotion_allowed": False,
        }

    proxy = lane_proxy.get(str(lane or "").upper())
    if isinstance(proxy, Mapping) and str(proxy.get("status") or "") in {
        "AVAILABLE", "LOW_N"
    }:
        return {
            "selection_status": "LANE_PROXY_FALLBACK_RESEARCH_ONLY",
            "selection_key": str(lane or "").upper(),
            "fallback_used": True,
            "fallback_reason": "EXACT_STRATEGY_PROFILE_CELL_UNSUPPORTED",
            "exact_strategy_profile_monitoring": False,
            "endpoint_horizon": proxy.get("endpoint_horizon"),
            "lane_proxy_status": proxy.get("status"),
            "lane_proxy_reason": proxy.get("reason"),
            "metrics": dict(_map(proxy.get("metrics"))),
            "promotion_allowed": False,
        }

    return {
        "selection_status": "UNSUPPORTED_NO_EXPECTED_MOVE_EVIDENCE",
        "selection_key": key,
        "fallback_used": True,
        "fallback_reason": "NO_EXACT_CELL_AND_NO_SUPPORTED_LANE_PROXY",
        "promotion_allowed": False,
    }


def _outcome_view(eval_row: Mapping[str, Any] | None) -> dict[str, Any]:
    if not isinstance(eval_row, Mapping):
        return {
            "status": "WAIT_R4_1_EVALUATION",
            "used_for_selection": False,
        }
    first = _map(eval_row.get("first_edge"))
    target = _map(eval_row.get("target_depth"))
    return {
        "status": "OBSERVED_AFTER_FROZEN_MEMBERSHIP",
        "used_for_selection": False,
        "first_edge_outcome": first.get("outcome"),
        "first_edge_event_at": first.get("event_at"),
        "r4_parity": first.get("r4_parity"),
        "highest_tp_hit": target.get("highest_tp_hit"),
        "target_leader": target.get("target_leader"),
        "mfe_pct": target.get("mfe_pct_until_depth_terminal_or_latest"),
        "mae_pct": target.get("mae_pct_until_depth_terminal_or_latest"),
    }


def build_overlay(
    *,
    registrations: list[Mapping[str, Any]],
    r3_owners: list[Mapping[str, Any]],
    a3_cells: list[Mapping[str, Any]],
    a3_summary: Mapping[str, Any],
    r41_evaluations: list[Mapping[str, Any]] | None = None,
    evaluated_at: datetime | None = None,
) -> dict[str, Any]:
    now = evaluated_at or datetime.now(UTC)
    owners = {
        str(row.get("signal_id") or ""): row
        for row in r3_owners
        if isinstance(row, Mapping) and row.get("signal_id")
    }
    cells = {}
    for row in a3_cells:
        if not isinstance(row, Mapping):
            continue
        cell = _map(row.get("cell"))
        key = _cell_key(cell.get("lane"), cell.get("strategy"), cell.get("profile"))
        if key.strip("|"):
            cells[key] = row
    eval_index: dict[str, Mapping[str, Any]] = {}
    for row in r41_evaluations or []:
        if not isinstance(row, Mapping):
            continue
        identity = _map(row.get("identity"))
        sid = str(identity.get("signal_id") or "")
        if sid:
            eval_index[sid] = row

    lane_proxy = _map(a3_summary.get("forward_lane_proxy"))
    rows: list[dict[str, Any]] = []
    integrity_failures: list[dict[str, Any]] = []
    for raw in registrations:
        if not isinstance(raw, Mapping):
            continue
        reg = dict(raw)
        sid = str(reg.get("signal_id") or "")
        failures = _verify_registration(reg)
        failures.extend(_verify_r3_parity(reg, owners.get(sid)))
        failures = sorted(set(failures))
        if failures:
            integrity_failures.append({"signal_id": sid, "failures": failures})
            continue

        profile = _map(reg.get("profile"))
        profile_id = (
            str(profile.get("profile_id") or "").upper()
            if profile.get("profile_id")
            else None
        )
        profile_eligible = profile.get("profile_evaluation_eligible") is True
        if not profile_eligible:
            profile_id = None

        lane = str(reg.get("owner_lane") or "").upper()
        strategy = str(reg.get("origin_primary_strategy") or "").upper()
        expected = select_expected_move_evidence(
            lane=lane,
            strategy=strategy,
            profile_id=profile_id,
            cell_calibration=cells,
            lane_proxy=lane_proxy,
        )
        row = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "signal_id": sid,
            "symbol": reg.get("symbol"),
            "decision_at": reg.get("decision_at"),
            "identity": {key: reg.get(key) for key in IDENTITY_FIELDS},
            "signal_plan_hash": reg.get("signal_plan_hash"),
            "r41_registration_sha256": reg.get("registration_sha256"),
            "strategy_profile": {
                "owner_cell": reg.get("owner_cell"),
                "owner_lane": lane,
                "origin_primary_strategy": strategy,
                "promotion_semantics_eligible": (
                    reg.get("promotion_semantics_eligible") is True
                ),
                "profile_id": profile_id,
                "profile_evaluation_eligible": profile_eligible,
                "profile_snapshot_sha256": profile.get("profile_snapshot_sha256"),
                "authority": "FROZEN_UPSTREAM_RESEARCH_EVIDENCE_ONLY",
                "reclassified_by_a4_v2": False,
            },
            "expected_move": expected,
            "outcome_observation": _outcome_view(eval_index.get(sid)),
            "decision_authority": DECISION_AUTHORITY,
            "execution_effect": EXECUTION_EFFECT,
            **SAFETY,
        }
        row["row_sha256"] = _sha(row)
        rows.append(row)

    selection_counts = Counter(
        str(_map(row.get("expected_move")).get("selection_status") or "UNKNOWN")
        for row in rows
    )
    cell_counts = Counter(
        str(_map(row.get("strategy_profile")).get("owner_cell") or "UNKNOWN")
        for row in rows
    )
    profile_counts = Counter(
        str(_map(row.get("strategy_profile")).get("profile_id") or "UNSUPPORTED")
        for row in rows
    )
    outcomes = Counter(
        str(_map(row.get("outcome_observation")).get("first_edge_outcome") or "WAIT")
        for row in rows
    )
    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": (
            "PASS_A4_V2_EXACT_INTEGRATION"
            if not integrity_failures
            else "A4_V2_FAIL_CLOSED_INTEGRITY_ERRORS"
        ),
        "evaluated_at": _iso(now),
        "source_registration_count": len(registrations),
        "integrated_row_count": len(rows),
        "integrity_failure_count": len(integrity_failures),
        "integrity_failures": integrity_failures,
        "selection_status_counts": dict(sorted(selection_counts.items())),
        "owner_cell_counts": dict(sorted(cell_counts.items())),
        "profile_counts": dict(sorted(profile_counts.items())),
        "outcome_observation_counts": dict(sorted(outcomes.items())),
        "exact_r3_owner_parity_required": True,
        "profile_source": "R4_1_FROZEN_POINT_IN_TIME_PROFILE",
        "strategy_source": "R3_EXACT_LINEAGE_OWNER_V2",
        "expected_move_source": "A3_2_SUPPORT_AWARE_CALIBRATION",
        "outcome_source": "R4_1_EXACT_R4_PARITY_GROUND_TRUTH",
        "unsupported_cells_fail_closed": True,
        "runtime_expected_move_mode_change": False,
        "canonical_strategy_profile_promotion": False,
        "canonical_expected_move_promotion": False,
        "production_promotion_performed": False,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        **SAFETY,
    }
    return {"summary": summary, "rows": rows}


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "select_expected_move_evidence",
    "build_overlay",
]
