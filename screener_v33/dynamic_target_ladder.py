from __future__ import annotations

"""Research-only dynamic target ladder for Binance Spot READY signals.

This module does not change READY eligibility, canonical TP1, core strategy
thresholds, or execution.  It enriches an already-canonical READY signal with
1..10 ordered research targets so forward outcomes can measure continuation
depth beyond TP1/TP2/TP3.
"""

from dataclasses import dataclass
import math
from typing import Any, Iterable, Mapping

MODEL = "SPOT_DYNAMIC_TARGET_LADDER_V1"
MAX_TARGETS = 10
EPSILON = 1e-9


def _float(value: Any, default: float = 0.0) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return number if math.isfinite(number) else default


def _mode(record: Mapping[str, Any]) -> str:
    return str(
        record.get("best_mode")
        or record.get("lane")
        or record.get("watch_lane")
        or "UNKNOWN"
    )


def _phase(record: Mapping[str, Any]) -> str:
    phase = record.get("recent_impulse_phase")
    if isinstance(phase, Mapping):
        return str(phase.get("phase") or "UNKNOWN")
    return "UNKNOWN"


def _structural_resistance_prices(record: Mapping[str, Any], entry: float) -> list[tuple[float, str]]:
    sr = record.get("support_resistance")
    if not isinstance(sr, Mapping):
        canonical = record.get("canonical_signal")
        if isinstance(canonical, Mapping):
            sr = canonical.get("support_resistance")
    if not isinstance(sr, Mapping):
        return []

    result: list[tuple[float, str]] = []
    by_tf = sr.get("by_timeframe")
    if isinstance(by_tf, Mapping):
        for timeframe, payload in by_tf.items():
            if not isinstance(payload, Mapping):
                continue
            zones = payload.get("zones")
            if not isinstance(zones, list):
                continue
            for zone in zones:
                if not isinstance(zone, Mapping):
                    continue
                if str(zone.get("direction")) != "RESISTANCE":
                    continue
                if str(zone.get("state", "ACTIVE")) != "ACTIVE":
                    continue
                strength = _float(zone.get("strength_score"))
                if strength < 5.0:
                    continue
                for boundary_name in ("bottom", "top"):
                    price = _float(zone.get(boundary_name))
                    if price > entry * (1.0 + EPSILON):
                        result.append(
                            (
                                price,
                                f"SNR_{timeframe}_{boundary_name.upper()}_S{round(strength, 1)}",
                            )
                        )
    nearest = sr.get("nearest_resistance")
    if isinstance(nearest, Mapping):
        for boundary_name in ("bottom", "top"):
            price = _float(nearest.get(boundary_name))
            if price > entry * (1.0 + EPSILON):
                result.append((price, f"SNR_NEAREST_{boundary_name.upper()}"))
    return result


def _canonical_targets(record: Mapping[str, Any], entry: float) -> list[tuple[float, str]]:
    canonical = record.get("canonical_signal")
    source: Mapping[str, Any] = canonical if isinstance(canonical, Mapping) else record
    targets = source.get("targets")
    result: list[tuple[float, str]] = []
    if isinstance(targets, list):
        for index, target in enumerate(targets, start=1):
            if isinstance(target, Mapping):
                price = _float(target.get("price"))
                source_name = str(target.get("source") or f"CANONICAL_TP{index}")
            else:
                price = _float(target)
                source_name = f"CANONICAL_TP{index}"
            if price > entry * (1.0 + EPSILON):
                result.append((price, source_name))
    return result


def _dedupe_candidates(
    candidates: Iterable[tuple[float, str]],
    *,
    entry: float,
    minimum_spacing_pct: float,
) -> list[tuple[float, str]]:
    ordered = sorted(
        ((float(price), str(source)) for price, source in candidates if price > entry),
        key=lambda item: item[0],
    )
    output: list[tuple[float, str]] = []
    for price, source in ordered:
        if not output:
            output.append((price, source))
            continue
        previous = output[-1][0]
        spacing_pct = (price / previous - 1.0) * 100.0
        if spacing_pct + EPSILON < minimum_spacing_pct:
            # Keep the lower/earlier boundary but retain combined provenance.
            old_price, old_source = output[-1]
            if source not in old_source.split("|"):
                output[-1] = (old_price, f"{old_source}|{source}")
            continue
        output.append((price, source))
    return output


def _extensions_allowed(record: Mapping[str, Any]) -> bool:
    mode = _mode(record).upper()
    phase = _phase(record).upper()
    continuation_tokens = (
        "CONTINUATION",
        "PUMP",
        "PRE_PUMP",
        "BREAKOUT",
        "RECLAIM",
        "LEADER",
    )
    return (
        any(token in mode for token in continuation_tokens)
        or phase in {"INITIAL_IMPULSE", "ACTIVE_CONTINUATION"}
    )


