from __future__ import annotations

"""Persistent setup-episode identity for Strategy Matrix shadow candidates.

Research-only.  The episode groups repeated detections of the same matrix
hypothesis without turning each generation/detection into a new signal.  It
does not create READY state, Telegram messages, paper orders, or live orders.
"""

from datetime import UTC, datetime
import hashlib
import json
from typing import Any, Iterable, Mapping

MODEL = "PERSISTENT_SETUP_EPISODE_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"

ACTIVE_EPISODE_STATES = frozenset(
    {
        "ACTIVE",
        "WAIT_ENTRY",
        "ENTRY_MISSED_WAIT_RETEST",
        "FILLED",
        "RUNNER_ACTIVE",
    }
)
TERMINAL_REASONS = frozenset(
    {
        "THESIS_INVALIDATED",
        "STRUCTURAL_RESET_CONFIRMED",
        "TARGET_TERMINAL",
        "RUNNER_TERMINAL",
        "MODE_SPECIFIC_TERMINAL",
        "RESEARCH_MANUAL_CLOSE",
    }
)

# Research clustering caps only.  They are NOT automatic terminal timers.
# The values intentionally allow the long-wait positive fixtures referenced
# by the V1 contract (e.g. multi-hour MEDIUM/SWING waits).
LANE_CONTINUITY_GAP_MINUTES = {
    "FAST": 360.0,
    "MEDIUM": 1440.0,
    "SWING": 4320.0,
}

# V1 does not silently merge different strategy families.  Future compatible
# family mappings must be explicit here and tested before use.
COMPATIBLE_FAMILY_MAP: dict[str, frozenset[str]] = {}


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    text = str(value).strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def utc_iso(value: Any) -> str:
    stamp = _ts(value)
    if stamp is None:
        raise ValueError(f"TIMESTAMP_INVALID:{value}")
    return stamp.isoformat().replace("+00:00", "Z")


def matrix_cell_parts(cell: str) -> tuple[str, str]:
    value = str(cell or "").upper()
    for lane in ("FAST", "MEDIUM", "SWING"):
        prefix = lane + "_"
        if value.startswith(prefix):
            family = value[len(prefix):]
            if family:
                return lane, family
    raise ValueError(f"MATRIX_CELL_INVALID:{cell}")


def normalized_setup_family(cell_or_family: str) -> str:
    value = str(cell_or_family or "").upper()
    if value.startswith(("FAST_", "MEDIUM_", "SWING_")):
        _, value = matrix_cell_parts(value)
    aliases = {
        "REVERSAL_EXHAUSTION": "REVERSAL_EXHAUSTION",
        "REVERSAL_RECLAIM": "REVERSAL_RECLAIM",
        "TREND_FOLLOWING": "TREND_FOLLOWING",
    }
    return aliases.get(value, value)


def strategy_id_for_cell(cell: str) -> str:
    lane, family = matrix_cell_parts(cell)
    return f"STRATEGY_MATRIX_V1_{lane}_{normalized_setup_family(family)}"


def families_compatible(left: str, right: str) -> bool:
    a = normalized_setup_family(left)
    b = normalized_setup_family(right)
    if a == b:
        return True
    return b in COMPATIBLE_FAMILY_MAP.get(a, frozenset()) or a in COMPATIBLE_FAMILY_MAP.get(
        b, frozenset()
    )


def stable_episode_id(
    *,
    strategy_id: str,
    symbol: str,
    normalized_family: str,
    first_member_detection_id: str,
) -> str:
    payload = "|".join(
        (
            str(strategy_id).upper(),
            str(symbol).upper(),
            normalized_setup_family(normalized_family),
            str(first_member_detection_id),
        )
    )
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:24]
    return f"EP-{digest}"


def continuity_gap_minutes(lanes: Iterable[str]) -> float:
    values = [
        LANE_CONTINUITY_GAP_MINUTES[str(lane).upper()]
        for lane in lanes
        if str(lane).upper() in LANE_CONTINUITY_GAP_MINUTES
    ]
    return max(values) if values else LANE_CONTINUITY_GAP_MINUTES["MEDIUM"]


def _active(episode: Mapping[str, Any]) -> bool:
    state = str(episode.get("episode_state") or "ACTIVE").upper()
    return state in ACTIVE_EPISODE_STATES


def find_compatible_episode(
    episodes: Iterable[Mapping[str, Any]],
    *,
    strategy_id: str,
    symbol: str,
    side: str,
    family: str,
    lane: str,
    detected_at: Any,
) -> dict[str, Any] | None:
    detected = _ts(detected_at)
    if detected is None:
        raise ValueError("DETECTION_TIMESTAMP_INVALID")
    candidates: list[tuple[datetime, dict[str, Any]]] = []
    for raw in episodes:
        episode = dict(raw)
        if not _active(episode):
            continue
        if str(episode.get("strategy_id") or "").upper() != str(strategy_id).upper():
            continue
        if str(episode.get("symbol") or "").upper() != str(symbol).upper():
            continue
        if str(episode.get("side") or "LONG").upper() != str(side).upper():
            continue
        family_set = episode.get("family_set") or [episode.get("normalized_setup_family")]
        if not any(families_compatible(family, item) for item in family_set if item):
            continue
        last_seen = _ts(episode.get("last_seen_at"))
        if last_seen is None or detected < last_seen:
            continue
        gap = (detected - last_seen).total_seconds() / 60.0
        lane_set = {str(item).upper() for item in (episode.get("lane_set") or []) if item}
        lane_set.add(str(lane).upper())
        if gap > continuity_gap_minutes(lane_set):
            continue
        candidates.append((last_seen, episode))
    if not candidates:
        return None
    candidates.sort(key=lambda pair: pair[0], reverse=True)
    return candidates[0][1]


