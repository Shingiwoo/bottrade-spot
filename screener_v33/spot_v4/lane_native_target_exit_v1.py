from __future__ import annotations

"""Lane-native target/exit semantics for Spot V4 MEDIUM/SWING.

S8 is a research adapter. It consumes:
- S7 lane regime/remaining-move compatibility;
- Phase-7 target/exit plan (TP1 + canonical exit behavior);
- exact-generation S2/S3 qualification evidence.

It intentionally does NOT promote Phase-7 synthetic risk-spacing extensions
into MEDIUM/SWING lane-native targets. TP1 remains the first edge/milestone.
Later targets require causal HTF structure/liquidity evidence.

Target ladder and exit allocation are separate contracts:
    more target slots != more exit slices
    FULL_TP1 remains FULL_TP1
"""

from collections import Counter
from datetime import UTC, datetime
from decimal import Decimal, ROUND_FLOOR, InvalidOperation
import math
from typing import Any, Mapping


MODEL = "SPOT_V4_LANE_NATIVE_TARGET_EXIT_V1"
SCHEMA_VERSION = "2.0.0"

S7_MODEL = "SPOT_V4_LANE_REGIME_REMAINING_MOVE_V1"
PHASE7_MODEL = "SPOT_V4_FINAL_TARGET_EXIT_PLAN_RESEARCH_V1"
EVIDENCE_MODEL = "SPOT_V4_FINAL_QUALIFICATION_EVIDENCE_V1"

LANES = frozenset({"MEDIUM", "SWING"})
DECISION_AUTHORITY = "RESEARCH_TARGET_EXIT_ONLY"
EXECUTION_EFFECT = "NONE"
MIN_TARGET_SPACING_PCT = 1.0

LANE_TARGET_INTENT = {
    "MEDIUM": {
        "preferred_depth_min": 3,
        "preferred_depth_max": 5,
        "capacity": 5,
        "target_timeframes": ["4h", "1d"],
        "runner_management_timeframes": ["1h"],
        "horizon": "1_2_DAYS",
    },
    "SWING": {
        "preferred_depth_min": 4,
        "preferred_depth_max": 10,
        "capacity": 10,
        "target_timeframes": ["1d", "1w"],
        "fallback_target_timeframes": ["4h"],
        "runner_management_timeframes": ["4h", "1h"],
        "horizon": "UP_TO_7_DAYS",
    },
}


