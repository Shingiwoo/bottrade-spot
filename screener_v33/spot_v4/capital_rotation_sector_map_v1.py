from __future__ import annotations

"""Sector aggregation for Capital Rotation V1.

Consumes a frozen historical-memory snapshot plus a versioned taxonomy.
Research/observability only; no trading authority.
"""

from collections import defaultdict
import math
from datetime import UTC, datetime
import statistics
from typing import Any, Mapping, Sequence

MODEL = "SPOT_V4_CAPITAL_ROTATION_SECTOR_MAP_V1"
SCHEMA_VERSION = "1.2.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"

BREADTH_THRESHOLDS = (10.0, 20.0, 30.0, 50.0, 100.0)
BREADTH_WEIGHTS = (0.30, 0.25, 0.20, 0.15, 0.10)
MIN_FULL_SECTOR_MEMBERS = 8


def _num(value: Any) -> float | None:
    try:
        if value in (None, ""):
            return None
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


def _median(values: Sequence[float]) -> float | None:
    return statistics.median(values) if values else None


def _percentile_ranks(values: Mapping[str, float | None]) -> dict[str, float | None]:
    valid = sorted(float(v) for v in values.values() if v is not None and math.isfinite(float(v)))
    out: dict[str, float | None] = {}
    for key, value in values.items():
        if value is None or not math.isfinite(float(value)) or not valid:
            out[key] = None
            continue
        target = float(value)
        lower = sum(item < target for item in valid)
        equal = sum(item == target for item in valid)
        out[key] = (lower + 0.5 * equal) / len(valid) * 100.0
    return out


def normalize_symbol(raw: str) -> str:
    value = str(raw or "").strip().upper()
    if value.endswith("USDT"):
        return value
    return value + "USDT"


def _normalized_symbol_set(values: Any) -> set[str]:
    return {
        normalize_symbol(str(value))
        for value in (values or [])
        if str(value or "").strip()
    }


def build_membership_index(taxonomy: Mapping[str, Any]) -> dict[str, list[str]]:
    sectors = taxonomy.get("sectors") if isinstance(taxonomy.get("sectors"), Mapping) else {}
    index: dict[str, list[str]] = defaultdict(list)
    for sector_id, raw_sector in sectors.items():
        if not isinstance(raw_sector, Mapping):
            continue
        for raw_symbol in raw_sector.get("symbols") or []:
            symbol = normalize_symbol(str(raw_symbol))
            if sector_id not in index[symbol]:
                index[symbol].append(str(sector_id))
    return {symbol: sorted(ids) for symbol, ids in sorted(index.items())}


def _breadth(returns: Sequence[float]) -> dict[str, float]:
    n = len(returns)
    if not n:
        return {
            "breadth_10": 0.0,
            "breadth_20": 0.0,
            "breadth_30": 0.0,
            "breadth_50": 0.0,
            "breadth_100": 0.0,
            "breadth_raw": 0.0,
        }
    rates = [
        sum(value >= threshold for value in returns) / n * 100.0
        for threshold in BREADTH_THRESHOLDS
    ]
    raw = sum(rate * weight for rate, weight in zip(rates, BREADTH_WEIGHTS))
    return {
        "breadth_10": rates[0],
        "breadth_20": rates[1],
        "breadth_30": rates[2],
        "breadth_50": rates[3],
        "breadth_100": rates[4],
        "breadth_raw": raw,
    }


def _leader_reference(returns: Sequence[float]) -> tuple[float | None, int]:
    if not returns:
        return None, 0
    n = len(returns)
    k = min(3, max(1, math.ceil(0.20 * n)))
    top = sorted(returns, reverse=True)[:k]
    return statistics.median(top), k


