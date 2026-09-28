from __future__ import annotations

"""Telegram Presentation V2 pure formatter.

Source-only presentation contract:
- one public SIAP ENTRY message per public episode;
- lifecycle updates edit the same logical message;
- internal timestamps remain UTC;
- rendered Telegram timestamps are WIB;
- target percentages come only from immutable target return_pct fields;
- market context comes only from the causal Decision Packet.

No network or Telegram API call exists in this module.
"""

import html
import re
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any, Mapping
from zoneinfo import ZoneInfo

MODEL = "TELEGRAM_PRESENTATION_V2_6"
SCHEMA_VERSION = "2.6.0"
TIMEZONE = "Asia/Jakarta"
WIB = ZoneInfo(TIMEZONE)

TOPICS = (
    "👀 DETEKSI",
    "🟠 PEMANTAUAN",
    "🔥 SIAP ENTRY",
    "📊 LAPORAN",
    "⚙️ SISTEM",
)


def _parse_ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        stamp = value
    else:
        text = str(value).strip().replace("Z", "+00:00")
        try:
            stamp = datetime.fromisoformat(text)
        except ValueError:
            return None
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC)


def _decimal_places(value: Any) -> int | None:
    if value in (None, ""):
        return None
    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        match = re.search(r"-?\d+(?:\.\d+)?", str(value))
        if match is None:
            return None
        try:
            number = Decimal(match.group(0))
        except (InvalidOperation, TypeError, ValueError):
            return None
    if not number.is_finite():
        return None
    rendered = format(number, "f")
    if "." not in rendered:
        return 0
    fraction = rendered.split(".", 1)[1].rstrip("0")
    return len(fraction)


def _display_decimals(value: Any) -> int | None:
    places = _decimal_places(value)
    if value in (None, ""):
        return places
    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        match = re.search(r"-?\d+(?:\.\d+)?", str(value))
        if match is None:
            return places
        try:
            number = Decimal(match.group(0))
        except (InvalidOperation, TypeError, ValueError):
            return places
    if not number.is_finite() or number == 0:
        return max(2, places or 0)
    significant_floor = max(2, 3 - number.copy_abs().adjusted())
    return max(places or 0, significant_floor)


