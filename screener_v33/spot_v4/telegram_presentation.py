from __future__ import annotations

"""Canonical user-facing Telegram presentation adapter for SPOT V4.

This module is presentation/delivery only. It does not create READY, alter any
risk/room/SMC/anti-chase threshold, or enable exchange orders.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
import math
import os
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Optional
from zoneinfo import ZoneInfo

from screener_v33 import high_mover_telegram as hm
from screener_v33.spot_v4 import telegram_monitoring_context_v5 as monitoring_v5
from screener_v33.spot_v4.telegram_public_episode_gate_v1 import (
    active_public_owner_for_stage_event,
)

BASE_PRESENTATION_VERSION = "HM_TELEGRAM_INDONESIAN_SIMPLE_V4"
PRESENTATION_VERSION = monitoring_v5.PRESENTATION_VERSION
STRICT_FIREWALL_VERSION = "HM_TELEGRAM_STRICT_SIMPLE_V5_R1"
PRESENTATION_CONTRACT = "INDONESIAN_SIMPLE_V5_MONITORING_CONTEXT_WITH_STRICT_FIREWALL_V5_R1"
RUNTIME_PRESENTATION_PATCH = "SPOT_V4_RC1_TELEGRAM_MONITORING_CONTEXT_V5"
TELEGRAM_TIMEZONE = "Asia/Jakarta"
WIB = ZoneInfo(TELEGRAM_TIMEZONE)

EARLY_FAMILY = "HM_EARLY_WATCH"
READY_FAMILY = "HM_SMC_CONFIRMED"
SYSTEM_FAMILY = "SYSTEM"

FORBIDDEN_EARLY_USER_TOKENS = (
    "V4 RC1 PEMANTAUAN",
    "V4 RC1 ARMED",
    "V4 RC1 PAPER READY",
    "Generation:",
    "Version: 4.0.0",
    "paper signal owner aktif",
    "HM CONTINUATION",
    "UPDATE #",
    "TRACK / WATCH ONLY",
)


@dataclass(frozen=True)
class PresentationEvent:
    family: str
    symbol: str
    episode_id: str
    text: str
    material: dict[str, Any]


def assert_canonical_contract() -> None:
    """Fail closed if the inherited base presentation/firewall drifts."""
    actual_presentation = getattr(hm, "HM_TELEGRAM_PRESENTATION_VERSION", None)
    actual_firewall = getattr(hm, "HM_TELEGRAM_STRICT_FIREWALL_VERSION", None)
    if actual_presentation != BASE_PRESENTATION_VERSION:
        raise RuntimeError(
            f"TELEGRAM_BASE_PRESENTATION_CONTRACT_DRIFT:{actual_presentation!r}!={BASE_PRESENTATION_VERSION!r}"
        )
    if actual_firewall != STRICT_FIREWALL_VERSION:
        raise RuntimeError(
            f"TELEGRAM_STRICT_FIREWALL_DRIFT:{actual_firewall!r}!={STRICT_FIREWALL_VERSION!r}"
        )


def _fnum(value: Any) -> Optional[float]:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _telegram_wib_timestamp(value: Any) -> str | None:
    """Render user-facing Telegram timestamps in WIB without mutating source data."""
    if value is None:
        return None
    if isinstance(value, datetime):
        stamp = value
    else:
        text = str(value).strip()
        if not text:
            return None
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        try:
            stamp = datetime.fromisoformat(text)
        except ValueError:
            return str(value)
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    local = stamp.astimezone(WIB)
    rendered = local.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    return f"{rendered} WIB"


def _runtime_tracker(runtime_root: Path) -> Path:
    return runtime_root / "state" / "forward_high_mover_v4.json"


def load_observations(runtime_root: Path) -> dict[str, dict[str, Any]]:
    tracker = _runtime_tracker(runtime_root)
    if not tracker.is_file():
        return {}
    return hm.canonical_observations(hm.read_forward_rows(tracker))


def _observation_for(event: Mapping[str, Any], observations: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    symbol = str(event.get("symbol") or "").upper()
    raw = observations.get(symbol)
    observation = dict(raw) if isinstance(raw, Mapping) else {}
    observation["symbol"] = symbol
    if observation.get("last_observed_at") is None and event.get("observed_at") is not None:
        observation["last_observed_at"] = event.get("observed_at")
    if observation.get("last_price") is None and event.get("entry_reference") is not None:
        observation["last_price"] = event.get("entry_reference")
    if observation.get("checkpoint_price") is None:
        observation["checkpoint_price"] = observation.get("last_price")
    return observation


def _state_status(state: str) -> str:
    if state == "V4_SHADOW_READY":
        return "READY_SIGNAL"
    if state == "V4_ARMED":
        return "ARMED"
    return "WAIT_TRIGGER"


def _risk_and_rr(entry: Optional[float], invalid: Optional[float], tp1: Optional[float]) -> tuple[Optional[float], Optional[float]]:
    if entry is None or entry <= 0 or invalid is None or invalid <= 0 or invalid >= entry:
        return None, None
    risk = entry - invalid
    risk_pct = risk / entry * 100.0
    rr = (tp1 - entry) / risk if tp1 is not None and tp1 > entry and risk > 0 else None
    return risk_pct, rr


def _record_for(event: Mapping[str, Any], observation: Mapping[str, Any]) -> dict[str, Any]:
    state = str(event.get("state") or "V4_WATCH")
    status = _state_status(state)
    record: dict[str, Any] = {
        "symbol": str(event.get("symbol") or "").upper(),
        "status": status,
        "best_mode": "PRE_PUMP_STRUCTURE_ARMED",
    }
    if isinstance(event.get("smc_confluence"), Mapping):
        record["smc_confluence"] = dict(event["smc_confluence"])
    if isinstance(event.get("support_resistance"), Mapping):
        record["support_resistance"] = dict(event["support_resistance"])
    if status != "READY_SIGNAL":
        return record

    entry_zone_raw = event.get("entry_zone")
    entry_reference = _fnum(event.get("entry_reference"))
    if isinstance(entry_zone_raw, (list, tuple)) and len(entry_zone_raw) >= 2:
        entry_low = _fnum(entry_zone_raw[0])
        entry_high = _fnum(entry_zone_raw[1])
    else:
        entry_low = entry_high = entry_reference
    invalid = _fnum(event.get("invalid_below"))
    tp1 = _fnum(event.get("tp1"))
    raw_targets = event.get("targets")
    targets: list[dict[str, Any]] = []
    if isinstance(raw_targets, list):
        for item in raw_targets:
            value = item.get("price") if isinstance(item, Mapping) else item
            price = _fnum(value)
            if price is not None and price > 0:
                targets.append({"price": price})
    if not targets and tp1 is not None and tp1 > 0:
        targets = [{"price": tp1}]

    midpoint = None
    if entry_low is not None and entry_high is not None and entry_low > 0 and entry_high >= entry_low:
        midpoint = (entry_low + entry_high) / 2.0
    risk_pct, rr = _risk_and_rr(midpoint, invalid, targets[0]["price"] if targets else tp1)
    signal_id = event.get("signal_id") or event.get("generation_id") or "-"
    canonical_signal = {
        "signal_id": signal_id,
        "entry_zone": [entry_low, entry_high],
        "invalid_below": invalid,
        "targets": targets,
        "risk_pct": risk_pct,
        "planned_rr": rr,
        "trigger_timeframe": event.get("trigger_timeframe") or "15m",
        "trigger_source": event.get("trigger_source") or "V4_CONTINUATION_ACCEPTANCE",
        "trigger_closed_at": _telegram_wib_timestamp(event.get("trigger_at") or event.get("observed_at")),
    }
    record["signal_id"] = signal_id
    record["canonical_signal"] = canonical_signal
    return record


def _profile_score(observation: Mapping[str, Any]) -> float:
    scorer = getattr(hm, "_hm_v3_immutable_profile_score", None)
    if callable(scorer):
        score, _reasons = scorer(observation)
        return float(score)
    return 0.0


def _monitoring_text(row: Mapping[str, Any], observation: Mapping[str, Any], record: Mapping[str, Any], score: float) -> str:
    sr = record.get("support_resistance") if isinstance(record.get("support_resistance"), Mapping) else {}
    room = sr.get("nearest_resistance_room_pct")
    support = bool(sr.get("support_maturity_gate_pass", False))
    structure_text = hm._hm_v4_structure_text(record)
    return monitoring_v5.format_monitoring_context(
        row,
        observation,
        hm_score=score,
        structure_text=structure_text,
        room=room,
        support_valid=support,
    )


def build_presentation_event(
    event: Mapping[str, Any],
    *,
    observations: Mapping[str, Mapping[str, Any]],
    signal_id_factory: Optional[Callable[[str, str, Any], str]] = None,
) -> PresentationEvent:
    assert_canonical_contract()
    row = dict(event)
    symbol = str(row.get("symbol") or "").upper()
    state = str(row.get("state") or "V4_WATCH")
    if state == "V4_SHADOW_READY" and not row.get("signal_id") and signal_id_factory is not None:
        row["signal_id"] = signal_id_factory(symbol, str(row.get("generation_id") or ""), row.get("trigger_at"))

    observation = _observation_for(row, observations)
    record = _record_for(row, observation)
    score = _profile_score(observation)
    decision = hm.CandidateDecision(True, score, "V4_PRESENTATION_ONLY", ("CANONICAL_PRESENTATION_REUSE",))
    episode_id = hm._episode_id(symbol, observation)

    if state == "V4_SHADOW_READY":
        family = READY_FAMILY
        text = hm.format_smc_confirmed(observation, record, decision)
    else:
        family = EARLY_FAMILY
        text = _monitoring_text(row, observation, record, score)
        for token in FORBIDDEN_EARLY_USER_TOKENS:
            if token in text:
                raise RuntimeError(f"TELEGRAM_EARLY_PRESENTATION_FIREWALL:{token}")

    material = hm._material_payload(
        family,
        observation,
        record,
        score,
        episode_id=episode_id,
    )
    material.update({
        "v4_stage": state,
        "v4_generation_id": row.get("generation_id"),
        "presentation_contract": PRESENTATION_CONTRACT,
        "presentation_version": PRESENTATION_VERSION,
        "strict_firewall_version": STRICT_FIREWALL_VERSION,
        "runtime_presentation_patch": RUNTIME_PRESENTATION_PATCH,
    })
    return PresentationEvent(
        family=family,
        symbol=symbol,
        episode_id=episode_id,
        text=text,
        material=material,
    )


def deliver_stage_events(
    events: Iterable[Mapping[str, Any]],
    *,
    runtime_root: Path,
    signal_id_factory: Optional[Callable[[str, str, Any], str]] = None,
) -> dict[str, Any]:
    """Deliver V4 stage changes through the existing canonical HM upsert path.

    READY is additionally guarded by the shared public-episode registry. If a
    different admitted strategy already published an active Entry first, this
    canonical path suppresses its duplicate publication. WATCH/ARMED behavior
    is unchanged.
    """
    assert_canonical_contract()
    enabled = hm._truthy("SPOT_V4_SHADOW_TELEGRAM_ENABLED", True)
    result: dict[str, Any] = {
        "enabled": enabled,
        "sent": 0,
        "edited": 0,
        "deduplicated": 0,
        "debounced": 0,
        "public_episode_suppressed": 0,
        "failed": 0,
        "errors": [],
        "presentation_contract": PRESENTATION_CONTRACT,
        "presentation_version": PRESENTATION_VERSION,
        "strict_firewall_version": STRICT_FIREWALL_VERSION,
        "delivery_mode": "FIRST_PUBLICATION_ONE_ENTRY_ONE_UPDATE_PER_ACTIVE_EPISODE",
    }
    if not enabled:
        return result

    observations = load_observations(runtime_root)
    state_path = runtime_root / "paper" / "telegram_delivery_v4.json"
    state = hm.load_state(state_path)
    max_events = max(0, int(os.environ.get("SPOT_V4_SHADOW_TELEGRAM_MAX_SENDS_PER_CYCLE", "5")))
    actionable = [
        dict(event) for event in events
        if str(event.get("state") or "") in {"V4_WATCH", "V4_ARMED", "V4_SHADOW_READY"}
    ][:max_events]
    run_id = "V4:" + str(actionable[0].get("observed_at") if actionable else "NO_EVENT")

    for raw in actionable:
        try:
            if str(raw.get("state") or "") == "V4_SHADOW_READY":
                existing_owner = active_public_owner_for_stage_event(
                    runtime_root=runtime_root,
                    event=raw,
                )
                if existing_owner is not None:
                    result["deduplicated"] += 1
                    result["public_episode_suppressed"] += 1
                    continue

            rendered = build_presentation_event(
                raw,
                observations=observations,
                signal_id_factory=signal_id_factory,
            )
            action, detail, _slot = hm._upsert_message(
                family=rendered.family,
                kind=rendered.family,
                symbol=rendered.symbol,
                episode_id=rendered.episode_id,
                material=rendered.material,
                message_factory=lambda _revision, text=rendered.text: text,
                state=state,
                run_dir=run_id,
                dry_run=False,
            )
            if action == "SENT":
                result["sent"] += 1
            elif action == "EDITED":
                result["edited"] += 1
            elif action == "DEDUPLICATED":
                result["deduplicated"] += 1
            elif action == "DEBOUNCED":
                result["debounced"] += 1
            elif action == "ERROR":
                result["failed"] += 1
                result["errors"].append({"symbol": rendered.symbol, "family": rendered.family, "error": detail})
        except Exception as exc:
            result["failed"] += 1
            result["errors"].append({
                "symbol": str(raw.get("symbol") or "").upper(),
                "error": f"{type(exc).__name__}:{exc}",
            })

    hm.save_state(state, state_path)
    return result


__all__ = [
    "BASE_PRESENTATION_VERSION",
    "EARLY_FAMILY",
    "FORBIDDEN_EARLY_USER_TOKENS",
    "PRESENTATION_CONTRACT",
    "PRESENTATION_VERSION",
    "READY_FAMILY",
    "RUNTIME_PRESENTATION_PATCH",
    "STRICT_FIREWALL_VERSION",
    "TELEGRAM_TIMEZONE",
    "PresentationEvent",
    "assert_canonical_contract",
    "build_presentation_event",
    "deliver_stage_events",
    "load_observations",
]
