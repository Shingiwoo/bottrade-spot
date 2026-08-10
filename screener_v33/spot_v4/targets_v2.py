from __future__ import annotations

"""SPOT V4 P2 adaptive target and runner-depth research.

This module is intentionally non-executing.  It builds a point-in-time target
ladder only for an already valid canonical Spot plan.  Canonical TP1 is
immutable, P1 ranking score/tier are forbidden as target-depth inputs, and
runner eligibility is a shadow annotation only.

The replay helper is deliberately conservative:

* the fill bar can establish a fill but cannot contribute target/MFE evidence;
* a later bar touching both the stop and a new target is marked ambiguous and
  the new target is not credited;
* target/runner milestones are observational and never mutate the stop or
  executor.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
import math
from typing import Any, Iterable, Mapping

VERSION = "SPOT_V4_ADAPTIVE_TARGET_ENGINE_V2"
PROFILE_VERSION = "SPOT_V4_TARGET_PROFILE_V2"
REPLAY_VERSION = "SPOT_V4_TARGET_DEPTH_REPLAY_V2"
RUNNER_VERSION = "SPOT_V4_RUNNER_ELIGIBILITY_V1"
EXECUTION_EFFECT = "NONE"
MAX_TARGETS = 10
EPSILON = 1e-9

# Ranking remains research telemetry.  Target depth may not depend on the P1
# result because P1 ordering was not proven on the historical control cohort.
FORBIDDEN_P1_FIELDS = frozenset({
    "p1_score",
    "p1_tier",
    "opportunity_score",
    "opportunity_tier",
    "ranking_score",
    "ranking_tier",
    "priority_score",
    "priority_tier",
})


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    text = str(value).strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _canonical(record: Mapping[str, Any]) -> Mapping[str, Any]:
    source = record.get("canonical_signal")
    return source if isinstance(source, Mapping) else record


def canonical_geometry(record: Mapping[str, Any]) -> dict[str, float | None]:
    source = _canonical(record)
    plan = _map(record.get("research_plan"))
    entry = _float(source.get("entry_reference") or record.get("entry_reference"))
    invalid = _float(
        source.get("invalid_below")
        or source.get("invalid")
        or plan.get("invalid_below")
        or plan.get("invalid")
    )
    tp1 = _float(source.get("tp1") or plan.get("tp1"))
    if tp1 is None:
        targets = source.get("targets")
        if isinstance(targets, list) and targets:
            first = targets[0]
            tp1 = _float(first.get("price")) if isinstance(first, Mapping) else _float(first)
    return {"entry": entry, "invalid": invalid, "tp1": tp1}


def _room_state(record: Mapping[str, Any]) -> str:
    snr = _map(record.get("support_resistance"))
    state = str(snr.get("room_state") or _map(record.get("research_plan")).get("room_state") or "").upper()
    if state:
        return state
    if snr.get("nearest_resistance") is None and bool(snr):
        return "OPEN_ROOM_NO_ACTIVE_RESISTANCE"
    return "UNKNOWN"


def _atr_pct(record: Mapping[str, Any], entry: float) -> float:
    explicit = _float(record.get("atr_15m_pct"))
    if explicit is not None and explicit >= 0:
        return explicit
    absolute = _float(record.get("atr_15m"))
    if absolute is not None and entry > 0:
        return max(0.0, absolute / entry * 100.0)
    return 0.0


def _p1_fields_present(record: Mapping[str, Any]) -> tuple[str, ...]:
    return tuple(sorted(field for field in FORBIDDEN_P1_FIELDS if field in record))


def target_profile_v2(record: Mapping[str, Any]) -> dict[str, Any]:
    mode = str(record.get("best_mode") or record.get("normalized_mode") or record.get("mode") or "UNKNOWN").upper()
    phase_payload = record.get("recent_impulse_phase")
    phase = str(phase_payload.get("phase") or "UNKNOWN").upper() if isinstance(phase_payload, Mapping) else "UNKNOWN"
    sources = {
        str(item).upper()
        for item in (record.get("discovery_sources") or [record.get("discovery_source")])
        if item
    }
    durable_leader = bool(
        record.get("leader_rotation_confirmed")
        or record.get("leader_evidence")
        or sources.intersection({"TOP_GAINER", "ACCELERATION_1H", "ACCELERATION_15M", "LEADER_ROTATION"})
    )
    continuation = bool(
        (record.get("structure_valid") and record.get("trigger_valid"))
        or record.get("persistent_acceptance")
        or "CONTINUATION" in mode
        or "RECLAIM" in mode
        or "PUMP" in mode
        or phase in {"INITIAL_IMPULSE", "ACTIVE_CONTINUATION", "MATURE_CONTINUATION", "EXTREME_CONTINUATION"}
    )
    extreme = bool(durable_leader and phase in {"MATURE_CONTINUATION", "EXTREME_CONTINUATION"})
    if extreme:
        profile, max_targets, horizon = "EXTREME", 10, 168
    elif durable_leader:
        profile, max_targets, horizon = "LEADER", 10, 168
    elif continuation:
        profile, max_targets, horizon = "CONTINUATION", 6, 72
    else:
        profile, max_targets, horizon = "NORMAL", 4, 24
    return {
        "version": PROFILE_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "profile": profile,
        "max_targets": max_targets,
        "horizon_hours": horizon,
        "durable_leader_evidence": durable_leader,
        "continuation_evidence": continuation,
        "extreme_evidence": extreme,
        "p1_fields_used": [],
    }


def _structural_resistances(record: Mapping[str, Any], *, entry: float, tp1: float) -> list[dict[str, Any]]:
    snr = _map(record.get("support_resistance"))
    by_tf = _map(snr.get("by_timeframe"))
    out: list[dict[str, Any]] = []
    for timeframe, payload in by_tf.items():
        for zone in _list(_map(payload).get("zones")):
            if not isinstance(zone, Mapping):
                continue
            if str(zone.get("direction") or "").upper() != "RESISTANCE":
                continue
            if str(zone.get("state") or "ACTIVE").upper() != "ACTIVE":
                continue
            strength = _float(zone.get("strength_score"))
            if strength is not None and strength < 5.0:
                continue
            for boundary in ("bottom", "top"):
                price = _float(zone.get(boundary))
                if price is None or price <= max(entry, tp1) * (1.0 + EPSILON):
                    continue
                out.append({
                    "price": price,
                    "source": f"SNR_{timeframe}_{boundary.upper()}",
                    "kind": "STRUCTURAL_RESISTANCE",
                    "timeframe": str(timeframe),
                    "strength_score": strength,
                })
    nearest = _map(snr.get("nearest_resistance"))
    if nearest:
        for field in ("bottom", "top", "price", "base_price"):
            price = _float(nearest.get(field))
            if price is not None and price > max(entry, tp1) * (1.0 + EPSILON):
                out.append({
                    "price": price,
                    "source": f"NEAREST_RESISTANCE_{field.upper()}",
                    "kind": "STRUCTURAL_RESISTANCE",
                    "timeframe": str(nearest.get("timeframe") or "UNKNOWN"),
                    "strength_score": _float(nearest.get("strength_score")),
                })
    out.sort(key=lambda row: float(row["price"]))
    return out


def _cluster_structural(
    candidates: Iterable[Mapping[str, Any]], *, entry: float, atr_pct: float
) -> tuple[list[dict[str, Any]], float]:
    threshold_pct = max(0.35, max(0.0, atr_pct) * 0.50)
    ordered = sorted([dict(row) for row in candidates], key=lambda row: float(row["price"]))
    clusters: list[list[dict[str, Any]]] = []
    for row in ordered:
        if not clusters:
            clusters.append([row])
            continue
        prior = float(clusters[-1][-1]["price"])
        spacing = (float(row["price"]) / prior - 1.0) * 100.0
        if spacing <= threshold_pct + EPSILON:
            clusters[-1].append(row)
        else:
            clusters.append([row])
    out: list[dict[str, Any]] = []
    for cluster in clusters:
        prices = [float(row["price"]) for row in cluster]
        sources: list[str] = []
        for row in cluster:
            source = str(row.get("source") or "UNKNOWN")
            if source not in sources:
                sources.append(source)
        out.append({
            "near": min(prices),
            "far": max(prices),
            "sources": sources,
            "width_pct": round((max(prices) - min(prices)) / entry * 100.0, 6),
        })
    return out, threshold_pct


def _append_measurement_extensions(
    targets: list[dict[str, Any]],
    *,
    entry: float,
    risk: float,
    atr_pct: float,
    capacity: int,
    extension_cap_pct: float,
) -> None:
    if not targets:
        return
    cap_price = entry * (1.0 + max(0.0, extension_cap_pct) / 100.0)
    # Fixed ex-ante progression.  ATR/risk can widen a milestone but future
    # outcome data can never make it closer or farther.
    steps = (4.0, 5.0, 6.0, 8.0, 10.0, 12.0, 15.0, 18.0, 20.0)
    while len(targets) < capacity:
        prior = float(targets[-1]["price"])
        index = len(targets) - 1
        step_pct = max(steps[min(index, len(steps) - 1)], atr_pct * 1.25)
        by_spacing = prior * (1.0 + step_pct / 100.0)
        by_r = entry + risk * max(2.0, float(len(targets) + 1))
        price = max(by_spacing, by_r)
        if price > cap_price + EPSILON:
            break
        targets.append({
            "price": price,
            "source": f"P2_MEASUREMENT_EXTENSION_{step_pct:.3f}PCT",
            "kind": "MEASUREMENT_EXTENSION",
        })


def build_adaptive_target_ladder_v2(
    record: Mapping[str, Any], *, extension_cap_pct: float = 150.0
) -> dict[str, Any]:
    geometry = canonical_geometry(record)
    entry = geometry["entry"]
    invalid = geometry["invalid"]
    tp1 = geometry["tp1"]
    forbidden_present = _p1_fields_present(record)
    if entry is None or invalid is None or tp1 is None or not (0 < invalid < entry < tp1):
        return {
            "version": VERSION,
            "execution_effect": EXECUTION_EFFECT,
            "valid": False,
            "reason": "CANONICAL_GEOMETRY_INVALID",
            "targets": [],
            "p1_fields_present_but_ignored": list(forbidden_present),
            "p1_fields_used": [],
        }

    risk = entry - invalid
    risk_pct = risk / entry * 100.0
    atr_pct = _atr_pct(record, entry)
    profile = target_profile_v2(record)
    room_state = _room_state(record)
    open_room = room_state == "OPEN_ROOM_NO_ACTIVE_RESISTANCE"
    structural, cluster_threshold = _cluster_structural(
        _structural_resistances(record, entry=entry, tp1=tp1),
        entry=entry,
        atr_pct=atr_pct,
    )

    targets: list[dict[str, Any]] = [{
        "price": tp1,
        "source": "CANONICAL_TP1",
        "kind": "CANONICAL_TP1",
    }]
    for cluster in structural:
        if len(targets) >= int(profile["max_targets"]):
            break
        price = float(cluster["near"])
        if price <= float(targets[-1]["price"]) * (1.0 + EPSILON):
            continue
        targets.append({
            "price": price,
            "source": "|".join(cluster["sources"]),
            "kind": "STRUCTURAL_CLUSTER",
        })

    # Only genuinely open-room continuation/leader profiles receive synthetic
    # measurement milestones.  Finite-room plans remain bounded by structure.
    if open_room and profile["profile"] in {"CONTINUATION", "LEADER", "EXTREME"}:
        _append_measurement_extensions(
            targets,
            entry=entry,
            risk=risk,
            atr_pct=atr_pct,
            capacity=int(profile["max_targets"]),
            extension_cap_pct=extension_cap_pct,
        )

    deduped: list[dict[str, Any]] = []
    for item in sorted(targets, key=lambda row: float(row["price"])):
        if deduped and float(item["price"]) <= float(deduped[-1]["price"]) * (1.0 + EPSILON):
            continue
        deduped.append(dict(item))
    targets = deduped[:MAX_TARGETS]
    for level, item in enumerate(targets, start=1):
        price = float(item["price"])
        item.update({
            "level": level,
            "price": round(price, 10),
            "return_pct": round((price / entry - 1.0) * 100.0, 6),
            "rr": round((price - entry) / risk, 6),
        })

    canonical_preserved = bool(
        targets
        and abs(float(targets[0]["price"]) - tp1) <= max(EPSILON, abs(tp1) * 1e-12)
        and targets[0]["kind"] == "CANONICAL_TP1"
    )
    farthest_return = float(targets[-1]["return_pct"]) if targets else None
    canonical_ready = bool(
        record.get("canonical_ready")
        or str(record.get("status") or record.get("execution_state") or "").upper() in {"READY", "READY_SIGNAL"}
        or record.get("strategy_ready_executable_shadow")
    )
    runner_reasons: list[str] = []
    runner_eligible = True
    if not canonical_ready:
        runner_eligible = False
        runner_reasons.append("CANONICAL_READY_REQUIRED")
    if profile["profile"] not in {"CONTINUATION", "LEADER", "EXTREME"}:
        runner_eligible = False
        runner_reasons.append("CONTINUATION_OR_LEADER_PROFILE_REQUIRED")
    if len(targets) < 3:
        runner_eligible = False
        runner_reasons.append("TARGET_DEPTH_BELOW_3")
    if not open_room and (farthest_return is None or farthest_return < 12.0):
        runner_eligible = False
        runner_reasons.append("FINITE_ROOM_EXTENSION_BELOW_12PCT")
    if forbidden_present:
        runner_reasons.append("P1_FIELDS_PRESENT_BUT_IGNORED")
    if runner_eligible:
        runner_reasons.append("POINT_IN_TIME_EXTENSION_EVIDENCE_AVAILABLE")

    return {
        "version": VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "valid": canonical_preserved and bool(targets),
        "reason": "OK" if canonical_preserved and targets else "CANONICAL_TP1_NOT_PRESERVED",
        "entry_reference": round(entry, 10),
        "invalid_below": round(invalid, 10),
        "risk_pct": round(risk_pct, 6),
        "atr_15m_pct": round(atr_pct, 6),
        "room_state": room_state,
        "open_room_unbounded": open_room,
        "target_profile": profile,
        "cluster_threshold_pct": round(cluster_threshold, 6),
        "structural_cluster_count": len(structural),
        "structural_clusters": structural,
        "canonical_tp1": round(tp1, 10),
        "canonical_tp1_preserved": canonical_preserved,
        "target_count": len(targets),
        "targets": targets,
        "farthest_target_return_pct": farthest_return,
        "runner": {
            "version": RUNNER_VERSION,
            "execution_effect": EXECUTION_EFFECT,
            "eligible_shadow": runner_eligible,
            "reasons": runner_reasons,
            "activation": "AFTER_CANONICAL_TP1_ON_NEXT_BAR_ONLY",
        },
        "p1_fields_present_but_ignored": list(forbidden_present),
        "p1_fields_used": [],
    }


def _bar_time(bar: Mapping[str, Any], key: str) -> datetime | None:
    return _ts(bar.get(key))


def _fill_proxy(bar: Mapping[str, Any], *, entry: float, lower: float, upper: float) -> tuple[float | None, str]:
    low = _float(bar.get("low"))
    high = _float(bar.get("high"))
    if low is None or high is None or not (low <= upper and high >= lower):
        return None, "NO_ZONE_TOUCH"
    op = _float(bar.get("open"))
    if op is not None and lower <= op <= upper:
        return op, "BAR_OPEN_IN_ENTRY_ZONE"
    if low <= entry <= high:
        return entry, "ENTRY_REFERENCE_TRADED"
    if op is not None and op < lower:
        return lower, "LOWER_ZONE_BOUNDARY_PROXY"
    if op is not None and op > upper:
        return upper, "UPPER_ZONE_BOUNDARY_PROXY"
    return entry, "ENTRY_REFERENCE_PROXY"


@dataclass(frozen=True)
class TargetDepthReplay:
    state: str
    filled: bool
    fill_price: float | None
    fill_at: str | None
    highest_tp_hit: int
    first_hit_at: Mapping[str, str]
    same_bar_target_stop_ambiguity_count: int
    fill_bar_evidence_excluded: bool
    mfe_pct: float | None
    mae_pct: float | None
    post_tp1_next_bar_mfe_pct: float | None
    final_target_excess_pct: float | None
    version: str = REPLAY_VERSION
    execution_effect: str = EXECUTION_EFFECT


def replay_target_ladder_v2(
    bars: Iterable[Mapping[str, Any]],
    *,
    signal_at: Any,
    entry_reference: Any,
    entry_zone: Iterable[Any],
    stop: Any,
    targets: Iterable[Mapping[str, Any]],
) -> TargetDepthReplay:
    signal = _ts(signal_at)
    entry = _float(entry_reference)
    stop_f = _float(stop)
    zone = [_float(value) for value in entry_zone]
    ladder = sorted(
        [dict(item) for item in targets if _float(item.get("price")) is not None],
        key=lambda item: float(item["price"]),
    )
    if signal is None or entry is None or stop_f is None or len(zone) != 2 or any(value is None for value in zone) or not ladder:
        return TargetDepthReplay(
            state="REPLAY_UNAVAILABLE",
            filled=False,
            fill_price=None,
            fill_at=None,
            highest_tp_hit=0,
            first_hit_at={},
            same_bar_target_stop_ambiguity_count=0,
            fill_bar_evidence_excluded=True,
            mfe_pct=None,
            mae_pct=None,
            post_tp1_next_bar_mfe_pct=None,
            final_target_excess_pct=None,
        )
    lower, upper = float(zone[0]), float(zone[1])
    ordered = []
    for raw in bars:
        row = dict(raw)
        open_at = _bar_time(row, "open_time")
        close_at = _bar_time(row, "close_time")
        if open_at is None or close_at is None or close_at <= open_at or open_at <= signal:
            continue
        ordered.append(row)
    ordered.sort(key=lambda row: _bar_time(row, "open_time") or datetime.max.replace(tzinfo=UTC))

    filled = False
    fill_price: float | None = None
    fill_at: str | None = None
    highest = 0
    first_hit: dict[str, str] = {}
    ambiguity = 0
    max_high: float | None = None
    min_low: float | None = None
    tp1_hit_bar: int | None = None
    final_hit_bar: int | None = None
    post_tp1_max: float | None = None
    post_final_max: float | None = None

    for index, row in enumerate(ordered):
        close_at = _bar_time(row, "close_time")
        high = _float(row.get("high"))
        low = _float(row.get("low"))
        if close_at is None or high is None or low is None:
            continue
        if not filled:
            proxy, _reason = _fill_proxy(row, entry=entry, lower=lower, upper=upper)
            if proxy is None:
                continue
            filled = True
            fill_price = float(proxy)
            fill_at = close_at.isoformat()
            # Exact intrabar order relative to the fill is unknown.  Do not let
            # this bar contribute target, stop, MFE or MAE evidence.
            continue

        max_high = high if max_high is None else max(max_high, high)
        min_low = low if min_low is None else min(min_low, low)
        if tp1_hit_bar is not None and index > tp1_hit_bar:
            post_tp1_max = high if post_tp1_max is None else max(post_tp1_max, high)
        if final_hit_bar is not None and index > final_hit_bar:
            post_final_max = high if post_final_max is None else max(post_final_max, high)

        newly_reached = [
            level
            for level, item in enumerate(ladder, start=1)
            if level > highest and high + EPSILON >= float(item["price"])
        ]
        stop_touch = low <= stop_f + EPSILON
        if stop_touch and newly_reached:
            ambiguity += 1
            return TargetDepthReplay(
                state="TARGET_STOP_SAME_BAR_AMBIGUOUS",
                filled=True,
                fill_price=round(fill_price, 10) if fill_price is not None else None,
                fill_at=fill_at,
                highest_tp_hit=highest,
                first_hit_at=first_hit,
                same_bar_target_stop_ambiguity_count=ambiguity,
                fill_bar_evidence_excluded=True,
                mfe_pct=round((max_high / fill_price - 1.0) * 100.0, 6) if max_high is not None and fill_price else None,
                mae_pct=round((min_low / fill_price - 1.0) * 100.0, 6) if min_low is not None and fill_price else None,
                post_tp1_next_bar_mfe_pct=(
                    round((post_tp1_max / float(ladder[0]["price"]) - 1.0) * 100.0, 6)
                    if post_tp1_max is not None and highest >= 1
                    else None
                ),
                final_target_excess_pct=(
                    round((post_final_max / float(ladder[-1]["price"]) - 1.0) * 100.0, 6)
                    if post_final_max is not None and highest >= len(ladder)
                    else None
                ),
            )
        if stop_touch:
            state = "STOP_AFTER_TARGETS" if highest else "STOP_BEFORE_TP1"
            return TargetDepthReplay(
                state=state,
                filled=True,
                fill_price=round(fill_price, 10) if fill_price is not None else None,
                fill_at=fill_at,
                highest_tp_hit=highest,
                first_hit_at=first_hit,
                same_bar_target_stop_ambiguity_count=ambiguity,
                fill_bar_evidence_excluded=True,
                mfe_pct=round((max_high / fill_price - 1.0) * 100.0, 6) if max_high is not None and fill_price else None,
                mae_pct=round((min_low / fill_price - 1.0) * 100.0, 6) if min_low is not None and fill_price else None,
                post_tp1_next_bar_mfe_pct=(
                    round((post_tp1_max / float(ladder[0]["price"]) - 1.0) * 100.0, 6)
                    if post_tp1_max is not None and highest >= 1
                    else None
                ),
                final_target_excess_pct=(
                    round((post_final_max / float(ladder[-1]["price"]) - 1.0) * 100.0, 6)
                    if post_final_max is not None and highest >= len(ladder)
                    else None
                ),
            )
        if newly_reached:
            highest = max(newly_reached)
            for level in newly_reached:
                first_hit.setdefault(str(level), close_at.isoformat())
            if tp1_hit_bar is None and highest >= 1:
                tp1_hit_bar = index
            if final_hit_bar is None and highest >= len(ladder):
                final_hit_bar = index

    if not filled:
        state = "NO_FILL"
    elif highest >= len(ladder):
        state = "FINAL_TARGET_REACHED_WINDOW_END"
    elif highest >= 1:
        state = "TARGETS_REACHED_WINDOW_END"
    else:
        state = "FILLED_WINDOW_END"
    return TargetDepthReplay(
        state=state,
        filled=filled,
        fill_price=round(fill_price, 10) if fill_price is not None else None,
        fill_at=fill_at,
        highest_tp_hit=highest,
        first_hit_at=first_hit,
        same_bar_target_stop_ambiguity_count=ambiguity,
        fill_bar_evidence_excluded=True,
        mfe_pct=round((max_high / fill_price - 1.0) * 100.0, 6) if max_high is not None and fill_price else None,
        mae_pct=round((min_low / fill_price - 1.0) * 100.0, 6) if min_low is not None and fill_price else None,
        post_tp1_next_bar_mfe_pct=(
            round((post_tp1_max / float(ladder[0]["price"]) - 1.0) * 100.0, 6)
            if post_tp1_max is not None and highest >= 1
            else None
        ),
        final_target_excess_pct=(
            round((post_final_max / float(ladder[-1]["price"]) - 1.0) * 100.0, 6)
            if post_final_max is not None and highest >= len(ladder)
            else None
        ),
    )


def replay_as_dict(result: TargetDepthReplay) -> dict[str, Any]:
    return {
        "version": result.version,
        "execution_effect": result.execution_effect,
        "state": result.state,
        "filled": result.filled,
        "fill_price": result.fill_price,
        "fill_at": result.fill_at,
        "highest_tp_hit": result.highest_tp_hit,
        "first_hit_at": dict(result.first_hit_at),
        "same_bar_target_stop_ambiguity_count": result.same_bar_target_stop_ambiguity_count,
        "fill_bar_evidence_excluded": result.fill_bar_evidence_excluded,
        "mfe_pct": result.mfe_pct,
        "mae_pct": result.mae_pct,
        "post_tp1_next_bar_mfe_pct": result.post_tp1_next_bar_mfe_pct,
        "final_target_excess_pct": result.final_target_excess_pct,
    }


__all__ = [
    "FORBIDDEN_P1_FIELDS",
    "MAX_TARGETS",
    "VERSION",
    "build_adaptive_target_ladder_v2",
    "canonical_geometry",
    "replay_as_dict",
    "replay_target_ladder_v2",
    "target_profile_v2",
]