def _price(value: Any, *, max_decimals: int | None = None) -> str:
    if value in (None, ""):
        return "-"
    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return str(value)
    if not number.is_finite():
        return str(value)
    if max_decimals is not None:
        places = max(0, int(max_decimals))
        quantum = Decimal("1").scaleb(-places)
        number = number.quantize(quantum, rounding=ROUND_HALF_UP)
    text = format(number, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text or "0"


def _pct(value: Any) -> str:
    if value in (None, ""):
        return "N/A"
    try:
        return f"{float(value):+.2f}%"
    except (TypeError, ValueError):
        return "N/A"


def _local(value: Any) -> datetime | None:
    stamp = _parse_ts(value)
    return stamp.astimezone(WIB) if stamp else None


def render_entry_time(value: Any) -> str:
    local = _local(value)
    if local is None:
        return "-"
    return local.strftime("%d-%m-%y | %H:%M WIB")


def render_event_time(value: Any, *, entry_at: Any) -> str:
    event = _local(value)
    entry = _local(entry_at)
    if event is None:
        return "-"
    if entry is not None and event.date() == entry.date():
        return event.strftime("%H:%M WIB")
    return event.strftime("%d-%m-%y | %H:%M WIB")


def render_target_hit_time(value: Any, *, entry_at: Any) -> str:
    event = _local(value)
    entry = _local(entry_at)
    if event is None:
        return "-"
    if entry is not None and event.date() == entry.date():
        return event.strftime("%H:%M WIB")
    return event.strftime("%d-%m-%y | %H:%M WIB")


def _market_value(market: Mapping[str, Any], key: str) -> Any:
    row = market.get(key)
    if isinstance(row, Mapping):
        return row.get("value")
    return row


def _market_regime_label(value: Any) -> str | None:
    text = str(value or "").upper()
    mapping = {
        "NEUTRAL": "NETRAL",
        "RISING": "NAIK",
        "FALLING": "TURUN",
        "UP": "NAIK",
        "DOWN": "TURUN",
        "STABLE": "STABIL",
        "STRONG": "KUAT",
        "WEAK": "LEMAH",
        "UNKNOWN": "TIDAK DIKETAHUI",
        "UNAVAILABLE": "TIDAK TERSEDIA",
    }
    return mapping.get(text, text or None)


def _relative_strength_label(value: Any) -> str | None:
    text = str(value or "").upper()
    mapping = {
        "STRONGER_THAN_BTC": "KUAT",
        "WEAKER_THAN_BTC": "LEMAH",
        "INLINE_WITH_BTC": "SEARAH",
        "STRONG": "KUAT",
        "WEAK": "LEMAH",
        "NEUTRAL": "NETRAL",
        "UNKNOWN": "TIDAK DIKETAHUI",
        "UNAVAILABLE": "TIDAK TERSEDIA",
    }
    return mapping.get(text, text or None)


def market_lines(decision_packet: Mapping[str, Any]) -> list[str]:
    market = (
        decision_packet.get("market")
        if isinstance(decision_packet.get("market"), Mapping)
        else {}
    )
    if market.get("availability") != "AVAILABLE_CAUSAL_SOURCE_JOIN":
        return ["Pasar", "⚠️ Konteks kausal presisi tidak tersedia"]
    btc = _market_regime_label(_market_value(market, "btc_regime"))
    usdt = _market_regime_label(_market_value(market, "usdt_d_regime"))
    rs = _relative_strength_label(_market_value(market, "relative_strength"))
    return [
        "Pasar",
        f"BTC    : {btc or 'N/A'}",
        f"USDT.D : {usdt or 'N/A'}",
        f"RS     : {rs or 'N/A'}",
    ]


def lifecycle_delivery_action(*, existing_message_id: Any) -> str:
    return "EDIT_SAME_MESSAGE" if existing_message_id not in (None, "") else "SEND_ENTRY_ONCE"


def public_topic_for_event(event_kind: Any) -> str | None:
    """Map internal event classes to the five public V2 topics.

    MAJOR_MOVER_CANDIDATE intentionally remains an internal classification and
    has no V2 public topic.
    """
    kind = str(event_kind or "").upper()
    mapping = {
        "INITIAL_DETECTION": "👀 DETEKSI",
        "DETECTION": "👀 DETEKSI",
        "MONITORING": "🟠 PEMANTAUAN",
        "READY": "🔥 SIAP ENTRY",
        "READY_SIGNAL": "🔥 SIAP ENTRY",
        "REPORT": "📊 LAPORAN",
        "SYSTEM": "⚙️ SISTEM",
    }
    if kind == "MAJOR_MOVER_CANDIDATE":
        return None
    return mapping.get(kind)



def _target_hits(update_packet: Mapping[str, Any] | None) -> dict[str, Mapping[str, Any]]:
    monitoring = (
        update_packet.get("monitoring")
        if isinstance(update_packet, Mapping)
        and isinstance(update_packet.get("monitoring"), Mapping)
        else {}
    )
    rows = monitoring.get("target_hits") if isinstance(monitoring.get("target_hits"), list) else []
    return {
        str(row.get("label")): row
        for row in rows
        if isinstance(row, Mapping) and row.get("label")
    }


def render_ready_lifecycle(
    decision_packet: Mapping[str, Any],
    update_packet: Mapping[str, Any] | None = None,
    *,
    public_signal_id: str | None = None,
) -> str:
    """Render the public Spot READY card using the proven BF Telegram surface.

    Entry, SL, and TP values use Telegram HTML code formatting. No inline
    keyboard is required.
    """
    identity = (
        decision_packet.get("identity")
        if isinstance(decision_packet.get("identity"), Mapping)
        else {}
    )
    state = (
        decision_packet.get("state")
        if isinstance(decision_packet.get("state"), Mapping)
        else {}
    )
    price = (
        decision_packet.get("price")
        if isinstance(decision_packet.get("price"), Mapping)
        else {}
    )
    risk = (
        decision_packet.get("risk")
        if isinstance(decision_packet.get("risk"), Mapping)
        else {}
    )
    monitoring = (
        update_packet.get("monitoring")
        if isinstance(update_packet, Mapping)
        and isinstance(update_packet.get("monitoring"), Mapping)
        else {}
    )

    signal_id = html.escape(str(public_signal_id or identity.get("signal_id") or "-"))
    symbol_raw = str(identity.get("symbol") or "").upper()
    display_symbol = symbol_raw[:-4] if symbol_raw.endswith("USDT") else symbol_raw
    symbol = html.escape(f"${display_symbol}/USDT")
    decision_at = identity.get("decision_at")
    strategy = html.escape(str(state.get("strategy") or "UNKNOWN"))
    lane = html.escape(str(state.get("lane") or "N/A"))
    major_mover_fast = (
        state.get("major_mover_fast")
        if isinstance(state.get("major_mover_fast"), Mapping)
        else {}
    )
    major_mover_badge = ""
    if major_mover_fast.get("eligible") is True:
        subtype = html.escape(str(major_mover_fast.get("subtype") or "FRESH_IGNITION"))
        major_mover_badge = f"⚡ <b>MAJOR MOVER FAST · {subtype}</b>"
    entry_reference = price.get("entry_reference")
    display_decimals = _display_decimals(entry_reference)

    hits = _target_hits(update_packet)
    invalidated = monitoring.get("invalidated") is True
    update_state = str(monitoring.get("state") or "").upper()
    highest = int(monitoring.get("highest_tp_hit") or 0)

    if invalidated:
        paper_title = "🛑 <b>PAPER TRADE DITUTUP — INVALID</b>"
        status_label = "❌ INVALID / DITUTUP"
    elif update_state in {"TARGETS_REACHED", "CLOSED"}:
        paper_title = "✅ <b>PAPER TRADE DITUTUP — TARGET SELESAI</b>"
        status_label = "✅ DITUTUP / TARGET TERCAPAI"
    else:
        paper_title = "📘 <b>PAPER TRADE AKTIF</b>"
        status_label = f"🟢 RUNNER AKTIF • TP{highest}" if highest > 0 else "✅ SIAP ENTRY"

    sl_line = (
        "Invalid / SL: <code>"
        + _price(risk.get("invalidation"), max_decimals=display_decimals)
        + "</code>"
    )
    if invalidated and monitoring.get("invalid_at"):
        sl_line += " ❌ " + render_event_time(
            monitoring.get("invalid_at"), entry_at=decision_at
        )

    header = (
        f"🔥<b>ID SINYAL {signal_id}</b>"
        if invalidated
        else f"🔥 <b>SIAP ENTRY {signal_id}</b>"
    )
    lines = [
        header,
        "━━━━━━━━━━━━━━━━━━",
        paper_title,
        f"Simbol: <b>{symbol}</b>",
        "Arah: <b>LONG — SPOT</b>",
        f"Strategi: <b>{strategy}</b>",
        f"Jalur: <b>{lane}</b>",
        *([major_mover_badge] if major_mover_badge else []),
        f"Entry: <code>{_price(entry_reference)}</code>",
        f"Waktu: <code>{render_entry_time(decision_at)}</code>",
        sl_line,
        "━━━━━━━━━━━━━━━━━━",
        *market_lines(decision_packet),
    ]

    targets = (
        decision_packet.get("targets")
        if isinstance(decision_packet.get("targets"), list)
        else []
    )
    invalid_has_hits = bool(
        invalidated
        and (
            highest > 0
            or any(
                isinstance(row, Mapping) and row.get("hit") is True
                for row in hits.values()
            )
        )
    )

    if invalidated and not invalid_has_hits:
        lines.extend(
            (
                "━━━━━━━━━━━━━━━━━━",
                f"Status: <b>{html.escape(status_label)}</b>",
                "Mode: <b>PAPER TRADE</b>",
            )
        )
        return "\n".join(lines)[:4096]

    lines.append("━━━━━━━━━━━━━━━━━━")

    for index, target in enumerate(targets, start=1):
        if not isinstance(target, Mapping):
            continue
        level = int(target.get("level") or index)
        raw_label = str(target.get("label") or f"TP{level}")
        label = html.escape(raw_label)
        hit = hits.get(raw_label)
        is_hit = bool(
            (hit and hit.get("hit") is True)
            or (highest > 0 and level <= highest)
        )
        if invalidated and not is_hit:
            continue
        line = (
            f"{label}: <code>{_price(target.get('price'), max_decimals=display_decimals)}</code> "
            f"({_pct(target.get('return_pct'))})"
        )
        if is_hit:
            if hit and hit.get("hit_at"):
                line += "\n✅ " + render_target_hit_time(
                    hit.get("hit_at"), entry_at=decision_at
                )
            else:
                line += "\n✅"
        elif update_state in {"TARGETS_REACHED", "CLOSED"}:
            line += " — belum tercapai sebelum PAPER TRADE ditutup"
        lines.append(line)

    lines.extend(
        (
            "━━━━━━━━━━━━━━━━━━",
            f"Status: <b>{html.escape(status_label)}</b>",
            "Mode: <b>PAPER TRADE</b>",
        )
    )
    return "\n".join(lines)[:4096]

def assert_no_deprecated_public_topic(text: str) -> None:
    first = str(text or "").splitlines()[0] if text else ""
    forbidden = (
        "📈 UPDATE",
        "📕 CLOSED",
        "🟣 POTENSI KENAIKAN BESAR",
        "🔥 UPDATE SIGNAL",
    )
    if any(first.startswith(token) for token in forbidden):
        raise ValueError(f"TELEGRAM_V2_DEPRECATED_TOPIC:{first}")


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "TIMEZONE",
    "TOPICS",
    "assert_no_deprecated_public_topic",
    "lifecycle_delivery_action",
    "market_lines",
    "public_topic_for_event",
    "render_entry_time",
    "render_event_time",
    "render_target_hit_time",
    "render_ready_lifecycle",
]
