from __future__ import annotations

from bisect import bisect_left
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor, as_completed
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from html.parser import HTMLParser
import html
import json
import re
from pathlib import Path
from typing import Any, Callable, Mapping
from urllib.request import Request, urlopen

MODEL = "SPOT_V4_EXTERNAL_INTELLIGENCE_SHADOW_V1"
SCHEMA_VERSION = "1.1.0"
MODE = "RESEARCH_SHADOW"
USER_AGENT = "bottrade-spot-external-intelligence-shadow/1.0"
EVENT_RETENTION_HOURS = 72
MAX_EVENTS = 2500
CORRELATION_WINDOW_SECONDS = 6 * 3600
DEFAULT_TIMEOUT_SECONDS = 15
DEFAULT_FETCH_ATTEMPTS = 2

SOURCE_DEFS = (
    {
        "key": "WHALE_SNIPER_20",
        "name": "WhaleSniper20",
        "channel": "WhaleSniper20",
        "url": "https://t.me/s/WhaleSniper20",
        "family": "WHALE_FLOW",
        "bs_relevance": "HIGH",
        "bf_relevance": "MEDIUM",
    },
    {
        "key": "WHALEBOT_PUMPS",
        "name": "WhaleBot Pumps",
        "channel": "whalebotpumps",
        "url": "https://t.me/s/whalebotpumps",
        "family": "MOVER_DERIVATIVES",
        "bs_relevance": "HIGH",
        "bf_relevance": "HIGH",
    },
    {
        "key": "WHALEBOT_REKTD",
        "name": "WhaleBot Rektd",
        "channel": "WhaleBotRektd",
        "url": "https://t.me/s/WhaleBotRektd",
        "family": "LIQUIDATION",
        "bs_relevance": "MEDIUM",
        "bf_relevance": "HIGH",
    },
    {
        "key": "COINTRENDZ_PUMP",
        "name": "CoinTrendz Pump Detector",
        "channel": "cointrendz_pumpdetector",
        "url": "https://t.me/s/cointrendz_pumpdetector",
        "family": "MOVER",
        "bs_relevance": "HIGH",
        "bf_relevance": "HIGH",
    },
    {
        "key": "COINTRENDZ_WHALE",
        "name": "CoinTrendz Whale Hunter",
        "channel": "cointrendz_whalehunter",
        "url": "https://t.me/s/cointrendz_whalehunter",
        "family": "WHALE_FLOW",
        "bs_relevance": "HIGH",
        "bf_relevance": "MEDIUM",
    },
    {
        "key": "COINTRENDZ_MARGIN",
        "name": "CoinTrendz Margin Sniper",
        "channel": "cointrendz_marginsniper",
        "url": "https://t.me/s/cointrendz_marginsniper",
        "family": "LIQUIDATION",
        "bs_relevance": "MEDIUM",
        "bf_relevance": "HIGH",
    },
    {
        "key": "COINTRENDZ_WALL",
        "name": "CoinTrendz Wall Monitor",
        "channel": "cointrendz_wallmonitor",
        "url": "https://t.me/s/cointrendz_wallmonitor",
        "family": "ORDERBOOK_WALL",
        "bs_relevance": "HIGH",
        "bf_relevance": "HIGH",
    },
    {
        "key": "COINSONAR_V2",
        "name": "CoinSonar V2",
        "channel": "CoinSonarV2",
        "url": "https://t.me/s/CoinSonarV2",
        "family": "MICRO_ACCELERATION",
        "bs_relevance": "HIGH",
        "bf_relevance": "MEDIUM",
    },
    {
        "key": "NERDBOT",
        "name": "NerdAI / NerdBot",
        "channel": "nerdbot_channel",
        "url": "https://t.me/s/nerdbot_channel",
        "family": "SMART_MONEY_ONCHAIN",
        "bs_relevance": "HIGH",
        "bf_relevance": "LOW",
    },
)

