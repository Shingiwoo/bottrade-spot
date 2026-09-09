from __future__ import annotations

"""Presentation-only Telegram monitoring context for Spot V4.

This module is deliberately read-only with respect to strategy, READY,
execution, risk and lifecycle ownership. It formats causal context already
present in stage events / forward observations and may read the latest causal
discovery snapshot at-or-before the Telegram snapshot. It never manufactures
missing structure evidence and never changes qualification state.
"""

from datetime import UTC, datetime
import json
import os
from pathlib import Path
from typing import Any, Mapping, Optional
from zoneinfo import ZoneInfo


PRESENTATION_VERSION = "SPOT_V4_TELEGRAM_MONITORING_CONTEXT_V5_3"
PRESENTATION_CONTRACT = "INDONESIAN_SIMPLE_V5_3_MONITORING_CONTEXT"
DISCOVERY_CONTEXT_BRIDGE = "SPOT_V4_TELEGRAM_DISCOVERY_CONTEXT_BRIDGE_V1"
DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
MAX_DISCOVERY_RUNS = 16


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
        parts.append(f"{days} hari")
    if hours or days:
        parts.append(f"{hours} jam")
    parts.append(f"{minutes} menit")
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


def _move_pct(checkpoint_price: Any, last_price: Any) -> Optional[float]:
    try:
        checkpoint = float(checkpoint_price)
        current = float(last_price)
    except (TypeError, ValueError):
        return None
    if checkpoint <= 0:
        return None
    return (current / checkpoint - 1.0) * 100.0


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


def _causal_at_or_none(value: Any, current_value: Any) -> Optional[datetime]:
    stamp = _timestamp(value)
    current = _timestamp(current_value)
    if stamp is None or current is None or stamp > current:
        return None
    return stamp


def _runtime_root() -> Path:
    return Path(os.environ.get("SPOT_V4_RUNTIME_ROOT", str(DEFAULT_RUNTIME_ROOT))).absolute()


def _latest_causal_discovery_context(symbol: str, current_value: Any) -> dict[str, Any]:
    current = _timestamp(current_value)
    if current is None or not symbol:
        return {}
    discovery_root = _runtime_root() / "discovery"
    try:
        runs = sorted((path for path in discovery_root.glob("run_*") if path.is_dir()), reverse=True)[:MAX_DISCOVERY_RUNS]
    except OSError:
        return {}

    needle = f'"symbol": "{symbol}"'
    for run in runs:
        scan = run / "scan_incremental_v3_3.jsonl"
        if not scan.is_file():
            continue
        try:
            with scan.open("r", encoding="utf-8") as handle:
                for raw in handle:
                    if needle not in raw:
                        continue
                    payload = json.loads(raw)
                    main = payload.get("main") if isinstance(payload, Mapping) else None
                    if not isinstance(main, Mapping):
                        continue
                    as_of = _timestamp(main.get("snapshot_as_of"))
                    if as_of is None or as_of > current:
                        continue
                    return dict(main)
        except (OSError, json.JSONDecodeError):
            continue
    return {}


