from __future__ import annotations

from typing import Any, Optional

import json
import threading
import time

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .config import (
    CONFIG, EXCLUDED_BASE_ASSETS, KLINE_COLUMNS, NUMERIC_COLUMNS, VERSION, ensure_utc_timestamp,
)
from .market_guard import evaluate_live_ticker_guard

class BinancePublicClient:
    """Read-only Binance Spot market-data client with bounded retries."""

    def __init__(self, base_url: str = CONFIG["BASE_URL"]) -> None:
        self.base_url = base_url.rstrip("/")
        # Candidate BS/PAPER MUST NOT hold a direct-HTTP requests session.
        # All its public data is fetched through the checked UDS broker.
        import os
        self.session = (
            None if os.environ.get("SPOT_V4_S8_TRUSTED_CODE_ROOT", "").strip()
            else self._build_session()
        )
        self._owner_thread = threading.get_ident()
        self._thread_local = threading.local()
        self._cache_lock = threading.RLock()
        self._rate_lock = threading.Lock()
        self._next_request_at = 0.0
        self._kline_cache: dict[tuple[str, str, int], pd.DataFrame] = {}
        self._exchange_info_cache: dict[str, dict[str, Any]] = {}
        self._exchange_info_loaded_at = 0.0

    def _build_session(self) -> requests.Session:
        session = requests.Session()
        retry = Retry(
            total=CONFIG["RETRY_TOTAL"],
            connect=CONFIG["RETRY_TOTAL"],
            read=CONFIG["RETRY_TOTAL"],
            status=CONFIG["RETRY_TOTAL"],
            backoff_factor=CONFIG["RETRY_BACKOFF"],
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=frozenset({"GET"}),
            respect_retry_after_header=True,
            raise_on_status=False,
        )
        session.mount("https://", HTTPAdapter(max_retries=retry))
        session.headers.update({"User-Agent": f"coin-screener/{VERSION}"})
        return session

    def _session_for_thread(self) -> requests.Session:
        import os
        if os.environ.get("SPOT_V4_S8_TRUSTED_CODE_ROOT", "").strip():
            raise RuntimeError("S8_DIRECT_HTTP_SESSION_FORBIDDEN")
        if threading.get_ident() == self._owner_thread:
            return self.session
        session = getattr(self._thread_local, "session", None)
        if session is None:
            session = self._build_session()
            self._thread_local.session = session
        return session

    def _wait_for_request_slot(self) -> None:
        rate = float(CONFIG["REQUESTS_PER_SECOND"])
        interval = 1.0 / rate
        with self._rate_lock:
            now = time.monotonic()
            slot = max(now, self._next_request_at)
            self._next_request_at = slot + interval
        wait = slot - now
        if wait > 0:
            time.sleep(wait)

    def _get_json(self, path: str, params: Optional[dict[str, Any]] = None) -> Any:
        self._wait_for_request_slot()
        # S8 candidate opt-in MUST use the public-only Unix broker.
        # Missing/untrusted broker is fatal: never fallback to public HTTP or
        # any exchange endpoint with direct network capability.
        import os
        if os.environ.get("SPOT_V4_S8_TRUSTED_CODE_ROOT", "").strip():
            from .spot_v4.s8_public_market_uds_client_v1 import get_public_market_json
            return get_public_market_json(path, params)
        url = f"{self.base_url}{path}"
        response = self._session_for_thread().get(
            url,
            params=params,
            timeout=CONFIG["TIMEOUT"],
        )
        # Optional, disabled-by-default G1B metadata from an EXISTING final
        # direct-HTTP response. Never makes another Binance request, never
        # reserves quota, and never runs for the S8 UDS broker return branch.
        if os.environ.get("SPOT_V4_P2A_G1B_FINAL_RESPONSE_TELEMETRY") == "1":
            try:
                from .spot_v4.p2a_g1b_spot_response_telemetry_v1 import observe_final_response
                observe_final_response(
                    path=path, status=response.status_code, headers=response.headers,
                )
            except Exception:
                pass  # Metadata cannot change legacy market-data semantics.
        if response.status_code in (418, 429):
            retry_after = response.headers.get("Retry-After", "unknown")
            raise RuntimeError(f"Binance rate limit HTTP {response.status_code}; Retry-After={retry_after}")
        response.raise_for_status()
        return response.json()

    @staticmethod
    def _spot_symbol_is_active(
        info: dict[str, Any],
        quote: str,
    ) -> bool:
        order_types = {str(item).upper() for item in info.get("orderTypes", [])}
        return (
            str(info.get("status", "")).upper() == "TRADING"
            and str(info.get("quoteAsset", "")).upper() == str(quote).upper()
            and bool(info.get("isSpotTradingAllowed", False))
            and "MARKET" in order_types
            and "LIMIT" in order_types
        )

    def get_spot_exchange_info(
        self,
        *,
        force: bool = False,
    ) -> dict[str, dict[str, Any]]:
        ttl = float(CONFIG.get("LIVE_EXCHANGE_INFO_CACHE_SECONDS", 300.0))
        now = time.monotonic()
        with self._cache_lock:
            if (
                not force
                and self._exchange_info_cache
                and now - self._exchange_info_loaded_at <= ttl
            ):
                return {
                    symbol: dict(info)
                    for symbol, info in self._exchange_info_cache.items()
                }

        raw = self._get_json("/api/v3/exchangeInfo")
        if not isinstance(raw, dict) or not isinstance(raw.get("symbols"), list):
            raise RuntimeError("Binance exchangeInfo response tidak valid")
        mapping = {
            str(info.get("symbol", "")): dict(info)
            for info in raw["symbols"]
            if isinstance(info, dict) and str(info.get("symbol", ""))
        }
        with self._cache_lock:
            self._exchange_info_cache = mapping
            self._exchange_info_loaded_at = now
        return {symbol: dict(info) for symbol, info in mapping.items()}

    @staticmethod
    def _annotate_ticker_with_market_info(
        ticker: dict[str, Any],
        info: dict[str, Any],
    ) -> dict[str, Any]:
        annotated = dict(ticker)
        order_types = [str(item).upper() for item in info.get("orderTypes", [])]
        annotated.update({
            "_market_guard_required": True,
            "exchange_status": str(info.get("status", "UNKNOWN")).upper(),
            "is_spot_trading_allowed": bool(info.get("isSpotTradingAllowed", False)),
            "quote_asset": str(info.get("quoteAsset", "")).upper(),
            "base_asset": str(info.get("baseAsset", "")).upper(),
            "order_types": order_types,
            "market_universe_eligible": BinancePublicClient._spot_symbol_is_active(
                info,
                str(info.get("quoteAsset", "")),
            ),
        })
        return annotated

    def get_all_tickers(self, quote: str = "USDT") -> list[dict[str, Any]]:
        exchange_info = self.get_spot_exchange_info()
        raw = self._get_json("/api/v3/ticker/24hr")
        if not isinstance(raw, list):
            raise RuntimeError("Binance ticker/24hr response tidak valid")
        result: list[dict[str, Any]] = []
        for item in raw:
            if not isinstance(item, dict):
                continue
            symbol = str(item.get("symbol", ""))
            info = exchange_info.get(symbol)
            if not isinstance(info, dict):
                continue
            if not self._spot_symbol_is_active(info, quote):
                continue
            base = str(info.get("baseAsset", "")).upper()
            if base in EXCLUDED_BASE_ASSETS:
                continue
            annotated = self._annotate_ticker_with_market_info(item, info)
            guard = evaluate_live_ticker_guard(
                annotated,
                validated_at=pd.Timestamp.now(tz="UTC"),
                quote_asset=quote,
            )
            if not guard.get("passed", False):
                continue
            annotated["market_guard"] = guard
            result.append(annotated)
        return result

    def get_rolling_tickers(
        self,
        symbols: list[str],
        window_size: str,
        *,
        batch_size: int = 100,
        known_symbols: set[str] | None = None,
    ) -> dict[str, dict[str, Any]]:
        """Fetch public rolling-window ticker statistics in bounded symbol batches.

        Binance Spot GET /api/v3/ticker requires symbol(s), accepts at most
        100 symbols per request, and computes the requested rolling window
        on demand. This helper is market-data only and does not alter the
        canonical Spot universe.

        Binance answers HTTP 400 for a whole batch when it holds one unknown
        symbol, so an optional `known_symbols` set (usually the exchangeInfo
        keys already cached by get_all_tickers) drops unknown names before the
        request. Non-ASCII tickers stay: they are real Spot markets and the
        endpoint accepts them as raw UTF-8.
        """
        normalized = []
        seen: set[str] = set()
        for raw in symbols:
            symbol = str(raw or "").strip().upper()
            if not symbol or symbol in seen:
                continue
            if known_symbols is not None and symbol not in known_symbols:
                continue
            seen.add(symbol)
            normalized.append(symbol)
        if not normalized:
            return {}
        if batch_size <= 0 or batch_size > 100:
            raise ValueError("batch_size harus 1..100")
        allowed = {"1m", "1h", "4h", "1d"}
        if window_size not in allowed:
            raise ValueError(
                f"rolling window tidak didukung untuk mover telemetry: {window_size}"
            )

        result: dict[str, dict[str, Any]] = {}
        for start in range(0, len(normalized), batch_size):
            batch = normalized[start:start + batch_size]
            raw = self._get_json(
                "/api/v3/ticker",
                params={
                    "symbols": json.dumps(batch, separators=(",", ":"), ensure_ascii=False),
                    "windowSize": window_size,
                    "type": "FULL",
                },
            )
            if not isinstance(raw, list):
                raise RuntimeError(
                    f"Binance rolling ticker response tidak valid: {window_size}"
                )
            for item in raw:
                if not isinstance(item, dict):
                    continue
                symbol = str(item.get("symbol", "")).upper()
                if symbol in seen:
                    result[symbol] = dict(item)
        return result


    def get_ticker(self, symbol: str) -> dict[str, Any]:
        """Fetch a fresh Spot 24h ticker and current exchange status."""
        exchange_info = self.get_spot_exchange_info()
        info = exchange_info.get(symbol)
        if not isinstance(info, dict):
            raise RuntimeError(f"Exchange symbol {symbol} tidak ditemukan")
        raw = self._get_json(
            "/api/v3/ticker/24hr",
            params={"symbol": symbol},
        )
        if not isinstance(raw, dict):
            raise RuntimeError(
                f"Ticker response tidak valid untuk {symbol}"
            )
        if str(raw.get("symbol", "")) != symbol:
            raise RuntimeError(
                f"Ticker symbol mismatch: expected={symbol} "
                f"actual={raw.get('symbol')}"
            )
        return self._annotate_ticker_with_market_info(raw, info)

    def get_klines(
        self,
        symbol: str,
        interval: str,
        limit: int,
        as_of: Optional[pd.Timestamp] = None,
    ) -> pd.DataFrame:
        evaluation_time = ensure_utc_timestamp(as_of or pd.Timestamp.now(tz="UTC"))
        cache_key = (symbol, interval, int(evaluation_time.timestamp() * 1000))
        with self._cache_lock:
            cached = self._kline_cache.get(cache_key)
            if cached is not None and len(cached) >= limit:
                return cached.tail(limit).reset_index(drop=True).copy()

        request_limit = min(max(limit + 2, 10), 1000)
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": request_limit,
            "endTime": int(evaluation_time.timestamp() * 1000),
        }
        raw = self._get_json("/api/v3/klines", params=params)
        frame = klines_to_frame(raw, evaluation_time, limit)
        with self._cache_lock:
            current_cached = self._kline_cache.get(cache_key)
            if current_cached is None or len(frame) >= len(current_cached):
                self._kline_cache[cache_key] = frame.copy()
        return frame

    def get_klines_between(
        self,
        symbol: str,
        interval: str,
        start: pd.Timestamp,
        end: pd.Timestamp,
        limit: int = 1000,
    ) -> pd.DataFrame:
        start_time = ensure_utc_timestamp(start)
        end_time = ensure_utc_timestamp(end)
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": min(max(limit, 1), 1000),
            "startTime": int(start_time.timestamp() * 1000),
            "endTime": int(end_time.timestamp() * 1000),
        }
        raw = self._get_json("/api/v3/klines", params=params)
        frame = klines_to_frame(raw, end_time, limit)
        return frame[frame["open_time"] >= start_time].reset_index(drop=True)



    def get_klines_between_paginated(
        self,
        symbol: str,
        interval: str,
        start: pd.Timestamp,
        end: pd.Timestamp,
        max_rows: int = 20_000,
    ) -> pd.DataFrame:
        """Fetch complete historical interval in bounded pages of 1000 klines."""
        start_time = ensure_utc_timestamp(start)
        end_time = ensure_utc_timestamp(end)
        interval_ms = {
            "1m": 60_000,
            "3m": 3 * 60_000,
            "5m": 5 * 60_000,
            "15m": 15 * 60_000,
            "1h": 60 * 60_000,
        }.get(interval)
        if interval_ms is None:
            raise ValueError(f"Interval pagination tidak didukung: {interval}")

        cursor_ms = int(start_time.timestamp() * 1000)
        end_ms = int(end_time.timestamp() * 1000)
        pages: list[pd.DataFrame] = []

        while cursor_ms <= end_ms and sum(len(page) for page in pages) < max_rows:
            raw = self._get_json(
                "/api/v3/klines",
                params={
                    "symbol": symbol,
                    "interval": interval,
                    "limit": 1000,
                    "startTime": cursor_ms,
                    "endTime": end_ms,
                },
            )
            if not raw:
                break
            page = klines_to_frame(raw, end_time, 1000)
            page = page[page["open_time"] >= pd.to_datetime(cursor_ms, unit="ms", utc=True)]
            if page.empty:
                break
            pages.append(page)
            last_open_ms = int(page["open_time"].iloc[-1].timestamp() * 1000)
            next_cursor_ms = last_open_ms + interval_ms
            if next_cursor_ms <= cursor_ms:
                break
            cursor_ms = next_cursor_ms

        if not pages:
            return pd.DataFrame(columns=KLINE_COLUMNS)
        result = pd.concat(pages, ignore_index=True)
        result = result.drop_duplicates(subset=["open_time"]).sort_values("open_time")
        result = result[result["open_time"] >= start_time]
        return result.head(max_rows).reset_index(drop=True)



    def get_aggregate_trades_between_paginated(
        self,
        symbol: str,
        start: pd.Timestamp,
        end: pd.Timestamp,
        max_rows: int = 100_000,
    ) -> pd.DataFrame:
        """Fetch ordered Spot aggregate trades for a bounded event window.

        The first request is time-bounded. Additional pages continue by
        aggregate-trade id and are clipped back to the requested UTC window.
        This is used only to disambiguate an event candle, not for full-history
        scanning.
        """
        start_time = ensure_utc_timestamp(start)
        end_time = ensure_utc_timestamp(end)
        if end_time < start_time:
            raise ValueError("end harus >= start")

        start_ms = int(start_time.timestamp() * 1000)
        end_ms = int(end_time.timestamp() * 1000)
        rows: list[dict[str, Any]] = []
        next_id: Optional[int] = None
        seen_ids: set[int] = set()

        while len(rows) < max_rows:
            if next_id is None:
                params: dict[str, Any] = {
                    "symbol": symbol,
                    "startTime": start_ms,
                    "endTime": end_ms,
                    "limit": 1000,
                }
            else:
                params = {
                    "symbol": symbol,
                    "fromId": next_id,
                    "limit": 1000,
                }

            raw = self._get_json("/api/v3/aggTrades", params=params)
            if not raw:
                break

            reached_end = False
            for item in raw:
                agg_id = int(item["a"])
                timestamp_ms = int(item["T"])
                if timestamp_ms > end_ms:
                    reached_end = True
                    break
                if timestamp_ms < start_ms or agg_id in seen_ids:
                    continue
                seen_ids.add(agg_id)
                rows.append({
                    "agg_id": agg_id,
                    "price": float(item["p"]),
                    "quantity": float(item["q"]),
                    "time": pd.to_datetime(timestamp_ms, unit="ms", utc=True),
                    "is_buyer_maker": bool(item.get("m", False)),
                })
                if len(rows) >= max_rows:
                    break

            last_id = int(raw[-1]["a"])
            candidate_next_id = last_id + 1
            if reached_end or len(raw) < 1000 or candidate_next_id == next_id:
                break
            next_id = candidate_next_id

        if not rows:
            return pd.DataFrame(columns=[
                "agg_id", "price", "quantity", "time", "is_buyer_maker",
            ])
        return (
            pd.DataFrame(rows)
            .drop_duplicates(subset=["agg_id"])
            .sort_values(["time", "agg_id"])
            .reset_index(drop=True)
        )

