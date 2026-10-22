from __future__ import annotations

from .g1b_spot_rest_sender_telemetry_v1 import observed_public_urlopen

from copy import deepcopy
from datetime import datetime, timezone
import json
import threading
import time
from typing import Any
from urllib.request import Request, urlopen

MODEL = "SPOT_V4_WEB_MARKET_MOVER_STREAM_V1"
SCHEMA_VERSION = "1.0.0"
STREAM_URL = (
    "wss://stream.binance.com:9443/stream?streams="
    "!ticker_1h@arr/!ticker_4h@arr/!ticker_1d@arr"
)
EXCHANGE_INFO_URL = "https://data-api.binance.vision/api/v3/exchangeInfo"
WINDOW_STREAMS = {
    "!ticker_1h@arr": "1h",
    "!ticker_4h@arr": "4h",
    "!ticker_1d@arr": "24h",
}
WINDOWS = ("1h", "4h", "24h")
STALE_AFTER_MS = 5_000
EXCHANGE_INFO_TTL_SECONDS = 1_800.0


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _to_float(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number else None


def _event_ms(event: dict[str, Any]) -> int | None:
    for key in ("E", "C"):
        try:
            value = int(event.get(key))
        except (TypeError, ValueError):
            continue
        if value > 0:
            return value
    return None


def _rank_state(side: str, rank: int, prior_rank: int | None, *, top_n: int = 20) -> str:
    prefix = "GAINER" if side == "GAINER" else "LOSER"
    if rank > top_n:
        return f"{prefix}_OUTSIDE_TOP_N"
    if prior_rank is None:
        return f"NEW_{prefix}"
    delta = prior_rank - rank
    if delta >= 10:
        return f"{prefix}_ACCELERATING"
    if delta <= -10:
        return f"{prefix}_DECELERATING"
    return f"{prefix}_STABLE"


class BinanceSpotMoverStream:
    """Single-process Binance Spot market stream cache for presentation only."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._started = False
        self._connected = False
        self._connection_count = 0
        self._reconnect_count = 0
        self._last_error: str | None = None
        self._last_message_at_ms: int | None = None
        self._last_event_at_ms: dict[str, int | None] = {window: None for window in WINDOWS}
        self._last_event_received_mono: dict[str, float | None] = {window: None for window in WINDOWS}
        self._rows: dict[str, dict[str, dict[str, Any]]] = {window: {} for window in WINDOWS}
        self._prior_ranks: dict[str, dict[str, dict[str, int]]] = {
            window: {"gainer": {}, "loser": {}} for window in WINDOWS
        }
        self._eligible_symbols: set[str] = set()
        self._exchange_symbols: set[str] = set()
        self._exchange_info_loaded_mono = 0.0
        self._exchange_refresh_in_flight = False
        self._exchange_info_error: str | None = None
        self._seed_captured_at: str | None = None
        self._seed_source: str | None = None
        # Read-only BTC reference is independent of mover ranking/universe.
        self._btc_last_price: dict[str, Any] | None = None

    def ensure_started(self, seed: dict[str, Any] | None = None) -> None:
        if seed:
            self.seed_from_market_movers(seed)
        with self._lock:
            if self._started:
                return
            self._started = True
            self._thread = threading.Thread(
                target=self._run,
                name="spot-v4-binance-mover-stream",
                daemon=True,
            )
            self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def seed_from_market_movers(self, movers: dict[str, Any]) -> None:
        if not isinstance(movers, dict):
            return
        captured = str(movers.get("captured_at_utc") or "")
        rank_index = movers.get("rank_index")
        if not isinstance(rank_index, dict) or not rank_index:
            return
        with self._lock:
            if captured and captured == self._seed_captured_at:
                return
            eligible = {str(symbol).upper() for symbol in rank_index if symbol}
            self._eligible_symbols = eligible
            for window in WINDOWS:
                self._rows[window] = {
                    symbol: row for symbol, row in self._rows[window].items()
                    if symbol in eligible
                }
            for symbol, source in rank_index.items():
                if not isinstance(source, dict):
                    continue
                sym = str(symbol).upper()
                for window in WINDOWS:
                    change = _to_float(source.get(f"change_{window}_pct"))
                    if change is None:
                        continue
                    self._rows[window].setdefault(sym, {
                        "symbol": sym,
                        "price": _to_float(source.get("price")),
                        "change_pct": change,
                        "quote_volume": _to_float(
                            source.get(f"quote_volume_{window}")
                            or source.get("quote_volume_24h")
                        ),
                        "event_time_ms": None,
                        "source": "PRODUCER_SEED",
                    })
            self._seed_captured_at = captured or None
            self._seed_source = str(movers.get("model") or "PRODUCER_SEED")

    def _refresh_exchange_info(self, *, force: bool = False) -> None:
        now = time.monotonic()
        with self._lock:
            if (
                not force
                and self._exchange_symbols
                and now - self._exchange_info_loaded_mono < EXCHANGE_INFO_TTL_SECONDS
            ):
                return
        req = Request(EXCHANGE_INFO_URL, headers={"User-Agent": "bottrade-spot-ui/1"})
        with observed_public_urlopen(req, timeout=10, opener=urlopen) as response:
            payload = json.load(response)
        symbols = set()
        for info in payload.get("symbols") or []:
            if not isinstance(info, dict):
                continue
            order_types = {str(value).upper() for value in info.get("orderTypes") or []}
            if (
                str(info.get("status") or "").upper() == "TRADING"
                and str(info.get("quoteAsset") or "").upper() == "USDT"
                and bool(info.get("isSpotTradingAllowed"))
                and "MARKET" in order_types
                and "LIMIT" in order_types
            ):
                symbols.add(str(info.get("symbol") or "").upper())
        with self._lock:
            self._exchange_symbols = symbols
            self._exchange_info_loaded_mono = now

    def _refresh_exchange_info_async(self) -> None:
        with self._lock:
            if self._exchange_refresh_in_flight:
                return
            self._exchange_refresh_in_flight = True

        def worker():
            try:
                self._refresh_exchange_info()
                with self._lock:
                    self._exchange_info_error = None
            except Exception as exc:
                with self._lock:
                    self._exchange_info_error = f"{type(exc).__name__}:{exc}"[:240]
            finally:
                with self._lock:
                    self._exchange_refresh_in_flight = False

        threading.Thread(
            target=worker,
            name="spot-v4-binance-exchange-info",
            daemon=True,
        ).start()

    def _symbol_allowed(self, symbol: str) -> bool:
        symbol = str(symbol or "").upper()
        with self._lock:
            seed_ok = not self._eligible_symbols or symbol in self._eligible_symbols
            exchange_ok = not self._exchange_symbols or symbol in self._exchange_symbols
        return bool(symbol and symbol.endswith("USDT") and seed_ok and exchange_ok)

    def symbol_status(self, symbol: str, *, refresh_if_empty: bool = False) -> dict[str, Any]:
        """Fail-closed Binance Spot USDT symbol validation for presentation consumers."""
        normalized = str(symbol or "").strip().upper()
        with self._lock:
            ready = bool(self._exchange_symbols)
        if refresh_if_empty and not ready:
            try:
                self._refresh_exchange_info()
                with self._lock:
                    self._exchange_info_error = None
            except Exception as exc:
                with self._lock:
                    self._exchange_info_error = f"{type(exc).__name__}:{exc}"[:240]

        with self._lock:
            ready = bool(self._exchange_symbols)
            supported = normalized in self._exchange_symbols if ready else False
            error = self._exchange_info_error
            count = len(self._exchange_symbols)

        return {
            "symbol": normalized,
            "universe_ready": ready,
            "supported": bool(supported) if ready else False,
            "fail_closed": not ready,
            "exchange_filter_count": count,
            "exchange_filter_error": error,
            "source": "BINANCE_SPOT_EXCHANGE_INFO_BACKEND_CACHE",
            "browser_binance_connections": 0,
        }

    def feed_combined_message(self, payload: dict[str, Any], *, received_mono: float | None = None) -> int:
        stream_name = str(payload.get("stream") or "")
        window = WINDOW_STREAMS.get(stream_name)
        data = payload.get("data")
        if window is None or not isinstance(data, list):
            return 0
        received_mono = time.monotonic() if received_mono is None else received_mono
        updated = 0
        max_event_ms = None
        with self._lock:
            for event in data:
                if not isinstance(event, dict):
                    continue
                symbol = str(event.get("s") or "").upper()
                # The existing 1h rolling feed already includes BTC/USDT.
                # Capture its last trade price without adding REST or WS streams.
                # BTC is excluded from the mover rank universe by design.
                if window == "1h" and symbol == "BTCUSDT":
                    ref_price = _to_float(event.get("c"))
                    ref_event = _event_ms(event)
                    if (
                        ref_price is not None and 0 < ref_price < 1_000_000_000
                        and ref_event is not None
                        and 0 <= time.time() * 1000 - ref_event <= 15_000
                        and (self._btc_last_price is None
                             or ref_event > self._btc_last_price["event_ms"])
                    ):
                        self._btc_last_price = {
                            "price": ref_price, "event_ms": ref_event,
                            "received_mono": received_mono,
                        }
                if not self._symbol_allowed(symbol):
                    continue
                change = _to_float(event.get("P"))
                price = _to_float(event.get("c"))
                if change is None or price is None:
                    continue
                event_ms = _event_ms(event)
                self._rows[window][symbol] = {
                    "symbol": symbol,
                    "price": price,
                    "change_pct": change,
                    "quote_volume": _to_float(event.get("q")),
                    "event_time_ms": event_ms,
                    "source": "BINANCE_SPOT_ROLLING_WS",
                }
                if event_ms is not None:
                    max_event_ms = event_ms if max_event_ms is None else max(max_event_ms, event_ms)
                updated += 1
            if updated:
                self._last_event_received_mono[window] = received_mono
                if max_event_ms is not None:
                    self._last_event_at_ms[window] = max_event_ms
                    self._last_message_at_ms = max_event_ms
        return updated

    def _run(self) -> None:
        backoff = 1.0
        while not self._stop.is_set():
            try:
                self._refresh_exchange_info_async()
                from websockets.sync.client import connect

                with connect(
                    STREAM_URL,
                    open_timeout=10,
                    ping_interval=20,
                    ping_timeout=20,
                    close_timeout=5,
                    max_size=4 * 1024 * 1024,
                ) as ws:
                    with self._lock:
                        self._connected = True
                        self._connection_count += 1
                        self._last_error = None
                    backoff = 1.0
                    for raw in ws:
                        if self._stop.is_set():
                            break
                        try:
                            payload = json.loads(raw)
                        except (json.JSONDecodeError, TypeError):
                            continue
                        self.feed_combined_message(payload)
            except Exception as exc:
                with self._lock:
                    self._connected = False
                    self._reconnect_count += 1
                    self._last_error = f"{type(exc).__name__}:{exc}"[:240]
                self._stop.wait(backoff)
                backoff = min(backoff * 2.0, 30.0)
            finally:
                with self._lock:
                    self._connected = False

    def _build_window(self, window: str, *, top_n: int, now_mono: float) -> dict[str, Any]:
        source_rows = list(self._rows.get(window, {}).values())
        gainers_all = sorted(
            source_rows,
            key=lambda row: (
                float(row.get("change_pct") or 0.0),
                float(row.get("quote_volume") or 0.0),
            ),
            reverse=True,
        )
        losers_all = sorted(
            source_rows,
            key=lambda row: (
                float(row.get("change_pct") or 0.0),
                -float(row.get("quote_volume") or 0.0),
            ),
        )
        current_g = {row["symbol"]: idx for idx, row in enumerate(gainers_all, 1)}
        current_l = {row["symbol"]: idx for idx, row in enumerate(losers_all, 1)}
        prior_g = self._prior_ranks[window]["gainer"]
        prior_l = self._prior_ranks[window]["loser"]

        def project(row: dict[str, Any]) -> dict[str, Any]:
            symbol = row["symbol"]
            result = {
                "symbol": symbol,
                "price": row.get("price"),
                "change_1h_pct": self._rows["1h"].get(symbol, {}).get("change_pct"),
                "change_4h_pct": self._rows["4h"].get(symbol, {}).get("change_pct"),
                "change_24h_pct": self._rows["24h"].get(symbol, {}).get("change_pct"),
                "quote_volume_1h": self._rows["1h"].get(symbol, {}).get("quote_volume"),
                "quote_volume_4h": self._rows["4h"].get(symbol, {}).get("quote_volume"),
                "quote_volume_24h": self._rows["24h"].get(symbol, {}).get("quote_volume"),
                "event_time_ms": row.get("event_time_ms"),
                "window_alignment": "PARTIAL_WINDOW_DATA",
            }
            changes = [result["change_1h_pct"], result["change_4h_pct"], result["change_24h_pct"]]
            if all(value is not None for value in changes):
                if all(float(value) > 0 for value in changes):
                    result["window_alignment"] = "UP_1H_4H_24H"
                elif all(float(value) < 0 for value in changes):
                    result["window_alignment"] = "DOWN_1H_4H_24H"
                else:
                    result["window_alignment"] = "MIXED_1H_4H_24H"
            for name in WINDOWS:
                g_rank = current_g.get(symbol) if name == window else None
                l_rank = current_l.get(symbol) if name == window else None
                p_g = prior_g.get(symbol) if name == window else None
                p_l = prior_l.get(symbol) if name == window else None
                result[f"gainer_rank_{name}"] = g_rank
                result[f"loser_rank_{name}"] = l_rank
                result[f"gainer_rank_delta_{name}"] = (
                    p_g - g_rank if p_g is not None and g_rank is not None else None
                )
                result[f"loser_rank_delta_{name}"] = (
                    p_l - l_rank if p_l is not None and l_rank is not None else None
                )
                result[f"gainer_state_{name}"] = (
                    _rank_state("GAINER", g_rank, p_g, top_n=top_n)
                    if g_rank is not None else "WINDOW_UNAVAILABLE"
                )
                result[f"loser_state_{name}"] = (
                    _rank_state("LOSER", l_rank, p_l, top_n=top_n)
                    if l_rank is not None else "WINDOW_UNAVAILABLE"
                )
            result["gainer_rank"] = result.get("gainer_rank_24h")
            result["loser_rank"] = result.get("loser_rank_24h")
            result["gainer_rank_delta"] = result.get("gainer_rank_delta_24h")
            result["loser_rank_delta"] = result.get("loser_rank_delta_24h")
            result["gainer_state"] = result.get("gainer_state_24h")
            result["loser_state"] = result.get("loser_state_24h")
            return result

        last_received = self._last_event_received_mono.get(window)
        age_ms = None if last_received is None else max(0, int((now_mono - last_received) * 1000))
        stale = age_ms is None or age_ms > STALE_AFTER_MS
        window_payload = {
            "window": window,
            "available_count": len(source_rows),
            "complete": bool(source_rows),
            "fetch_error": None,
            "event_age_ms": age_ms,
            "event_at_ms": self._last_event_at_ms.get(window),
            "stale": stale,
            "gainers": [project(row) for row in gainers_all[:top_n]],
            "losers": [project(row) for row in losers_all[:top_n]],
        }
        self._prior_ranks[window]["gainer"] = current_g
        self._prior_ranks[window]["loser"] = current_l
        return window_payload

    def fresh_btc_usdt_price(self, *, now_mono: float | None = None,
                             now_ms: float | None = None) -> dict[str, Any] | None:
        """Read-only 1h rolling-WS last price; fail closed on age/disconnect."""
        mono = time.monotonic() if now_mono is None else float(now_mono)
        wall = time.time() * 1000 if now_ms is None else float(now_ms)
        with self._lock:
            row = self._btc_last_price
            if not self._connected or not row:
                return None
            received_age_ms = (mono - row["received_mono"]) * 1000
            event_age_ms = wall - row["event_ms"]
            if (not 0 <= received_age_ms <= STALE_AFTER_MS
                    or not 0 <= event_age_ms <= 15_000):
                return None
            return {
                "btc_usdt_price": row["price"],
                "btc_price_source": "BINANCE_SPOT_ROLLING_WS",
                "btc_price_event_at_ms": row["event_ms"],
                "btc_price_age_ms": int(received_age_ms),
                "btc_price_presentation_only": True,
            }

    def snapshot(self, *, top_n: int = 20) -> dict[str, Any]:
        top_n = max(1, min(int(top_n or 20), 50))
        now_mono = time.monotonic()
        with self._lock:
            windows = {
                window: self._build_window(window, top_n=top_n, now_mono=now_mono)
                for window in WINDOWS
            }
            ages = [w["event_age_ms"] for w in windows.values() if w["event_age_ms"] is not None]
            max_age = max(ages) if ages else None
            ready = all(w["available_count"] > 0 for w in windows.values())
            stale = any(w["stale"] for w in windows.values())
            eligible_count = max((w["available_count"] for w in windows.values()), default=0)
            return {
                "model": MODEL,
                "schema_version": SCHEMA_VERSION,
                "captured_at_utc": _utc_now_iso(),
                "source": "BINANCE_SPOT_ALL_MARKET_ROLLING_WS",
                "window": "1H_4H_24H_ROLLING",
                "windows_supported": list(WINDOWS),
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "changes_admission": False,
                "changes_score": False,
                "ready_mutation": False,
                "strategy_mutation": False,
                "be_mutation": False,
                "rank_delta_semantics": "OLD_RANK_MINUS_NEW_RANK_POSITIVE_STRENGTHENED",
                "top_n": top_n,
                "eligible_count": eligible_count,
                "multi_window_complete": ready,
                "rolling_fetch_errors": {},
                "gainers": deepcopy(windows["24h"]["gainers"]),
                "losers": deepcopy(windows["24h"]["losers"]),
                "windows": windows,
                "rank_index": {},
                "freshness": {
                    "ready": ready,
                    "stale": stale,
                    "max_event_age_ms": max_age,
                    "stale_after_ms": STALE_AFTER_MS,
                    "connected": self._connected,
                    "connection_count": self._connection_count,
                    "reconnect_count": self._reconnect_count,
                    "last_error": self._last_error,
                    "stream_url_class": "BINANCE_SPOT_COMBINED_1H_4H_1D",
                    "backend_connections": 1 if self._started else 0,
                    "browser_binance_connections": 0,
                    "seed_captured_at": self._seed_captured_at,
                    "seed_source": self._seed_source,
                    "eligible_seed_count": len(self._eligible_symbols),
                    "exchange_filter_count": len(self._exchange_symbols),
                    "exchange_filter_ready": bool(self._exchange_symbols),
                    "exchange_filter_refreshing": self._exchange_refresh_in_flight,
                    "exchange_filter_error": self._exchange_info_error,
                    "bootstrap_filter": "UPSTREAM_CRYPTO_ONLY_USDT_ELIGIBLE_UNIVERSE",
                },
            }


MARKET_MOVER_STREAM = BinanceSpotMoverStream()