def _parse_dt(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        dt = value
    else:
        try:
            dt = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
        except (TypeError, ValueError):
            return None
    if dt.tzinfo is None or dt.utcoffset() is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _iso(value: Any) -> str | None:
    dt = _parse_dt(value)
    return dt.isoformat().replace("+00:00", "Z") if dt else None


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _decimal(value: Any) -> Decimal | None:
    if value in (None, ""):
        return None
    try:
        out = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return None
    return out if out.is_finite() else None


def _tick_floor(price: float, tick_size: float | None) -> float:
    if tick_size is None or tick_size <= 0:
        return round(price, 12)
    p = _decimal(price)
    t = _decimal(tick_size)
    if p is None or t is None or p <= 0 or t <= 0:
        return round(price, 12)
    units = (p / t).to_integral_value(rounding=ROUND_FLOOR)
    return float(units * t)


def _index_exact(
    state: Mapping[str, Any] | None,
    *,
    duplicate_error: str,
) -> dict[tuple[str, str], dict[str, Any]]:
    result: dict[tuple[str, str], dict[str, Any]] = {}
    for raw in ((state or {}).get("contexts") or []):
        if not isinstance(raw, Mapping):
            continue
        oid = str(raw.get("opportunity_id") or "")
        gid = str(raw.get("generation_id") or "")
        if not oid or not gid:
            continue
        key = (oid, gid)
        if key in result:
            raise ValueError(duplicate_error)
        result[key] = dict(raw)
    return result


def _phase7_tp1(row: Mapping[str, Any]) -> tuple[dict[str, Any] | None, float | None, float | None]:
    plan = row.get("target_plan") if isinstance(row.get("target_plan"), Mapping) else {}
    targets = [x for x in (plan.get("targets") or []) if isinstance(x, Mapping)]
    if not targets:
        return None, None, None
    first = targets[0]
    if int(first.get("level") or 0) != 1:
        return None, None, None
    price = _float(first.get("price"))
    entry = _float(plan.get("entry_reference"))
    if price is None or entry is None or not (0 < entry < price):
        return None, None, None
    return dict(first), entry, _float(plan.get("tick_size"))


def _zone_price(value: Any) -> float | None:
    if not isinstance(value, Mapping):
        return None
    for key in ("bottom", "price", "top"):
        number = _float(value.get(key))
        if number is not None and number > 0:
            return number
    return None


def _latest_high_price(snapshot: Mapping[str, Any] | None) -> tuple[float | None, dict[str, Any]]:
    snap = snapshot if isinstance(snapshot, Mapping) else {}
    structure = snap.get("structure") if isinstance(snap.get("structure"), Mapping) else {}
    high = structure.get("latest_high") if isinstance(structure.get("latest_high"), Mapping) else {}
    price = _float(high.get("price"))
    return price, dict(high)


def _resistance_price(snapshot: Mapping[str, Any] | None) -> tuple[float | None, dict[str, Any]]:
    snap = snapshot if isinstance(snapshot, Mapping) else {}
    support = snap.get("support_demand") if isinstance(snap.get("support_demand"), Mapping) else {}
    zone = support.get("nearest_resistance") if isinstance(support.get("nearest_resistance"), Mapping) else {}
    return _zone_price(zone), dict(zone)


def _candidate_levels(
    *,
    lane: str,
    evidence: Mapping[str, Any],
    entry: float,
    tp1_price: float,
    tick_size: float | None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    native = evidence.get("native_htf_structure") if isinstance(evidence.get("native_htf_structure"), Mapping) else {}
    timeframes = native.get("timeframes") if isinstance(native.get("timeframes"), Mapping) else {}
    intent = LANE_TARGET_INTENT[lane]

    w1_snapshot = timeframes.get("1w") if isinstance(timeframes.get("1w"), Mapping) else None
    w1_available = bool(
        isinstance(w1_snapshot, Mapping)
        and w1_snapshot.get("status") == "PASS"
        and w1_snapshot.get("available") is True
        and w1_snapshot.get("causal_boundary_verified") is True
    )
    provenance = {
        "preferred_target_timeframes": list(intent["target_timeframes"]),
        "fallback_target_timeframes": list(intent.get("fallback_target_timeframes") or []),
        "w1_status": "AVAILABLE" if w1_available else "UNAVAILABLE_NOT_PRODUCED_OR_NOT_CAUSAL",
        "w1_target_invented": False,
        "synthetic_phase7_extensions_used": False,
        "phase7_tp1_used": True,
    }

    if lane == "MEDIUM":
        ordered_frames = [("4h", False), ("1d", False)]
    else:
        ordered_frames = [("1d", False), ("1w", False), ("4h", True)]

    candidates: list[dict[str, Any]] = []
    for tf, fallback in ordered_frames:
        snap = timeframes.get(tf) if isinstance(timeframes.get(tf), Mapping) else {}
        if not snap:
            continue
        if snap.get("causal_boundary_verified") is not True:
            continue

        resistance, resistance_meta = _resistance_price(snap)
        if resistance is not None:
            normalized = _tick_floor(resistance, tick_size)
            if normalized > tp1_price:
                candidates.append({
                    "price": normalized,
                    "timeframe": tf,
                    "kind": "HTF_SUPPLY_RESISTANCE_MILESTONE",
                    "source": "S2_NATIVE_HTF_NEAREST_RESISTANCE",
                    "fallback": fallback,
                    "metadata": resistance_meta,
                })

        high_price, high_meta = _latest_high_price(snap)
        if high_price is not None:
            normalized = _tick_floor(high_price, tick_size)
            if normalized > tp1_price:
                candidates.append({
                    "price": normalized,
                    "timeframe": tf,
                    "kind": "HTF_LIQUIDITY_SWING_HIGH_MILESTONE",
                    "source": "S2_NATIVE_HTF_CONFIRMED_SWING_HIGH",
                    "fallback": fallback,
                    "metadata": high_meta,
                })

    # Higher-timeframe preference resolves near-duplicate prices, while the
    # final ladder itself must remain price-ascending.
    tf_priority = {"1w": 0, "1d": 1, "4h": 2, "1h": 3}
    candidates.sort(
        key=lambda item: (
            float(item["price"]),
            tf_priority.get(str(item["timeframe"]), 9),
            str(item["kind"]),
        )
    )

    deduped: list[dict[str, Any]] = []
    for item in candidates:
        if deduped:
            prior = deduped[-1]
            distance = abs(float(item["price"]) / float(prior["price"]) - 1.0) * 100.0
            if distance < MIN_TARGET_SPACING_PCT:
                # Keep higher-timeframe evidence for effectively the same milestone.
                if tf_priority.get(str(item["timeframe"]), 9) < tf_priority.get(str(prior["timeframe"]), 9):
                    deduped[-1] = item
                continue
        deduped.append(item)

    max_extra = max(0, int(intent["capacity"]) - 1)
    return deduped[:max_extra], provenance


def _lane_ladder(
    *,
    lane: str,
    phase7: Mapping[str, Any],
    evidence: Mapping[str, Any],
) -> dict[str, Any]:
    tp1, entry, tick_size = _phase7_tp1(phase7)
    intent = dict(LANE_TARGET_INTENT[lane])
    base = {
        "lane": lane,
        "entry_reference": entry,
        "preferred_depth_min": intent["preferred_depth_min"],
        "preferred_depth_max": intent["preferred_depth_max"],
        "capacity": intent["capacity"],
        "horizon": intent["horizon"],
        "targets": [],
        "target_count": 0,
        "depth_status": "WAIT_PHASE7_TP1",
        "lane_native_depth_ready": False,
        "synthetic_extension_used": False,
        "fallback_used": False,
        "provenance": {},
    }
    if tp1 is None or entry is None:
        return base

    first = {
        **tp1,
        "level": 1,
        "timeframe": tp1.get("timeframe") or "execution_edge",
        "kind": "FIRST_EDGE_MILESTONE",
        "source": "PHASE7_CANONICAL_TP1",
        "lane_native": False,
        "return_pct": round((float(tp1["price"]) / entry - 1.0) * 100.0, 6),
    }
    targets = [first]

    extra, provenance = _candidate_levels(
        lane=lane,
        evidence=evidence,
        entry=entry,
        tp1_price=float(first["price"]),
        tick_size=tick_size,
    )
    previous = float(first["price"])
    for item in extra:
        price = float(item["price"])
        spacing = (price / previous - 1.0) * 100.0
        if spacing + 1e-12 < MIN_TARGET_SPACING_PCT:
            continue
        targets.append({
            **item,
            "level": len(targets) + 1,
            "lane_native": True,
            "return_pct": round((price / entry - 1.0) * 100.0, 6),
        })
        previous = price
        if len(targets) >= int(intent["capacity"]):
            break

    count = len(targets)
    if count >= int(intent["preferred_depth_min"]):
        depth_status = "LANE_NATIVE_DEPTH_READY"
        depth_ready = True
    elif count > 1:
        depth_status = "PARTIAL_STRUCTURAL_DEPTH_NO_SYNTHETIC_FILL"
        depth_ready = False
    else:
        depth_status = "TP1_ONLY_NO_HTF_MILESTONE"
        depth_ready = False

    base.update({
        "targets": targets,
        "target_count": count,
        "depth_status": depth_status,
        "lane_native_depth_ready": depth_ready,
        "synthetic_extension_used": False,
        "fallback_used": any(bool(x.get("fallback")) for x in targets[1:]),
        "provenance": provenance,
    })
    return base


def _exit_semantics(
    *,
    lane: str,
    phase7: Mapping[str, Any],
    target_ladder: Mapping[str, Any],
) -> dict[str, Any]:
    source = phase7.get("exit_plan") if isinstance(phase7.get("exit_plan"), Mapping) else {}
    allocations = [
        dict(x)
        for x in (source.get("allocations") or [])
        if isinstance(x, Mapping)
    ]
    policy = str(source.get("exit_policy_id") or "")
    later_target_fraction = sum(
        float(x.get("fraction") or 0.0)
        for x in allocations
        if int(x.get("target_level") or 0) > 1
    )
    runner_fraction = float(source.get("runner_fraction") or 0.0)
    residual = later_target_fraction + runner_fraction
    tp1_fraction = sum(
        float(x.get("fraction") or 0.0)
        for x in allocations
        if int(x.get("target_level") or 0) == 1
    )

    if policy == "FULL_TP1_V1" or residual <= 1e-12:
        tp1_action = "FULL_EXIT_AT_TP1"
        runner = {
            "active": False,
            "fraction": 0.0,
            "management_timeframes": [],
            "activation_after_target_level": None,
            "exit_policy_id": None,
            "activation_reason": "NO_RESIDUAL_POSITION_AFTER_TP1",
        }
    else:
        tp1_action = "PARTIAL_EXIT_AT_TP1"
        explicit_runner = bool(source.get("runner_allowed")) and runner_fraction > 1e-12
        # Preserve the legacy annotation semantics for non-canonical research
        # policies while exposing the explicit P5-B runner contract when the
        # canonical STANDARD policy supplies runner metadata.
        legacy_residual_management = not explicit_runner and residual > 1e-12
        runner_enabled = explicit_runner or legacy_residual_management
        runner = {
            "active": runner_enabled,
            "fraction": round(runner_fraction, 12),
            "management_timeframes": (
                list(LANE_TARGET_INTENT[lane]["runner_management_timeframes"])
                if runner_enabled
                else []
            ),
            "activation_after_target_level": (
                source.get("runner_activation_after_target_level")
                if explicit_runner
                else None
            ),
            "exit_policy_id": (
                source.get("runner_exit_policy_id")
                if explicit_runner
                else None
            ),
            "activation_reason": (
                "P5B_CANONICAL_RUNNER_FRACTION_AFTER_TP2"
                if explicit_runner
                else "EXISTING_EXIT_POLICY_LEAVES_RESIDUAL_POSITION"
            ),
        }

    return {
        "canonical_exit_policy_id": policy or None,
        "canonical_allocations": allocations,
        "tp1_fraction": round(tp1_fraction, 12),
        "later_target_fraction": round(later_target_fraction, 12),
        "runner_fraction": round(runner_fraction, 12),
        "residual_after_tp1_fraction": round(residual, 12),
        "tp1_action": tp1_action,
        "profile_specific_tp1_only_preserved": policy == "FULL_TP1_V1",
        "target_count_does_not_change_exit_allocation": True,
        "runner_auto_enabled_by_target_depth": False,
        "runner_management": runner,
        "advanced_runner_auto_promotion": False,
        "source_exit_plan_preserved": True,
        "target_depth": target_ladder.get("target_count"),
    }


def _classify(
    s7: Mapping[str, Any],
    *,
    phase7: Mapping[str, Any] | None,
    evidence: Mapping[str, Any] | None,
    evaluated_at: datetime,
) -> dict[str, Any]:
    lane = str(s7.get("lane") or "").upper()
    base = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "opportunity_id": s7.get("opportunity_id"),
        "generation_id": s7.get("generation_id"),
        "market_context_id": s7.get("market_context_id"),
        "symbol": s7.get("symbol"),
        "side": s7.get("side"),
        "lane": lane or None,
        "evaluated_at": _iso(evaluated_at),
        "s7_compatibility_status": s7.get("compatibility_status"),
        "target_exit_status": "WAIT_INTEGRITY",
        "target_exit_ready": False,
        "target_ladder": None,
        "exit_semantics": None,
        "reason_codes": [],
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "shadow_only": True,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }
    if lane not in LANES:
        base["target_exit_status"] = "OUT_OF_SCOPE"
        base["reason_codes"] = ["S8_MEDIUM_SWING_ONLY"]
        return base

    if s7.get("compatible") is not True:
        base["target_exit_status"] = "WAIT_S7_COMPATIBILITY"
        base["reason_codes"] = [
            str(s7.get("compatibility_status") or "S7_NOT_COMPATIBLE")
        ]
        return base

    p7 = phase7 if isinstance(phase7, Mapping) else {}
    ev = evidence if isinstance(evidence, Mapping) else {}
    oid = str(s7.get("opportunity_id") or "")
    gid = str(s7.get("generation_id") or "")
    if (
        not p7
        or str(p7.get("opportunity_id") or "") != oid
        or str(p7.get("generation_id") or "") != gid
        or p7.get("target_exit_complete") is not True
    ):
        base["target_exit_status"] = "WAIT_PHASE7_TARGET_EXIT"
        base["reason_codes"] = ["EXACT_PHASE7_TARGET_EXIT_MISSING_OR_INCOMPLETE"]
        return base
    if (
        not ev
        or str(ev.get("opportunity_id") or "") != oid
        or str(ev.get("generation_id") or "") != gid
        or str(ev.get("market_context_id") or "") != str(s7.get("market_context_id") or "")
    ):
        base["target_exit_status"] = "WAIT_HTF_TARGET_EVIDENCE"
        base["reason_codes"] = ["EXACT_GENERATION_HTF_EVIDENCE_MISMATCH"]
        return base

    ladder = _lane_ladder(lane=lane, phase7=p7, evidence=ev)
    exit_semantics = _exit_semantics(
        lane=lane,
        phase7=p7,
        target_ladder=ladder,
    )
    if not ladder.get("targets"):
        base["target_exit_status"] = "WAIT_PHASE7_TP1"
        base["reason_codes"] = ["PHASE7_TP1_INVALID_OR_MISSING"]
        return base

    base["target_ladder"] = ladder
    base["exit_semantics"] = exit_semantics
    base["target_exit_ready"] = True
    base["target_exit_status"] = "LANE_NATIVE_TARGET_EXIT_READY"
    reasons = [
        "PHASE7_TP1_PRESERVED_AS_FIRST_EDGE",
        "LANE_NATIVE_HTF_TARGETS_ONLY_AFTER_TP1",
        "PHASE7_SYNTHETIC_EXTENSIONS_EXCLUDED_FROM_S8",
        "TARGET_LADDER_SEPARATE_FROM_EXIT_ALLOCATION",
    ]
    if ladder.get("lane_native_depth_ready") is True:
        reasons.append("PREFERRED_LANE_TARGET_DEPTH_SUPPORTED_BY_STRUCTURE")
    else:
        reasons.append("PARTIAL_TARGET_DEPTH_PRESERVED_NO_SYNTHETIC_FILL")
    if exit_semantics.get("profile_specific_tp1_only_preserved") is True:
        reasons.append("FULL_TP1_EXIT_BEHAVIOR_PRESERVED")
    if lane == "SWING" and ladder.get("provenance", {}).get("w1_status") != "AVAILABLE":
        reasons.append("W1_TARGET_SOURCE_UNAVAILABLE_NOT_INVENTED")
    base["reason_codes"] = reasons
    return base


def build_lane_native_target_exit_registry(
    *,
    s7_state: Mapping[str, Any],
    phase7_target_exit_state: Mapping[str, Any],
    qualification_evidence_state: Mapping[str, Any],
    evaluated_at: Any = None,
    upstream_max_age_minutes: float = 15.0,
) -> dict[str, Any]:
    if str(s7_state.get("model") or "") != S7_MODEL:
        raise ValueError("S8_S7_MODEL_MISMATCH")
    if str(phase7_target_exit_state.get("model") or "") != PHASE7_MODEL:
        raise ValueError("S8_PHASE7_MODEL_MISMATCH")
    if str(qualification_evidence_state.get("model") or "") != EVIDENCE_MODEL:
        raise ValueError("S8_EVIDENCE_MODEL_MISMATCH")

    now = _parse_dt(evaluated_at) or datetime.now(UTC)
    for label, state in (
        ("S7", s7_state),
        ("PHASE7", phase7_target_exit_state),
        ("EVIDENCE", qualification_evidence_state),
    ):
        stamp = _parse_dt(state.get("evaluated_at"))
        if stamp is None:
            raise ValueError(f"S8_{label}_TIME_MISSING")
        age = (now - stamp).total_seconds()
        if age < -1.0:
            raise ValueError(f"S8_{label}_FROM_FUTURE")
        if age > float(upstream_max_age_minutes) * 60.0:
            raise ValueError(f"S8_{label}_STALE")

    phase7 = _index_exact(
        phase7_target_exit_state,
        duplicate_error="S8_PHASE7_IDENTITY_DUPLICATE",
    )
    evidence = _index_exact(
        qualification_evidence_state,
        duplicate_error="S8_EVIDENCE_IDENTITY_DUPLICATE",
    )

    contexts: list[dict[str, Any]] = []
    for raw in s7_state.get("contexts") or []:
        if not isinstance(raw, Mapping):
            continue
        oid = str(raw.get("opportunity_id") or "")
        gid = str(raw.get("generation_id") or "")
        if str(raw.get("lane") or "").upper() not in LANES:
            continue
        contexts.append(
            _classify(
                raw,
                phase7=phase7.get((oid, gid)),
                evidence=evidence.get((oid, gid)),
                evaluated_at=now,
            )
        )

    contexts.sort(
        key=lambda row: (
            str(row.get("symbol") or ""),
            str(row.get("opportunity_id") or ""),
        )
    )
    statuses = Counter(str(row.get("target_exit_status") or "UNKNOWN") for row in contexts)
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(now),
        "counts": {
            "contexts": len(contexts),
            "ready": sum(row.get("target_exit_ready") is True for row in contexts),
            "preferred_depth_ready": sum(
                bool((row.get("target_ladder") or {}).get("lane_native_depth_ready"))
                for row in contexts
            ),
            "statuses": dict(sorted(statuses.items())),
        },
        "lane_target_intent": LANE_TARGET_INTENT,
        "target_contract": {
            "tp1_role": "FIRST_EDGE_MILESTONE_FROM_PHASE7",
            "later_targets": "CAUSAL_LANE_NATIVE_HTF_ONLY",
            "synthetic_phase7_extension_promotion": False,
            "missing_htf_levels": "DO_NOT_SYNTHETICALLY_FILL",
            "target_count_defines_lane": False,
        },
        "exit_contract": {
            "target_ladder_equals_exit_ladder": False,
            "target_count_can_change_exit_allocation": False,
            "full_tp1_baseline_preserved": True,
            "runner_requires_existing_residual_position": True,
            "advanced_runner_auto_promotion": False,
        },
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "shadow_only": True,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "contexts": contexts,
    }


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "build_lane_native_target_exit_registry",
]
