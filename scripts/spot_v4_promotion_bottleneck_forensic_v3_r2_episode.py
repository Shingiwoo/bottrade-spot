from __future__ import annotations

"""Exact episode identity for Promotion Bottleneck Forensic V3 R2."""

from datetime import UTC, datetime
import math
from typing import Any, Mapping, Optional

import pandas as pd

PRIMARY = ("TUTUSDT", "REDUSDT", "LAUSDT", "XAIUSDT")
CONTROLS = ("ACEUSDT", "EDENUSDT", "GPSUSDT", "ONGUSDT", "OPNUSDT")
DEFAULT_SYMBOLS = PRIMARY + CONTROLS

FROZEN_PRIMARY = {
    "TUTUSDT": {
        "observation_id": "TUTUSDT:20260805T2200Z",
        "historical_max_move_reference": 11.10,
        "legacy_pre4_generation_reference": 5,
    },
    "REDUSDT": {
        "observation_id": "REDUSDT:20260806T0200Z",
        "historical_max_move_reference": 28.36,
        "legacy_pre4_generation_reference": 5,
    },
    "LAUSDT": {
        "observation_id": "LAUSDT:20260806T0600Z",
        "historical_max_move_reference": 18.16,
        "legacy_pre4_generation_reference": 12,
    },
    "XAIUSDT": {
        "observation_id": "XAIUSDT:20260805T1600Z",
        "historical_max_move_reference": 6.01,
        "legacy_pre4_generation_reference": 9,
    },
}


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def fnum(value: Any) -> Optional[float]:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def ts(value: Any) -> Optional[datetime]:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    try:
        stamp = pd.Timestamp(value)
    except Exception:
        return None
    if pd.isna(stamp):
        return None
    stamp = stamp.tz_localize("UTC") if stamp.tzinfo is None else stamp.tz_convert("UTC")
    return stamp.to_pydatetime()


def _anchor(row: Mapping[str, Any], selection: Mapping[str, Any]) -> dict[str, Any]:
    discovered = ts(row.get("first_discovered_at"))
    watch = ts(row.get("first_watch_at"))
    armed = ts(row.get("first_armed_at"))
    ready = ts(row.get("first_ready_at"))
    checkpoint = ts(row.get("checkpoint_at"))
    first_4 = ts(row.get("first_4pct_at"))
    anchor_at = discovered or watch or armed or checkpoint
    return {
        "symbol": str(row.get("symbol") or "").upper(),
        "observation_id": row.get("observation_id"),
        "anchor_at": anchor_at.isoformat() if anchor_at else None,
        "checkpoint_at": checkpoint.isoformat() if checkpoint else None,
        "first_discovered_at": discovered.isoformat() if discovered else None,
        "first_watch_at": watch.isoformat() if watch else None,
        "first_armed_at": armed.isoformat() if armed else None,
        "first_ready_at": ready.isoformat() if ready else None,
        "first_4pct_at": first_4.isoformat() if first_4 else None,
        "max_forward_return_pct": fnum(row.get("max_forward_return_pct")),
        "min_forward_return_pct": fnum(row.get("min_forward_return_pct")),
        "selection": dict(selection),
        "episode_fields_from_single_observation": True,
    }


def coherent_tracker_anchors(rows: list[Mapping[str, Any]], symbols: tuple[str, ...]) -> dict[str, dict[str, Any]]:
    """Select exact frozen primary IDs and one intact control row; never merge fields."""
    grouped = {symbol: [] for symbol in symbols}
    for row in rows:
        symbol = str(row.get("symbol") or "").upper()
        if symbol in grouped and row.get("observation_id"):
            grouped[symbol].append(row)

    result: dict[str, dict[str, Any]] = {}
    for symbol in symbols:
        candidates = grouped.get(symbol) or []
        if symbol in FROZEN_PRIMARY:
            expected = str(FROZEN_PRIMARY[symbol]["observation_id"])
            exact = [row for row in candidates if str(row.get("observation_id")) == expected]
            if len(exact) != 1:
                result[symbol] = {
                    "symbol": symbol,
                    "expected_observation_id": expected,
                    "error": "FROZEN_PRIMARY_OBSERVATION_ID_NOT_RESOLVED",
                    "candidate_count": len(exact),
                }
                continue
            selected = exact[0]
            result[symbol] = _anchor(selected, {
                "method": "FROZEN_PRIMARY_OBSERVATION_ID_R2",
                "identity_only": True,
                "expected_observation_id": expected,
                "identity_match": True,
                "historical_max_move_reference": FROZEN_PRIMARY[symbol]["historical_max_move_reference"],
                "legacy_pre4_generation_reference": FROZEN_PRIMARY[symbol]["legacy_pre4_generation_reference"],
                "observed_current_max_move": fnum(selected.get("max_forward_return_pct")),
            })
            continue

        completed = [row for row in candidates if ts(row.get("checkpoint_at")) is not None]
        completed.sort(key=lambda row: ts(row.get("checkpoint_at")) or datetime.min.replace(tzinfo=UTC))
        if completed:
            result[symbol] = _anchor(completed[-1], {
                "method": "LATEST_COHERENT_CONTROL_OBSERVATION_R2",
                "identity_only": True,
                "identity_match": True,
            })
    return result
