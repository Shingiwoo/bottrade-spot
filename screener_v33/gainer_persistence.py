from __future__ import annotations

import json
import os
import tempfile
import threading
from pathlib import Path
from typing import Any, Iterable, Optional

import pandas as pd

from .config import CONFIG

_MUTEX = threading.RLock()


def _path() -> Path:
    return Path(
        os.environ.get(
            "SCREENER_GAINER_PERSISTENCE_STORE",
            str(Path(".screener_state") / "gainer_persistence_v3335.json"),
        )
    )


def _load(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(payload, dict):
            payload.setdefault("symbols", {})
            return payload
    except (OSError, json.JSONDecodeError):
        pass
    return {"schema_version": "1.0.0", "symbols": {}}


def _save(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, ensure_ascii=False, sort_keys=True)
        os.replace(temporary, path)
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass


def update_gainer_persistence(
    candidates: Iterable[dict[str, Any]],
    *,
    observed_at: Optional[pd.Timestamp] = None,
    path: Optional[Path] = None,
) -> dict[str, dict[str, Any]]:
    """Persist rank/change/price continuity without deleting prior evidence.

    The store is deliberately advisory: first appearance remains discoverable,
    while READY promotion may require a second consecutive observation.
    """
    path = path or _path()
    now = observed_at or pd.Timestamp.now(tz="UTC")
    if now.tzinfo is None:
        now = now.tz_localize("UTC")
    else:
        now = now.tz_convert("UTC")
    rows = list(candidates)
    max_gap = float(CONFIG.get("GAINER_PERSISTENCE_MAX_GAP_MINUTES", 45))
    history_limit = int(CONFIG.get("GAINER_PERSISTENCE_HISTORY_LIMIT", 20))
    result: dict[str, dict[str, Any]] = {}

    with _MUTEX:
        state = _load(path)
        symbols = state.setdefault("symbols", {})
        for rank, ticker in enumerate(rows, 1):
            symbol = str(ticker.get("symbol", "")).upper()
            if not symbol:
                continue
            change = float(ticker.get("priceChangePercent", 0.0) or 0.0)
            price = float(ticker.get("lastPrice", 0.0) or 0.0)
            previous = symbols.get(symbol) if isinstance(symbols.get(symbol), dict) else {}
            previous_at_raw = previous.get("last_seen_at")
            previous_at = None
            if previous_at_raw:
                try:
                    previous_at = pd.Timestamp(previous_at_raw)
                    if previous_at.tzinfo is None:
                        previous_at = previous_at.tz_localize("UTC")
                    else:
                        previous_at = previous_at.tz_convert("UTC")
                except (TypeError, ValueError):
                    previous_at = None
            gap_minutes = (
                (now - previous_at).total_seconds() / 60.0
                if previous_at is not None else None
            )
            consecutive = (
                int(previous.get("consecutive_scans", 0) or 0) + 1
                if gap_minutes is not None and 0 <= gap_minutes <= max_gap
                else 1
            )
            previous_change = previous.get("change_24h_pct")
            previous_price = previous.get("price")
            change_acceleration = (
                change - float(previous_change)
                if previous_change is not None else None
            )
            price_return = (
                (price / float(previous_price) - 1.0) * 100.0
                if previous_price not in (None, 0, 0.0) and price > 0 else None
            )
            observation = {
                "observed_at": now.isoformat(),
                "rank": rank,
                "change_24h_pct": round(change, 6),
                "price": round(price, 12),
            }
            history = list(previous.get("history", []) or [])
            history.append(observation)
            history = history[-history_limit:]
            current = {
                "symbol": symbol,
                "first_seen_at": previous.get("first_seen_at") or now.isoformat(),
                "last_seen_at": now.isoformat(),
                "rank": rank,
                "previous_rank": previous.get("rank"),
                "consecutive_scans": consecutive,
                "change_24h_pct": round(change, 6),
                "previous_change_24h_pct": previous_change,
                "change_acceleration_pp": (
                    round(change_acceleration, 6)
                    if change_acceleration is not None else None
                ),
                "price": round(price, 12),
                "previous_price": previous_price,
                "price_return_since_previous_scan_pct": (
                    round(price_return, 6) if price_return is not None else None
                ),
                "gap_minutes": round(gap_minutes, 4) if gap_minutes is not None else None,
                "history": history,
            }
            symbols[symbol] = current
            result[symbol] = dict(current)
        state["schema_version"] = "1.0.0"
        state["updated_at"] = now.isoformat()
        _save(path, state)
    return result


__all__ = ["update_gainer_persistence"]