def _member_state(
    *,
    return_30d: float | None,
    rs30: float | None,
    rs_accel: float | None,
    trajectory: float | None,
    leader_reference: float | None,
) -> str:
    if return_30d is None:
        return "UNRESOLVED"
    if return_30d >= 50.0:
        return "LEADER_FUNDED"
    improving = (rs_accel is not None and rs_accel > 0.0) or (
        trajectory is not None and trajectory > 0.0
    )
    rs_positive = rs30 is not None and rs30 > 0.0
    gap = (
        max(0.0, float(leader_reference) - return_30d)
        if leader_reference is not None
        else 0.0
    )
    if improving and (rs_positive or gap > 0.0):
        return "FOLLOWER_ACTIVATING"
    if gap > 0.0 and improving:
        return "ROTATION_WATCH"
    if rs30 is not None and rs30 < 0.0 and (rs_accel is None or rs_accel <= 0.0):
        return "LAGGARD_WEAK"
    return "ROTATION_WATCH"


def _short_horizon_index(
    unified_market_context: Mapping[str, Any] | None,
) -> dict[str, dict[str, float | None]]:
    payload = unified_market_context or {}
    raw_rows = payload.get("rows") or payload.get("contexts") or []
    if isinstance(raw_rows, Mapping):
        raw_rows = list(raw_rows.values())
    if not isinstance(raw_rows, list):
        return {}

    out: dict[str, dict[str, float | None]] = {}
    observed: dict[str, str] = {}
    for row in raw_rows:
        if not isinstance(row, Mapping):
            continue
        if row.get("causal_boundary_verified") is not True:
            continue
        if row.get("future_source_read") is True:
            continue
        symbol = str(row.get("symbol") or "").upper().strip()
        if not symbol:
            continue
        coin = row.get("coin_context")
        if not isinstance(coin, Mapping):
            continue
        r1 = _num(coin.get("ret_1h_pct"))
        r4 = _num(coin.get("ret_4h_pct"))
        if r1 is None and r4 is None:
            continue
        stamp = str(row.get("observed_at") or "")
        if symbol in out and stamp < observed.get(symbol, ""):
            continue
        out[symbol] = {"return_1h_pct": r1, "return_4h_pct": r4}
        observed[symbol] = stamp
    return out


def _sonar_24h_index(
    unified_sonar: Mapping[str, Any] | None, evaluated_at: datetime | None,
) -> dict[str, float]:
    if evaluated_at is None:
        return {}
    now = evaluated_at.astimezone(UTC)
    payload = unified_sonar or {}
    rows = payload.get("rows") or []
    if isinstance(rows, Mapping):
        rows = list(rows.values())
    if not isinstance(rows, list):
        return {}
    latest: dict[str, tuple[datetime, float]] = {}
    for row in rows:
        if not isinstance(row, Mapping):
            continue
        symbol = str(row.get("symbol") or "").upper()
        features = row.get("features") or {}
        if not isinstance(features, Mapping):
            continue
        value = _num(features.get("change_24h_pct"))
        if not symbol or value is None:
            continue
        try:
            observed = datetime.fromisoformat(
                str(row.get("last_seen_at") or "").replace("Z", "+00:00")
            )
            if observed.tzinfo is None:
                continue
            observed = observed.astimezone(UTC)
        except ValueError:
            continue
        age = (now - observed).total_seconds()
        if age < 0 or age > 900:
            continue
        if symbol not in latest or observed > latest[symbol][0]:
            latest[symbol] = (observed, value)
    return {symbol: value for symbol, (_, value) in latest.items()}


def _daily_7d_index(
    daily_return_cache: Mapping[str, Any] | None,
) -> dict[str, float]:
    rows = (daily_return_cache or {}).get("rows") or {}
    if not isinstance(rows, Mapping):
        return {}
    return {
        str(symbol).upper(): float(value)
        for symbol, row in rows.items()
        if isinstance(row, Mapping)
        and row.get("source_status") == "AVAILABLE"
        for value in [_num(row.get("return_7d_pct"))]
        if value is not None
    }


