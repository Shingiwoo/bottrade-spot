#!/usr/bin/env python3
from __future__ import annotations

"""Forward-only persistent-opportunity -> early-entry shadow.

This runner closes the missing live bridge between the persistent opportunity
state machine and the requalification-aware Entry Engine V2 research policy.
A detection opens a persistent lineage. Subsequent cycles rescan that symbol
with current *closed* Binance candles even when no new detection is emitted.

Selection contract:
- 15m/5m dynamic requalification, 1h context only;
- existing Strategy Matrix thresholds are reused unchanged;
- high confidence requires FAST_MOMENTUM + MEDIUM_MOMENTUM + MEDIUM_BREAKOUT;
- MEDIUM_MOMENTUM V1.1 owns structural invalidation;
- existing INITIAL_IMPULSE_15M 4% risk cap remains hard;
- canonical 4% room is telemetry/context only for this research shadow;
- selection never consumes future outcome.

The first invocation only creates an activation watermark. There is no
historical backfill. Candidate outcomes are attached later from closed 1m bars
(+4% vs structural invalidation, bounded to 24h).

Research-only: no canonical READY, strategy, paper, Telegram, or live-order
mutation.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime, timedelta
import importlib.util
import json
import math
import os
from pathlib import Path
import statistics
import sys
import tempfile
from typing import Any, Iterable, Mapping, Sequence
from urllib.parse import urlencode
from urllib.request import urlopen

MODEL = "SPOT_V4_PERSISTENT_OPPORTUNITY_ENTRY_FORWARD_SHADOW_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"
SELECTION_USES_OUTCOME = False
FORWARD_ONLY = True
HISTORICAL_BACKFILL = False
RISK_MODE = "INITIAL_IMPULSE_15M"
DEFAULT_RISK_CAP_PCT = 4.0
OUTCOME_HORIZON_HOURS = 24
TARGET4_PCT = 4.0
STRONG_CELLS = frozenset({"FAST_MOMENTUM", "MEDIUM_MOMENTUM", "MEDIUM_BREAKOUT"})

WATCH_NO_STRONG_MATRIX = "WATCH_NO_STRONG_MATRIX"
WATCH_SINGLE_STRONG_CELL = "WATCH_SINGLE_STRONG_CELL"
ARMED_STRONG_CONFLUENCE = "ARMED_STRONG_CONFLUENCE"
HIGH_CONFIDENCE_WAIT_GEOMETRY = "HIGH_CONFIDENCE_WAIT_GEOMETRY"
HIGH_CONFIDENCE_GEOMETRY_BLOCKED = "HIGH_CONFIDENCE_GEOMETRY_BLOCKED"
HIGH_CONFIDENCE_RISK_BLOCKED = "HIGH_CONFIDENCE_RISK_BLOCKED"
HIGH_CONFIDENCE_ENTRY_CANDIDATE_SHADOW = "HIGH_CONFIDENCE_ENTRY_CANDIDATE_SHADOW"

# These blockers belong to the canonical pending-support geometry. The V2
# counterfactual deliberately re-evaluates them for current-price initial
# expansion: room becomes context, while risk and TP1 feasibility are recomputed
# from the frozen structural invalidation and the current shadow entry.
RECOMPUTED_GEOMETRY_BLOCKER_PREFIXES = (
    "TARGET_RISK_OWNER_BLOCKED:NEAREST_RESISTANCE_ROOM_BELOW_MIN",
    "TARGET_RISK_OWNER_BLOCKED:RISK_EXCEEDS_MODE_MAX",
    "TARGET_RISK_OWNER_BLOCKED:TP1_FLOOR_EXCEEDS_MODE_CAP",
)

MUTATION_CONTRACT = {
    "ready_mutation": False,
    "strategy_mutation": False,
    "paper_mutation": False,
    "telegram_mutation": False,
    "live_order_change": False,
}


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        stamp = value
    else:
        try:
            stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except ValueError:
            return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC)


def _iso(value: Any) -> str:
    stamp = _ts(value)
    if stamp is None:
        raise ValueError(f"TIMESTAMP_INVALID:{value}")
    return stamp.isoformat().replace("+00:00", "Z")


def _pct(price: Any, reference: Any) -> float | None:
    p, r = _float(price), _float(reference)
    if p is None or r is None or r <= 0:
        return None
    return (p / r - 1.0) * 100.0


def _atomic_json(path: Path, document: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(document, handle, indent=2, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)


def _load_json(path: Path) -> dict[str, Any]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return raw if isinstance(raw, dict) else {}


def _records(path: Path) -> dict[str, dict[str, Any]]:
    rows: dict[str, dict[str, Any]] = {}
    if not path.exists():
        return rows
    for item in sorted(path.glob("*.json")):
        row = _load_json(item)
        if not row:
            continue
        detection_id = str(row.get("detection_id") or item.stem)
        rows[detection_id] = row
    return rows


def _safe_id(value: Any) -> str:
    text = str(value or "").strip()
    if not text:
        raise ValueError("ID_REQUIRED")
    return "".join(ch if ch.isalnum() or ch in "-_.:" else "_" for ch in text)


def _load_sibling(filename: str, module_name: str):
    path = Path(__file__).resolve().with_name(filename)
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"MODULE_LOAD_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    # Required for dataclasses under Python 3.12.
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _ema(values: Sequence[float], span: int = 13) -> list[float]:
    if not values:
        return []
    alpha = 2.0 / (float(span) + 1.0)
    out = [float(values[0])]
    for value in values[1:]:
        out.append(alpha * float(value) + (1.0 - alpha) * out[-1])
    return out


def _consecutive_hold(closes: Sequence[float], ema: Sequence[float], tolerance_pct: float = 0.35) -> int:
    if not closes or len(closes) != len(ema):
        return 0
    tolerance = tolerance_pct / 100.0
    count = 0
    for close, mean in zip(reversed(closes), reversed(ema)):
        if float(close) + 1e-15 < float(mean) * (1.0 - tolerance):
            break
        count += 1
    return count


def _higher_low_proxy(lows: Sequence[float]) -> bool:
    # Pure causal micro-structure proxy: the latest 3-bar low is above the
    # preceding 3-bar low. No future pivot confirmation is needed.
    if len(lows) < 6:
        return False
    prior = min(float(x) for x in lows[-6:-3])
    recent = min(float(x) for x in lows[-3:])
    return recent > prior


def _frame_values(frame: Any, column: str) -> list[float]:
    try:
        values = frame[column].tolist()
    except Exception:
        return []
    out: list[float] = []
    for value in values:
        number = _float(value)
        if number is not None:
            out.append(number)
    return out


def _one_bar_return(closes: Sequence[float]) -> float | None:
    if len(closes) < 2 or closes[-2] <= 0:
        return None
    return (closes[-1] / closes[-2] - 1.0) * 100.0


def _previous_bar_high_pct(price: float, highs: Sequence[float]) -> float | None:
    if len(highs) < 2:
        return None
    return _pct(price, highs[-2])


def _volume_accel(volumes: Sequence[float]) -> float | None:
    if len(volumes) < 9:
        return None
    baseline = [float(x) for x in volumes[-9:-1] if float(x) >= 0]
    if not baseline:
        return None
    med = statistics.median(baseline)
    return None if med <= 0 else float(volumes[-1]) / med


def build_market_facts(
    *,
    symbol: str,
    frames: Mapping[str, Any],
    btc_frames: Mapping[str, Any],
    observed_at: Any,
) -> dict[str, Any]:
    c5 = _frame_values(frames.get("5m"), "close")
    l5 = _frame_values(frames.get("5m"), "low")
    v5 = _frame_values(frames.get("5m"), "volume")
    c15 = _frame_values(frames.get("15m"), "close")
    h15 = _frame_values(frames.get("15m"), "high")
    c1h = _frame_values(frames.get("1h"), "close")
    h1h = _frame_values(frames.get("1h"), "high")
    c4h = _frame_values(frames.get("4h"), "close")
    h4h = _frame_values(frames.get("4h"), "high")
    btc1h = _frame_values(btc_frames.get("1h"), "close")
    btc4h = _frame_values(btc_frames.get("4h"), "close")

    if not c5 or not c15 or not c1h or not c4h:
        raise ValueError("MARKET_FRAMES_INCOMPLETE")

    ema5 = _ema(c5, 13)
    ema15 = _ema(c15, 13)
    price = float(c5[-1])
    coin_ret_1h = _one_bar_return(c1h)
    coin_ret_4h = _one_bar_return(c4h)
    btc_ret_1h = _one_bar_return(btc1h)
    btc_ret_4h = _one_bar_return(btc4h)
    rs1h = None if coin_ret_1h is None or btc_ret_1h is None else coin_ret_1h - btc_ret_1h
    rs4h = None if coin_ret_4h is None or btc_ret_4h is None else coin_ret_4h - btc_ret_4h
    ema5_hold = _consecutive_hold(c5, ema5)
    ema15_hold = _consecutive_hold(c15, ema15)
    above_ema5 = bool(ema5 and price >= ema5[-1])
    higher_low = _higher_low_proxy(l5)
    vs_prev1h = _previous_bar_high_pct(price, h1h)
    vs_prev4h = _previous_bar_high_pct(price, h4h)

    bos15 = False
    if len(c15) >= 9 and len(h15) >= 9:
        bos15 = c15[-1] > max(float(x) for x in h15[-9:-1])
    reclaim15 = False
    if len(c15) >= 2 and len(ema15) >= 2:
        reclaim15 = c15[-2] <= ema15[-2] and c15[-1] > ema15[-1]

    facts = {
        "symbol": str(symbol).upper(),
        "detection_at": _iso(observed_at),
        "observer_detection_age_min": 0.0,
        "fill_move_pct": 0.0,
        "ema5_hold": ema5_hold,
        "ema15_hold": ema15_hold,
        "higher_low_5m": higher_low,
        "above_ema13_5m": above_ema5,
        "dist_ema13_5m_pct": _pct(price, ema5[-1] if ema5 else None),
        "vs_prev1h_high_pct": vs_prev1h,
        "vs_prev4h_high_pct": vs_prev4h,
        "macro_available": True,
        "macro_regime": "BTC_CONTEXT_AVAILABLE",
        "btc_stress_state": None,
        "coin_ret_15m_pct": _one_bar_return(c15),
        "coin_ret_1h_pct": coin_ret_1h,
        "coin_ret_4h_pct": coin_ret_4h,
        "rs_15m_vs_btc_pp": None,
        "rs_1h_vs_btc_pp": rs1h,
        "rs_4h_vs_btc_pp": rs4h,
        "usdt_d_delta_1h_pp": None,
        "usdt_d_delta_4h_pp": None,
    }
    return {
        "observed_at": _iso(observed_at),
        "symbol": str(symbol).upper(),
        "price": price,
        "facts": facts,
        "structure": {
            "ema13_hold_5m_closed": ema5_hold,
            "ema13_hold_15m_closed": ema15_hold,
            "above_ema13_5m": above_ema5,
            "higher_low_5m_proxy": higher_low,
            "bos_15m": bos15,
            "reclaim_15m": reclaim15,
            "structure_15m": bool(ema15_hold >= 4 and ((vs_prev4h is not None and vs_prev4h >= -2.0) or bos15 or reclaim15)),
            "execution_5m": bool(above_ema5 and ema5_hold >= 1 and higher_low),
            "volume_accel_vs_prior8_median": _volume_accel(v5),
        },
        "closed_candle_only": True,
    }


def evaluate_execution(
    *,
    matched_cells: Iterable[Any],
    entry_price: Any,
    structural_invalid: Any,
    risk_cap_pct: float,
    geometry_evidence_missing: Iterable[Any] | None = None,
    room_state: Any = None,
    remaining_room_pct: Any = None,
) -> dict[str, Any]:
    normalized = {str(cell).strip().upper() for cell in matched_cells if str(cell).strip()}
    strong = tuple(sorted(normalized & STRONG_CELLS))
    count = len(strong)
    result = {
        "strong_cells": list(strong),
        "strong_cell_count": count,
        "high_confidence": count == len(STRONG_CELLS),
        "entry_price": _float(entry_price),
        "structural_invalid": _float(structural_invalid),
        "risk_cap_pct": float(risk_cap_pct),
        "risk_pct": None,
        "room_state": room_state,
        "remaining_room_pct": _float(remaining_room_pct),
        "room_gate_role": "SOFT_CONTEXT_ONLY_FOR_THIS_FORWARD_SHADOW",
        "geometry_evidence_missing": [str(x) for x in (geometry_evidence_missing or [])],
        "unresolved_geometry_blockers": [],
        "state": WATCH_NO_STRONG_MATRIX,
        "selection_uses_outcome": False,
        **MUTATION_CONTRACT,
    }
    if count == 0:
        return result
    if count == 1:
        result["state"] = WATCH_SINGLE_STRONG_CELL
        return result
    if count == 2:
        result["state"] = ARMED_STRONG_CONFLUENCE
        return result

    entry = _float(entry_price)
    invalid = _float(structural_invalid)
    if entry is None or invalid is None or entry <= 0 or invalid <= 0 or invalid >= entry:
        result["state"] = HIGH_CONFIDENCE_WAIT_GEOMETRY
        return result

    unresolved = [
        blocker
        for blocker in result["geometry_evidence_missing"]
        if not str(blocker).startswith(RECOMPUTED_GEOMETRY_BLOCKER_PREFIXES)
    ]
    result["unresolved_geometry_blockers"] = unresolved
    if unresolved:
        result["state"] = HIGH_CONFIDENCE_GEOMETRY_BLOCKED
        return result

    risk_pct = (entry - invalid) / entry * 100.0
    result["risk_pct"] = risk_pct
    if risk_pct > float(risk_cap_pct) + 1e-12:
        result["state"] = HIGH_CONFIDENCE_RISK_BLOCKED
        return result

    result["state"] = HIGH_CONFIDENCE_ENTRY_CANDIDATE_SHADOW
    return result


def settle_outcome_rows(
    *,
    rows: Sequence[Mapping[str, Any]],
    entry_price: float,
    structural_invalid: float,
    target4_price: float,
) -> dict[str, Any]:
    max_high = float(entry_price)
    min_low = float(entry_price)
    for row in rows:
        high = _float(row.get("high"))
        low = _float(row.get("low"))
        at = row.get("close_at")
        if high is None or low is None:
            continue
        max_high = max(max_high, high)
        min_low = min(min_low, low)
        hit_target = high >= float(target4_price)
        hit_stop = low <= float(structural_invalid)
        if hit_target and hit_stop:
            return {
                "state": "AMBIGUOUS_TARGET_STOP_SAME_1M",
                "terminal": True,
                "event_at": at,
                "mfe_pct": (max_high / entry_price - 1.0) * 100.0,
                "mae_pct": (min_low / entry_price - 1.0) * 100.0,
            }
        if hit_target:
            return {
                "state": "TARGET4_FIRST",
                "terminal": True,
                "event_at": at,
                "mfe_pct": (max_high / entry_price - 1.0) * 100.0,
                "mae_pct": (min_low / entry_price - 1.0) * 100.0,
            }
        if hit_stop:
            return {
                "state": "STOP_FIRST",
                "terminal": True,
                "event_at": at,
                "mfe_pct": (max_high / entry_price - 1.0) * 100.0,
                "mae_pct": (min_low / entry_price - 1.0) * 100.0,
            }
    return {
        "state": "OPEN",
        "terminal": False,
        "event_at": None,
        "mfe_pct": (max_high / entry_price - 1.0) * 100.0,
        "mae_pct": (min_low / entry_price - 1.0) * 100.0,
    }


def _fetch_binance_1m_rows(symbol: str, start_at: datetime, end_at: datetime) -> list[dict[str, Any]]:
    # Start from the first *full* minute after the decision to avoid using a
    # same-minute high/low that may have occurred before the shadow entry.
    start_ms_raw = int(start_at.timestamp() * 1000)
    start_ms = ((start_ms_raw // 60000) + 1) * 60000
    end_ms = int(end_at.timestamp() * 1000)
    cursor = start_ms
    rows: list[dict[str, Any]] = []
    while cursor <= end_ms:
        query = urlencode(
            {
                "symbol": str(symbol).upper(),
                "interval": "1m",
                "startTime": cursor,
                "endTime": end_ms,
                "limit": 1000,
            }
        )
        with urlopen(f"https://api.binance.com/api/v3/klines?{query}", timeout=10) as response:
            payload = json.loads(response.read().decode("utf-8"))
        if not isinstance(payload, list) or not payload:
            break
        for item in payload:
            if not isinstance(item, list) or len(item) < 7:
                continue
            close_ms = int(item[6])
            if close_ms > end_ms:
                continue
            rows.append(
                {
                    "open_ms": int(item[0]),
                    "high": float(item[2]),
                    "low": float(item[3]),
                    "close": float(item[4]),
                    "close_at": datetime.fromtimestamp(close_ms / 1000.0, tz=UTC).isoformat().replace("+00:00", "Z"),
                }
            )
        next_cursor = int(payload[-1][0]) + 60000
        if next_cursor <= cursor:
            break
        cursor = next_cursor
        if len(payload) < 1000:
            break
    return rows


def _opportunity_from_dict(engine: Any, raw: Mapping[str, Any]):
    fields = engine.Opportunity.__dataclass_fields__
    return engine.Opportunity(**{key: raw[key] for key in fields if key in raw})


def _seed_forward_opportunities(
    *,
    engine: Any,
    early_rows: Mapping[str, Mapping[str, Any]],
    watermark: datetime,
    output_root: Path,
) -> tuple[int, dict[str, str]]:
    index_path = output_root / "symbol_index.json"
    symbol_index = {str(k): str(v) for k, v in _load_json(index_path).items()}
    seeded = 0
    opportunities_root = output_root / "opportunities"
    ordered = sorted(
        early_rows.values(),
        key=lambda row: str(row.get("detection_executable_fill_at") or row.get("first_discovered_at") or ""),
    )
    for row in ordered:
        at = _ts(row.get("detection_executable_fill_at") or row.get("first_discovered_at"))
        if at is None or at <= watermark:
            continue
        symbol = str(row.get("symbol") or "").upper()
        detection_id = str(row.get("detection_id") or "")
        if not symbol or not detection_id:
            continue
        existing_id = symbol_index.get(symbol)
        existing_path = opportunities_root / f"{_safe_id(existing_id)}.json" if existing_id else None
        if existing_path is not None and existing_path.exists():
            opportunity = _opportunity_from_dict(engine, _load_json(existing_path))
            if detection_id not in opportunity.generation_ids:
                opportunity.generation_ids.append(detection_id)
                _atomic_json(existing_path, opportunity.to_dict())
            continue
        opportunity_id = f"OPP-{symbol}-{at.strftime('%Y%m%dT%H%M%SZ')}"
        opportunity = engine.new_opportunity(
            opportunity_id=opportunity_id,
            symbol=symbol,
            side="LONG",
            detected_at=at,
            detected_price=row.get("detection_executable_fill_price") or row.get("checkpoint_price"),
            lineage_id=opportunity_id,
            generation_id=detection_id,
        )
        path = opportunities_root / f"{_safe_id(opportunity_id)}.json"
        _atomic_json(path, opportunity.to_dict())
        symbol_index[symbol] = opportunity_id
        seeded += 1
    _atomic_json(index_path, symbol_index)
    return seeded, symbol_index


def _runtime_modules(app_root: Path):
    if str(app_root) not in sys.path:
        sys.path.insert(0, str(app_root))
    import pandas as pd  # lazy: CI unit tests do not require pandas
    from screener_v33.client import BinancePublicClient
    from screener_v33.config import CONFIG
    from screener_v33.spot_v4.strategy_matrix_shadow import evaluate_matrix
    from screener_v33.spot_v4.causal_geometry_freezer import fetch_detection_frames
    from screener_v33.spot_v4.causal_geometry_freezer_v11 import freeze_detection_geometry

    return pd, BinancePublicClient, CONFIG, evaluate_matrix, fetch_detection_frames, freeze_detection_geometry


def _scan_frames(client: Any, pd: Any, symbol: str, observed_at: datetime) -> tuple[dict[str, Any], dict[str, Any]]:
    frames = {
        "5m": client.get_klines(symbol, "5m", 120, as_of=pd.Timestamp(observed_at)),
        "15m": client.get_klines(symbol, "15m", 120, as_of=pd.Timestamp(observed_at)),
        "1h": client.get_klines(symbol, "1h", 80, as_of=pd.Timestamp(observed_at)),
        "4h": client.get_klines(symbol, "4h", 80, as_of=pd.Timestamp(observed_at)),
    }
    btc = {
        "1h": client.get_klines("BTCUSDT", "1h", 80, as_of=pd.Timestamp(observed_at)),
        "4h": client.get_klines("BTCUSDT", "4h", 80, as_of=pd.Timestamp(observed_at)),
    }
    return frames, btc


def _synthetic_early_registration(opportunity: Any, scan: Mapping[str, Any]) -> dict[str, Any]:
    facts = scan["facts"]
    structure = scan["structure"]
    at = scan["observed_at"]
    price = scan["price"]
    return {
        "detection_id": f"{opportunity.opportunity_id}::RQ::{str(at).replace(':', '').replace('-', '')}",
        "symbol": opportunity.symbol,
        "checkpoint_at": opportunity.first_detected_at,
        "checkpoint_price": opportunity.first_detected_price,
        "first_discovered_at": opportunity.first_detected_at,
        "detection_executable_fill_at": at,
        "detection_executable_fill_price": price,
        "observer_registered_at": at,
        "observer_market_price": price,
        "observer_detection_age_min": 0.0,
        "detection_fill_move_from_checkpoint_pct": _pct(price, opportunity.first_detected_price),
        "features_at_detection": {
            "complete": True,
            "ema13_hold_5m_closed": structure.get("ema13_hold_5m_closed"),
            "ema13_hold_15m_closed": structure.get("ema13_hold_15m_closed"),
            "higher_low_5m_proxy": structure.get("higher_low_5m_proxy"),
            "latest_closed_5m_above_ema13": structure.get("above_ema13_5m"),
            "cp_dist_ema13_5m_pct": facts.get("dist_ema13_5m_pct"),
            "cp_vs_prev1h_high_pct": facts.get("vs_prev1h_high_pct"),
            "cp_vs_prev4h_high_pct": facts.get("vs_prev4h_high_pct"),
        },
    }


def _synthetic_macro_registration(scan: Mapping[str, Any]) -> dict[str, Any]:
    facts = scan["facts"]
    return {
        "detection_id": scan.get("detection_id"),
        "symbol": scan.get("symbol"),
        "macro_regime": facts.get("macro_regime"),
        "relative_strength": {
            "coin_ret_15m_pct": facts.get("coin_ret_15m_pct"),
            "coin_ret_1h_pct": facts.get("coin_ret_1h_pct"),
            "coin_ret_4h_pct": facts.get("coin_ret_4h_pct"),
            "coin_vs_btc_15m_pct_points": facts.get("rs_15m_vs_btc_pp"),
            "coin_vs_btc_1h_pct_points": facts.get("rs_1h_vs_btc_pp"),
            "coin_vs_btc_4h_pct_points": facts.get("rs_4h_vs_btc_pp"),
        },
        "btc": {"btc_stress_state": facts.get("btc_stress_state")},
        "usdt_d": {},
    }


def _geometry_for_scan(
    *,
    client: Any,
    freeze_detection_geometry: Any,
    fetch_detection_frames: Any,
    opportunity: Any,
    scan: Mapping[str, Any],
    observed_at: datetime,
) -> tuple[dict[str, Any], dict[str, Any]]:
    early = _synthetic_early_registration(opportunity, scan)
    macro = _synthetic_macro_registration(scan)
    cutoff = early["detection_executable_fill_at"]
    frames = fetch_detection_frames(client, symbol=opportunity.symbol, cutoff_at=cutoff)
    snapshot = freeze_detection_geometry(
        early_registration=early,
        macro_registration=macro,
        matched_cells=["MEDIUM_MOMENTUM"],
        frames=frames,
        frozen_at=observed_at,
    )
    cell = (snapshot.get("by_matrix_cell") or {}).get("MEDIUM_MOMENTUM") or {}
    return snapshot, dict(cell)


def _candidate_path(output_root: Path, opportunity_id: str) -> Path:
    return output_root / "candidates" / f"{_safe_id(opportunity_id)}.json"


def _update_candidate_outcomes(output_root: Path, now: datetime) -> tuple[int, Counter[str]]:
    settled = 0
    states: Counter[str] = Counter()
    root = output_root / "candidates"
    if not root.exists():
        return settled, states
    for path in sorted(root.glob("*.json")):
        candidate = _load_json(path)
        outcome = candidate.get("outcome") if isinstance(candidate.get("outcome"), Mapping) else {}
        if bool(outcome.get("terminal")):
            states[str(outcome.get("state") or "UNKNOWN")] += 1
            continue
        entry_at = _ts(candidate.get("entry_at"))
        entry = _float(candidate.get("entry_price"))
        invalid = _float(candidate.get("structural_invalid"))
        target = _float(candidate.get("target4_price"))
        symbol = str(candidate.get("symbol") or "")
        if entry_at is None or entry is None or invalid is None or target is None or not symbol:
            continue
        horizon_end = entry_at + timedelta(hours=OUTCOME_HORIZON_HOURS)
        end_at = min(now, horizon_end)
        try:
            rows = _fetch_binance_1m_rows(symbol, entry_at, end_at)
            result = settle_outcome_rows(
                rows=rows,
                entry_price=entry,
                structural_invalid=invalid,
                target4_price=target,
            )
        except Exception as exc:
            candidate["outcome_fetch_error"] = f"{type(exc).__name__}:{exc}"
            _atomic_json(path, candidate)
            continue
        if not result["terminal"] and now >= horizon_end:
            result["state"] = "HORIZON_24H"
            result["terminal"] = True
            result["event_at"] = _iso(horizon_end)
        result["observed_through"] = _iso(end_at)
        result["target_proxy"] = "+4PCT_FROM_SHADOW_ENTRY_NOT_CANONICAL_TP1"
        result["selection_uses_outcome"] = False
        candidate["outcome"] = result
        candidate.pop("outcome_fetch_error", None)
        _atomic_json(path, candidate)
        states[str(result.get("state") or "UNKNOWN")] += 1
        if result["terminal"]:
            settled += 1
    return settled, states


def run(
    *,
    app_root: Path,
    early_root: Path,
    output_root: Path,
    source_git_sha: str,
    observed_at: datetime | None = None,
) -> dict[str, Any]:
    now = (observed_at or datetime.now(UTC)).astimezone(UTC)
    output_root.mkdir(parents=True, exist_ok=True)
    activation_path = output_root / "activation.json"
    if not activation_path.exists():
        activation = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "activation_watermark_at": _iso(now),
            "forward_only": True,
            "historical_backfill": False,
            "source_git_sha": source_git_sha,
            "selection_uses_outcome": False,
            **MUTATION_CONTRACT,
        }
        _atomic_json(activation_path, activation)
        summary = {
            **activation,
            "status": "ACTIVATED_NO_BACKFILL",
            "observed_at": _iso(now),
            "seeded_opportunity_count": 0,
            "active_opportunity_count": 0,
            "new_candidate_count": 0,
            "outcome_states": {},
        }
        _atomic_json(output_root / "latest_summary.json", summary)
        return summary

    activation = _load_json(activation_path)
    watermark = _ts(activation.get("activation_watermark_at"))
    if watermark is None:
        raise RuntimeError("ACTIVATION_WATERMARK_INVALID")

    engine = _load_sibling("spot_v4_persistent_opportunity_engine_v1.py", "spot_v4_persistent_opportunity_engine_runtime_v1")
    pd, BinancePublicClient, CONFIG, evaluate_matrix, fetch_detection_frames, freeze_detection_geometry = _runtime_modules(app_root)
    risk_cap = float((CONFIG.get("MAIN_MODE_RISK_MAX_PCT") or {}).get(RISK_MODE, DEFAULT_RISK_CAP_PCT))
    early_rows = _records(early_root / "registrations")
    seeded, symbol_index = _seed_forward_opportunities(
        engine=engine,
        early_rows=early_rows,
        watermark=watermark,
        output_root=output_root,
    )

    client = BinancePublicClient()
    state_counts: Counter[str] = Counter()
    execution_counts: Counter[str] = Counter()
    errors: list[dict[str, Any]] = []
    new_candidates = 0
    scanned = 0

    for symbol, opportunity_id in sorted(symbol_index.items()):
        opportunity_path = output_root / "opportunities" / f"{_safe_id(opportunity_id)}.json"
        if not opportunity_path.exists():
            continue
        opportunity = _opportunity_from_dict(engine, _load_json(opportunity_path))
        if opportunity.state == engine.State.INVALIDATED.value:
            state_counts[opportunity.state] += 1
            continue
        try:
            frames, btc_frames = _scan_frames(client, pd, symbol, now)
            scan = build_market_facts(symbol=symbol, frames=frames, btc_frames=btc_frames, observed_at=now)
            matrix = evaluate_matrix(scan["facts"])
            matched_cells = sorted(cell for cell, result in matrix.items() if bool(result.get("matched")))
            strong_count = len(set(matched_cells) & STRONG_CELLS)
            geometry_snapshot: dict[str, Any] = {}
            geometry_cell: dict[str, Any] = {}
            decision = evaluate_execution(
                matched_cells=matched_cells,
                entry_price=scan["price"],
                structural_invalid=None,
                risk_cap_pct=risk_cap,
            )
            if strong_count == len(STRONG_CELLS) and scan["structure"]["execution_5m"]:
                geometry_snapshot, geometry_cell = _geometry_for_scan(
                    client=client,
                    freeze_detection_geometry=freeze_detection_geometry,
                    fetch_detection_frames=fetch_detection_frames,
                    opportunity=opportunity,
                    scan=scan,
                    observed_at=now,
                )
                decision = evaluate_execution(
                    matched_cells=matched_cells,
                    entry_price=scan["price"],
                    structural_invalid=geometry_cell.get("execution_invalid") or geometry_cell.get("invalidation_price"),
                    risk_cap_pct=risk_cap,
                    geometry_evidence_missing=geometry_cell.get("evidence_missing") or [],
                    room_state=geometry_cell.get("room_state"),
                    remaining_room_pct=geometry_cell.get("remaining_room_pct"),
                )
                geometry_path = output_root / "geometry" / f"{_safe_id(opportunity_id)}__{now.strftime('%Y%m%dT%H%M%SZ')}.json"
                _atomic_json(geometry_path, geometry_snapshot)

            blockers: list[str] = []
            if decision["state"] == HIGH_CONFIDENCE_RISK_BLOCKED:
                blockers.append("RISK_CAP")
            observation = {
                "observed_at": _iso(now),
                "generation_id": opportunity.generation_ids[-1] if opportunity.generation_ids else None,
                "structure_15m": bool(scan["structure"]["structure_15m"]),
                "bos_15m": bool(scan["structure"]["bos_15m"]),
                "reclaim_15m": bool(scan["structure"]["reclaim_15m"]),
                "execution_5m": bool(scan["structure"]["execution_5m"]),
                "momentum_accelerating": bool((scan["facts"].get("rs_1h_vs_btc_pp") or -999) >= 1.0),
                "volume_accelerating": bool((scan["structure"].get("volume_accel_vs_prior8_median") or 0) >= 1.05),
                "blockers": blockers,
                "dormant": not bool(scan["structure"]["structure_15m"]),
            }
            opportunity = engine.requalify(opportunity, observation)
            _atomic_json(opportunity_path, opportunity.to_dict())
            scanned += 1
            state_counts[opportunity.state] += 1
            execution_counts[decision["state"]] += 1

            candidate_path = _candidate_path(output_root, opportunity_id)
            if decision["state"] == HIGH_CONFIDENCE_ENTRY_CANDIDATE_SHADOW and not candidate_path.exists():
                entry = float(scan["price"])
                invalid = float(decision["structural_invalid"])
                candidate = {
                    "model": MODEL,
                    "schema_version": SCHEMA_VERSION,
                    "execution_effect": EXECUTION_EFFECT,
                    "source_git_sha": source_git_sha,
                    "selection_uses_outcome": False,
                    "forward_only": True,
                    "historical_backfill": False,
                    **MUTATION_CONTRACT,
                    "opportunity_id": opportunity_id,
                    "lineage_id": opportunity.lineage_id,
                    "symbol": symbol,
                    "opportunity_origin_at": opportunity.first_detected_at,
                    "opportunity_origin_price": opportunity.first_detected_price,
                    "entry_at": _iso(now),
                    "entry_price": entry,
                    "entry_model": "CURRENT_REQUALIFICATION_PRICE_INITIAL_EXPANSION_SHADOW",
                    "required_high_confidence_cells": sorted(STRONG_CELLS),
                    "matched_cells": matched_cells,
                    "strong_cells": decision["strong_cells"],
                    "risk_mode": RISK_MODE,
                    "risk_cap_pct": risk_cap,
                    "risk_pct": decision["risk_pct"],
                    "structural_invalid": invalid,
                    "invalidation_source": geometry_cell.get("invalidation_source"),
                    "room_state": geometry_cell.get("room_state"),
                    "remaining_room_pct": geometry_cell.get("remaining_room_pct"),
                    "room_gate_role": "SOFT_CONTEXT_ONLY_FOR_THIS_FORWARD_SHADOW",
                    "target4_price": entry * (1.0 + TARGET4_PCT / 100.0),
                    "target_proxy_is_canonical_tp1": False,
                    "scan_facts": scan,
                    "geometry_snapshot_sha256": geometry_snapshot.get("snapshot_sha256"),
                    "geometry_cell_snapshot_sha256": geometry_cell.get("snapshot_sha256"),
                    "outcome": {
                        "state": "OPEN",
                        "terminal": False,
                        "event_at": None,
                        "selection_uses_outcome": False,
                    },
                }
                _atomic_json(candidate_path, candidate)
                new_candidates += 1
        except Exception as exc:
            errors.append(
                {
                    "opportunity_id": opportunity_id,
                    "symbol": symbol,
                    "stage": "SCAN_OR_EVALUATE",
                    "error": f"{type(exc).__name__}:{exc}",
                }
            )

    settled, outcome_states = _update_candidate_outcomes(output_root, now)
    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "status": "PASS_FORWARD_SHADOW_CYCLE" if not errors else "FORWARD_SHADOW_CYCLE_WITH_ERRORS",
        "observed_at": _iso(now),
        "activation_watermark_at": _iso(watermark),
        "source_git_sha": source_git_sha,
        "forward_only": True,
        "historical_backfill": False,
        "selection_uses_outcome": False,
        **MUTATION_CONTRACT,
        "contract": {
            "opportunity_lineage_persistent_across_time": True,
            "new_detection_required_for_requalification": False,
            "primary_structure_tf": "15m",
            "execution_precision_tf": "5m",
            "one_hour_role": "CONTEXT_NOT_TRIGGER",
            "required_high_confidence_cells": sorted(STRONG_CELLS),
            "structural_invalidation_owner": "MEDIUM_MOMENTUM_V1_1",
            "risk_mode": RISK_MODE,
            "risk_cap_pct": risk_cap,
            "room_gate_role": "SOFT_CONTEXT_ONLY_FOR_THIS_FORWARD_SHADOW",
            "outcome": "+4PCT_VS_STRUCTURAL_INVALIDATION_1M_CLOSED_BARS_24H",
        },
        "counts": {
            "early_registration_total": len(early_rows),
            "seeded_opportunity_count": seeded,
            "indexed_opportunity_count": len(symbol_index),
            "scanned_opportunity_count": scanned,
            "new_candidate_count": new_candidates,
            "settled_candidate_count_this_cycle": settled,
            "error_count": len(errors),
        },
        "opportunity_state_counts": dict(sorted(state_counts.items())),
        "execution_state_counts": dict(sorted(execution_counts.items())),
        "outcome_states": dict(sorted(outcome_states.items())),
        "errors": errors[:50],
    }
    _atomic_json(output_root / "latest_summary.json", summary)
    return summary


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app-root", type=Path, default=Path("/home/coin_screener_v4_0_0_rc1_1/app"))
    parser.add_argument("--early-root", type=Path, default=Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_early_entry_shadow_v1"))
    parser.add_argument("--output-root", type=Path, default=Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_persistent_opportunity_entry_forward_shadow_v1"))
    parser.add_argument("--source-git-sha", required=True)
    args = parser.parse_args(argv)
    summary = run(
        app_root=args.app_root,
        early_root=args.early_root,
        output_root=args.output_root,
        source_git_sha=args.source_git_sha,
    )
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True))
    return 0 if int((summary.get("counts") or {}).get("error_count") or 0) == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
