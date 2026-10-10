from __future__ import annotations

"""Opt-in read-only M9F BTC 5m market capture, independent of trading.

Uses six Binance PUBLIC endpoints with exchange-owned observation timestamps.
This does not back-date or replace the canonical SOP_ANALYSIS_DATA_PACKET_V2.
It does not grant M3 publication; US2Y/US10Y/DXY/oil remain separate gates.
"""
from datetime import UTC, datetime
import math
from typing import Any, Mapping, Sequence

SCHEMA = "SPOT_V4_MACRO_M9F_BTC_BINANCE_5M_SOURCE_V1"
SOURCE_NAMES = ("spot_5m", "futures_oi_5m", "futures_funding", "futures_taker_5m", "futures_kline_5m", "futures_oi_live")
AUTHORITY = {"decision_authority":"NONE", "ready_effect":"NONE", "execution_effect":"NONE"}
FIVE_MIN_MS = 300_000
MAX_SOURCE_AGE_SECONDS = 300


class M9FBinanceSourceError(ValueError):
    pass


def _ms_stamp(value: Any) -> datetime:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise M9FBinanceSourceError("EXCHANGE_TIMESTAMP_REQUIRED")
    stamp = float(value)
    if not math.isfinite(stamp) or stamp < 1500000000000:
        raise M9FBinanceSourceError("EXCHANGE_TIMESTAMP_INVALID")
    try:
        return datetime.fromtimestamp(stamp / 1000.0, UTC)
    except (OverflowError, OSError, ValueError) as exc:
        raise M9FBinanceSourceError("EXCHANGE_TIMESTAMP_OUT_OF_RANGE") from exc


def _number(raw: Any, field: str, *, positive: bool = False, allow_negative: bool = False) -> float:
    if isinstance(raw, bool):
        raise M9FBinanceSourceError(field + ":BOOLEAN_INVALID")
    try:
        value = float(raw)
    except (ValueError, TypeError) as exc:
        raise M9FBinanceSourceError(field + ":NUMBER_REQUIRED") from exc
    if not math.isfinite(value) or (positive and value <= 0) or (not positive and not allow_negative and value < 0):
        raise M9FBinanceSourceError(field + ":VALUE_INVALID")
    return value


def _source_leg(name: str, observed_ms: Any, *, retrieved_at: datetime, as_of: datetime, ref: str) -> dict[str, Any]:
    observed = _ms_stamp(observed_ms)
    if retrieved_at.utcoffset() is None or as_of.utcoffset() is None:
        raise M9FBinanceSourceError("TIMEZONE_REQUIRED")
    fetched = retrieved_at.astimezone(UTC)
    point = as_of.astimezone(UTC)
    if observed > fetched or fetched > point:
        raise M9FBinanceSourceError(name + ":LOOKAHEAD_OR_RETRIEVAL_FROM_FUTURE")
    if (point - observed).total_seconds() > MAX_SOURCE_AGE_SECONDS:
        raise M9FBinanceSourceError(name + ":SOURCE_TOO_OLD")
    return {
        "source": "BINANCE_SPOT" if name == "spot_5m" else "BINANCE_USDM_FUTURES",
        "source_record_id": ref,
        "source_observed_at": observed.isoformat(),
        "retrieved_at": fetched.isoformat(),
        "timestamp_class": "EXCHANGE_REPORTED",
    }


def _raw_kline(row: Sequence[Any]) -> dict[str, Any]:
    if not isinstance(row, (list, tuple)) or len(row) < 11:
        raise M9FBinanceSourceError("SPOT_KLINE_INVALID")
    open_ms, close_ms = row[0], row[6]
    if isinstance(open_ms, bool) or isinstance(close_ms, bool) or not isinstance(open_ms, int) or not isinstance(close_ms, int):
        raise M9FBinanceSourceError("SPOT_KLINE_TIME_INVALID")
    if close_ms - open_ms != FIVE_MIN_MS - 1:
        raise M9FBinanceSourceError("SPOT_KLINE_INTERVAL_INVALID")
    quote_volume = _number(row[7], "spot.quote_volume")
    taker_buy_quote = _number(row[10], "spot.taker_buy_quote")
    if taker_buy_quote > quote_volume:
        raise M9FBinanceSourceError("SPOT_KLINE_TAKER_EXCEEDS_VOLUME")
    return {
        "open_ms":open_ms, "close_ms":close_ms,
        "close":_number(row[4], "spot.close", positive=True),
        "quote_volume":quote_volume,
        "taker_buy_quote":taker_buy_quote,
    }