def _event_key(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _bridge_context(event: Mapping[str, Any], observation: Mapping[str, Any], current_value: Any) -> dict[str, Any]:
    symbol = str(observation.get("symbol") or event.get("symbol") or "").upper()
    main = _latest_causal_discovery_context(symbol, current_value)
    if not main:
        return {}
    smc = main.get("smc_confluence") if isinstance(main.get("smc_confluence"), Mapping) else {}
    setup = smc.get("setup_structure") if isinstance(smc.get("setup_structure"), Mapping) else {}
    internal = smc.get("internal_execution") if isinstance(smc.get("internal_execution"), Mapping) else {}

    channel: Mapping[str, Any] = {}
    timeframe = None
    if bool(setup.get("fresh_bullish_choch_then_bos")):
        channel = setup
        timeframe = "15m"
    elif bool(internal.get("fresh_bullish_choch_then_bos")):
        channel = internal
        timeframe = "5m"

    choch = _event_key(channel.get("bullish_choch"))
    bos = _event_key(channel.get("bullish_bos_after_choch"))
    feature_snapshot = main.get("feature_snapshot") if isinstance(main.get("feature_snapshot"), Mapping) else {}
    pre_pump = feature_snapshot.get("pre_pump_structure") if isinstance(feature_snapshot.get("pre_pump_structure"), Mapping) else {}
    support_resistance = main.get("support_resistance") if isinstance(main.get("support_resistance"), Mapping) else {}
    room_pct = pre_pump.get("room_pct")
    if room_pct is None:
        room_pct = support_resistance.get("nearest_resistance_room_pct")
    support_valid = pre_pump.get("support_maturity_gate_pass")
    if support_valid is None:
        support_valid = support_resistance.get("support_maturity_gate_pass")
    blockers = list(pre_pump.get("blockers") or main.get("plan_blockers") or main.get("blockers") or [])

    return {
        "snapshot_as_of": main.get("snapshot_as_of"),
        "main_status": main.get("status"),
        "failed_stage": main.get("failed_stage"),
        "timeframe": timeframe,
        "choch": dict(choch),
        "bos": dict(bos),
        "room_pct": room_pct,
        "support_valid": support_valid,
        "blockers": blockers,
        "execution_readiness_score": pre_pump.get("execution_readiness_score") or smc.get("execution_readiness_score"),
        "execution_readiness_min": pre_pump.get("execution_readiness_min") or smc.get("minimum_score"),
    }


def _structure_lines(event: Mapping[str, Any], current_value: Any) -> list[str]:
    choch_tf = _structure_value(event, "first_choch_tf", "first_choch_tf")
    choch_at_raw = _structure_value(event, "first_choch_at", "first_choch_at")
    bos_tf = _structure_value(event, "first_bos_tf", "first_bos_tf")
    bos_at_raw = _structure_value(event, "first_bos_at", "first_bos_at")
    trigger_tf = event.get("entry_trigger_tf") or event.get("trigger_timeframe") or _structure_value(event, "entry_trigger_tf", "entry_trigger_tf")
    trigger_type = event.get("entry_trigger_type") or event.get("trigger_source") or _structure_value(event, "entry_trigger_type", "entry_trigger_type")
    trigger_at_raw = event.get("entry_trigger_at") or event.get("trigger_at") or _structure_value(event, "entry_trigger_at", "entry_trigger_at")

    choch_at = _causal_at_or_none(choch_at_raw, current_value)
    bos_at = _causal_at_or_none(bos_at_raw, current_value)
    trigger_at = _causal_at_or_none(trigger_at_raw, current_value)

    lines: list[str] = []
    if choch_tf and choch_at is not None:
        lines.append(f"CHoCH {str(choch_tf).upper():<4}: {_display_time(choch_at)}")
    if bos_tf and bos_at is not None:
        lines.append(f"BOS {str(bos_tf).upper():<6}: {_display_time(bos_at)}")
    if trigger_tf and trigger_type and trigger_at is not None:
        label = str(trigger_type).replace("_", " ")
        lines.append(f"Trigger {str(trigger_tf).upper()}: {label} • {_display_time(trigger_at)}")
    if not lines:
        lines.append("Struktur causal: BELUM TERSEDIA")
    return lines


def _bridge_wait_reason(context: Mapping[str, Any]) -> Optional[str]:
    blockers = {str(item) for item in context.get("blockers", [])}
    if "EXECUTION_READINESS_BELOW_MIN" in blockers:
        score = context.get("execution_readiness_score")
        minimum = context.get("execution_readiness_min")
        if score is not None and minimum is not None:
            return f"Struktur terbentuk; execution readiness {score}/{minimum}, belum memenuhi minimum."
        return "Struktur terbentuk; execution readiness belum memenuhi minimum."
    if any("ROOM" in item for item in blockers) or context.get("room_pct") == 0:
        return "Struktur terbentuk, tetapi room ke resistance belum cukup untuk entry baru."
    if "FRESH_SETUP_BULLISH_CHOCH_BOS_REQUIRED" in blockers:
        return "Menunggu fresh CHoCH→BOS pada setup 15M."
    return None


def _wait_reason(event: Mapping[str, Any], state: str, bridge: Mapping[str, Any] | None = None) -> str:
    for key in ("telegram_wait_reason", "wait_reason_human", "presentation_reason"):
        value = event.get(key)
        if value not in (None, ""):
            return str(value)
    if bridge:
        bridged = _bridge_wait_reason(bridge)
        if bridged:
            return bridged
    if state == "V4_ARMED":
        return "Menunggu konfirmasi akhir / retest / acceptance."
    if state == "V4_WATCH":
        return "Menunggu struktur dan trigger entry yang valid."
    return "-"


def format_monitoring_context(event: Mapping[str, Any], observation: Mapping[str, Any], *, hm_score: float, structure_text: str, room: Any, support_valid: bool) -> str:
    state = str(event.get("state") or "V4_WATCH")
    detection_at = observation.get("first_discovered_at") or observation.get("checkpoint_at")
    current_at = observation.get("last_observed_at") or event.get("observed_at")
    lane = _candidate_value(event, "lane", "candidate_lane", "watch_lane")
    strategy = _candidate_value(event, "strategy", "strategy_family", "candidate_strategy")
    profile = _candidate_value(event, "rise_profile", "profile", "candidate_profile")
    move_pct = _move_pct(observation.get("checkpoint_price"), observation.get("last_price"))
    bridge = _bridge_context(event, observation, current_at)
    rendered_event = dict(event)
    tf = bridge.get("timeframe") if bridge else None
    choch = bridge.get("choch") if isinstance(bridge.get("choch"), Mapping) else {}
    bos = bridge.get("bos") if isinstance(bridge.get("bos"), Mapping) else {}
    if tf and choch and bos:
        rendered_event.setdefault("first_choch_tf", tf)
        rendered_event.setdefault("first_choch_at", choch.get("event_at"))
        rendered_event.setdefault("first_bos_tf", tf)
        rendered_event.setdefault("first_bos_at", bos.get("event_at"))
        if structure_text == "BELUM MATANG":
            structure_text = f"CHOCH→BOS {str(tf).upper()} TERKONFIRMASI"
    if bridge.get("room_pct") is not None:
        room = bridge.get("room_pct")
    if bridge.get("support_valid") is not None:
        support_valid = bool(bridge.get("support_valid"))
    lines = [
        "🚀 PEMANTAUAN AWAL", "", _display_symbol(observation.get("symbol") or event.get("symbol")),
        f"Status: {_status_label(state)}", "", "📍 DETEKSI AWAL",
        f"Harga : {_number(observation.get('checkpoint_price'))}", f"Waktu : {_display_time(detection_at)}", "",
        "📊 KONDISI SEKARANG", f"Harga : {_number(observation.get('last_price'))}", f"Move  : {_pct(move_pct)}",
        f"Umur  : {_age_text(detection_at, current_at)}", f"Update: {_display_time(current_at)}", "", "🔎 SETUP",
        f"Lifecycle: {_lifecycle(state)}",
    ]
    if lane:
        lines.append(f"Lane     : {lane}")
    if strategy:
        lines.append(f"Strategy : {strategy}")
    if profile:
        lines.append(f"Profile  : {profile}")
    lines.extend([
        "", "Struktur:", *_structure_lines(rendered_event, current_at), "",
        f"HM score awal: {hm_score:.1f}/100", f"Struktur     : {structure_text}",
        f"Room         : {_pct(room) if room is not None else 'BELUM TERSEDIA'}",
        f"Support      : {'VALID' if support_valid else 'BELUM VALID'}", "", "Signal entry: BELUM",
        f"Menunggu: {_wait_reason(rendered_event, state, bridge)}", "", "⚠️ Pemantauan, bukan signal entry.",
    ])
    return "\n".join(lines)


__all__ = ["DISCOVERY_CONTEXT_BRIDGE", "PRESENTATION_CONTRACT", "PRESENTATION_VERSION", "format_monitoring_context"]
