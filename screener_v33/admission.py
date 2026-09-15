from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Iterable, Optional

from .config import CONFIG


@dataclass(frozen=True, slots=True)
class MainAdmissionPolicy:
    market_total: int
    market_eligible: int
    core_threshold_usdt: float
    promotion_threshold_usdt: float
    core_eligible: int
    core_admitted: int
    core_truncated: int
    rejected_liquidity: int
    core_symbols: tuple[str, ...]

    def universe_metrics(self) -> dict[str, Any]:
        return {
            "market_total": self.market_total,
            "market_eligible": self.market_eligible,
            "main_core_volume_quantile": float(
                CONFIG["MAIN_CORE_VOLUME_QUANTILE"]
            ),
            "main_core_absolute_floor_usdt": float(
                CONFIG["MAIN_CORE_ABSOLUTE_FLOOR_USDT"]
            ),
            "main_core_volume_threshold_usdt": round(
                self.core_threshold_usdt,
                8,
            ),
            "main_promotion_volume_quantile": float(
                CONFIG["MAIN_PROMOTION_VOLUME_QUANTILE"]
            ),
            "main_promotion_absolute_floor_usdt": float(
                CONFIG["MAIN_PROMOTION_ABSOLUTE_FLOOR_USDT"]
            ),
            "main_promotion_volume_threshold_usdt": round(
                self.promotion_threshold_usdt,
                8,
            ),
            "main_core_eligible": self.core_eligible,
            "main_core_admitted": self.core_admitted,
            "main_core_truncated": self.core_truncated,
            "main_rejected_liquidity": self.rejected_liquidity,
            "main_promotion_considered": 0,
            "main_promoted_from_pump": 0,
            "main_promotion_rejected": 0,
            "main_promotion_rejection_reasons": {},
            "main_selected_total": self.core_admitted,
        }


def ticker_quote_volume(ticker: dict[str, Any]) -> float:
    return float(ticker.get("quoteVolume", 0) or 0)


def ticker_change_24h(ticker: dict[str, Any]) -> float:
    return float(ticker.get("priceChangePercent", 0) or 0)


def ticker_last_price(ticker: dict[str, Any]) -> float:
    return float(ticker.get("lastPrice", 0) or 0)


def ticker_market_eligible(ticker: dict[str, Any]) -> bool:
    if bool(ticker.get("_market_guard_required", False)):
        if not bool(ticker.get("market_universe_eligible", False)):
            return False
        guard = ticker.get("market_guard")
        if isinstance(guard, dict) and not bool(guard.get("passed", False)):
            return False
    return (
        bool(str(ticker.get("symbol", "")))
        and ticker_last_price(ticker) > 0
        and ticker_quote_volume(ticker) > 0
        and abs(ticker_change_24h(ticker)) < 60.0
    )


def nearest_rank_quantile(
    values: Iterable[float],
    quantile: float,
) -> float:
    """Exact nearest-rank quantile.

    rank = ceil(q * N), with rank clamped to [1, N].
    """
    ordered = sorted(float(value) for value in values)
    if not ordered:
        return 0.0
    q = float(quantile)
    if not 0.0 < q <= 1.0:
        raise ValueError("quantile harus dalam rentang (0, 1]")
    rank = min(len(ordered), max(1, math.ceil(q * len(ordered))))
    return ordered[rank - 1]


def build_main_admission_policy(
    tickers: list[dict[str, Any]],
    max_core_symbols: Optional[int],
) -> tuple[MainAdmissionPolicy, list[dict[str, Any]]]:
    eligible = [ticker for ticker in tickers if ticker_market_eligible(ticker)]
    volumes = [ticker_quote_volume(ticker) for ticker in eligible]
    core_threshold = max(
        float(CONFIG["MAIN_CORE_ABSOLUTE_FLOOR_USDT"]),
        nearest_rank_quantile(
            volumes,
            float(CONFIG["MAIN_CORE_VOLUME_QUANTILE"]),
        ),
    )
    promotion_threshold = max(
        float(CONFIG["MAIN_PROMOTION_ABSOLUTE_FLOOR_USDT"]),
        nearest_rank_quantile(
            volumes,
            float(CONFIG["MAIN_PROMOTION_VOLUME_QUANTILE"]),
        ),
    )
    core_all = sorted(
        [
            ticker
            for ticker in eligible
            if ticker_quote_volume(ticker) >= core_threshold
        ],
        key=lambda ticker: (
            -ticker_quote_volume(ticker),
            str(ticker["symbol"]),
        ),
    )
    if max_core_symbols:
        core_selected = core_all[: max(1, int(max_core_symbols))]
    else:
        core_selected = core_all
    policy = MainAdmissionPolicy(
        market_total=len(tickers),
        market_eligible=len(eligible),
        core_threshold_usdt=core_threshold,
        promotion_threshold_usdt=promotion_threshold,
        core_eligible=len(core_all),
        core_admitted=len(core_selected),
        core_truncated=max(0, len(core_all) - len(core_selected)),
        rejected_liquidity=sum(
            1
            for ticker in eligible
            if ticker_quote_volume(ticker) < core_threshold
        ),
        core_symbols=tuple(
            str(ticker["symbol"])
            for ticker in core_selected
        ),
    )
    return policy, core_selected