_SYMBOL_RE = (
    re.compile(r"#([A-Z0-9]{2,20})\b"),
    re.compile(r"\b([A-Z0-9]{2,20})/USDT\b"),
    re.compile(r"\b([A-Z0-9]{2,20})-USDT\b"),
    re.compile(r"\b([A-Z][A-Z0-9]{1,19})(?:USDT|USDC|BUSD)\b"),
    re.compile(r"\$([A-Z][A-Z0-9]{1,19})\b"),
)
_MAG_RE = re.compile(r"^\$?([0-9][0-9,]*(?:\.[0-9]+)?)\s*([KMBT])?$", re.I)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime | None) -> str | None:
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z") if dt else None


def _parse_dt(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _number(text: str | None) -> float | None:
    if text is None:
        return None
    match = _MAG_RE.match(str(text).strip())
    if not match:
        return None
    value = float(match.group(1).replace(",", ""))
    suffix = (match.group(2) or "").upper()
    return value * {"": 1.0, "K": 1e3, "M": 1e6, "B": 1e9, "T": 1e12}.get(suffix, 1.0)


class TelegramPageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.messages: list[dict[str, Any]] = []
        self._message: dict[str, Any] | None = None
        self._text_depth: int | None = None
        self._text: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        attrs_d = dict(attrs)
        classes = set(str(attrs_d.get("class") or "").split())
        if tag == "div" and "js-widget_message" in classes:
            post = attrs_d.get("data-post")
            if post:
                self._message = {"post": post, "text": "", "observed_at": None}
        if self._message is not None and tag == "div" and "tgme_widget_message_text" in classes:
            self._text_depth = 0
            self._text = []
            return
        if self._text_depth is not None:
            self._text_depth += 1
            if tag == "br":
                self._text.append("\n")
        if self._message is not None and tag == "time":
            observed_at = attrs_d.get("datetime")
            if observed_at:
                self._message["observed_at"] = observed_at

    def handle_endtag(self, tag: str) -> None:
        if self._text_depth is not None:
            if tag == "div" and self._text_depth == 0:
                if self._message is not None:
                    self._message["text"] = html.unescape("".join(self._text)).strip()
                self._text_depth = None
                self._text = []
                return
            if self._text_depth > 0:
                self._text_depth -= 1
        if tag == "div" and self._message is not None and self._text_depth is None:
            if self._message.get("text") and self._message.get("post"):
                if not any(row.get("post") == self._message.get("post") for row in self.messages[-2:]):
                    self.messages.append(self._message)
                    self._message = None

    def handle_data(self, data: str) -> None:
        if self._text_depth is not None:
            self._text.append(data)


def parse_telegram_page(payload: str) -> list[dict[str, Any]]:
    parser = TelegramPageParser()
    parser.feed(payload)
    by_post: dict[str, dict[str, Any]] = {}
    for row in parser.messages:
        post = str(row.get("post") or "")
        if not post or not row.get("text"):
            continue
        if not row.get("observed_at"):
            marker = f'data-post="{post}"'
            start = payload.find(marker)
            if start >= 0:
                nxt = payload.find('data-post="', start + len(marker))
                block = payload[start : nxt if nxt >= 0 else len(payload)]
                match = re.search(r'<time\s+datetime="([^"]+)"', block, re.I)
                if match:
                    row["observed_at"] = html.unescape(match.group(1))
        by_post[post] = row
    return list(by_post.values())


def _extract_symbol(text: str, source_key: str | None = None) -> str | None:
    upper = text.upper()
    if source_key == "NERDBOT":
        for match in re.finditer(r"\$([A-Z][A-Z0-9]{1,15})\b", upper):
            symbol = match.group(1)
            if symbol not in {"USDT", "USD", "THE", "AI", "ATH", "ROI"}:
                return f"{symbol}USDT"
        return None
    for regex in _SYMBOL_RE:
        match = regex.search(upper)
        if match:
            symbol = match.group(1).replace("1000000", "1000000")
            for quote in ("USDT", "USDC", "BUSD"):
                if symbol.endswith(quote) and len(symbol) > len(quote):
                    symbol = symbol[: -len(quote)]
                    break
            if symbol not in {"USDT", "USD", "THE", "AI", "ATH", "ROI"}:
                return f"{symbol}USDT"
    return None


def _extract_exchange(text: str) -> str | None:
    patterns = (
        r"\[([A-Za-z0-9 -]+)\]",
        r"\bon ([A-Za-z0-9 -]+?)(?:!| Futures|$)",
        r"^📈([A-Za-z0-9 -]+) Liquidated",
        r"^📉([A-Za-z0-9 -]+) Liquidated",
    )
    for pattern in patterns:
        match = re.search(pattern, text, re.M)
        if match:
            return match.group(1).strip().upper().replace("BINANCE-FUTURES", "BINANCE FUTURES")
    return None


def _match_float(pattern: str, text: str, flags: int = 0) -> float | None:
    match = re.search(pattern, text, flags)
    if not match:
        return None
    try:
        return float(match.group(1).replace(",", ""))
    except ValueError:
        return None


def _match_mag(pattern: str, text: str, flags: int = 0) -> float | None:
    match = re.search(pattern, text, flags)
    return _number(match.group(1)) if match else None


def _event_type(source_key: str, text: str) -> tuple[str | None, str | None]:
    low = text.lower()
    if source_key == "COINSONAR_V2":
        move = _match_float(r"(?:sec|min)\s+change:\s*([+-]?[0-9.,]+)%", text, re.I)
        if move is None:
            move = _match_float(r"change:\s*([+-]?[0-9.,]+)%", text, re.I)
        direction = "UP" if move is not None and move > 0 else "DOWN" if move is not None and move < 0 else "MIXED"
        return "MICRO_ACCELERATION", direction
    if source_key == "NERDBOT":
        if "smart money" in low or "accumulat" in low or "withdrew from binance" in low or "dca" in low:
            return "SMART_MONEY_ONCHAIN", "MIXED"
        return None, None
    if "unusual buying activity" in low or "big whales buy activity" in low:
        return "WHALE_BUY_ACTIVITY", "UP"
    if "unusual selling activity" in low or "big whales sell activity" in low:
        return "WHALE_SELL_ACTIVITY", "DOWN"
    if "liquidated short" in low or "short liquidation" in low:
        return "SHORT_LIQUIDATION", "UP"
    if "liquidated long" in low or "long liquidation" in low:
        return "LONG_LIQUIDATION", "DOWN"
    if "is pumping" in low or "pump activity" in low or re.search(r"\balert!.*pumping", low):
        return "PUMP", "UP"
    if "is dumping" in low or "dump activity" in low:
        return "DUMP", "DOWN"
    if "buy wall" in low:
        return "BUY_WALL", "UP"
    if "sell wall" in low:
        return "SELL_WALL", "DOWN"
    return None, None


def _parse_metrics(text: str, event_type: str) -> dict[str, Any]:
    price = None
    move_pct = None
    price_range = re.search(r"Price:\s*\$?([0-9.,]+)\s*➜\s*\$?([0-9.,]+)\s*\(([+-]?[0-9.,]+)%\)", text, re.I)
    if price_range:
        price = float(price_range.group(2).replace(",", ""))
        move_pct = float(price_range.group(3).replace(",", ""))
    if price is None:
        price = _match_float(r"(?:💸)?Price:\s*\$?([0-9][0-9,]*(?:\.[0-9]+)?)", text, re.I)
    if price is None:
        price = _match_float(r"@\s*\$?([0-9][0-9,]*(?:\.[0-9]+)?)", text)
    if move_pct is None:
        move_pct = _match_float(r"(?:💸)?Price:[^\n]*\(([+-]?[0-9.,]+)%\)", text, re.I)
    if move_pct is None:
        move_pct = _match_float(r"\bP:[^\n]*\(([+-]?[0-9.,]+)%\)", text, re.I)

    notional = None
    if event_type in {"WHALE_BUY_ACTIVITY", "WHALE_SELL_ACTIVITY"}:
        notional = _match_mag(r"Order Size:\s*\$?([0-9.,]+\s*[KMBT]?)\s*USDT", text, re.I)
        if notional is None:
            notional = _match_mag(r"\b([0-9.,]+\s*[KMBT]?)\s*USDT\s+in\s+", text, re.I)
    if event_type in {"LONG_LIQUIDATION", "SHORT_LIQUIDATION"}:
        notional = _match_mag(r"(?:Buy|Sell)\s+\$([0-9.,]+\s*[KMBT]?)", text, re.I)

    volume24h = _match_mag(r"24h Vol:\s*\$?([0-9.,]+\s*[KMBT]?)\s*USDT", text, re.I)
    if volume24h is None:
        volume24h = _match_mag(r"24H Vol:\s*\$?([0-9.,]+\s*[KMBT]?)\s*USDT", text, re.I)
    volume_change_pct = _match_float(r"(?:📊)?Volume:[^\n]*\(([+-]?[0-9.,]+)%\)", text, re.I)
    if volume_change_pct is None:
        volume_change_pct = _match_float(r"Last Vol:[^\n]*\(([+-]?[0-9.,]+)%\)", text, re.I)
    oi_change_pct = _match_float(r"OI:[^\n]*\(([+-]?[0-9.,]+)%\)", text, re.I)
    funding_pct = _match_float(r"Funding:\s*([+-]?[0-9.,]+)%", text, re.I)
    change24h_pct = _match_float(r"24h%:\s*([+-]?[0-9.,]+)%", text, re.I)
    if change24h_pct is None:
        change24h_pct = _match_float(r"Price:[^\n]*\(([+-]?[0-9.,]+)%\s+in\s+24h\)", text, re.I)
    bid_depth = _match_mag(r"^Bids:\s*\$?([0-9.,]+\s*[KMBT]?)\s*USDT", text, re.I | re.M)
    ask_depth = _match_mag(r"^Asks:\s*\$?([0-9.,]+\s*[KMBT]?)\s*USDT", text, re.I | re.M)

    micro_change_pct = _match_float(
        r"(?:\d+\s+)?(?:sec|min)\s+change:\s*([+-]?[0-9.,]+)%",
        text,
        re.I,
    )
    micro_volume_usdt = _match_mag(
        r"^([0-9.,]+\s*[KMBT]?)\s*USDT\s+traded\s+in\s+(?:\d+\s+)?(?:sec|min)",
        text,
        re.I | re.M,
    )
    window_match = re.search(
        r"(\d+)\s*(sec|min)\s+change:",
        text,
        re.I,
    )
    micro_window_seconds = None
    if window_match:
        amount = int(window_match.group(1))
        micro_window_seconds = amount if window_match.group(2).lower() == "sec" else amount * 60

    side_match = re.search(
        r"(?:^|\n)[^\n]*?(Buys|Sells):\s*([0-9.,]+\s*[KMBT]?)\s*USDT\s*\[([0-9.,]+)%\]",
        text,
        re.I,
    )
    dominant_side = None
    dominant_pct = None
    buy_volume_usdt = None
    sell_volume_usdt = None
    if side_match:
        dominant_side = side_match.group(1).upper()
        dominant_pct = float(side_match.group(3).replace(",", ""))
        side_value = _number(side_match.group(2))
        if dominant_side == "BUYS":
            buy_volume_usdt = side_value
        else:
            sell_volume_usdt = side_value

    alerts_this_hour = _match_float(r"Alerts\s+in\s+this\s+hour:\s*([0-9]+)", text, re.I)
    if event_type == "MICRO_ACCELERATION" and micro_change_pct is not None:
        move_pct = micro_change_pct

    return {
        "price": price,
        "move_pct": move_pct,
        "notional_usdt": notional,
        "volume24h_usdt": volume24h,
        "volume_change_pct": volume_change_pct,
        "oi_change_pct": oi_change_pct,
        "funding_pct": funding_pct,
        "change24h_pct": change24h_pct,
        "bid_depth_usdt": bid_depth,
        "ask_depth_usdt": ask_depth,
        "micro_window_seconds": micro_window_seconds,
        "micro_price_change_pct": micro_change_pct,
        "micro_volume_usdt": micro_volume_usdt,
        "buy_volume_usdt": buy_volume_usdt,
        "sell_volume_usdt": sell_volume_usdt,
        "dominant_side": dominant_side,
        "dominant_pct": dominant_pct,
        "alerts_this_hour": int(alerts_this_hour) if alerts_this_hour is not None else None,
    }


def _stable_event_id(source_key: str, post: str, observed_at: datetime, text: str) -> str:
    identity = f"{source_key}|{post}" if post else f"{source_key}|{observed_at.isoformat()}|{text}"
    return sha256(identity.encode()).hexdigest()[:24]


def _stable_event_id_from_row(row: Mapping[str, Any]) -> str:
    source_key = str(row.get("source_key") or "")
    message_url = str(row.get("message_url") or "")
    post = ""
    if message_url.startswith("https://t.me/"):
        candidate = message_url.removeprefix("https://t.me/").strip("/")
        if re.fullmatch(r"[^/]+/\d+", candidate):
            post = candidate
    observed_at = _parse_dt(row.get("observed_at")) or datetime.min.replace(tzinfo=timezone.utc)
    return _stable_event_id(source_key, post, observed_at, str(row.get("raw_text") or ""))


def normalize_message(source: Mapping[str, Any], message: Mapping[str, Any], fetched_at: datetime) -> dict[str, Any] | None:
    text = str(message.get("text") or "").strip()
    event_type, direction = _event_type(str(source.get("key")), text)
    if not event_type:
        return None
    symbol = _extract_symbol(text, str(source.get("key") or ""))
    if not symbol:
        return None
    published_at = _parse_dt(message.get("observed_at"))
    observed_at = published_at or fetched_at
    post = str(message.get("post") or "")
    event_id = _stable_event_id(str(source["key"]), post, observed_at, text)
    exchange = _extract_exchange(text)
    market_type = "UNKNOWN"
    if str(source.get("key") or "") == "COINSONAR_V2":
        exchange = "BINANCE"
        market_type = "SPOT"
    elif event_type in {"LONG_LIQUIDATION", "SHORT_LIQUIDATION"}:
        market_type = "FUTURES"
    elif "FUTURES" in str(exchange or "") or "futures" in text.lower():
        market_type = "FUTURES"
    elif event_type == "SMART_MONEY_ONCHAIN":
        market_type = "ONCHAIN"
    elif "/USDT" in text or "USDT Market" in text:
        market_type = "SPOT"

    metrics = _parse_metrics(text, event_type)
    return {
        "event_id": event_id,
        "source_key": source["key"],
        "source_name": source["name"],
        "source_family": source["family"],
        "source_channel": source["channel"],
        "source_url": source["url"],
        "message_url": f"https://t.me/{post}" if post else source["url"],
        "observed_at": _iso(observed_at),
        "observed_at_source": "TELEGRAM_PUBLISHED_AT" if published_at is not None else "FETCHED_AT_FALLBACK",
        "fetched_at": _iso(fetched_at),
        "symbol": symbol,
        "event_type": event_type,
        "direction": direction,
        "exchange": exchange,
        "market_type": market_type,
        "bs_relevance": source["bs_relevance"],
        "bf_relevance": source["bf_relevance"],
        **metrics,
        "raw_text": text,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }


def default_fetch(url: str, timeout: int = DEFAULT_TIMEOUT_SECONDS) -> str:
    request = Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml",
            "Cache-Control": "no-cache",
        },
    )
    with urlopen(request, timeout=timeout) as response:
        return response.read(750_000).decode("utf-8", "replace")


