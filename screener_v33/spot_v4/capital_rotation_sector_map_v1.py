from __future__ import annotations

"""Sector aggregation for Capital Rotation V1.

Consumes a frozen historical-memory snapshot plus a versioned taxonomy.
Research/observability only; no trading authority.
"""

from collections import Counter, defaultdict
import math
from datetime import UTC, datetime
import statistics
from typing import Any, Mapping, Sequence

MODEL = "SPOT_V4_CAPITAL_ROTATION_SECTOR_MAP_V1"
SCHEMA_VERSION = "1.5.0"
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


def _parse_utc(value: Any) -> datetime | None:
    try:
        result = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return result.astimezone(UTC) if result.tzinfo is not None else None
    except (TypeError, ValueError, OverflowError):
        return None


def _matched_btc_rs_index(
    unified_market_context: Mapping[str, Any] | None,
    evaluated_at: datetime | None,
) -> dict[str, dict[str, float | None]]:
    """Reuse paired coin-minus-BTC causal returns; never mix unrelated cutoffs."""
    if evaluated_at is None or evaluated_at.tzinfo is None:
        return {}
    now = evaluated_at.astimezone(UTC)
    payload = unified_market_context or {}
    rows = payload.get("rows") or payload.get("contexts") or []
    if isinstance(rows, Mapping):
        rows = list(rows.values())
    if not isinstance(rows, list):
        return {}

    out: dict[str, dict[str, float | None]] = {}
    selected_at: dict[str, datetime] = {}
    for row in rows:
        if not isinstance(row, Mapping):
            continue
        if row.get("causal_boundary_verified") is not True:
            continue
        if row.get("future_source_read") is True:
            continue
        symbol = str(row.get("symbol") or "").upper().strip()
        observed = _parse_utc(row.get("observed_at"))
        market_asof = _parse_utc(row.get("market_data_as_of"))
        cutoffs = row.get("source_cutoffs") or {}
        if not isinstance(cutoffs, Mapping):
            continue
        coin_cutoff = _parse_utc(cutoffs.get("coin_closed_bar_cutoff_at"))
        btc_cutoff = _parse_utc(cutoffs.get("btc_closed_bar_cutoff_at"))
        if not all((symbol, observed, market_asof, coin_cutoff, btc_cutoff)):
            continue
        if coin_cutoff != btc_cutoff:
            continue
        if any(t > now for t in (observed, market_asof, coin_cutoff)):
            continue
        if market_asof < coin_cutoff or observed < market_asof:
            continue
        if (now - observed).total_seconds() > 900:
            continue
        rs = row.get("relative_strength") or {}
        if not isinstance(rs, Mapping):
            continue
        rs1 = _num(rs.get("coin_vs_btc_1h_pct_points"))
        rs4 = _num(rs.get("coin_vs_btc_4h_pct_points"))
        if rs1 is None and rs4 is None:
            continue
        if symbol in selected_at and observed < selected_at[symbol]:
            continue
        selected_at[symbol] = observed
        out[symbol] = {
            "excess_1h_pct_points": rs1,
            "excess_4h_pct_points": rs4,
            "matched_cutoff_at": coin_cutoff.isoformat(),
            "coin_return_1h_pct": _num(rs.get("coin_ret_1h_pct")),
            "coin_return_4h_pct": _num(rs.get("coin_ret_4h_pct")),
        }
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