def _positive_breadth(values: Sequence[float]) -> float | None:
    if not values:
        return None
    return sum(value > 0.0 for value in values) / len(values) * 100.0


def build_sector_map(
    memory_snapshot: Mapping[str, Any],
    taxonomy: Mapping[str, Any],
    unified_market_context: Mapping[str, Any] | None = None,
    unified_sonar: Mapping[str, Any] | None = None,
    daily_return_cache: Mapping[str, Any] | None = None,
    evaluated_at: datetime | None = None,
) -> dict[str, Any]:
    rows = [
        row for row in (memory_snapshot.get("rows") or [])
        if isinstance(row, Mapping)
    ]
    by_symbol = {
        str(row.get("symbol") or "").upper(): row
        for row in rows
        if str(row.get("symbol") or "")
    }
    index = build_membership_index(taxonomy)
    sectors_cfg = taxonomy.get("sectors") if isinstance(taxonomy.get("sectors"), Mapping) else {}
    membership_policy = str(taxonomy.get("membership_policy") or "LEGACY_MULTI_SECTOR")
    excluded_symbols = _normalized_symbol_set(taxonomy.get("excluded_symbols"))
    active_anchor_only_symbols = _normalized_symbol_set(taxonomy.get("active_anchor_only_symbols"))
    external_anchor_symbols = _normalized_symbol_set(taxonomy.get("external_anchor_symbols"))
    short_horizon = _short_horizon_index(unified_market_context)
    rolling_24h = _sonar_24h_index(unified_sonar, evaluated_at)
    daily_7d = _daily_7d_index(daily_return_cache)

    excluded_overlap = sorted(excluded_symbols & set(index))
    if excluded_overlap:
        raise ValueError("EXCLUDED_SYMBOL_IN_SECTOR:" + ",".join(excluded_overlap))
    active_anchor_overlap = sorted(active_anchor_only_symbols & set(index))
    if active_anchor_overlap:
        raise ValueError("ANCHOR_ONLY_SYMBOL_IN_SECTOR:" + ",".join(active_anchor_overlap))
    external_anchor_overlap = sorted(external_anchor_symbols & set(index))
    if external_anchor_overlap:
        raise ValueError("EXTERNAL_ANCHOR_IN_SECTOR:" + ",".join(external_anchor_overlap))
    if membership_policy == "PRIMARY_ONLY":
        duplicates = sorted(symbol for symbol, sector_ids in index.items() if len(sector_ids) != 1)
        if duplicates:
            raise ValueError("PRIMARY_ONLY_MEMBERSHIP_VIOLATION:" + ",".join(duplicates))

    sector_work: dict[str, dict[str, Any]] = {}
    for sector_id, raw_sector in sectors_cfg.items():
        cfg = raw_sector if isinstance(raw_sector, Mapping) else {}
        configured = [normalize_symbol(str(x)) for x in cfg.get("symbols") or []]
        members = [
            by_symbol[symbol]
            for symbol in configured
            if symbol in by_symbol and bool(by_symbol[symbol].get("active_at_snapshot"))
        ]
        r0 = [
            value
            for row in members
            for value in [_num((row.get("history") or {}).get("return_30d_0"))]
            if value is not None
        ]
        r1 = [
            value
            for row in members
            for value in [_num((row.get("history") or {}).get("return_30d_1"))]
            if value is not None
        ]
        rs0 = [
            value
            for row in members
            for value in [_num((row.get("relative_strength") or {}).get("rs30_0"))]
            if value is not None
        ]
        returns_1h = [
            float(short_horizon[row["symbol"]]["return_1h_pct"])
            for row in members
            if row["symbol"] in short_horizon
            and short_horizon[row["symbol"]].get("return_1h_pct") is not None
        ]
        returns_4h = [
            float(short_horizon[row["symbol"]]["return_4h_pct"])
            for row in members
            if row["symbol"] in short_horizon
            and short_horizon[row["symbol"]].get("return_4h_pct") is not None
        ]
        returns_24h = [
            rolling_24h[row["symbol"]] for row in members
            if row["symbol"] in rolling_24h
        ]
        returns_7d = [
            daily_7d[row["symbol"]] for row in members
            if row["symbol"] in daily_7d
        ]
        breadth_now = _breadth(r0)
        breadth_prev = _breadth(r1)
        observed_n = len(r0)
        coverage = min(observed_n / MIN_FULL_SECTOR_MEMBERS, 1.0)
        breadth_score = breadth_now["breadth_raw"] * coverage
        breadth_accel = breadth_now["breadth_raw"] - breadth_prev["breadth_raw"]
        leader_density = (
            sum(value >= 50.0 for value in r0) / observed_n * 100.0
            if observed_n else 0.0
        )
        leader_reference, leader_k = _leader_reference(r0)
        sector_work[str(sector_id)] = {
            "sector_id": str(sector_id),
            "label": str(cfg.get("label") or sector_id),
            "configured_members": configured,
            "configured_member_count": len(configured),
            "observed_members": members,
            "observed_member_count": observed_n,
            "sector_coverage": coverage,
            **breadth_now,
            "breadth_score": breadth_score,
            "breadth_prev_raw": breadth_prev["breadth_raw"],
            "breadth_acceleration": breadth_accel,
            "sector_median_rs30": _median(rs0),
            "leader_density": leader_density,
            "leader_reference": leader_reference,
            "leader_reference_k": leader_k,
            "breadth_positive_24h": _positive_breadth(returns_24h),
            "breadth_positive_7d": _positive_breadth(returns_7d),
            "sector_median_return_24h": _median(returns_24h),
            "sector_median_return_7d": _median(returns_7d),
            "observed_member_count_24h": len(returns_24h),
            "observed_member_count_7d": len(returns_7d),
            "short_horizon_coverage_24h": (
                len(returns_24h) / len(members) if members else None
            ),
            "short_horizon_coverage_7d": (
                len(returns_7d) / len(members) if members else None
            ),
            "breadth_positive_1h": _positive_breadth(returns_1h),
            "breadth_positive_4h": _positive_breadth(returns_4h),
            "sector_median_return_1h": _median(returns_1h),
            "sector_median_return_4h": _median(returns_4h),
            "observed_member_count_1h": len(returns_1h),
            "observed_member_count_4h": len(returns_4h),
            "short_horizon_coverage_1h": (
                len(returns_1h) / len(members) if members else None
            ),
            "short_horizon_coverage_4h": (
                len(returns_4h) / len(members) if members else None
            ),
        }

    rs_pct = _percentile_ranks({
        key: value["sector_median_rs30"] for key, value in sector_work.items()
    })
    accel_pct = _percentile_ranks({
        key: value["breadth_acceleration"] for key, value in sector_work.items()
    })

    sectors: list[dict[str, Any]] = []
    for sector_id in sorted(sector_work):
        work = sector_work[sector_id]
        rs_score = rs_pct[sector_id] or 0.0
        accel_score = accel_pct[sector_id] or 0.0
        raw_strength = (
            0.40 * work["breadth_score"]
            + 0.25 * rs_score
            + 0.20 * accel_score
            + 0.15 * work["leader_density"]
        )
        strength = raw_strength * work["sector_coverage"]

        member_rows: list[dict[str, Any]] = []
        for row in work["observed_members"]:
            history = row.get("history") if isinstance(row.get("history"), Mapping) else {}
            rs = row.get("relative_strength") if isinstance(row.get("relative_strength"), Mapping) else {}
            r30 = _num(history.get("return_30d_0"))
            rs30 = _num(rs.get("rs30_0"))
            rs_accel = _num(rs.get("rs30_accel_raw"))
            trajectory = _num(history.get("trajectory_raw"))
            state = _member_state(
                return_30d=r30,
                rs30=rs30,
                rs_accel=rs_accel,
                trajectory=trajectory,
                leader_reference=work["leader_reference"],
            )
            gap = (
                max(0.0, float(work["leader_reference"]) - float(r30))
                if work["leader_reference"] is not None and r30 is not None
                else None
            )
            move_consumed_pct = None
            if work["leader_reference"] is not None and r30 is not None:
                denominator = max(float(work["leader_reference"]), 1.0)
                move_consumed_pct = (
                    max(0.0, min(float(r30) / denominator, 1.5))
                    / 1.5
                    * 100.0
                )
            member_rows.append({
                "symbol": row["symbol"],
                "return_30d": r30,
                "rs30": rs30,
                "rs30_accel_raw": rs_accel,
                "trajectory_raw": trajectory,
                "capital_gap_pct": gap,
                "move_consumed_pct": move_consumed_pct,
                "historical_state": state,
            })

        def select(state: str) -> list[str]:
            return [
                item["symbol"]
                for item in sorted(
                    (x for x in member_rows if x["historical_state"] == state),
                    key=lambda x: (-(x["return_30d"] or -10**9), x["symbol"]),
                )
            ]

        if work["observed_member_count"] == 0:
            sector_state = "INSUFFICIENT_COVERAGE"
        elif work["leader_density"] > 0 and work["breadth_20"] >= 25:
            sector_state = "ROTATING"
        elif work["leader_density"] > 0:
            sector_state = "NARROW_OR_ISOLATED"
        elif work["breadth_acceleration"] > 0:
            sector_state = "BUILDING"
        else:
            sector_state = "DORMANT_OR_MIXED"

        sectors.append({
            "sector_id": sector_id,
            "label": work["label"],
            "sector_state": sector_state,
            "sector_strength_score": strength,
            "sector_coverage": work["sector_coverage"],
            "configured_member_count": work["configured_member_count"],
            "observed_member_count": work["observed_member_count"],
            "breadth_10": work["breadth_10"],
            "breadth_20": work["breadth_20"],
            "breadth_30": work["breadth_30"],
            "breadth_50": work["breadth_50"],
            "breadth_100": work["breadth_100"],
            "breadth_raw": work["breadth_raw"],
            "breadth_score": work["breadth_score"],
            "breadth_acceleration": work["breadth_acceleration"],
            "sector_median_rs30": work["sector_median_rs30"],
            "sector_median_rs30_percentile": rs_pct[sector_id],
            "breadth_acceleration_percentile": accel_pct[sector_id],
            "leader_density": work["leader_density"],
            "leader_reference": work["leader_reference"],
            "leader_reference_k": work["leader_reference_k"],
            "breadth_positive_24h": work["breadth_positive_24h"],
            "breadth_positive_7d": work["breadth_positive_7d"],
            "sector_median_return_24h": work["sector_median_return_24h"],
            "sector_median_return_7d": work["sector_median_return_7d"],
            "observed_member_count_24h": work["observed_member_count_24h"],
            "observed_member_count_7d": work["observed_member_count_7d"],
            "short_horizon_coverage_24h": work["short_horizon_coverage_24h"],
            "short_horizon_coverage_7d": work["short_horizon_coverage_7d"],
            "breadth_positive_1h": work["breadth_positive_1h"],
            "breadth_positive_4h": work["breadth_positive_4h"],
            "sector_median_return_1h": work["sector_median_return_1h"],
            "sector_median_return_4h": work["sector_median_return_4h"],
            "observed_member_count_1h": work["observed_member_count_1h"],
            "observed_member_count_4h": work["observed_member_count_4h"],
            "short_horizon_coverage_1h": work["short_horizon_coverage_1h"],
            "short_horizon_coverage_4h": work["short_horizon_coverage_4h"],
            "short_horizon_used_for_sector_strength": False,
            "leaders": select("LEADER_FUNDED"),
            "followers_activating": select("FOLLOWER_ACTIVATING"),
            "rotation_watch": select("ROTATION_WATCH"),
            "weak_laggards": select("LAGGARD_WEAK"),
            "members": member_rows,
        })

    classified_active = {
        symbol
        for symbol, sector_ids in index.items()
        if sector_ids and symbol in by_symbol and bool(by_symbol[symbol].get("active_at_snapshot"))
    }
    active_symbols = {
        symbol for symbol, row in by_symbol.items()
        if bool(row.get("active_at_snapshot"))
    }
    excluded_active = active_symbols & excluded_symbols
    anchor_only_active = active_symbols & active_anchor_only_symbols
    eligible_active = active_symbols - excluded_active - anchor_only_active
    unclassified = sorted(eligible_active - classified_active)

    taxonomy_declared_exhaustive = bool(taxonomy.get("exhaustive"))
    taxonomy_exhaustive = taxonomy_declared_exhaustive and not unclassified
    exhaustive_invalidated_by_unclassified = (
        taxonomy_declared_exhaustive and bool(unclassified)
    )
    if taxonomy_exhaustive:
        coverage_state = "EXHAUSTIVE"
    elif unclassified:
        coverage_state = "PARTIAL_EXPLICIT_UNCLASSIFIED"
    else:
        coverage_state = "COMPLETE_COVERAGE_AUDIT_PENDING"

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "snapshot_at": memory_snapshot.get("snapshot_at"),
        "source_memory_model": memory_snapshot.get("model"),
        "source_rolling_24h_model": (unified_sonar or {}).get("model"),
        "source_daily_7d_model": (daily_return_cache or {}).get("model"),
        "return_24h_semantics": "SONAR_ROLLING_TICKER_24H_SNAPSHOT_MAX_900S",
        "return_7d_semantics": (
            "LAST_COMPLETED_1D_CLOSE_TO_CLOSE_7_CALENDAR_DAYS"
        ),
        "short_horizon_used_for_sector_strength": False,
        "source_short_horizon_model": (
            (unified_market_context or {}).get("model")
        ),
        "source_short_horizon_schema_version": (
            (unified_market_context or {}).get("schema_version")
        ),
        "short_horizon_source_semantics": (
            "CAUSAL_CLOSED_SPOT_CANDLES_UNIFIED_MARKET_CONTEXT"
        ),
        "short_horizon_used_for_sector_strength": False,
        "taxonomy_version": taxonomy.get("taxonomy_version"),
        "taxonomy_mode": taxonomy.get("taxonomy_mode"),
        "taxonomy_status": taxonomy.get("status"),
        "taxonomy_source": taxonomy.get("source_document"),
        "taxonomy_declared_exhaustive": taxonomy_declared_exhaustive,
        "taxonomy_exhaustive": taxonomy_exhaustive,
        "taxonomy_exhaustive_invalidated_by_unclassified": (
            exhaustive_invalidated_by_unclassified
        ),
        "taxonomy_coverage_state": coverage_state,
        "promotion_eligible": taxonomy_exhaustive,
        "promotion_blocked_reason": (
            None if taxonomy_exhaustive else "NON_EXHAUSTIVE_TAXONOMY"
        ),
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "membership_policy": membership_policy,
        "counts": {
            "sectors": len(sectors),
            "active_symbols": len(active_symbols),
            "eligible_active_symbols": len(eligible_active),
            "classified_active_symbols": len(classified_active),
            "excluded_active_symbols": len(excluded_active),
            "anchor_only_active_symbols": len(anchor_only_active),
            "unclassified_active_symbols": len(unclassified),
        },
        "taxonomy_coverage_pct": (
            len(classified_active) / len(eligible_active) * 100.0
            if eligible_active else 100.0
        ),
        "excluded_symbols": sorted(excluded_active),
        "anchor_only_symbols": sorted(anchor_only_active),
        "sectors": sectors,
        "unclassified_symbols": unclassified,
    }