def _load_json(path: Path) -> Mapping[str, Any]:
    if not path.is_file():
        return {}
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, Mapping) else {}


def _load_jsonl_tail(path: Path, maxlen: int = 12000) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: deque[dict[str, Any]] = deque(maxlen=maxlen)
    try:
        with path.open("r", encoding="utf-8", errors="replace") as handle:
            for line in handle:
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(row, dict):
                    rows.append(row)
    except OSError:
        return []
    return list(rows)


def _internal_event_index(research_root: Path) -> dict[str, list[tuple[datetime, str, str | None]]]:
    out: dict[str, list[tuple[datetime, str, str | None]]] = defaultdict(list)
    sources = (
        (
            research_root / "spot_v4_unified_attention_sonar_v1" / "events.jsonl",
            "SONAR",
            "sonar_state",
        ),
        (
            research_root / "spot_v4_fast_strength_ingress_v1" / "events.jsonl",
            "FAST_STRENGTH",
            "event",
        ),
    )
    for path, family, state_key in sources:
        for row in _load_jsonl_tail(path):
            symbol = str(row.get("symbol") or "").upper()
            at = _parse_dt(row.get("observed_at") or row.get("evaluated_at"))
            if not symbol or at is None:
                continue
            out[symbol].append((at, family, str(row.get(state_key) or "") or None))
    for symbol in out:
        out[symbol].sort(key=lambda item: item[0])
    return out


