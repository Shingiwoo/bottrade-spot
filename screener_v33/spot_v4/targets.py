from __future__ import annotations

"""Adaptive Spot V4 target research adapted from the R3.4.1 ladder work.

Canonical v3.3.35 targets are never mutated here.  The module builds a shadow
ladder with ATR-aware target clustering, balanced long-range selection, durable
leader/continuation profiles and post-fill RR diagnostics.
"""

import math
from typing import Any, Iterable, Mapping

VERSION = "SPOT_V4_ADAPTIVE_TARGET_MODEL_V1"
PROFILE_VERSION = "SPOT_V4_TARGET_PROFILE_V1"
POST_FILL_VERSION = "SPOT_V4_POST_FILL_RR_REVALIDATION_V1"
MAX_TARGETS = 10
EPSILON = 1e-9


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _canonical_source(record: Mapping[str, Any]) -> Mapping[str, Any]:
    value = record.get("canonical_signal")
    return value if isinstance(value, Mapping) else record


def _target_candidates(record: Mapping[str, Any], entry: float) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    source = _canonical_source(record)
    targets = source.get("targets")
    if isinstance(targets, list):
        for index, item in enumerate(targets, start=1):
            if isinstance(item, Mapping):
                price = _float(item.get("price"))
                label = str(item.get("source") or f"CANONICAL_TP{index}")
            else:
                price = _float(item)
                label = f"CANONICAL_TP{index}"
            if price is not None and price > entry * (1 + EPSILON):
                result.append({"price": price, "source": label, "kind": "CANONICAL"})

    sr = record.get("support_resistance")
    if not isinstance(sr, Mapping) and isinstance(source.get("support_resistance"), Mapping):
        sr = source.get("support_resistance")
    if isinstance(sr, Mapping):
        for tf, payload in (sr.get("by_timeframe") or {}).items() if isinstance(sr.get("by_timeframe"), Mapping) else []:
            if not isinstance(payload, Mapping):
                continue
            for zone in payload.get("zones") or []:
                if not isinstance(zone, Mapping):
                    continue
                if str(zone.get("direction") or "").upper() != "RESISTANCE":
                    continue
                if str(zone.get("state") or "ACTIVE").upper() != "ACTIVE":
                    continue
                if _float(zone.get("strength_score")) is not None and float(zone.get("strength_score")) < 5.0:
                    continue
                for boundary in ("bottom", "top"):
                    price = _float(zone.get(boundary))
                    if price is not None and price > entry * (1 + EPSILON):
                        result.append({
                            "price": price,
                            "source": f"SNR_{tf}_{boundary.upper()}",
                            "kind": "STRUCTURAL",
                        })
    return result


def target_profile(record: Mapping[str, Any]) -> dict[str, Any]:
    mode = str(record.get("best_mode") or record.get("mode") or record.get("lane") or "UNKNOWN").upper()
    phase_payload = record.get("recent_impulse_phase")
    phase = str(phase_payload.get("phase") or "UNKNOWN").upper() if isinstance(phase_payload, Mapping) else "UNKNOWN"
    sources = {str(x).upper() for x in (record.get("discovery_sources") or [record.get("discovery_source")]) if x}
    durable_leader = bool(
        record.get("leader_rotation_confirmed")
        or record.get("leader_evidence")
        or sources.intersection({"TOP_GAINER", "ACCELERATION_1H", "ACCELERATION_15M", "LEADER_ROTATION"})
    )
    extreme = phase in {"EXTREME_CONTINUATION", "MATURE_CONTINUATION"} or "EXTREME" in mode
    continuation = bool(
        "CONTINUATION" in mode
        or "RECLAIM" in mode
        or "PUMP" in mode
        or phase in {"INITIAL_IMPULSE", "ACTIVE_CONTINUATION", "MATURE_CONTINUATION"}
    )
    if extreme and durable_leader:
        name, max_targets, horizon = "EXTREME", 10, 168
    elif durable_leader:
        name, max_targets, horizon = "LEADER", 10, 168
    elif continuation:
        name, max_targets, horizon = "CONTINUATION", 6, 72
    else:
        name, max_targets, horizon = "NORMAL", 4, 24
    return {
        "version": PROFILE_VERSION,
        "execution_effect": "NONE",
        "profile": name,
        "max_targets": max_targets,
        "horizon_hours": horizon,
        "durable_leader_evidence": durable_leader,
        "continuation_evidence": continuation,
        "extreme_evidence": extreme,
    }