def _alt_universe_reference(
    *,
    symbols: set[str],
    paired_rs: Mapping[str, Mapping[str, Any]],
    rolling_24h: Mapping[str, float],
    daily_7d: Mapping[str, float],
) -> dict[str, dict[str, Any]]:
    """Only active classified non-anchor symbols; matched closed-bar cohort."""
    reference: dict[str, dict[str, Any]] = {}
    for horizon in ("1h", "4h"):
        field = f"excess_{horizon}_pct_points"
        eligible = {
            symbol: row for symbol, row in paired_rs.items()
            if symbol in symbols and _num(row.get(field)) is not None
            and str(row.get("matched_cutoff_at") or "")
        }
        cutoff_counts = Counter(
            str(row["matched_cutoff_at"]) for row in eligible.values()
        )
        # Largest aligned cohort; deterministic latest cutoff breaks ties.
        cutoff = max(
            cutoff_counts, key=lambda value: (cutoff_counts[value], value),
            default=None,
        )
        selected = {
            symbol: row for symbol, row in eligible.items()
            if cutoff is not None and row["matched_cutoff_at"] == cutoff
        }
        values = [float(row[field]) for row in selected.values()]
        reference[horizon] = {
            "median": _median(values),
            "observed_member_count": len(values),
            "matching_cutoff_at": cutoff,
            "members": selected,
        }
    for horizon, source in (("24h", rolling_24h), ("7d", daily_7d)):
        values = [float(source[symbol]) for symbol in symbols if symbol in source]
        reference[horizon] = {
            "median": _median(values),
            "observed_member_count": len(values),
            "matching_cutoff_at": None,
            "members": {},
        }
    return reference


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
    matched_btc_rs = _matched_btc_rs_index(
        unified_market_context, evaluated_at,
    )
    btc_rolling_24h = rolling_24h.get("BTCUSDT")
    btc_daily_7d = daily_7d.get("BTCUSDT")
    active_primary_alts = {
        symbol for symbol, row in by_symbol.items()
        if symbol in index and bool(row.get("active_at_snapshot"))
        and symbol not in excluded_symbols
        and symbol not in active_anchor_only_symbols
        and symbol not in external_anchor_symbols
        and symbol != "BTCUSDT"
    }
    alt_reference = _alt_universe_reference(
        symbols=active_primary_alts,
        paired_rs=matched_btc_rs,
        rolling_24h=rolling_24h,
        daily_7d=daily_7d,
    )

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
        excess_1h = [
            float(matched_btc_rs[row["symbol"]]["excess_1h_pct_points"])
            for row in members
            if row["symbol"] in matched_btc_rs
            and matched_btc_rs[row["symbol"]].get("excess_1h_pct_points") is not None
        ]
        excess_4h = [
            float(matched_btc_rs[row["symbol"]]["excess_4h_pct_points"])
            for row in members
            if row["symbol"] in matched_btc_rs
            and matched_btc_rs[row["symbol"]].get("excess_4h_pct_points") is not None
        ]
        excess_24h = (
            [x - btc_rolling_24h for x in returns_24h]
            if btc_rolling_24h is not None else []
        )
        excess_7d = (
            [x - btc_daily_7d for x in returns_7d]
            if btc_daily_7d is not None else []
        )
        alt_excess: dict[str, float | None] = {}
        alt_matched: dict[str, int] = {}
        for horizon in ("1h", "4h"):
            universe = alt_reference[horizon]
            cohort = universe["members"]
            value_key = f"excess_{horizon}_pct_points"
            compared = [
                float(cohort[row["symbol"]][value_key])
                for row in members if row["symbol"] in cohort
            ]
            benchmark = universe["median"]
            alt_excess[horizon] = (
                _median(compared) - benchmark
                if compared and benchmark is not None else None
            )
            alt_matched[horizon] = len(compared)
        for horizon, source in (("24h", rolling_24h), ("7d", daily_7d)):
            compared = [
                source[row["symbol"]]
                for row in members if row["symbol"] in source
            ]
            benchmark = alt_reference[horizon]["median"]
            alt_excess[horizon] = (
                _median(compared) - benchmark
                if compared and benchmark is not None else None
            )
            alt_matched[horizon] = len(compared)

        # E4 "velocity" is participation breadth differential across nested
        # 1H/4H windows using the identical eligible matched-member cohort.
        # It is NOT the temporal derivative of breadth.
        aligned_1h = alt_reference["1h"]["members"]
        aligned_4h = alt_reference["4h"]["members"]
        paired = [
            (
                _num(aligned_1h[row["symbol"]].get("coin_return_1h_pct")),
                _num(aligned_4h[row["symbol"]].get("coin_return_4h_pct")),
            )
            for row in members
            if row["symbol"] in aligned_1h
            and row["symbol"] in aligned_4h
        ]
        paired = [(one, four) for one, four in paired
                  if one is not None and four is not None]
        breadth_velocity = (
            100.0 * (
                sum(one > 0 for one, _ in paired)
                - sum(four > 0 for _, four in paired)
            ) / len(paired)
            if paired else None
        )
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
            "sector_excess_vs_alt_universe": dict(alt_excess),
            "alt_universe_matched_member_counts": dict(alt_matched),
            "breadth_velocity": breadth_velocity,
            "breadth_velocity_member_count": len(paired),
            "sector_excess_vs_btc_1h": _median(excess_1h),
            "sector_excess_vs_btc_4h": _median(excess_4h),
            "sector_excess_vs_btc_24h": _median(excess_24h),
            "sector_excess_vs_btc_7d": _median(excess_7d),
            "excess_matched_member_count_1h": len(excess_1h),
            "excess_matched_member_count_4h": len(excess_4h),
            "excess_matched_member_count_24h": len(excess_24h),
            "excess_matched_member_count_7d": len(excess_7d),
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
            # E5B: purely descriptive sample quality; not a scoring input.
            # Denominator is active configured members, not the fixed
            # eight-member reference used by legacy scoring dampening.
            "effective_observed_n": work["observed_member_count"],
            "sample_coverage": (
                work["observed_member_count"] / len(work["observed_members"])
                if work["observed_members"] else None
            ),
            "small_n_confidence": (
                "NO_SAMPLE" if work["observed_member_count"] == 0
                else "LOW_N" if work["observed_member_count"] < 4
                else "PARTIAL_N" if work["observed_member_count"] < MIN_FULL_SECTOR_MEMBERS
                else "REFERENCE_MET"
            ),
            "shrinkage_reference": {
                "reference_member_count": MIN_FULL_SECTOR_MEMBERS,
                "existing_coverage_factor": work["sector_coverage"],
                "breadth_component_exponent": 2,
                "other_component_exponent": 1,
                "additional_shrinkage_applied": False,
            },
            "normalization_mode": "E4_LEGACY_SCORE_UNCHANGED_E5B_OBSERVABILITY_ONLY",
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
            "sector_excess_vs_alt_universe": work["sector_excess_vs_alt_universe"],
            "breadth_velocity": work["breadth_velocity"],
            "breadth_velocity_member_count": work["breadth_velocity_member_count"],
            "alt_universe_matched_member_counts": work["alt_universe_matched_member_counts"],
            "sector_excess_vs_btc_1h": work["sector_excess_vs_btc_1h"],
            "sector_excess_vs_btc_4h": work["sector_excess_vs_btc_4h"],
            "sector_excess_vs_btc_24h": work["sector_excess_vs_btc_24h"],
            "sector_excess_vs_btc_7d": work["sector_excess_vs_btc_7d"],
            "excess_matched_member_count_1h": work["excess_matched_member_count_1h"],
            "excess_matched_member_count_4h": work["excess_matched_member_count_4h"],
            "excess_matched_member_count_24h": work["excess_matched_member_count_24h"],
            "excess_matched_member_count_7d": work["excess_matched_member_count_7d"],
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
        "alt_universe_benchmark": {
            "eligible_active_primary_members": len(active_primary_alts),
            "self_inclusive": True,
            "per_horizon": {
                horizon: {
                    "median": value["median"],
                    "observed_member_count": value["observed_member_count"],
                    "matching_cutoff_at": value["matching_cutoff_at"],
                    "coverage": (
                        value["observed_member_count"] / len(active_primary_alts)
                        if active_primary_alts else None
                    ),
                }
                for horizon, value in alt_reference.items()
            },
        },
        "alt_universe_excess_used_for_sector_strength": False,
        "breadth_velocity_semantics": (
            "PAIRED_MEMBER_POSITIVE_BREADTH_1H_MINUS_4H_PERCENTAGE_POINTS"
            "_NOT_TIME_DERIVATIVE"
        ),
        "excess_vs_btc_source_semantics": {
            "1h": "MATCHED_CAUSAL_CLOSED_CANDLE_COIN_MINUS_BTC_RETURN",
            "4h": "MATCHED_CAUSAL_CLOSED_CANDLE_COIN_MINUS_BTC_RETURN",
            "24h": "SAME_SONAR_ROLLING_TICKER_COIN_MINUS_BTC_RETURN",
            "7d": "SAME_CLOSED_D1_CACHE_COIN_MINUS_BTC_7D_RETURN",
        },
        "btc_anchor_24h_status": (
            "AVAILABLE" if btc_rolling_24h is not None else "MISSING"
        ),
        "btc_anchor_7d_status": (
            "AVAILABLE" if btc_daily_7d is not None else "MISSING_OR_STALE"
        ),
        "excess_used_for_sector_strength": False,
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