def _correlate_event(event: Mapping[str, Any], index: Mapping[str, list[tuple[datetime, str, str | None]]]) -> dict[str, Any]:
    symbol = str(event.get("symbol") or "").upper()
    at = _parse_dt(event.get("observed_at"))
    rows = index.get(symbol) or []
    if at is None or not rows:
        return {
            "internal_match": False,
            "lead_lag_seconds": None,
            "internal_family": None,
            "internal_state": None,
            "internal_observed_at": None,
        }
    times = [row[0] for row in rows]
    pos = bisect_left(times, at)
    candidates = []
    if pos < len(rows):
        candidates.append(rows[pos])
    if pos > 0:
        candidates.append(rows[pos - 1])
    nearest = min(candidates, key=lambda row: abs((row[0] - at).total_seconds()))
    delta = (nearest[0] - at).total_seconds()
    if abs(delta) > CORRELATION_WINDOW_SECONDS:
        return {
            "internal_match": False,
            "lead_lag_seconds": None,
            "internal_family": None,
            "internal_state": None,
            "internal_observed_at": None,
        }
    return {
        "internal_match": True,
        "lead_lag_seconds": round(delta, 3),
        "external_led_internal": delta > 0,
        "internal_family": nearest[1],
        "internal_state": nearest[2],
        "internal_observed_at": _iso(nearest[0]),
    }