def build_m9f_btc_binance_5m_evidence(
    *,
    as_of: datetime,
    spot_klines: Sequence[Any] | None,
    futures_oi_rows: Sequence[Any] | None,
    premium_index: Mapping[str, Any] | None,
    futures_taker_rows: Sequence[Any] | None,
    retrieved_at_by_source: Mapping[str, datetime],
    futures_klines: Sequence[Any] | None = None,
    futures_oi_live: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Return READY or explicit WAIT_SOURCE; never infer observation timestamps."""
    if as_of.utcoffset() is None:
        raise M9FBinanceSourceError("AS_OF_TIMEZONE_REQUIRED")
    point = as_of.astimezone(UTC)
    problems: list[str] = []
    legs: dict[str, dict[str, Any]] = {}
    evidence: dict[str, Any] = {}
    try:
        parsed = [_raw_kline(row) for row in (spot_klines or [])]
        if len(parsed) < 12:
            raise M9FBinanceSourceError("SPOT_12_CLOSED_5M_BARS_REQUIRED")
        # Spot API can include the currently forming 5m bar; never treat it as
        # closed. Only exchange close times already elapsed are eligible.
        closed = [row for row in parsed if _ms_stamp(row["close_ms"]) <= retrieved_at_by_source["spot_5m"]]
        if len(closed) < 12:
            raise M9FBinanceSourceError("SPOT_12_CLOSED_5M_BARS_REQUIRED")
        bars = closed[-12:]
        if any(bars[i]["open_ms"] - bars[i-1]["open_ms"] != FIVE_MIN_MS for i in range(1,12)):
            raise M9FBinanceSourceError("SPOT_5M_BARS_NOT_CONTIGUOUS")
        volume = sum(row["quote_volume"] for row in bars)
        taker = sum(row["taker_buy_quote"] for row in bars)
        if volume <= 0 or taker > volume:
            raise M9FBinanceSourceError("SPOT_VOLUME_TAKER_INVALID")
        close = bars[-1]["close_ms"]
        legs["spot_5m"] = _source_leg("spot_5m",close,
            retrieved_at=retrieved_at_by_source["spot_5m"],as_of=point,
            ref=f"BTCUSDT:SPOT:5M:{bars[0]['open_ms']}:{close}")
        evidence["spot"] = {
            "price_closed_5m":bars[-1]["close"],
            "volume_1h_quote":volume,
            "taker_buy_ratio_1h":taker/volume,
            "bar_count":len(bars),
            "last_closed_at":_ms_stamp(close).isoformat(),
        }
    except (M9FBinanceSourceError, KeyError, TypeError, ValueError) as exc:
        problems.append("SPOT:" + str(exc))

    try:
        if not isinstance(futures_oi_rows, (list,tuple)) or not futures_oi_rows:
            raise M9FBinanceSourceError("OI_5M_HISTORY_MISSING")
        last=futures_oi_rows[-1]
        if not isinstance(last, Mapping):
            raise M9FBinanceSourceError("OI_5M_ROW_INVALID")
        value=_number(last.get("sumOpenInterestValue"),"futures.oi_usdt",positive=True)
        legs["futures_oi_5m"]=_source_leg("futures_oi_5m",last.get("timestamp"),
            retrieved_at=retrieved_at_by_source["futures_oi_5m"],as_of=point,
            ref=f"BTCUSDT:USD_M:OI_5M:{last.get('timestamp')}")
        evidence["open_interest"]={"current_open_interest_value":value,"period":"5m"}
    except (M9FBinanceSourceError, KeyError, TypeError, ValueError) as exc:
        historical_problem=str(exc)
        try:
            if not isinstance(futures_oi_live, Mapping) or futures_oi_live.get("symbol") != "BTCUSDT":
                raise M9FBinanceSourceError("LIVE_OI_SOURCE_MISSING_OR_SYMBOL_INVALID")
            if not isinstance(premium_index, Mapping) or premium_index.get("symbol") != "BTCUSDT":
                raise M9FBinanceSourceError("OI_MARK_PRICE_SOURCE_MISSING")
            contracts=_number(futures_oi_live.get("openInterest"),"futures.live_open_interest",positive=True)
            mark_price=_number(premium_index.get("markPrice"),"futures.mark_price",positive=True)
            oi_stamp=_ms_stamp(futures_oi_live.get("time"))
            mark_stamp=_ms_stamp(premium_index.get("time"))
            if abs((oi_stamp-mark_stamp).total_seconds()) > 120:
                raise M9FBinanceSourceError("LIVE_OI_MARK_TIME_MISMATCH")
            legs["futures_oi_live"]=_source_leg("futures_oi_live",futures_oi_live["time"],
                retrieved_at=retrieved_at_by_source["futures_oi_live"],as_of=point,
                ref=f"BTCUSDT:USD_M:OI_CURRENT:{futures_oi_live['time']}")
            evidence["open_interest"]={
                "current_open_interest_value":contracts*mark_price,
                "open_interest_base_asset":contracts,
                "mark_price_usdt":mark_price,
                "value_kind":"ESTIMATED_USDT_NOTIONAL_AT_MARK_PRICE",
                "value_native_exchange":False,
                "historical_5m_status":"WAIT_SOURCE",
            }
        except (M9FBinanceSourceError,KeyError,TypeError,ValueError) as fallback_exc:
            problems.append("FUTURES_OI:" + historical_problem)
            problems.append("FUTURES_OI_LIVE_FALLBACK:" + str(fallback_exc))

    try:
        if not isinstance(premium_index, Mapping) or premium_index.get("symbol") != "BTCUSDT":
            raise M9FBinanceSourceError("PREMIUM_INDEX_INVALID")
        rate=_number(premium_index.get("lastFundingRate"),"futures.last_funding_rate",allow_negative=True)
        legs["futures_funding"]=_source_leg("futures_funding",premium_index.get("time"),
            retrieved_at=retrieved_at_by_source["futures_funding"],as_of=point,
            ref=f"BTCUSDT:USD_M:PREMIUM_INDEX:{premium_index.get('time')}")
        evidence["funding"]={"last_funding_rate_pct":rate*100.0,
                              "value_kind":"LAST_REPORTED_FUNDING_RATE"}
    except (M9FBinanceSourceError, KeyError, TypeError, ValueError) as exc:
        problems.append("FUNDING:" + str(exc))

    try:
        if not isinstance(futures_taker_rows, (list,tuple)) or not futures_taker_rows:
            raise M9FBinanceSourceError("TAKER_5M_HISTORY_MISSING")
        last=futures_taker_rows[-1]
        if not isinstance(last, Mapping):
            raise M9FBinanceSourceError("TAKER_5M_ROW_INVALID")
        ratio=_number(last.get("buySellRatio"),"futures.taker_buy_sell_ratio")
        legs["futures_taker_5m"]=_source_leg("futures_taker_5m",last.get("timestamp"),
            retrieved_at=retrieved_at_by_source["futures_taker_5m"],as_of=point,
            ref=f"BTCUSDT:USD_M:TAKER_5M:{last.get('timestamp')}")
        evidence["futures_taker"]={"buy_sell_ratio":ratio,"period":"5m"}
    except (M9FBinanceSourceError, KeyError, TypeError, ValueError) as exc:
        # The native 5m taker ratio endpoint can lag the exchange clock.
        # A closed futures kline supplies an independently timestamped,
        # quote-denominated buy/sell volume estimate, never a fabricated
        # "native Binance takerLongShortRatio" observation.
        native_reason=str(exc)
        try:
            if not isinstance(futures_klines,(tuple,list)) or not futures_klines:
                raise M9FBinanceSourceError("FUTURES_KLINE_5M_MISSING")
            raw=[_raw_kline(row) for row in futures_klines]
            fetched=retrieved_at_by_source["futures_kline_5m"]
            closed=[bar for bar in raw if _ms_stamp(bar["close_ms"]) <= fetched]
            if not closed:
                raise M9FBinanceSourceError("FUTURES_KLINE_5M_NO_CLOSED_BAR")
            bar=closed[-1]
            buy=bar["taker_buy_quote"]
            sell=bar["quote_volume"]-buy
            if buy <= 0 or sell <= 0:
                raise M9FBinanceSourceError("FUTURES_KLINE_TAKER_SIDE_ZERO")
            legs["futures_taker_5m"]=_source_leg("futures_taker_5m",bar["close_ms"],
                retrieved_at=fetched,as_of=point,
                ref=f"BTCUSDT:USD_M:KLINE_QUOTE_TAKER_5M:{bar['open_ms']}:{bar['close_ms']}")
            evidence["futures_taker"]={
                "buy_sell_ratio":buy/sell, "period":"5m",
                "value_kind":"KLINE_QUOTE_TAKER_BUY_SELL_RATIO",
                "native_feed_status":"UNAVAILABLE_OR_STALE",
            }
        except (M9FBinanceSourceError, KeyError, TypeError, ValueError) as fallback_exc:
            problems.append("FUTURES_TAKER:" + native_reason)
            problems.append("FUTURES_TAKER_FALLBACK:" + str(fallback_exc))

    return {
        "schema":SCHEMA, "symbol":"BTCUSDT","as_of":point.isoformat(),
        "status":"SOURCE_READY" if not problems else "WAIT_SOURCE",
        "reasons":sorted(problems),
        "source_manifest":legs,
        "btc_flow":evidence if not problems else None,
        "source_count":len(legs),
        "network_call_count":0,
        "publisher_enabled":False,
        "m3_published":False,
        **AUTHORITY,
    }


def project_btc_binance_5m_to_m3_evidence(sample: Mapping[str, Any]) -> dict[str, Any]:
    """Pure bridge into existing M3 builder; does NOT publish an M3 snapshot.

    The M3 observed_at is the last completed *spot candle close*, not the
    time at which HTTP happened or this function was called. Each other
    exchange source retains its native clock in source_manifest.
    """
    if sample.get("schema") != SCHEMA or sample.get("status") != "SOURCE_READY":
        raise M9FBinanceSourceError("M9F_BTC_VALIDATED_SOURCE_REQUIRED")
    if sample.get("symbol") != "BTCUSDT" or sample.get("decision_authority") != "NONE":
        raise M9FBinanceSourceError("M9F_BTC_AUTHORITY_OR_SYMBOL_INVALID")
    legs = sample.get("source_manifest")
    if not isinstance(legs, Mapping) or len(legs) < 4:
        raise M9FBinanceSourceError("M9F_BTC_SOURCE_MANIFEST_INCOMPLETE")
    expected = ("spot_5m", "futures_funding", "futures_taker_5m")
    if any(k not in legs for k in expected) or not ({"futures_oi_5m", "futures_oi_live"} & set(legs)):
        raise M9FBinanceSourceError("M9F_BTC_SOURCE_LEGS_INCOMPLETE")
    captured = datetime.fromisoformat(str(sample.get("as_of")).replace("Z","+00:00"))
    if captured.utcoffset() is None:
        raise M9FBinanceSourceError("M9F_BTC_CAPTURE_TIMESTAMP_INVALID")
    freshness = []
    for key,raw in legs.items():
        if not isinstance(raw, Mapping) or not raw.get("source") or not raw.get("source_record_id"):
            raise M9FBinanceSourceError("M9F_BTC_LEG_PROVENANCE_MISSING")
        try:
            observed = datetime.fromisoformat(str(raw.get("source_observed_at")).replace("Z","+00:00"))
            retrieved = datetime.fromisoformat(str(raw.get("retrieved_at")).replace("Z","+00:00"))
            if observed.utcoffset() is None or retrieved.utcoffset() is None:
                raise ValueError("timezone")
        except (ValueError,TypeError) as exc:
            raise M9FBinanceSourceError("M9F_BTC_LEG_TIMESTAMP_INVALID") from exc
        age=(captured-observed).total_seconds()
        if observed>retrieved or retrieved>captured or not 0<=age<=MAX_SOURCE_AGE_SECONDS:
            raise M9FBinanceSourceError("M9F_BTC_LEG_NOT_CAUSAL")
        freshness.append({
            "source_id":str(raw["source_record_id"]),
            "source_type":"BINANCE_PUBLIC_MARKET_DATA",
            "reference":str(raw["source"]),
            "observed_at":observed.astimezone(UTC).isoformat(),
            "retrieved_at":retrieved.astimezone(UTC).isoformat(),
            "measurement":key,
        })
    data=sample.get("btc_flow")
    if not isinstance(data,Mapping):
        raise M9FBinanceSourceError("M9F_BTC_FLOW_INCOMPLETE")
    spot=data.get("spot") or {}
    oi=data.get("open_interest") or {}
    funding=data.get("funding") or {}
    taker=data.get("futures_taker") or {}
    price=_number(spot.get("price_closed_5m"),"btc.price",positive=True)
    volume=_number(spot.get("volume_1h_quote"),"spot.volume_1h_quote",positive=True)
    spot_ratio=_number(spot.get("taker_buy_ratio_1h"),"spot.taker_ratio")
    oi_value=_number(oi.get("current_open_interest_value"),"futures.open_interest",positive=True)
    funding_rate=_number(funding.get("last_funding_rate_pct"),"futures.funding",allow_negative=True)
    taker_ratio=_number(taker.get("buy_sell_ratio"),"futures.taker_ratio")
    if not 0<=spot_ratio<=1 or not 0<taker_ratio<100:
        raise M9FBinanceSourceError("M9F_BTC_FLOW_RATIO_OUT_OF_RANGE")
    spot_time = legs["spot_5m"]["source_observed_at"]
    return {
        "observed_at":str(spot_time),
        "source":SCHEMA,
        "btc":{"price":price,"return_1h_pct":None,"return_4h_pct":None,"return_24h_pct":None},
        "spot":{"volume_1h_quote":volume,"taker_buy_ratio_1h":spot_ratio,
                "last_closed_5m_at":spot_time},
        "futures":{
            "open_interest":{"current_value":oi_value,
                             "value_kind":oi.get("value_kind","NATIVE_BINANCE_5M_QUOTE_VALUE")},
            "funding_rate_pct":funding_rate,
            "taker_buy_sell_ratio":taker_ratio,
            "taker_ratio_value_kind":taker.get("value_kind","NATIVE_BINANCE_5M_TAKER_RATIO"),
        },
        "technical":{"status":"UNAVAILABLE_NOT_IN_SOURCE_CANARY"},
        "source_manifest":freshness,
        "decision_authority":"NONE","ready_effect":"NONE","execution_effect":"NONE",
    }