from __future__ import annotations

"""P3 Expected Move / Target Path / Realistic Capture alignment research.

This layer is descriptive and research-only. It joins already-frozen A4 V2
Strategy/Profile + Expected Move evidence with R4.1 exact target-depth and A2
multi-horizon outcomes. It never changes Lane, Strategy, Profile, target, exit,
READY, PAPER, Telegram, BE, or LIVE authority.
"""

from collections import Counter, defaultdict
from datetime import UTC, datetime
import hashlib
import json
import math
import statistics
from typing import Any, Mapping

MODEL = "SPOT_V4_P3_EXPECTED_MOVE_CAPTURE_ALIGNMENT_V1"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"
LANE_SEMANTICS_ID = "SPOT_V4_LANE_CAPTURE_OBJECTIVES_V2"
LANE_SEMANTICS_VERSION = "2.0.0"

LANE_OBJECTIVES = {
    "FAST": {"floor_pct": 4.0, "ceiling_pct": 10.0, "horizon": "6h"},
    "MEDIUM": {"floor_pct": 20.0, "ceiling_pct": 40.0, "horizon": "48h"},
    "SWING": {"floor_pct": 50.0, "ceiling_pct": 100.0, "horizon": "7d"},
}
MIN_EXACT_MATURE_PER_CELL = 30

