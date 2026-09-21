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

from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping
from zoneinfo import ZoneInfo

MODEL = "TELEGRAM_PRESENTATION_V2_1"
SCHEMA_VERSION = "2.1.0"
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


def _price(value: Any) -> str:
    if value in (None, ""):
        return "-"
    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return str(value)
    if not number.is_finite():
        return str(value)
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
    return local.strftime("%d%m%y • %H:%M WIB")


def render_event_time(value: Any, *, entry_at: Any) -> str:
    event = _local(value)
    entry = _local(entry_at)
    if event is None:
        return "-"
    if entry is not None and event.date() == entry.date():
        return event.strftime("%H:%M WIB")
    return event.strftime("%d%m%y • %H:%M WIB")


def _market_value(market: Mapping[str, Any], key: str) -> Any:
    row = market.get(key)
    if isinstance(row, Mapping):
        return row.get("value")
    return row


def _relative_strength_label(value: Any) -> str | None:
    text = str(value or "").upper()
    mapping = {
        "STRONGER_THAN_BTC": "STRONG",
        "WEAKER_THAN_BTC": "WEAK",
        "INLINE_WITH_BTC": "INLINE",
    }
    return mapping.get(text, text or None)


def market_lines(decision_packet: Mapping[str, Any]) -> list[str]:
    market = (
        decision_packet.get("market")
        if isinstance(decision_packet.get("market"), Mapping)
        else {}
    )
    if market.get("availability") != "AVAILABLE_CAUSAL_SOURCE_JOIN":
        return ["Market", "⚠️ Exact causal context unavailable"]
    btc = _market_value(market, "btc_regime")
    usdt = _market_value(market, "usdt_d_regime")
    rs = _relative_strength_label(_market_value(market, "relative_strength"))
    return [
        "Market",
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


def build_copy_keyboard(
    decision_packet: Mapping[str, Any],
    *,
    public_signal_id: str,
) -> dict[str, Any]:
    """Build Telegram inline copy buttons for operational trade values."""
    identity = (
        decision_packet.get("identity")
        if isinstance(decision_packet.get("identity"), Mapping)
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
    symbol = str(identity.get("symbol") or "").upper()
    rows: list[list[dict[str, Any]]] = []

    def button(label: str, value: Any) -> dict[str, Any] | None:
        rendered = _price(value)
        if rendered in {"", "-"}:
            return None
        copied = str(rendered)
        if not (1 <= len(copied) <= 256):
            raise ValueError("TELEGRAM_COPY_TEXT_LENGTH_INVALID")
        return {"text": label, "copy_text": {"text": copied}}

    first_row: list[dict[str, Any]] = []
    if public_signal_id:
        first_row.append(
            {
                "text": f"📋 {public_signal_id}",
                "copy_text": {"text": str(public_signal_id)},
            }
        )
    if symbol:
        first_row.append(
            {
                "text": f"📋 {symbol}",
                "copy_text": {"text": symbol},
            }
        )
    if first_row:
        rows.append(first_row)

    trade_row = [
        value
        for value in (
            button(f"📋 Entry {_price(price.get('entry_reference'))}", price.get("entry_reference")),
            button(f"📋 SL {_price(risk.get('invalidation'))}", risk.get("invalidation")),
        )
        if value is not None
    ]
    if trade_row:
        rows.append(trade_row)

    targets = (
        decision_packet.get("targets")
        if isinstance(decision_packet.get("targets"), list)
        else []
    )
    target_buttons: list[dict[str, Any]] = []
    for index, target in enumerate(targets, start=1):
        if not isinstance(target, Mapping):
            continue
        level = int(target.get("level") or index)
        value = target.get("price")
        item = button(f"📋 TP{level} {_price(value)}", value)
        if item is not None:
            target_buttons.append(item)
    for index in range(0, len(target_buttons), 2):
        rows.append(target_buttons[index:index + 2])

    return {"inline_keyboard": rows}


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

    signal_id = str(public_signal_id or identity.get("signal_id") or "-")
    symbol = str(identity.get("symbol") or "").upper()
    display_symbol = symbol[:-4] if symbol.endswith("USDT") else symbol
    decision_at = identity.get("decision_at")
    strategy = str(state.get("strategy") or "UNKNOWN")
    lane = str(state.get("lane") or "N/A")

    heading_signal_id = signal_id if signal_id.startswith("BS#") else f"#{signal_id}"
    lines = [
        f"🔥 SIAP ENTRY {heading_signal_id}",
        "",
        f"${display_symbol}/USDT",
        "LONG — SPOT",
        "",
        f"Strategy: {strategy}",
        f"Lane: {lane}",
        f"Entry: {_price(price.get('entry_reference'))}",
        f"Entry time: {render_entry_time(decision_at)}",
        f"Invalid / SL: {_price(risk.get('invalidation'))}",
        "",
        "Targets",
    ]

    hits = _target_hits(update_packet)
    targets = decision_packet.get("targets") if isinstance(decision_packet.get("targets"), list) else []
    for index, target in enumerate(targets, start=1):
        if not isinstance(target, Mapping):
            continue
        level = int(target.get("level") or index)
        label = str(target.get("label") or f"TP{level}")
        hit = hits.get(label)
        is_hit = bool(hit and hit.get("hit") is True)
        suffix = "✅" if is_hit else "⏳"
        lines.append(
            f"{label}: {_price(target.get('price'))} ({_pct(target.get('return_pct'))}) {suffix}"
        )
        if is_hit and hit.get("hit_at"):
            lines.append(
                "     "
                + render_event_time(hit.get("hit_at"), entry_at=decision_at)
            )

    lines.extend(("", *market_lines(decision_packet), ""))

    invalidated = monitoring.get("invalidated") is True
    update_state = str(monitoring.get("state") or "")
    highest = int(monitoring.get("highest_tp_hit") or 0)
    if invalidated:
        lines.append("Status: ❌ INVALID / CLOSED")
        if monitoring.get("invalid_at"):
            lines.append(
                "Invalid at: "
                + render_event_time(monitoring.get("invalid_at"), entry_at=decision_at)
            )
    elif update_state.upper() in {"TARGETS_REACHED", "CLOSED"}:
        lines.append("Status: ✅ CLOSED / TARGETS REACHED")
    elif highest > 0:
        lines.append(f"Status: 🟢 RUNNER ACTIVE • TP{highest}")
    else:
        lines.append("Status: ✅ READY")

    lines.append("Mode: PAPER TRADE")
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
    "build_copy_keyboard",
    "lifecycle_delivery_action",
    "market_lines",
    "public_topic_for_event",
    "render_entry_time",
    "render_event_time",
    "render_ready_lifecycle",
]
