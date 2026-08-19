from __future__ import annotations

"""Episode identity helpers for Promotion Bottleneck Forensic V3 R1."""

from datetime import UTC, datetime
import math
from typing import Any, Mapping, Optional

import pandas as pd

PRIMARY = ("TUTUSDT", "REDUSDT", "LAUSDT", "XAIUSDT")
CONTROLS = ("ACEUSDT", "EDENUSDT", "GPSUSDT", "ONGUSDT", "OPNUSDT")
DEFAULT_SYMBOLS = PRIMARY + CONTROLS
DEFAULT_TOLERANCE = 1.0
FROZEN = {
    "TUTUSDT": {
        "observation_id": "TUTUSDT:20260805T2200Z",
        "max_move": 11.10,
        "pre4_generations": 5,
    },
    "REDUSDT": {"max_move": 28.36, "pre4_generations": 5},
    "LAUSDT": {"max_move": 18.16, "pre4_generations": 12},
    "XAIUSDT": {"max_move": 6.01, "pre4_generations": 9},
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


def parse_episode_ids(tokens: list[str]) -> dict[str, str]:
    result: dict[str, str] = {}
    for token in tokens:
        if "=" not in token:
            raise RuntimeError(f"EPISODE_ID_INVALID:{token}")
        symbol, observation_id = token.split("=", 1)
        symbol, observation_id = symbol.strip().upper(), observation_id.strip()
        if not symbol or not observation_id:
            raise RuntimeError(f"EPISODE_ID_INVALID:{token}")
        result[symbol] = observation_id
    return result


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


def coherent_tracker_anchors(
    rows: list[Mapping[str, Any]],
    symbols: tuple[str, ...],
    *,
    explicit: Mapping[str, str] | None = None,
    tolerance: float = DEFAULT_TOLERANCE,
) -> dict[str, dict[str, Any]]:
    """Select one intact row per symbol; never field-wise merge observations."""
    overrides = {str(k).upper(): str(v) for k, v in amap(explicit).items()}
    grouped = {symbol: [] for symbol in symbols}
    for row in rows:
        symbol = str(row.get("symbol") or "").upper()
        if symbol in grouped and row.get("observation_id"):
            grouped[symbol].append(row)

    result: dict[str, dict[str, Any]] = {}
    for symbol in symbols:
        candidates = grouped.get(symbol) or []
        if not candidates:
            continue

        if symbol in overrides:
            exact = [r for r in candidates if str(r.get("observation_id")) == overrides[symbol]]
            if len(exact) != 1:
                result[symbol] = {
                    "symbol": symbol,
                    "error": "EXPLICIT_EPISODE_NOT_FOUND",
                    "expected_observation_id": overrides[symbol],
                }
            else:
                result[symbol] = _anchor(exact[0], {
                    "method": "EXPLICIT_OBSERVATION_ID",
                    "identity_only": True,
                    "identity_match": True,
                })
            continue

        frozen = FROZEN.get(symbol)
        if frozen:
            frozen_observation_id = str(frozen.get("observation_id") or "")
            if frozen_observation_id:
                exact = [r for r in candidates if str(r.get("observation_id")) == frozen_observation_id]
                if len(exact) == 1:
                    result[symbol] = _anchor(exact[0], {
                        "method": "FROZEN_PRIMARY_OBSERVATION_ID",
                        "identity_only": True,
                        "identity_match": True,
                        "expected_observation_id": frozen_observation_id,
                        "expected_historical_max_move": float(frozen["max_move"]),
                        "observed_current_max_move": fnum(exact[0].get("max_forward_return_pct")),
                    })
                    continue
                result[symbol] = {
                    "symbol": symbol,
                    "error": "FROZEN_OBSERVATION_ID_DUPLICATE" if len(exact) > 1 else "FROZEN_OBSERVATION_ID_NOT_FOUND",
                    "expected_observation_id": frozen_observation_id,
                }
                continue

            expected = float(frozen["max_move"])
            scored = []
            for row in candidates:
                move = fnum(row.get("max_forward_return_pct"))
                checkpoint = ts(row.get("checkpoint_at"))
                if move is None or checkpoint is None or ts(row.get("first_4pct_at")) is None:
                    continue
                scored.append((abs(move - expected), checkpoint, row))
            scored.sort(key=lambda x: (x[0], x[1]))
            if not scored:
                result[symbol] = {
                    "symbol": symbol,
                    "error": "FROZEN_EPISODE_FINGERPRINT_NOT_FOUND",
                    "expected_max_move": expected,
                    "nearest_delta": None,
                }
                continue

            delta, _checkpoint, selected = scored[0]
            ambiguous = len(scored) > 1 and abs(scored[0][0] - scored[1][0]) <= 1e-9
            result[symbol] = _anchor(selected, {
                "method": "FROZEN_PRIMARY_OUTCOME_FINGERPRINT",
                "identity_only": True,
                "identity_match": bool(delta <= tolerance and not ambiguous),
                "fingerprint_ambiguous": ambiguous,
                "expected_max_move": expected,
                "observed_max_move": fnum(selected.get("max_forward_return_pct")),
                "delta": round(delta, 6),
                "tolerance": tolerance,
            })
            continue

        # Controls remain support-only unless an exact observation_id is supplied.
        completed = [r for r in candidates if ts(r.get("checkpoint_at")) is not None]
        completed.sort(key=lambda r: ts(r.get("checkpoint_at")) or datetime.min.replace(tzinfo=UTC))
        if completed:
            result[symbol] = _anchor(completed[-1], {
                "method": "LATEST_COHERENT_CONTROL_OBSERVATION",
                "identity_only": True,
                "identity_match": True,
            })
    return result