def _cluster_rollup(events: list[dict[str, Any]], now: datetime) -> list[dict[str, Any]]:
    by_symbol: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in events:
        by_symbol[str(row.get("symbol") or "")].append(row)
    rows = []
    for symbol, items in by_symbol.items():
        items.sort(key=lambda row: str(row.get("observed_at") or ""), reverse=True)
        latest = items[0]
        at5 = now - timedelta(minutes=5)
        at15 = now - timedelta(minutes=15)
        recent5 = [x for x in items if (_parse_dt(x.get("observed_at")) or datetime.min.replace(tzinfo=timezone.utc)) >= at5]
        recent15 = [x for x in items if (_parse_dt(x.get("observed_at")) or datetime.min.replace(tzinfo=timezone.utc)) >= at15]
        source_keys = sorted({str(x.get("source_key") or "") for x in recent15})
        event_types = sorted({str(x.get("event_type") or "") for x in recent15})
        matched = [x for x in items[:30] if x.get("internal_match")]
        positive_leads = [float(x["lead_lag_seconds"]) for x in matched if x.get("lead_lag_seconds") is not None and float(x["lead_lag_seconds"]) > 0]
        rows.append({
            "symbol": symbol,
            "latest_observed_at": latest.get("observed_at"),
            "latest_event_type": latest.get("event_type"),
            "latest_direction": latest.get("direction"),
            "latest_source": latest.get("source_name"),
            "latest_exchange": latest.get("exchange"),
            "latest_micro_price_change_pct": latest.get("micro_price_change_pct"),
            "latest_micro_volume_usdt": latest.get("micro_volume_usdt"),
            "latest_dominant_side": latest.get("dominant_side"),
            "latest_dominant_pct": latest.get("dominant_pct"),
            "latest_alerts_this_hour": latest.get("alerts_this_hour"),
            "events_5m": len(recent5),
            "events_15m": len(recent15),
            "source_count_15m": len(source_keys),
            "source_keys_15m": source_keys,
            "event_types_15m": event_types,
            "internal_match": bool(matched),
            "external_lead_seconds_latest": matched[0].get("lead_lag_seconds") if matched else None,
            "external_positive_lead_seconds_max": max(positive_leads) if positive_leads else None,
            "bs_relevance": latest.get("bs_relevance"),
            "bf_relevance": latest.get("bf_relevance"),
        })
    rows.sort(
        key=lambda row: (
            int(row.get("source_count_15m") or 0),
            int(row.get("events_15m") or 0),
            str(row.get("latest_observed_at") or ""),
        ),
        reverse=True,
    )
    return rows