def core_admission_metadata(
    ticker: dict[str, Any],
    policy: MainAdmissionPolicy,
) -> dict[str, Any]:
    return {
        "source": "MAIN_CORE_DYNAMIC",
        "volume_threshold_usdt": round(
            policy.core_threshold_usdt,
            8,
        ),
        "ticker_quote_volume_usdt": round(
            ticker_quote_volume(ticker),
            8,
        ),
        "quantile": float(CONFIG["MAIN_CORE_VOLUME_QUANTILE"]),
        "absolute_floor_usdt": float(
            CONFIG["MAIN_CORE_ABSOLUTE_FLOOR_USDT"]
        ),
        "promotion_source_lane": None,
        "promotion_source_status": None,
        "promotion_reasons": [],
    }


def ticker_spread_pct(ticker: dict[str, Any]) -> Optional[float]:
    explicit = ticker.get("spreadPct")
    if explicit is not None:
        try:
            value = float(explicit)
        except (TypeError, ValueError):
            return None
        return value if value >= 0 else None
    bid = float(ticker.get("bidPrice", 0) or 0)
    ask = float(ticker.get("askPrice", 0) or 0)
    if bid <= 0 or ask <= 0 or ask < bid:
        return None
    midpoint = (ask + bid) / 2.0
    if midpoint <= 0:
        return None
    return (ask - bid) / midpoint * 100.0


def _complete_pump_plan(record: dict[str, Any]) -> tuple[bool, float]:
    plan = record.get("trade_plan", record)
    zone = plan.get("entry_zone") or record.get("entry_zone")
    invalid = float(
        plan.get(
            "invalid_below",
            record.get("invalid_below", 0),
        )
        or 0
    )
    targets = plan.get("targets") or record.get("targets") or []
    if not isinstance(zone, (list, tuple)) or len(zone) != 2:
        return False, 0.0
    lower, upper = float(zone[0]), float(zone[1])
    if lower <= 0 or upper < lower or not invalid < lower:
        return False, 0.0
    if not targets:
        return False, 0.0
    entry = float(
        plan.get(
            "entry_reference",
            record.get("entry_reference", (lower + upper) / 2.0),
        )
        or 0
    )
    tp1 = float(targets[0].get("price", 0) or 0)
    if entry <= 0 or tp1 <= entry:
        return False, 0.0
    return True, (tp1 / entry - 1.0) * 100.0