def _cluster_candidates(
    candidates: Iterable[Mapping[str, Any]],
    *,
    entry: float,
    atr_15m_pct: float,
) -> tuple[list[dict[str, Any]], float]:
    threshold = max(0.35, max(0.0, atr_15m_pct) * 0.50)
    ordered = sorted(
        [dict(item) for item in candidates if (_float(item.get("price")) or 0) > entry],
        key=lambda item: float(item["price"]),
    )
    clusters: list[list[dict[str, Any]]] = []
    for item in ordered:
        if not clusters:
            clusters.append([item])
            continue
        prior = float(clusters[-1][-1]["price"])
        spacing = abs(float(item["price"]) - prior) / entry * 100.0
        if spacing <= threshold + EPSILON:
            clusters[-1].append(item)
        else:
            clusters.append([item])
    rows: list[dict[str, Any]] = []
    for cluster in clusters:
        levels = [float(item["price"]) for item in cluster]
        sources: list[str] = []
        kinds: set[str] = set()
        for item in cluster:
            source = str(item.get("source") or "UNKNOWN")
            if source not in sources:
                sources.append(source)
            kinds.add(str(item.get("kind") or "UNKNOWN"))
        rows.append({
            "near": min(levels),
            "far": max(levels),
            "levels": levels,
            "sources": sources,
            "kinds": sorted(kinds),
            "width_pct": round((max(levels) - min(levels)) / entry * 100.0, 6),
        })
    return rows, threshold


def _balanced_indices(count: int, capacity: int, mandatory: set[int]) -> list[int]:
    if count <= capacity:
        return list(range(count))
    chosen = set(index for index in mandatory if 0 <= index < count)
    chosen.add(0)
    chosen.add(count - 1)
    while len(chosen) < capacity:
        ordered = sorted(chosen)
        gaps: list[tuple[int, int, int]] = []
        boundaries = [-1, *ordered, count]
        for left, right in zip(boundaries, boundaries[1:]):
            if right - left <= 1:
                continue
            midpoint = (left + right) // 2
            midpoint = max(left + 1, min(right - 1, midpoint))
            gaps.append((right - left, -abs((left + right) / 2 - midpoint), midpoint))
        if not gaps:
            break
        chosen.add(max(gaps)[2])
    return sorted(chosen)[:capacity]