def open_episode(
    *,
    strategy_id: str,
    symbol: str,
    side: str,
    family: str,
    lane: str,
    detection_id: str,
    detected_at: Any,
) -> dict[str, Any]:
    normalized_family = normalized_setup_family(family)
    at = utc_iso(detected_at)
    episode_id = stable_episode_id(
        strategy_id=strategy_id,
        symbol=symbol,
        normalized_family=normalized_family,
        first_member_detection_id=detection_id,
    )
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "episode_id": episode_id,
        "setup_episode_id": episode_id,
        "strategy_id": str(strategy_id).upper(),
        "symbol": str(symbol).upper(),
        "side": str(side).upper(),
        "normalized_setup_family": normalized_family,
        "first_member_detection_id": str(detection_id),
        "member_detection_ids": [str(detection_id)],
        "opened_at": at,
        "last_seen_at": at,
        "lane_set": [str(lane).upper()],
        "family_set": [normalized_family],
        "episode_state": "ACTIVE",
        "entry_plan_id": None,
        "entry_plan_created_at": None,
        "replacement_count": 0,
        "terminal_reason": None,
        "generation_count": 1,
        "selection_uses_outcome": False,
        "market_fetch": False,
    }


def update_episode(
    episode: Mapping[str, Any],
    *,
    detection_id: str,
    detected_at: Any,
    family: str,
    lane: str,
) -> dict[str, Any]:
    updated = json.loads(json.dumps(dict(episode)))
    if not _active(updated):
        raise ValueError("EPISODE_TERMINAL")
    detected = _ts(detected_at)
    last_seen = _ts(updated.get("last_seen_at"))
    if detected is None or last_seen is None or detected < last_seen:
        raise ValueError("EPISODE_TIME_REGRESSION")
    detection_id = str(detection_id)
    members = [str(item) for item in (updated.get("member_detection_ids") or [])]
    if detection_id not in members:
        members.append(detection_id)
    updated["member_detection_ids"] = members
    updated["last_seen_at"] = utc_iso(detected)
    lanes = {str(item).upper() for item in (updated.get("lane_set") or []) if item}
    lanes.add(str(lane).upper())
    updated["lane_set"] = sorted(lanes)
    families = {
        normalized_setup_family(item)
        for item in (updated.get("family_set") or [])
        if item
    }
    families.add(normalized_setup_family(family))
    updated["family_set"] = sorted(families)
    updated["generation_count"] = len(members)
    return updated


def bind_entry_plan(
    episode: Mapping[str, Any],
    *,
    entry_plan_id: str,
    created_at: Any,
    replace: bool = False,
) -> dict[str, Any]:
    updated = json.loads(json.dumps(dict(episode)))
    existing = updated.get("entry_plan_id")
    if existing and not replace:
        if str(existing) != str(entry_plan_id):
            raise ValueError("EPISODE_PLAN_ALREADY_FROZEN")
        return updated
    if existing and str(existing) != str(entry_plan_id):
        updated["replacement_count"] = int(updated.get("replacement_count") or 0) + 1
    updated["entry_plan_id"] = str(entry_plan_id)
    updated["entry_plan_created_at"] = utc_iso(created_at)
    updated["episode_state"] = "WAIT_ENTRY"
    return updated


def terminalize_episode(
    episode: Mapping[str, Any],
    *,
    reason: str,
    terminal_at: Any,
) -> dict[str, Any]:
    value = str(reason).upper()
    if value not in TERMINAL_REASONS:
        raise ValueError(f"TERMINAL_REASON_UNSUPPORTED:{reason}")
    updated = json.loads(json.dumps(dict(episode)))
    updated["episode_state"] = "TERMINAL"
    updated["terminal_reason"] = value
    updated["terminal_at"] = utc_iso(terminal_at)
    return updated


def episode_contract() -> dict[str, Any]:
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "stable_identity_fields": [
            "strategy_id",
            "symbol",
            "normalized_setup_family",
            "first_member_detection_id",
        ],
        "generation_is_not_new_signal": True,
        "symbol_only_dedup": False,
        "compatible_family_mapping": {
            key: sorted(value) for key, value in COMPATIBLE_FAMILY_MAP.items()
        },
        "continuity_gap_is_clustering_only_not_terminal": True,
        "selection_uses_outcome": False,
        "market_fetch": False,
    }


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "EXECUTION_EFFECT",
    "ACTIVE_EPISODE_STATES",
    "TERMINAL_REASONS",
    "LANE_CONTINUITY_GAP_MINUTES",
    "matrix_cell_parts",
    "normalized_setup_family",
    "strategy_id_for_cell",
    "stable_episode_id",
    "find_compatible_episode",
    "open_episode",
    "update_episode",
    "bind_entry_plan",
    "terminalize_episode",
    "episode_contract",
]