def evaluate_pump_to_main_promotion(
    ticker: dict[str, Any],
    pump_record: Optional[dict[str, Any]],
    policy: MainAdmissionPolicy,
) -> dict[str, Any]:
    reasons: list[str] = []
    volume = ticker_quote_volume(ticker)
    spread_pct = ticker_spread_pct(ticker)
    trade_count = int(float(ticker.get("count", 0) or 0))

    if pump_record is None:
        reasons.append("PUMP_NO_MATCH")
        return {
            "considered": False,
            "eligible": False,
            "primary_rejection": reasons[0],
            "reasons": reasons,
        }

    status = str(pump_record.get("status", "UNKNOWN"))
    lane = str(pump_record.get("watch_lane", "UNKNOWN"))
    if pump_record.get("sendable") is not True:
        reasons.append("PUMP_NOT_SENDABLE")
    if status not in set(CONFIG["MAIN_PROMOTION_ALLOWED_STATUSES"]):
        reasons.append("PUMP_STATUS_NOT_PROMOTABLE")
    if lane not in set(CONFIG["MAIN_PROMOTION_ALLOWED_LANES"]):
        reasons.append("PUMP_LANE_NOT_PROMOTABLE")
    if "SEVERE_CHASE" in set(pump_record.get("risk_flags", [])):
        reasons.append("SEVERE_CHASE")
    if volume < policy.promotion_threshold_usdt:
        reasons.append("PROMOTION_VOLUME_BELOW_DYNAMIC_THRESHOLD")
    if trade_count < int(CONFIG["MAIN_PROMOTION_MIN_TRADES_24H"]):
        reasons.append("PROMOTION_TRADE_COUNT_TOO_LOW")
    if spread_pct is None:
        reasons.append("PROMOTION_SPREAD_UNAVAILABLE")
    elif spread_pct > float(CONFIG["MAIN_PROMOTION_MAX_SPREAD_PCT"]):
        reasons.append("PROMOTION_SPREAD_TOO_WIDE")

    complete, tp1_distance_pct = _complete_pump_plan(pump_record)
    min_tp1_pct = float(
        CONFIG.get(
            "MAIN_PROMOTION_MIN_TP1_PCT",
            CONFIG.get("MAIN_PROMOTION_MIN_ROOM_PCT", 4.0),
        )
    )
    if not complete:
        reasons.append("PROMOTION_TRADE_PLAN_INCOMPLETE")
    elif tp1_distance_pct + 1e-9 < min_tp1_pct:
        reasons.append("PROMOTION_TP1_BELOW_MINIMUM")

    eligible = not reasons
    metadata = {
        "source": "MAIN_PROMOTED_FROM_PUMP",
        "volume_threshold_usdt": round(
            policy.promotion_threshold_usdt,
            8,
        ),
        "ticker_quote_volume_usdt": round(volume, 8),
        "quantile": float(CONFIG["MAIN_PROMOTION_VOLUME_QUANTILE"]),
        "absolute_floor_usdt": float(
            CONFIG["MAIN_PROMOTION_ABSOLUTE_FLOOR_USDT"]
        ),
        "promotion_source_lane": lane,
        "promotion_source_status": status,
        "promotion_source_score": float(
            pump_record.get("core_score", 0) or 0
        ),
        "promotion_trade_count_24h": trade_count,
        "promotion_spread_pct": (
            round(spread_pct, 8)
            if spread_pct is not None else None
        ),
        "promotion_tp1_distance_pct": round(tp1_distance_pct, 8),
        # Deprecated compatibility alias: this was always TP1 distance, not S/R room.
        "promotion_room_to_tp1_pct": round(tp1_distance_pct, 8),
        "promotion_reasons": [
            "PUMP_SENDABLE",
            "NO_SEVERE_CHASE",
            "DYNAMIC_LIQUIDITY_PASS",
            "SPREAD_PASS",
            "TRADE_COUNT_PASS",
            "TRADE_PLAN_COMPLETE",
            "TP1_AT_LEAST_4PCT",
        ] if eligible else [],
    }
    return {
        "considered": True,
        "eligible": eligible,
        "primary_rejection": reasons[0] if reasons else None,
        "reasons": reasons,
        "admission": metadata if eligible else None,
        "spread_pct": spread_pct,
        "trade_count": trade_count,
        "tp1_distance_pct": tp1_distance_pct,
        # Deprecated compatibility alias: historically this was TP1 distance.
        "room_pct": tp1_distance_pct,
    }


def admission_volume_threshold(
    admission: Optional[dict[str, Any]],
) -> float:
    if not admission:
        return float(CONFIG["MIN_VOLUME_USDT"])
    return float(
        admission.get(
            "volume_threshold_usdt",
            CONFIG["MIN_VOLUME_USDT"],
        )
    )


def select_gainer_diagnostic_candidates(
    tickers: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Return a non-production top-gainer cohort for recall diagnostics.

    This path never changes READY eligibility.  It ensures liquid movers are
    evaluated and their exact pre-candidate/lane blockers remain observable.
    """
    if not bool(CONFIG.get("GAINER_DIAGNOSTIC_ADMISSION_ENABLED", True)):
        return []
    minimum_change = float(
        CONFIG.get("GAINER_DIAGNOSTIC_MIN_CHANGE_24H_PCT", 2.0)
    )
    limit = max(1, int(CONFIG.get("GAINER_DIAGNOSTIC_TOP_N", 50)))
    eligible = [
        ticker
        for ticker in tickers
        if ticker_market_eligible(ticker)
        and ticker_change_24h(ticker) >= minimum_change
    ]
    return sorted(
        eligible,
        key=lambda ticker: (
            -ticker_change_24h(ticker),
            -ticker_quote_volume(ticker),
            str(ticker.get("symbol", "")),
        ),
    )[:limit]


def gainer_diagnostic_admission_metadata(
    ticker: dict[str, Any],
) -> dict[str, Any]:
    return {
        "source": "GAINER_DIAGNOSTIC_ADMISSION",
        "volume_threshold_usdt": 0.0,
        "ticker_quote_volume_usdt": round(ticker_quote_volume(ticker), 8),
        "ticker_change_24h_pct": round(ticker_change_24h(ticker), 6),
        "production_eligible": False,
        "diagnostic_only": True,
    }