def build_snapshot(
    *,
    prior_state: Mapping[str, Any] | None = None,
    research_root: Path,
    fetcher: Callable[[str, int], str] = default_fetch,
    now: datetime | None = None,
) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    now = now or _utc_now()
    prior_state = dict(prior_state or {})
    prior_by_id: dict[str, dict[str, Any]] = {}
    for raw_row in prior_state.get("events", []):
        if not isinstance(raw_row, Mapping):
            continue
        row = dict(raw_row)
        stable_id = _stable_event_id_from_row(row)
        row["event_id"] = stable_id
        existing = prior_by_id.get(stable_id)
        if existing is None:
            prior_by_id[stable_id] = row
            continue
        existing_at = _parse_dt(existing.get("observed_at"))
        row_at = _parse_dt(row.get("observed_at"))
        if row_at is not None and (existing_at is None or row_at < existing_at):
            prior_by_id[stable_id] = row
    prior_events = list(prior_by_id.values())
    existing_ids = set(prior_by_id)
    source_health: list[dict[str, Any]] = []
    fetched_events: list[dict[str, Any]] = []

    def fetch_source(source):
        payload = None
        fetch_errors = []
        attempts_used = 0
        for attempt in range(1, DEFAULT_FETCH_ATTEMPTS + 1):
            attempts_used = attempt
            try:
                payload = fetcher(source["url"], DEFAULT_TIMEOUT_SECONDS)
                break
            except Exception as exc:
                fetch_errors.append(f"{type(exc).__name__}:{exc}")

        if payload is None:
            return {
                "source_key": source["key"],
                "source_name": source["name"],
                "family": source["family"],
                "url": source["url"],
                "status": "ERROR",
                "message_count": 0,
                "parsed_event_count": 0,
                "latest_event_at": None,
                "fetch_attempts": attempts_used,
                "recovered_after_retry": False,
                "last_fetch_error": fetch_errors[-1] if fetch_errors else None,
                "error": fetch_errors[-1] if fetch_errors else "FETCH_FAILED",
            }, []

        try:
            messages = parse_telegram_page(payload)
            parsed = []
            for message in messages:
                event = normalize_message(source, message, now)
                if event is not None:
                    parsed.append(event)
            latest_at = max((str(row.get("observed_at") or "") for row in parsed), default=None)
            health = {
                "source_key": source["key"],
                "source_name": source["name"],
                "family": source["family"],
                "url": source["url"],
                "status": "FRESH" if parsed else ("NO_MESSAGES" if not messages else "NO_RELEVANT_EVENTS"),
                "message_count": len(messages),
                "parsed_event_count": len(parsed),
                "latest_event_at": latest_at,
                "fetch_attempts": attempts_used,
                "recovered_after_retry": bool(fetch_errors),
                "last_fetch_error": fetch_errors[-1] if fetch_errors else None,
                "error": None,
            }
            return health, parsed
        except Exception as exc:
            return {
                "source_key": source["key"],
                "source_name": source["name"],
                "family": source["family"],
                "url": source["url"],
                "status": "ERROR",
                "message_count": 0,
                "parsed_event_count": 0,
                "latest_event_at": None,
                "fetch_attempts": attempts_used,
                "recovered_after_retry": bool(fetch_errors),
                "last_fetch_error": fetch_errors[-1] if fetch_errors else None,
                "error": f"{type(exc).__name__}:{exc}",
            }, []

    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(fetch_source, source): source for source in SOURCE_DEFS}
        for future in as_completed(futures):
            health, parsed = future.result()
            source_health.append(health)
            fetched_events.extend(parsed)

    source_health.sort(key=lambda row: row["source_key"])
    new_events = [row for row in fetched_events if str(row.get("event_id")) not in existing_ids]
    merged_by_id = {str(row.get("event_id")): row for row in prior_events if row.get("event_id")}
    for row in fetched_events:
        event_id = str(row.get("event_id") or "")
        if not event_id:
            continue
        existing = merged_by_id.get(event_id)
        if existing is None:
            merged_by_id[event_id] = row
        elif (
            row.get("observed_at_source") == "TELEGRAM_PUBLISHED_AT"
            and existing.get("observed_at_source") != "TELEGRAM_PUBLISHED_AT"
        ):
            merged_by_id[event_id] = row

    cutoff = now - timedelta(hours=EVENT_RETENTION_HOURS)
    merged = [
        row for row in merged_by_id.values()
        if (_parse_dt(row.get("observed_at")) or now) >= cutoff
    ]
    merged.sort(key=lambda row: str(row.get("observed_at") or ""), reverse=True)
    merged = merged[:MAX_EVENTS]

    internal_index = _internal_event_index(research_root)
    correlated = []
    for row in merged:
        enriched = deepcopy(row)
        enriched.update(_correlate_event(row, internal_index))
        correlated.append(enriched)

    rollup = _cluster_rollup(correlated, now)
    events_15m = [
        row for row in correlated
        if (_parse_dt(row.get("observed_at")) or datetime.min.replace(tzinfo=timezone.utc))
        >= now - timedelta(minutes=15)
    ]
    matched = [row for row in correlated if row.get("internal_match")]
    external_leads = [
        row for row in matched
        if row.get("lead_lag_seconds") is not None and float(row["lead_lag_seconds"]) > 0
    ]
    counts = {
        "sources_total": len(SOURCE_DEFS),
        "sources_fresh": sum(1 for row in source_health if row["status"] == "FRESH"),
        "sources_no_messages": sum(1 for row in source_health if row["status"] == "NO_MESSAGES"),
        "sources_error": sum(1 for row in source_health if row["status"] == "ERROR"),
        "events_retained": len(correlated),
        "events_new": len(new_events),
        "events_15m": len(events_15m),
        "symbols_15m": len({row.get("symbol") for row in events_15m}),
        "internal_matched": len(matched),
        "external_led_internal": len(external_leads),
    }

    snapshot = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "mode": MODE,
        "evaluated_at": _iso(now),
        "retention_hours": EVENT_RETENTION_HOURS,
        "counts": counts,
        "source_health": source_health,
        "symbol_rollup": rollup[:100],
        "events": correlated[:300],
        "methodology": {
            "collector": "PUBLIC_TELEGRAM_HTML_ONLY",
            "market_fetch": False,
            "binance_crosscheck_in_collector": False,
            "correlation_sources": ["SONAR", "FAST_STRENGTH"],
            "correlation_window_seconds": CORRELATION_WINDOW_SECONDS,
            "lead_lag_semantics": "positive = external event observed before nearest internal event",
            "shadow_only": True,
        },
        "authority": {
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "automatic_promotion": False,
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        },
    }
    state = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "updated_at": _iso(now),
        "events": merged,
    }
    return snapshot, state, new_events


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "MODE",
    "SOURCE_DEFS",
    "parse_telegram_page",
    "normalize_message",
    "build_snapshot",
]