def klines_to_frame(raw: list[list[Any]], as_of: pd.Timestamp, limit: int) -> pd.DataFrame:
    """Normalize Binance klines and remove every candle not closed by as_of."""
    if not raw:
        return pd.DataFrame(columns=KLINE_COLUMNS)
    df = pd.DataFrame(raw, columns=KLINE_COLUMNS)
    for column in NUMERIC_COLUMNS:
        df[column] = pd.to_numeric(df[column], errors="coerce")
    df["trades"] = pd.to_numeric(df["trades"], errors="coerce").fillna(0).astype("int64")
    df["open_time"] = pd.to_datetime(df["open_time"], unit="ms", utc=True)
    df["close_time"] = pd.to_datetime(df["close_time"], unit="ms", utc=True)
    df = df.dropna(subset=["open", "high", "low", "close", "volume", "quote_volume"])
    df = df[df["close_time"] <= ensure_utc_timestamp(as_of)]
    df = df.sort_values("open_time").tail(limit).reset_index(drop=True)
    return df


def ticker_from_history(client: BinancePublicClient, symbol: str, as_of: pd.Timestamp) -> dict[str, Any]:
    """Build a deterministic 24h ticker proxy for one historical symbol."""
    frame = client.get_klines(symbol, "1h", 30, as_of)
    if len(frame) < 25:
        raise RuntimeError(f"Data 1h historis {symbol} kurang dari 25 candle tertutup")
    window = frame.tail(25)
    first = float(window["close"].iloc[0])
    last = float(window["close"].iloc[-1])
    return {
        "symbol": symbol,
        "lastPrice": str(last),
        "priceChangePercent": str((last / first - 1.0) * 100.0 if first else 0.0),
        "quoteVolume": str(float(window["quote_volume"].iloc[1:].sum())),
        "volume": str(float(window["volume"].iloc[1:].sum())),
        "count": str(int(window["trades"].iloc[1:].sum())),
        "highPrice": str(float(window["high"].iloc[1:].max())),
        "lowPrice": str(float(window["low"].iloc[1:].min())),
        "ticker_provenance": "DERIVED_FROM_CLOSED_1H_24H",
        "historical_spread_evidence": "UNAVAILABLE",
    }
