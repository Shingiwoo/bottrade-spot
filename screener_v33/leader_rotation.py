from __future__ import annotations

"""Bounded Binance Spot leader-rotation discovery.

The module is deliberately separate from execution readiness.  It widens the
candidate pool with source quotas while preserving the existing strategy,
market, room, and anti-chase gates.  It only consumes active/fresh ticker rows
that already passed the v3.3.34 Spot market guard.
"""

import math
from collections import defaultdict
from typing import Any, Iterable, Mapping, Optional

from .config import CONFIG


def _float(value: Any, default: float = 0.0) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return number if math.isfinite(number) else default


def _distance_from_high_pct(ticker: Mapping[str, Any]) -> float:
    last = _float(ticker.get("lastPrice"))
    high = _float(ticker.get("highPrice"))
    if last <= 0 or high <= 0:
        return 999.0
    return max(0.0, (high / last - 1.0) * 100.0)


def _persistence_metrics(
    ticker: Mapping[str, Any],
    persistence: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    symbol = str(ticker.get("symbol", "")).upper()
    row = persistence.get(symbol) if isinstance(persistence, Mapping) else None
    row = row if isinstance(row, Mapping) else {}
    return {
        "consecutive_scans": int(row.get("consecutive_scans", 0) or 0),
        "price_return_scan_pct": _float(
            row.get("price_return_since_previous_scan_pct"),
            0.0,
        ),
        "change_acceleration_pp": _float(
            row.get("change_acceleration_pp"),
            0.0,
        ),
        "rank": row.get("rank"),
        "previous_rank": row.get("previous_rank"),
        "gap_minutes": row.get("gap_minutes"),
    }


def _source_rows(
    tickers: Iterable[dict[str, Any]],
    persistence: Mapping[str, Mapping[str, Any]],
) -> dict[str, list[dict[str, Any]]]:
    rows = [dict(item) for item in tickers]
    minimum_quote = float(CONFIG.get("LEADER_ROTATION_MIN_QUOTE_VOLUME_USDT", 500_000.0))
    eligible = [
        row for row in rows
        if _float(row.get("lastPrice")) > 0
        and _float(row.get("quoteVolume")) >= minimum_quote
        and bool(row.get("market_universe_eligible", True))
    ]

    def metrics(row: dict[str, Any]) -> dict[str, Any]:
        return _persistence_metrics(row, persistence)

    top_gainer = sorted(
        (row for row in eligible if _float(row.get("priceChangePercent")) > 0),
        key=lambda row: (
            _float(row.get("priceChangePercent")),
            math.log10(max(_float(row.get("quoteVolume")), 1.0)),
        ),
        reverse=True,
    )

    volume_rotation = sorted(
        eligible,
        key=lambda row: (
            math.log10(max(_float(row.get("quoteVolume")), 1.0)),
            max(0.0, metrics(row)["price_return_scan_pct"]),
            max(0.0, _float(row.get("priceChangePercent"))),
        ),
        reverse=True,
    )

    scan_acceleration = sorted(
        (
            row for row in eligible
            if metrics(row)["consecutive_scans"] >= 2
            and metrics(row)["price_return_scan_pct"] >= float(
                CONFIG.get("LEADER_ROTATION_SCAN_RETURN_MIN_PCT", 0.20)
            )
            and metrics(row)["change_acceleration_pp"] >= float(
                CONFIG.get("LEADER_ROTATION_CHANGE_ACCEL_MIN_PP", 0.10)
            )
        ),
        key=lambda row: (
            metrics(row)["price_return_scan_pct"] * 6.0
            + metrics(row)["change_acceleration_pp"] * 3.0
            + max(0.0, _float(row.get("priceChangePercent"))) * 0.25,
            _float(row.get("quoteVolume")),
        ),
        reverse=True,
    )

    near_high = sorted(
        (
            row for row in eligible
            if _distance_from_high_pct(row)
            <= float(CONFIG.get("LEADER_ROTATION_NEAR_HIGH_MAX_PCT", 2.5))
            and metrics(row)["price_return_scan_pct"] >= 0
        ),
        key=lambda row: (
            -_distance_from_high_pct(row),
            metrics(row)["price_return_scan_pct"],
            _float(row.get("quoteVolume")),
        ),
        reverse=True,
    )

    early_momentum = sorted(
        (
            row for row in eligible
            if float(CONFIG.get("LEADER_ROTATION_EARLY_CHANGE_MIN_PCT", 0.5))
            <= _float(row.get("priceChangePercent"))
            <= float(CONFIG.get("LEADER_ROTATION_EARLY_CHANGE_MAX_PCT", 12.0))
            and (
                metrics(row)["price_return_scan_pct"]
                >= float(CONFIG.get("LEADER_ROTATION_SCAN_RETURN_MIN_PCT", 0.20))
                or metrics(row)["change_acceleration_pp"]
                >= float(CONFIG.get("LEADER_ROTATION_CHANGE_ACCEL_MIN_PP", 0.10))
            )
        ),
        key=lambda row: (
            metrics(row)["price_return_scan_pct"] * 5.0
            + metrics(row)["change_acceleration_pp"] * 2.0
            + _float(row.get("priceChangePercent")) * 0.35,
            _float(row.get("quoteVolume")),
        ),
        reverse=True,
    )

    reversal = sorted(
        (
            row for row in eligible
            if metrics(row)["consecutive_scans"] >= 2
            and metrics(row)["price_return_scan_pct"]
            >= float(CONFIG.get("LEADER_ROTATION_REVERSAL_SCAN_RETURN_MIN_PCT", 0.60))
            and metrics(row)["change_acceleration_pp"]
            >= float(CONFIG.get("LEADER_ROTATION_REVERSAL_ACCEL_MIN_PP", 0.50))
            and _float(row.get("priceChangePercent"))
            <= float(CONFIG.get("LEADER_ROTATION_REVERSAL_MAX_CHANGE_24H_PCT", 8.0))
        ),
        key=lambda row: (
            metrics(row)["price_return_scan_pct"] * 7.0
            + metrics(row)["change_acceleration_pp"] * 3.0,
            _float(row.get("quoteVolume")),
        ),
        reverse=True,
    )

    return {
        "TOP_GAINER": top_gainer,
        "SCAN_ACCELERATION": scan_acceleration,
        "EARLY_MOMENTUM": early_momentum,
        "VOLUME_ROTATION": volume_rotation,
        "NEAR_24H_HIGH": near_high,
        "REVERSAL": reversal,
    }


def _leader_score(
    ticker: Mapping[str, Any],
    persistence: Mapping[str, Mapping[str, Any]],
) -> float:
    pm = _persistence_metrics(ticker, persistence)
    change = _float(ticker.get("priceChangePercent"))
    volume = _float(ticker.get("quoteVolume"))
    near_high_bonus = max(0.0, 3.0 - min(_distance_from_high_pct(ticker), 3.0))
    score = (
        max(0.0, change) * 0.8
        + max(0.0, pm["price_return_scan_pct"]) * 8.0
        + max(0.0, pm["change_acceleration_pp"]) * 4.0
        + min(12.0, math.log10(max(volume, 1.0)))
        + near_high_bonus
        + min(5.0, pm["consecutive_scans"] * 0.5)
    )
    return round(score, 6)


def build_leader_rotation_candidates(
    tickers: list[dict[str, Any]],
    persistence: Mapping[str, Mapping[str, Any]],
    *,
    max_candidates: Optional[int] = None,
) -> dict[str, Any]:
    """Return a source-quota shortlist without granting READY eligibility."""

    if not bool(CONFIG.get("LEADER_ROTATION_DISCOVERY_ENABLED", True)):
        return {
            "candidates": [],
            "candidates_by_source": {},
            "source_counts": {},
            "top10_gainers": [],
            "top10_coverage": "0/0",
        }

    by_source = _source_rows(tickers, persistence)
    quotas = dict(CONFIG.get("LEADER_ROTATION_SOURCE_QUOTAS", {}) or {})
    limit = max_candidates or int(CONFIG.get("LEADER_ROTATION_MAX_CANDIDATES", 40))
    limit = max(1, int(limit))
    selected: dict[str, dict[str, Any]] = {}
    source_counts: dict[str, int] = defaultdict(int)

    for source in (
        "SCAN_ACCELERATION",
        "EARLY_MOMENTUM",
        "TOP_GAINER",
        "VOLUME_ROTATION",
        "NEAR_24H_HIGH",
        "REVERSAL",
    ):
        quota = max(0, int(quotas.get(source, 0)))
        accepted = 0
        for rank, ticker in enumerate(by_source.get(source, []), 1):
            if accepted >= quota or len(selected) >= limit:
                break
            symbol = str(ticker.get("symbol", "")).upper()
            if not symbol:
                continue
            existing = selected.get(symbol)
            if existing is None:
                candidate = dict(ticker)
                candidate["_leader_rotation"] = {
                    "model": "SPOT_LEADER_ROTATION_DISCOVERY_V3335",
                    "primary_source": source,
                    "sources": [source],
                    "source_ranks": {source: rank},
                    "leader_score": _leader_score(ticker, persistence),
                    "persistence": _persistence_metrics(ticker, persistence),
                    "distance_from_24h_high_pct": round(
                        _distance_from_high_pct(ticker), 6
                    ),
                }
                selected[symbol] = candidate
                source_counts[source] += 1
                accepted += 1
            else:
                meta = existing.setdefault("_leader_rotation", {})
                sources = list(meta.get("sources") or [])
                if source not in sources:
                    sources.append(source)
                meta["sources"] = sources
                ranks = dict(meta.get("source_ranks") or {})
                ranks[source] = rank
                meta["source_ranks"] = ranks

    if len(selected) < limit:
        fallback = sorted(
            by_source.get("VOLUME_ROTATION", []),
            key=lambda row: _leader_score(row, persistence),
            reverse=True,
        )
        for ticker in fallback:
            if len(selected) >= limit:
                break
            symbol = str(ticker.get("symbol", "")).upper()
            if not symbol or symbol in selected:
                continue
            candidate = dict(ticker)
            candidate["_leader_rotation"] = {
                "model": "SPOT_LEADER_ROTATION_DISCOVERY_V3335",
                "primary_source": "SCORE_FILL",
                "sources": ["SCORE_FILL"],
                "source_ranks": {},
                "leader_score": _leader_score(ticker, persistence),
                "persistence": _persistence_metrics(ticker, persistence),
                "distance_from_24h_high_pct": round(
                    _distance_from_high_pct(ticker), 6
                ),
            }
            selected[symbol] = candidate
            source_counts["SCORE_FILL"] += 1

    candidates = sorted(
        selected.values(),
        key=lambda row: _float(
            (row.get("_leader_rotation") or {}).get("leader_score")
        ),
        reverse=True,
    )
    top10 = [
        str(row.get("symbol", ""))
        for row in sorted(
            tickers,
            key=lambda row: _float(row.get("priceChangePercent")),
            reverse=True,
        )[:10]
    ]
    selected_symbols = {str(row.get("symbol", "")) for row in candidates}
    coverage = sum(symbol in selected_symbols for symbol in top10)
    return {
        "model": "SPOT_LEADER_ROTATION_DISCOVERY_V3335",
        "candidates": candidates,
        "candidates_by_source": {
            source: [str(row.get("symbol", "")) for row in rows[: int(quotas.get(source, 0) or 0)]]
            for source, rows in by_source.items()
        },
        "source_counts": dict(source_counts),
        "top10_gainers": top10,
        "top10_coverage": f"{coverage}/{len(top10)}" if top10 else "0/0",
    }


def leader_rotation_admission_metadata(ticker: Mapping[str, Any]) -> dict[str, Any]:
    meta = ticker.get("_leader_rotation") if isinstance(ticker, Mapping) else None
    meta = dict(meta) if isinstance(meta, Mapping) else {}
    return {
        "source": "LEADER_ROTATION_DIAGNOSTIC_ADMISSION",
        "volume_threshold_usdt": 0.0,
        "ticker_quote_volume_usdt": round(_float(ticker.get("quoteVolume")), 8),
        "ticker_change_24h_pct": round(_float(ticker.get("priceChangePercent")), 6),
        "production_eligible": False,
        "diagnostic_only": True,
        "leader_rotation": meta,
    }


__all__ = [
    "build_leader_rotation_candidates",
    "leader_rotation_admission_metadata",
]