SAFETY = {
    "automatic_promotion": False,
    "production_mutation": False,
    "lane_mutation": False,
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
    "new_scheduler": False,
    "new_market_request": False,
    "future_outcome_used_for_decision": False,
    "outcome_feedback_to_selection": False,
}


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _num(value: Any) -> float | None:
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def _sha(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _iso(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _median(values: list[float | None]) -> float | None:
    clean = [float(x) for x in values if x is not None and math.isfinite(float(x))]
    return round(statistics.median(clean), 8) if clean else None


def _target_returns(reg: Mapping[str, Any]) -> list[float]:
    out: list[float] = []
    for raw in reg.get("targets") or []:
        if not isinstance(raw, Mapping):
            continue
        value = _num(raw.get("return_pct"))
        if value is not None:
            out.append(value)
    return out


def _exact_horizon(eval_row: Mapping[str, Any], lane: str) -> dict[str, Any]:
    obj = LANE_OBJECTIVES.get(lane)
    if not obj:
        return {"state": "UNSUPPORTED_LANE", "mature_complete": False}
    horizon = obj["horizon"]
    mh = _map(eval_row.get("multi_horizon"))
    if str(mh.get("a2_status") or "") != "A2_EXACT_IDENTITY_PASS":
        return {
            "state": "A2_EXACT_IDENTITY_UNAVAILABLE",
            "mature_complete": False,
            "horizon": horizon,
        }
    row = _map(_map(mh.get("horizons")).get(horizon))
    return {
        "state": row.get("state"),
        "data_complete": row.get("data_complete"),
        "mature_complete": (
            row.get("state") == "MATURE_COMPLETE" and row.get("data_complete") is True
        ),
        "horizon": horizon,
        "mfe_pct": _num(row.get("mfe_pct")),
        "mae_pct": _num(row.get("mae_pct")),
        "close_return_pct": _num(row.get("close_return_pct")),
        "coverage_ratio": _num(row.get("coverage_ratio")),
    }


def _expected_alignment(expected: Mapping[str, Any], lane: str) -> dict[str, Any]:
    objective = LANE_OBJECTIVES[lane]
    cases = _map(expected.get("calibrated_cases_pct"))
    base = _num(cases.get("base"))
    primary = _num(cases.get("primary"))
    stretch = _num(cases.get("stretch"))
    exact = (
        str(expected.get("selection_status") or "")
        == "EXACT_CELL_CASE_CONTRACT_RESEARCH_ONLY"
        and base is not None
        and primary is not None
        and stretch is not None
    )
    if not exact:
        return {
            "status": "NO_EXACT_CASE_CONTRACT",
            "exact_case_contract": False,
            "base_pct": base,
            "primary_pct": primary,
            "stretch_pct": stretch,
            "lane_floor_pct": objective["floor_pct"],
            "lane_ceiling_pct": objective["ceiling_pct"],
        }

    floor = float(objective["floor_pct"])
    if primary >= floor:
        status = "PRIMARY_MEETS_LANE_FLOOR"
    elif stretch >= floor:
        status = "ONLY_STRETCH_MEETS_LANE_FLOOR"
    else:
        status = "EXPECTED_MOVE_BELOW_LANE_FLOOR"
    return {
        "status": status,
        "exact_case_contract": True,
        "base_pct": base,
        "primary_pct": primary,
        "stretch_pct": stretch,
        "lane_floor_pct": floor,
        "lane_ceiling_pct": float(objective["ceiling_pct"]),
    }


def _target_alignment(target_returns: list[float], lane: str, expected: Mapping[str, Any]) -> dict[str, Any]:
    objective = LANE_OBJECTIVES[lane]
    if not target_returns:
        return {"status": "TARGET_PATH_MISSING", "target_count": 0}
    first = target_returns[0]
    last = target_returns[-1]
    floor = float(objective["floor_pct"])
    ceiling = float(objective["ceiling_pct"])
    cases = _map(expected.get("calibrated_cases_pct"))
    base = _num(cases.get("base"))
    primary = _num(cases.get("primary"))
    stretch = _num(cases.get("stretch"))

    tiers = []
    for idx, ret in enumerate(target_returns, start=1):
        if base is None or primary is None or stretch is None:
            tier = "NO_EXACT_EXPECTED_MOVE_CONTRACT"
        elif ret <= base:
            tier = "WITHIN_BASE"
        elif ret <= primary:
            tier = "WITHIN_PRIMARY"
        elif ret <= stretch:
            tier = "WITHIN_STRETCH"
        else:
            tier = "BEYOND_CALIBRATED_STRETCH"
        tiers.append({"level": idx, "return_pct": ret, "expected_move_tier": tier})

    if last < floor:
        status = "TARGET_PATH_BELOW_LANE_FLOOR"
    elif last < ceiling:
        status = "TARGET_PATH_COVERS_LANE_FLOOR"
    else:
        status = "TARGET_PATH_COVERS_LANE_OBJECTIVE_RANGE"

    overlap = None
    if base is not None and stretch is not None:
        low = max(floor, first, base)
        high = min(ceiling, last, stretch)
        if low <= high:
            overlap = {"low_pct": round(low, 8), "high_pct": round(high, 8)}
    return {
        "status": status,
        "target_count": len(target_returns),
        "first_target_return_pct": first,
        "max_target_return_pct": last,
        "covers_lane_floor": last >= floor,
        "covers_lane_ceiling": last >= ceiling,
        "research_overlap_band_pct": overlap,
        "target_tiers": tiers,
    }


def build_alignment(
    *,
    a4_rows: list[Mapping[str, Any]],
    registrations: list[Mapping[str, Any]],
    evaluations: list[Mapping[str, Any]],
    evaluated_at: datetime | None = None,
) -> dict[str, Any]:
    now = evaluated_at or datetime.now(UTC)
    reg_index = {str(x.get("signal_id") or ""): x for x in registrations if isinstance(x, Mapping)}
    eval_index = {}
    for row in evaluations:
        if not isinstance(row, Mapping):
            continue
        sid = str(_map(row.get("identity")).get("signal_id") or "")
        if sid:
            eval_index[sid] = row

    rows: list[dict[str, Any]] = []
    integrity: list[dict[str, Any]] = []
    for a4 in a4_rows:
        if not isinstance(a4, Mapping):
            continue
        sid = str(a4.get("signal_id") or "")
        reg = reg_index.get(sid)
        ev = eval_index.get(sid)
        failures: list[str] = []
        if not isinstance(reg, Mapping):
            failures.append("R41_REGISTRATION_MISSING")
        if not isinstance(ev, Mapping):
            failures.append("R41_EVALUATION_MISSING")
        if isinstance(reg, Mapping):
            if str(reg.get("signal_plan_hash") or "") != str(a4.get("signal_plan_hash") or ""):
                failures.append("PLAN_HASH_MISMATCH")
            if str(reg.get("registration_sha256") or "") != str(a4.get("r41_registration_sha256") or ""):
                failures.append("R41_REGISTRATION_SHA_MISMATCH")
        if isinstance(ev, Mapping):
            identity = _map(ev.get("identity"))
            if str(identity.get("signal_id") or "") != sid:
                failures.append("R41_SIGNAL_ID_MISMATCH")
            if str(identity.get("signal_plan_hash") or "") != str(a4.get("signal_plan_hash") or ""):
                failures.append("R41_EVALUATION_PLAN_HASH_MISMATCH")
        if failures:
            integrity.append({"signal_id": sid, "failures": sorted(set(failures))})
            continue

        sp = _map(a4.get("strategy_profile"))
        lane = str(sp.get("owner_lane") or "").upper()
        if lane not in LANE_OBJECTIVES:
            integrity.append({"signal_id": sid, "failures": ["UNSUPPORTED_LANE"]})
            continue

        expected = _map(a4.get("expected_move"))
        expected_alignment = _expected_alignment(expected, lane)
        targets = _target_returns(reg)
        target_alignment = _target_alignment(targets, lane, expected)
        horizon = _exact_horizon(ev, lane)
        first_edge = _map(ev.get("first_edge"))
        depth = _map(ev.get("target_depth"))

        mfe = _num(horizon.get("mfe_pct"))
        base = _num(expected_alignment.get("base_pct"))
        primary = _num(expected_alignment.get("primary_pct"))
        stretch = _num(expected_alignment.get("stretch_pct"))
        floor = float(LANE_OBJECTIVES[lane]["floor_pct"])

        realized = {
            "horizon": horizon.get("horizon"),
            "horizon_state": horizon.get("state"),
            "mature_complete": horizon.get("mature_complete") is True,
            "mfe_pct": mfe,
            "mae_pct": _num(horizon.get("mae_pct")),
            "close_return_pct": _num(horizon.get("close_return_pct")),
            "first_edge_outcome": first_edge.get("outcome"),
            "highest_tp_hit": depth.get("highest_tp_hit"),
            "target_leader": depth.get("target_leader"),
            "lane_floor_hit": bool(mfe is not None and mfe >= floor) if horizon.get("mature_complete") is True else None,
            "base_case_hit": bool(mfe is not None and base is not None and mfe >= base) if horizon.get("mature_complete") is True and base is not None else None,
            "primary_case_hit": bool(mfe is not None and primary is not None and mfe >= primary) if horizon.get("mature_complete") is True and primary is not None else None,
            "stretch_case_hit": bool(mfe is not None and stretch is not None and mfe >= stretch) if horizon.get("mature_complete") is True and stretch is not None else None,
        }

        target_hit_return = _num(depth.get("highest_target_return_pct"))
        if target_hit_return is None:
            target_hit_return = 0.0 if int(depth.get("highest_tp_hit") or 0) == 0 else None
        realized["target_depth_capture_proxy_pct_of_mfe"] = (
            round(100.0 * target_hit_return / mfe, 8)
            if target_hit_return is not None and mfe is not None and mfe > 0
            else None
        )

        if expected_alignment["exact_case_contract"] is not True:
            research_status = "UNSUPPORTED_EXPECTED_MOVE_CONTRACT"
        elif expected_alignment["status"] == "ONLY_STRETCH_MEETS_LANE_FLOOR":
            research_status = "LANE_OBJECTIVE_REQUIRES_STRETCH_ONLY"
        elif expected_alignment["status"] == "EXPECTED_MOVE_BELOW_LANE_FLOOR":
            research_status = "EXPECTED_MOVE_INCOMPATIBLE_WITH_LANE_OBJECTIVE"
        elif horizon.get("mature_complete") is not True:
            research_status = "WAIT_LANE_HORIZON_MATURITY"
        elif realized["primary_case_hit"] is True:
            research_status = "PRIMARY_CASE_OBSERVED_HIT"
        else:
            research_status = "PRIMARY_CASE_OBSERVED_MISS"

        row = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "signal_id": sid,
            "symbol": a4.get("symbol"),
            "decision_at": a4.get("decision_at"),
            "identity": dict(_map(a4.get("identity"))),
            "signal_plan_hash": a4.get("signal_plan_hash"),
            "owner_cell": sp.get("owner_cell"),
            "lane": lane,
            "strategy": sp.get("origin_primary_strategy"),
            "profile_id": sp.get("profile_id"),
            "lane_objective": {
                **LANE_OBJECTIVES[lane],
                "semantics_id": LANE_SEMANTICS_ID,
                "semantics_version": LANE_SEMANTICS_VERSION,
            },
            "expected_move_alignment": expected_alignment,
            "active_target_path_alignment": target_alignment,
            "realized_research_observation": realized,
            "research_status": research_status,
            "decision_authority": DECISION_AUTHORITY,
            "execution_effect": EXECUTION_EFFECT,
            **SAFETY,
        }
        row["row_sha256"] = _sha(row)
        rows.append(row)

    by_cell_rows: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        by_cell_rows[str(row.get("owner_cell") or "UNKNOWN")].append(row)

    by_cell = {}
    for cell, members in sorted(by_cell_rows.items()):
        mature = [x for x in members if _map(x.get("realized_research_observation")).get("mature_complete") is True]
        exact_mature = [x for x in mature if _map(x.get("expected_move_alignment")).get("exact_case_contract") is True]
        def _count(flag: str) -> int:
            return sum(_map(x.get("realized_research_observation")).get(flag) is True for x in exact_mature)
        exact_n = len(exact_mature)
        statuses = Counter(str(x.get("research_status") or "UNKNOWN") for x in members)
        by_cell[cell] = {
            "row_count": len(members),
            "mature_count": len(mature),
            "exact_case_mature_count": exact_n,
            "review_sample_gate": exact_n >= MIN_EXACT_MATURE_PER_CELL,
            "minimum_exact_mature_per_cell": MIN_EXACT_MATURE_PER_CELL,
            "lane_floor_hit_count": sum(_map(x.get("realized_research_observation")).get("lane_floor_hit") is True for x in mature),
            "lane_floor_hit_rate_pct": round(100.0 * sum(_map(x.get("realized_research_observation")).get("lane_floor_hit") is True for x in mature) / len(mature), 6) if mature else None,
            "base_case_hit_count": _count("base_case_hit"),
            "base_case_hit_rate_pct": round(100.0 * _count("base_case_hit") / exact_n, 6) if exact_n else None,
            "primary_case_hit_count": _count("primary_case_hit"),
            "primary_case_hit_rate_pct": round(100.0 * _count("primary_case_hit") / exact_n, 6) if exact_n else None,
            "stretch_case_hit_count": _count("stretch_case_hit"),
            "stretch_case_hit_rate_pct": round(100.0 * _count("stretch_case_hit") / exact_n, 6) if exact_n else None,
            "median_mfe_pct": _median([_num(_map(x.get("realized_research_observation")).get("mfe_pct")) for x in mature]),
            "median_mae_pct": _median([_num(_map(x.get("realized_research_observation")).get("mae_pct")) for x in mature]),
            "median_primary_expected_pct": _median([_num(_map(x.get("expected_move_alignment")).get("primary_pct")) for x in exact_mature]),
            "median_max_target_return_pct": _median([_num(_map(x.get("active_target_path_alignment")).get("max_target_return_pct")) for x in members]),
            "research_status_counts": dict(sorted(statuses.items())),
            "promotion_authority": False,
        }

    mature_all = [x for x in rows if _map(x.get("realized_research_observation")).get("mature_complete") is True]
    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": "PASS_P3_CAPTURE_ALIGNMENT" if not integrity else "P3_FAIL_CLOSED_INTEGRITY_ERRORS",
        "evaluated_at": _iso(now),
        "source_a4_row_count": len(a4_rows),
        "integrated_row_count": len(rows),
        "integrity_failure_count": len(integrity),
        "integrity_failures": integrity,
        "mature_lane_horizon_count": len(mature_all),
        "lane_floor_hit_count": sum(_map(x.get("realized_research_observation")).get("lane_floor_hit") is True for x in mature_all),
        "lane_floor_hit_rate_pct": round(100.0 * sum(_map(x.get("realized_research_observation")).get("lane_floor_hit") is True for x in mature_all) / len(mature_all), 6) if mature_all else None,
        "all_target_paths_cover_lane_floor_count": sum(_map(x.get("active_target_path_alignment")).get("covers_lane_floor") is True for x in rows),
        "exact_case_contract_row_count": sum(_map(x.get("expected_move_alignment")).get("exact_case_contract") is True for x in rows),
        "by_cell": by_cell,
        "review_gate": {
            "minimum_exact_mature_per_cell": MIN_EXACT_MATURE_PER_CELL,
            "same_cohort_threshold_tuning_allowed": False,
            "production_promotion_allowed": False,
        },
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        **SAFETY,
    }
    return {"summary": summary, "rows": rows}


__all__ = ["MODEL", "SCHEMA_VERSION", "LANE_OBJECTIVES", "build_alignment"]
