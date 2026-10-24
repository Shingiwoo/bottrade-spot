from __future__ import annotations

from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
from math import ceil
from statistics import median
from typing import Any, Mapping

MODEL = "SPOT_V4_MICRO_SONAR_OBSERVER_V1"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"

MAX_HISTORY_POINTS = 20
TOP_RANK_FLOOR = 20
RANK_ACCEL_MIN = 20
PRICE_VELOCITY_MIN_PCT = 1.0
VOLUME_RATIO_MIN = 2.0
PERSISTENCE_MIN_POSITIVE_SAMPLES = 3


def _as_mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _as_float(value: Any) -> float | None:
    try:
        if value in (None, ""):
            return None
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result


def _as_int(value: Any) -> int | None:
    try:
        if value in (None, ""):
            return None
        return int(value)
    except (TypeError, ValueError):
        return None


def _parse_iso(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    return stamp.astimezone(timezone.utc)


def _iso(value: datetime | str | None = None) -> str:
    if isinstance(value, str):
        stamp = _parse_iso(value)
    else:
        stamp = value
    stamp = stamp or datetime.now(timezone.utc)
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    return stamp.astimezone(timezone.utc).isoformat()


def _bounded_history(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    rows: list[dict[str, Any]] = []
    for raw in value[-MAX_HISTORY_POINTS:]:
        if not isinstance(raw, Mapping):
            continue
        price = _as_float(raw.get("price"))
        rank = _as_int(raw.get("rank_1m"))
        observed_at = _parse_iso(raw.get("observed_at"))
        if price is None or price <= 0 or rank is None or observed_at is None:
            continue
        rows.append(
            {
                "observed_at": observed_at.isoformat(),
                "price": price,
                "change_1m_pct": _as_float(raw.get("change_1m_pct")),
                "quote_volume_1m": _as_float(raw.get("quote_volume_1m")),
                "rank_1m": rank,
            }
        )
    return rows


def _rank_cutoff(total: int) -> int:
    if total <= 0:
        return TOP_RANK_FLOOR
    return max(TOP_RANK_FLOOR, ceil(total * 0.05))


def new_state(*, activated_at: str) -> dict[str, Any]:
    return {
        "model": f"{MODEL}_STATE",
        "schema_version": SCHEMA_VERSION,
        "activated_at": activated_at,
        "symbols": {},
    }


def build_snapshot(
    rolling_1m: Mapping[str, Mapping[str, Any]],
    *,
    prior_state: Mapping[str, Any] | None = None,
    observed_at: datetime | str | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    stamp = _iso(observed_at)
    prior = dict(prior_state or {})
    state = deepcopy(prior or new_state(activated_at=stamp))
    state["schema_version"] = SCHEMA_VERSION
    memories = state.setdefault("symbols", {})

    parsed: dict[str, dict[str, Any]] = {}
    for symbol_raw, raw in rolling_1m.items():
        symbol = str(symbol_raw or "").strip().upper()
        row = _as_mapping(raw)
        price = _as_float(row.get("lastPrice") or row.get("price"))
        change = _as_float(row.get("priceChangePercent"))
        quote_volume = _as_float(row.get("quoteVolume"))
        if (
            not symbol
            or price is None
            or price <= 0
            or change is None
            or quote_volume is None
            or quote_volume < 0
        ):
            continue
        parsed[symbol] = {
            "symbol": symbol,
            "price": price,
            "change_1m_pct": change,
            "quote_volume_1m": quote_volume,
        }

    ranked = sorted(
        parsed.values(),
        key=lambda row: (
            float(row["change_1m_pct"]),
            float(row["quote_volume_1m"]),
            row["symbol"],
        ),
        reverse=True,
    )
    rank_map = {
        row["symbol"]: index
        for index, row in enumerate(ranked, start=1)
    }
    rank_cutoff = _rank_cutoff(len(ranked))

    rows: list[dict[str, Any]] = []
    for symbol in sorted(parsed):
        current = parsed[symbol]
        rank_1m = rank_map[symbol]
        memory_raw = memories.get(symbol)
        memory = (
            dict(memory_raw)
            if isinstance(memory_raw, Mapping)
            else {
                "symbol": symbol,
                "first_observed_at": stamp,
                "history": [],
            }
        )
        history = _bounded_history(memory.get("history"))

        prior_rank = _as_int(memory.get("last_rank_1m"))
        rank_delta = (
            prior_rank - rank_1m
            if prior_rank is not None
            else None
        )

        baseline_volumes = [
            float(point["quote_volume_1m"])
            for point in history[-MAX_HISTORY_POINTS:]
            if _as_float(point.get("quote_volume_1m")) not in (None, 0.0)
            and float(point["quote_volume_1m"]) > 0
        ]
        volume_median = (
            float(median(baseline_volumes))
            if len(baseline_volumes) >= 3
            else None
        )
        volume_ratio = (
            float(current["quote_volume_1m"]) / volume_median
            if volume_median not in (None, 0.0)
            else None
        )

        history.append(
            {
                "observed_at": stamp,
                "price": current["price"],
                "change_1m_pct": current["change_1m_pct"],
                "quote_volume_1m": current["quote_volume_1m"],
                "rank_1m": rank_1m,
            }
        )
        history = history[-MAX_HISTORY_POINTS:]
        recent = history[-5:]
        positive_samples = sum(
            1
            for point in recent
            if (_as_float(point.get("change_1m_pct")) or 0.0) > 0.0
        )
        negative_samples = sum(
            1
            for point in recent
            if (_as_float(point.get("change_1m_pct")) or 0.0) < 0.0
        )

        first_stamp = _parse_iso(recent[0].get("observed_at")) if recent else None
        last_stamp = _parse_iso(recent[-1].get("observed_at")) if recent else None
        sample_span_min = (
            (last_stamp - first_stamp).total_seconds() / 60.0
            if first_stamp and last_stamp
            else 0.0
        )
        first_price = _as_float(recent[0].get("price")) if recent else None
        net_5m_pct = (
            100.0 * (float(current["price"]) / first_price - 1.0)
            if first_price not in (None, 0.0)
            else None
        )
        persistence_ready = len(recent) >= 4 and sample_span_min >= 3.0
        persistence_up = bool(
            persistence_ready
            and positive_samples >= PERSISTENCE_MIN_POSITIVE_SAMPLES
            and (net_5m_pct or 0.0) > 0.0
        )

        flags: list[str] = []
        if rank_1m <= rank_cutoff:
            flags.append("PRICE_VELOCITY_TOP_RANK")
        if float(current["change_1m_pct"]) >= PRICE_VELOCITY_MIN_PCT:
            flags.append("PRICE_VELOCITY_GTE_1PCT")
        if rank_delta is not None and rank_delta >= RANK_ACCEL_MIN:
            flags.append("RANK_ACCELERATION_1M")
        if volume_ratio is not None and volume_ratio >= VOLUME_RATIO_MIN:
            flags.append("RELATIVE_VOLUME_GTE_2X")
        if persistence_up:
            flags.append("PERSISTENCE_UP_5M")

        dynamic_flags = {
            "PRICE_VELOCITY_TOP_RANK",
            "PRICE_VELOCITY_GTE_1PCT",
            "RANK_ACCELERATION_1M",
            "RELATIVE_VOLUME_GTE_2X",
        }
        dynamic_count = sum(flag in dynamic_flags for flag in flags)

        if (
            "PERSISTENCE_UP_5M" in flags
            and dynamic_count >= 2
        ):
            sonar_state = "EARLY_ARMED"
        elif dynamic_count >= 2:
            sonar_state = "BUILDING"
        elif dynamic_count >= 1:
            sonar_state = "MICRO_WATCH"
        else:
            sonar_state = "NORMAL"

        memory.update(
            {
                "symbol": symbol,
                "last_observed_at": stamp,
                "last_rank_1m": rank_1m,
                "best_rank_1m": min(
                    value
                    for value in (
                        _as_int(memory.get("best_rank_1m")),
                        rank_1m,
                    )
                    if value is not None
                ),
                "history": history,
                "last_state": sonar_state,
            }
        )
        memories[symbol] = memory

        rows.append(
            {
                "symbol": symbol,
                "observed_at": stamp,
                "price": current["price"],
                "change_1m_pct": current["change_1m_pct"],
                "quote_volume_1m": current["quote_volume_1m"],
                "rank_1m": rank_1m,
                "prior_rank_1m": prior_rank,
                "rank_delta_1m": rank_delta,
                "rank_cutoff": rank_cutoff,
                "volume_median_prior_samples": volume_median,
                "volume_ratio_vs_prior_median": volume_ratio,
                "history_sample_count": len(history),
                "persistence_5m": {
                    "ready": persistence_ready,
                    "sample_count": len(recent),
                    "sample_span_min": round(sample_span_min, 4),
                    "positive_1m_samples": positive_samples,
                    "negative_1m_samples": negative_samples,
                    "net_return_pct": net_5m_pct,
                    "persistent_up": persistence_up,
                },
                "buy_sell_imbalance": None,
                "buy_sell_imbalance_status": "DEFERRED_DETECTED_SYMBOL_FAST_QUALIFICATION",
                "evidence_flags": flags,
                "micro_state": sonar_state,
                "decision_authority": DECISION_AUTHORITY,
                "execution_effect": EXECUTION_EFFECT,
                "changes_admission": False,
                "changes_score": False,
                "ready_mutation": False,
                "paper_mutation": False,
                "telegram_mutation": False,
                "be_mutation": False,
                "live_order_change": False,
            }
        )

    current_symbols = set(parsed)
    for symbol, memory_raw in list(memories.items()):
        if symbol in current_symbols or not isinstance(memory_raw, Mapping):
            continue
        memory = dict(memory_raw)
        memory["last_state"] = "INACTIVE"
        memories[symbol] = memory

    rows.sort(
        key=lambda row: (
            {"EARLY_ARMED": 3, "BUILDING": 2, "MICRO_WATCH": 1}.get(
                str(row["micro_state"]), 0
            ),
            -int(row["rank_delta_1m"] or 0),
            -float(row["change_1m_pct"]),
            int(row["rank_1m"]),
        ),
        reverse=True,
    )
    counts = Counter(row["micro_state"] for row in rows)

    state["last_evaluated_at"] = stamp
    state["symbols"] = memories
    snapshot = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": stamp,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "policy": {
            "profile": "RESEARCH_V0",
            "cadence_target_seconds": 60,
            "global_deep_symbol_fetch": False,
            "source": "BINANCE_SPOT_PUBLIC_ROLLING_TICKER_1M",
            "persistence_source": "STATEFUL_LAST_5_OBSERVATIONS",
            "rank_cutoff": f"MAX_{TOP_RANK_FLOOR}_OR_TOP_5PCT",
            "rank_accel_min": RANK_ACCEL_MIN,
            "price_velocity_min_pct": PRICE_VELOCITY_MIN_PCT,
            "volume_ratio_min": VOLUME_RATIO_MIN,
            "buy_sell_imbalance": "DEFERRED_TO_DETECTED_SYMBOL_FAST_QUALIFICATION",
            "automatic_promotion": False,
        },
        "counts": {
            "total": len(rows),
            "normal": counts.get("NORMAL", 0),
            "micro_watch": counts.get("MICRO_WATCH", 0),
            "building": counts.get("BUILDING", 0),
            "early_armed": counts.get("EARLY_ARMED", 0),
        },
        "rows": rows,
    }
    return snapshot, state



def fetch_live_rolling_1m(client: Any = None) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    if client is None:
        from screener_v33.client import BinancePublicClient

        client = BinancePublicClient()

    tickers = client.get_all_tickers("USDT")
    symbols = [
        str(row.get("symbol") or "").upper()
        for row in tickers
        if str(row.get("symbol") or "").upper().endswith("USDT")
    ]
    # Binance rolling /ticker rejects complete 100-symbol batches with
    # unsupported Unicode market symbols (HTTP 400 observed in DEV).
    # Do not make up 1m observations for skipped symbols, and do not let
    # one unsupported symbol invalidate the rest of the genuine cohort.
    rolling_symbols = [symbol for symbol in symbols if symbol.isascii()]
    excluded_nonascii_count = len(symbols) - len(rolling_symbols)
    rolling = client.get_rolling_tickers(rolling_symbols, "1m")
    telemetry = {
        "spot_universe_count": len(symbols),
        "rolling_nonascii_excluded_count": excluded_nonascii_count,
        "rolling_1m_count": len(rolling),
        "rolling_batch_size": 100,
        "rolling_batch_count": ceil(len(rolling_symbols) / 100) if rolling_symbols else 0,
        "deep_symbol_fetch_count": 0,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
    }
    return rolling, telemetry


def build_live_snapshot(
    *,
    prior_state: Mapping[str, Any] | None = None,
    observed_at: datetime | str | None = None,
    client: Any = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    rolling, telemetry = fetch_live_rolling_1m(client)
    snapshot, state = build_snapshot(
        rolling,
        prior_state=prior_state,
        observed_at=observed_at,
    )
    snapshot["fetch_telemetry"] = telemetry
    return snapshot, state