def build_dynamic_target_ladder(
    record: Mapping[str, Any],
    *,
    max_targets: int = MAX_TARGETS,
    minimum_spacing_pct: float = 1.0,
    extension_cap_pct: float = 100.0,
) -> dict[str, Any]:
    """Build 1..10 ascending targets without mutating the source record.

    TP1 from the canonical READY signal is preserved exactly.  Additional
    structural resistance levels are preferred.  Research extensions can fill
    the remaining ladder only for continuation/impulse-style setups.  These
    extension levels are measurement targets, not new READY gates.
    """
    canonical = record.get("canonical_signal")
    source: Mapping[str, Any] = canonical if isinstance(canonical, Mapping) else record
    entry = _float(source.get("entry_reference") or record.get("entry_reference"))
    invalid = _float(source.get("invalid_below") or record.get("invalid_below"))
    if entry <= 0 or invalid <= 0 or invalid >= entry:
        return {
            "model": MODEL,
            "valid": False,
            "reason": "INVALID_ENTRY_OR_STOP",
            "targets": [],
            "target_count": 0,
        }

    max_targets = max(1, min(MAX_TARGETS, int(max_targets)))
    risk = entry - invalid
    risk_pct = risk / entry * 100.0
    canonical_candidates = _canonical_targets(record, entry)
    if not canonical_candidates:
        return {
            "model": MODEL,
            "valid": False,
            "reason": "CANONICAL_TARGETS_MISSING",
            "targets": [],
            "target_count": 0,
        }

    # Preserve canonical TP1 exactly and collect later structural/canonical levels.
    canonical_tp1_price, canonical_tp1_source = canonical_candidates[0]
    later_candidates = canonical_candidates[1:] + _structural_resistance_prices(record, entry)
    later = _dedupe_candidates(
        later_candidates,
        entry=canonical_tp1_price,
        minimum_spacing_pct=minimum_spacing_pct,
    )
    later = [item for item in later if item[0] > canonical_tp1_price * (1.0 + EPSILON)]

    selected: list[tuple[float, str, str]] = [
        (canonical_tp1_price, canonical_tp1_source, "CANONICAL")
    ]
    for price, source_name in later:
        if len(selected) >= max_targets:
            break
        if price <= selected[-1][0] * (1.0 + minimum_spacing_pct / 100.0 - EPSILON):
            continue
        selected.append((price, source_name, "STRUCTURAL_OR_CANONICAL"))

    extension_used = False
    if len(selected) < max_targets and _extensions_allowed(record):
        # Research-only continuation extensions.  The next level must clear
        # both a risk-multiple floor and a percentage spacing floor.  Spacing
        # gradually widens so TP8-TP10 represent exceptional continuation.
        extension_rr_sequence = [5.0, 6.0, 7.5, 9.0, 11.0, 13.5, 16.0, 19.0, 23.0, 28.0]
        extension_spacing_sequence = [4.0, 4.0, 5.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 12.0]
        cap_price = entry * (1.0 + max(0.0, extension_cap_pct) / 100.0)
        for rr_multiple, spacing_pct in zip(extension_rr_sequence, extension_spacing_sequence):
            if len(selected) >= max_targets:
                break
            previous = selected[-1][0]
            floor_from_risk = entry + risk * rr_multiple
            floor_from_spacing = previous * (1.0 + spacing_pct / 100.0)
            price = max(floor_from_risk, floor_from_spacing)
            if price > cap_price * (1.0 + EPSILON):
                break
            if price <= previous * (1.0 + EPSILON):
                continue
            selected.append(
                (
                    price,
                    f"RESEARCH_EXTENSION_{rr_multiple:g}R_OR_{spacing_pct:g}PCT",
                    "RESEARCH_EXTENSION",
                )
            )
            extension_used = True

    targets: list[dict[str, Any]] = []
    for level, (price, source_name, target_kind) in enumerate(selected, start=1):
        return_pct = (price / entry - 1.0) * 100.0
        rr = (price - entry) / risk
        targets.append(
            {
                "level": level,
                "price": round(price, 10),
                "source": source_name,
                "kind": target_kind,
                "return_pct": round(return_pct, 6),
                "rr": round(rr, 6),
            }
        )

    strictly_ascending = all(
        left["price"] < right["price"]
        for left, right in zip(targets, targets[1:])
    )
    return {
        "model": MODEL,
        "valid": bool(targets and strictly_ascending),
        "reason": "OK" if targets and strictly_ascending else "TARGET_GEOMETRY_INVALID",
        "entry_reference": round(entry, 10),
        "invalid_below": round(invalid, 10),
        "risk_pct": round(risk_pct, 6),
        "target_count": len(targets),
        "max_targets": max_targets,
        "canonical_tp1_preserved": bool(
            targets and abs(targets[0]["price"] - canonical_tp1_price) <= EPSILON
        ),
        "research_extension_used": extension_used,
        "extension_cap_pct": extension_cap_pct,
        "targets": targets,
    }