def build_adaptive_target_ladder(
    record: Mapping[str, Any],
    *,
    extension_cap_pct: float = 150.0,
) -> dict[str, Any]:
    source = _canonical_source(record)
    entry = _float(source.get("entry_reference") or record.get("entry_reference") or record.get("price"))
    invalid = _float(source.get("invalid_below") or record.get("invalid_below") or record.get("invalid"))
    if entry is None or invalid is None or not (0 < invalid < entry):
        return {"version": VERSION, "valid": False, "reason": "INVALID_ENTRY_OR_STOP", "targets": []}
    risk = entry - invalid
    atr = _float(record.get("atr_15m_pct")) or 0.0
    candidates = _target_candidates(record, entry)
    if not candidates:
        return {"version": VERSION, "valid": False, "reason": "TARGET_EVIDENCE_MISSING", "targets": []}
    profile = target_profile(record)
    clusters, cluster_threshold = _cluster_candidates(candidates, entry=entry, atr_15m_pct=atr)
    canonical_prices = [float(item["price"]) for item in candidates if item.get("kind") == "CANONICAL"]
    canonical_tp1 = min(canonical_prices) if canonical_prices else None

    # Preserve an explicit canonical TP1 when present.  Other clusters are
    # selected across the whole envelope rather than consuming every slot near entry.
    mandatory: set[int] = set()
    if canonical_tp1 is not None:
        for index, cluster in enumerate(clusters):
            if cluster["near"] - EPSILON <= canonical_tp1 <= cluster["far"] + EPSILON:
                mandatory.add(index)
                break
    for index in range(min(3, len(clusters))):
        mandatory.add(index)
    selected_indices = _balanced_indices(len(clusters), int(profile["max_targets"]), mandatory)
    selected_clusters = [clusters[index] for index in selected_indices]

    targets: list[dict[str, Any]] = []
    for cluster in selected_clusters:
        price = float(cluster["near"])
        if canonical_tp1 is not None and cluster["near"] - EPSILON <= canonical_tp1 <= cluster["far"] + EPSILON:
            price = canonical_tp1
            kind = "CANONICAL_TP1_ZONE"
        else:
            kind = "STRUCTURAL_CLUSTER"
        targets.append({
            "price": price,
            "source": "|".join(cluster["sources"]),
            "kind": kind,
        })

    # If the structural map is sparse, add bounded measurement-only continuation
    # milestones.  They never make an otherwise invalid READY executable.
    cap_price = entry * (1 + max(0.0, extension_cap_pct) / 100.0)
    spacing_sequence = (4.0, 5.0, 6.0, 8.0, 10.0, 12.0, 15.0)
    while len(targets) < int(profile["max_targets"]):
        previous = targets[-1]["price"] if targets else entry
        spacing = spacing_sequence[min(len(targets), len(spacing_sequence) - 1)]
        candidate = max(previous * (1 + spacing / 100.0), entry + risk * max(2.0, len(targets) + 1))
        if candidate > cap_price + EPSILON:
            break
        targets.append({"price": candidate, "source": f"RESEARCH_EXTENSION_{spacing:g}PCT", "kind": "RESEARCH_EXTENSION"})

    targets.sort(key=lambda item: float(item["price"]))
    deduped: list[dict[str, Any]] = []
    for item in targets:
        if deduped and float(item["price"]) <= float(deduped[-1]["price"]) * (1 + EPSILON):
            continue
        deduped.append(item)
    targets = deduped[:MAX_TARGETS]
    for level, item in enumerate(targets, start=1):
        price = float(item["price"])
        item.update({
            "level": level,
            "price": round(price, 10),
            "return_pct": round((price / entry - 1) * 100.0, 6),
            "rr": round((price - entry) / risk, 6),
        })
    return {
        "version": VERSION,
        "execution_effect": "NONE",
        "valid": bool(targets),
        "reason": "OK" if targets else "NO_TARGETS",
        "entry_reference": round(entry, 10),
        "invalid_below": round(invalid, 10),
        "risk_pct": round(risk / entry * 100.0, 6),
        "atr_15m_pct": round(atr, 6),
        "cluster_threshold_pct": round(cluster_threshold, 6),
        "target_profile": profile,
        "canonical_tp1": canonical_tp1,
        "canonical_tp1_preserved": bool(canonical_tp1 is not None and any(abs(float(item["price"]) - canonical_tp1) <= EPSILON for item in targets)),
        "target_clusters": clusters,
        "targets": targets,
        "target_count": len(targets),
        "research_partial_milestone_pct": 4.0,
    }


def post_fill_rr_revalidation(
    *,
    fill: Any,
    stop: Any,
    tp1: Any,
    tp2: Any = None,
    min_tp1_r: float = 0.75,
    min_tp2_r: float = 1.50,
) -> dict[str, Any]:
    fill_f = _float(fill)
    stop_f = _float(stop)
    tp1_f = _float(tp1)
    tp2_f = _float(tp2)
    blockers: list[str] = []
    if fill_f is None or stop_f is None or tp1_f is None or not (0 < stop_f < fill_f < tp1_f):
        return {"version": POST_FILL_VERSION, "valid": False, "blockers": ["POST_FILL_GEOMETRY_INVALID"]}
    risk = fill_f - stop_f
    tp1_r = (tp1_f - fill_f) / risk
    if tp1_r + EPSILON < min_tp1_r:
        blockers.append(f"POST_FILL_TP1_R_BELOW_MIN:{tp1_r:.4f}<{min_tp1_r:.4f}")
    tp2_r = None
    if tp2_f is not None:
        if tp2_f <= tp1_f:
            blockers.append("POST_FILL_TP2_ORDER_INVALID")
        else:
            tp2_r = (tp2_f - fill_f) / risk
            if tp2_r + EPSILON < min_tp2_r:
                blockers.append(f"POST_FILL_TP2_R_BELOW_MIN:{tp2_r:.4f}<{min_tp2_r:.4f}")
    return {
        "version": POST_FILL_VERSION,
        "execution_effect": "NONE",
        "valid": not blockers,
        "fill": fill_f,
        "stop": stop_f,
        "tp1": tp1_f,
        "tp2": tp2_f,
        "tp1_r": round(tp1_r, 6),
        "tp2_r": round(tp2_r, 6) if tp2_r is not None else None,
        "blockers": blockers,
    }


__all__ = ["target_profile", "build_adaptive_target_ladder", "post_fill_rr_revalidation"]
