from __future__ import annotations

"""Presentation-only Telegram monitoring context for Spot V4.

This module is deliberately read-only with respect to strategy, READY,
execution, risk and lifecycle ownership. It formats causal context already
present in stage events / forward observations and never manufactures missing
structure evidence.
"""

from datetime import UTC, datetime
from typing import Any, Mapping, Optional
from zoneinfo import ZoneInfo


PRESENTATION_VERSION = "SPOT_V4_TELEGRAM_MONITORING_CONTEXT_V5"
PRESENTATION_CONTRACT = "INDONESIAN_SIMPLE_V5_MONITORING_CONTEXT"


def _timestamp(value: Any) -> Optional[datetime]:
    if value in (None, ""):
        return None
    text = str(value).strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _display_time(value: Any) -> str:
    parsed = _timestamp(value)
    if parsed is None:
        return "BELUM TERSEDIA"
    localized = parsed.astimezone(ZoneInfo("Asia/Jakarta"))
    return localized.strftime("%d-%m-%Y %H:%M WIB")


def _age_text(first_value: Any, current_value: Any) -> str:
    first = _timestamp(first_value)
    current = _timestamp(current_value) or datetime.now(UTC)
    if first is None or current < first:
        return "BELUM TERSEDIA"
    seconds = int((current - first).total_seconds())
    days, rem = divmod(seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes = rem // 60
    parts: list[str] = []
    if days:
        parts.append(f"{days}h")
    if hours or days:
        parts.append(f"{hours}j")
    parts.append(f"{minutes}m")
    return " ".join(parts)


def _number(value: Any) -> str:
    try:
        return f"{float(value):.8g}"
    except (TypeError, ValueError):
        return "-"


def _pct(value: Any) -> str:
    try:
        return f"{float(value):+.2f}%"
    except (TypeError, ValueError):
        return "-"


def _display_symbol(value: Any) -> str:
    symbol = str(value or "-").upper()
    base = symbol[:-4] if symbol.endswith("USDT") else symbol
    return f"${base}/USDT"


def _lifecycle(state: str) -> str:
    return {
        "V4_WATCH": "STRUCTURE_FORMING",
        "V4_ARMED": "ENTRY_WINDOW_FORMING",
        "V4_SHADOW_READY": "READY",
    }.get(state, "MONITORING")


def _status_label(state: str) -> str:
    return {
        "V4_WATCH": "🔵 MENUNGGU TRIGGER",
        "V4_ARMED": "🟠 MENUNGGU KONFIRMASI",
        "V4_SHADOW_READY": "✅ READY",
    }.get(state, "🟡 DIPANTAU")


def _candidate_value(event: Mapping[str, Any], *keys: str) -> Optional[str]:
    for key in keys:
        value = event.get(key)
        if value not in (None, ""):
            return str(value)
    return None


def _nested_mapping(event: Mapping[str, Any], key: str) -> Mapping[str, Any]:
    value = event.get(key)
    return value if isinstance(value, Mapping) else {}


def _structure_value(event: Mapping[str, Any], flat_key: str, nested_key: str) -> Any:
    if event.get(flat_key) not in (None, ""):
        return event.get(flat_key)
    provenance = _nested_mapping(event, "structure_provenance")
    return provenance.get(nested_key)


def _structure_lines(event: Mapping[str, Any]) -> list[str]:
    choch_tf = _structure_value(event, "first_choch_tf", "first_choch_tf")
    choch_at = _structure_value(event, "first_choch_at", "first_choch_at")
    bos_tf = _structure_value(event, "first_bos_tf", "first_bos_tf")
    bos_at = _structure_value(event, "first_bos_at", "first_bos_at")
    trigger_tf = (
        event.get("entry_trigger_tf")
        or event.get("trigger_timeframe")
        or _structure_value(event, "entry_trigger_tf", "entry_trigger_tf")
    )
    trigger_type = (
        event.get("entry_trigger_type")
        or event.get("trigger_source")
        or _structure_value(event, "entry_trigger_type", "entry_trigger_type")
    )
    trigger_at = (
        event.get("entry_trigger_at")
        or event.get("trigger_at")
        or _structure_value(event, "entry_trigger_at", "entry_trigger_at")
    )

    lines: list[str] = []
    if choch_tf or choch_at:
        lines.append(f"CHoCH {str(choch_tf or '-').upper():<4}: {_display_time(choch_at)}")
    if bos_tf or bos_at:
        lines.append(f"BOS {str(bos_tf or '-').upper():<6}: {_display_time(bos_at)}")
    if trigger_tf or trigger_type or trigger_at:
        label = str(trigger_type or "TRIGGER").replace("_", " ")
        lines.append(f"Trigger {str(trigger_tf or '-').upper()}: {label} • {_display_time(trigger_at)}")
    if not lines:
        lines.append("Struktur causal: BELUM TERSEDIA")
    return lines


def _wait_reason(event: Mapping[str, Any], state: str) -> str:
    for key in ("telegram_wait_reason", "wait_reason_human", "presentation_reason"):
        value = event.get(key)
        if value not in (None, ""):
            return str(value)
    if state == "V4_ARMED":
        return "Menunggu konfirmasi akhir / retest / acceptance."
    if state == "V4_WATCH":
        return "Menunggu struktur dan trigger entry yang valid."
    return "-"


def format_monitoring_context(
    event: Mapping[str, Any],
    observation: Mapping[str, Any],
    *,
    hm_score: float,
    structure_text: str,
    room: Any,
    support_valid: bool,
) -> str:
    state = str(event.get("state") or "V4_WATCH")
    detection_at = observation.get("first_discovered_at") or observation.get("checkpoint_at")
    current_at = observation.get("last_observed_at") or event.get("observed_at")
    lane = _candidate_value(event, "lane", "candidate_lane", "watch_lane")
    strategy = _candidate_value(event, "strategy", "strategy_family", "candidate_strategy")
    profile = _candidate_value(event, "rise_profile", "profile", "candidate_profile")

    lines = [
        "🚀 PEMANTAUAN AWAL",
        "",
        _display_symbol(observation.get("symbol") or event.get("symbol")),
        f"Status: {_status_label(state)}",
        "",
        "📍 DETEKSI AWAL",
        f"Harga : {_number(observation.get('checkpoint_price'))}",
        f"Waktu : {_display_time(detection_at)}",
        "",
        "📊 KONDISI SEKARANG",
        f"Harga : {_number(observation.get('last_price'))}",
        f"Move  : {_pct(observation.get('last_forward_return_pct'))}",
        f"Umur  : {_age_text(detection_at, current_at)}",
        f"Update: {_display_time(current_at)}",
        "",
        "🔎 SETUP",
        f"Lifecycle: {_lifecycle(state)}",
    ]
    if lane:
        lines.append(f"Lane     : {lane}")
    if strategy:
        lines.append(f"Strategy : {strategy}")
    if profile:
        lines.append(f"Profile  : {profile}")
    lines.extend([
        "",
        "Struktur:",
        *_structure_lines(event),
        "",
        f"HM score awal: {hm_score:.1f}/100",
        f"Struktur     : {structure_text}",
        f"Room         : {_pct(room) if room is not None else 'BELUM TERSEDIA'}",
        f"Support      : {'VALID' if support_valid else 'BELUM VALID'}",
        "",
        "Signal entry: BELUM",
        f"Menunggu: {_wait_reason(event, state)}",
        "",
        "⚠️ Pemantauan, bukan signal entry.",
    ])
    return "\n".join(lines)


__all__ = [
    "PRESENTATION_CONTRACT",
    "PRESENTATION_VERSION",
    "format_monitoring_context",
]
