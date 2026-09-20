from __future__ import annotations

"""Forward-only early setup/profile feature freeze for Spot V4.

This research observer watches post-cutover initial-detection episodes and
freezes the first causal 5m HH->HL break/reclaim candidate that is also
supported by a causal 15m HH+HL chain.

It is deliberately not a qualification owner:
- no READY mutation;
- no lane/strategy mutation;
- no Telegram mutation;
- no BE/live-order effect;
- no outcome field is written at feature-freeze time.

The observer reuses current canonical/research primitives:
- smc.alternating_swing_chain for causal confirmed swings;
- strategy_matrix_shadow for candidate-time strategy hypotheses;
- initial_detection_elliott_wave_profile_v1 for the existing early structural
  profile axis;
- support_resistance for point-in-time room/support diagnostics.
"""

from datetime import UTC, datetime
import hashlib
import json
import math
import os
from pathlib import Path
import tempfile
from typing import Any, Callable, Mapping, Optional

import pandas as pd
import requests

from screener_v33 import high_mover_telegram as hm
from screener_v33 import smc
from screener_v33 import support_resistance as snr
from screener_v33.spot_v4 import initial_detection_elliott_wave_profile_v1 as elliott
from screener_v33.spot_v4.strategy_matrix_shadow import evaluate_matrix

MODEL = "SPOT_V4_EARLY_SETUP_PROFILE_FORWARD_V1_1"
SCHEMA_VERSION = "1.1.1"
AUTHORITY = "RESEARCH_ONLY"
KLINE_URL = "https://api.binance.com/api/v3/klines"
OUTPUT_DIRNAME = "spot_v4_early_setup_profile_forward_v1_1"
DEFAULT_CADENCE_SECONDS = 60
DEFAULT_MAX_SYMBOLS_PER_CYCLE = 3
FAIRNESS_BURST_MAX_SYMBOLS_PER_CYCLE = 6
FIVE_MIN_LIMIT = 300
FIFTEEN_MIN_LIMIT = 180
ZIGZAG_INVALID_BUFFER_PCT = 0.10
RESEARCH_RISK_CAP_PCT = 3.0
MIN_TP1_PCT = 4.0
MAX_ENTRY_OPEN_LATENCY_SECONDS = 90.0
ARTIFACT_FILE_MODE = 0o644

MUTATION_CONTRACT = {
    "ready_mutation": False,
    "strategy_mutation": False,
    "profile_authority_mutation": False,
    "target_authority_mutation": False,
    "telegram_mutation": False,
    "be_mutation": False,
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
            stamp = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
        except (TypeError, ValueError):
            return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC)


def _iso(value: Any) -> str | None:
    stamp = _ts(value)
    return stamp.isoformat().replace("+00:00", "Z") if stamp is not None else None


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
            json.dump(document, handle, indent=2, sort_keys=True, ensure_ascii=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
        os.chmod(path, ARTIFACT_FILE_MODE)
    finally:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass


def _load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return dict(value) if isinstance(value, Mapping) else {}


def _frame_from_klines(rows: Any, cutoff: datetime, *, closed_only: bool) -> pd.DataFrame:
    cutoff_ms = int(cutoff.timestamp() * 1000)
    parsed: list[dict[str, Any]] = []
    if not isinstance(rows, list):
        return pd.DataFrame()
    for row in rows:
        if not isinstance(row, (list, tuple)) or len(row) < 12:
            continue
        try:
            open_ms = int(row[0])
            close_ms = int(row[6])
            if closed_only:
                if close_ms >= cutoff_ms:
                    continue
            elif open_ms >= cutoff_ms:
                continue
            parsed.append(
                {
                    "open_time": pd.to_datetime(open_ms, unit="ms", utc=True),
                    "open": float(row[1]),
                    "high": float(row[2]),
                    "low": float(row[3]),
                    "close": float(row[4]),
                    "volume": float(row[5]),
                    "close_time": pd.to_datetime(close_ms, unit="ms", utc=True),
                    "quote_volume": float(row[7]),
                }
            )
        except (TypeError, ValueError, OverflowError):
            continue
    return pd.DataFrame(parsed).sort_values("open_time").reset_index(drop=True) if parsed else pd.DataFrame()


def _fetch_klines(
    *,
    symbol: str,
    interval: str,
    cutoff: datetime,
    limit: int,
    request_get: Callable[..., Any],
    timeout: float = 8.0,
) -> list[Any]:
    response = request_get(
        KLINE_URL,
        params={
            "symbol": str(symbol).upper(),
            "interval": interval,
            "endTime": int(cutoff.timestamp() * 1000) - 1,
            "limit": max(16, min(int(limit), 1000)),
        },
        timeout=timeout,
    )
    response.raise_for_status()
    payload = response.json()
    return payload if isinstance(payload, list) else []


def _ema(values: list[float], span: int = 13) -> list[float]:
    if not values:
        return []
    alpha = 2.0 / (float(span) + 1.0)
    result = [float(values[0])]
    for value in values[1:]:
        result.append(alpha * float(value) + (1.0 - alpha) * result[-1])
    return result


def _strict_hold(closes: list[float], means: list[float]) -> int:
    count = 0
    for close, mean in zip(reversed(closes), reversed(means)):
        if float(close) < float(mean):
            break
        count += 1
    return count


def _horizon_return(closes: list[float], bars: int) -> float | None:
    if len(closes) <= bars or closes[-bars - 1] <= 0:
        return None
    return (closes[-1] / closes[-bars - 1] - 1.0) * 100.0


def _volume_accel(frame: pd.DataFrame) -> float | None:
    if frame.empty or "quote_volume" not in frame or len(frame) < 9:
        return None
    values = frame["quote_volume"].astype(float)
    baseline = values.iloc[-9:-1]
    median = float(baseline.median()) if not baseline.empty else 0.0
    return float(values.iloc[-1]) / median if median > 0 else None


def _point_time(point: Mapping[str, Any], key: str = "confirmed_at") -> datetime | None:
    return _ts(point.get(key))


def _latest_label(chain: Mapping[str, Any], *, kind: str) -> Mapping[str, Any] | None:
    points = chain.get("points") if isinstance(chain, Mapping) else []
    if not isinstance(points, list):
        return None
    return next(
        (
            row
            for row in reversed(points)
            if isinstance(row, Mapping) and str(row.get("kind")) == kind
        ),
        None,
    )


def _latency_observability(
    *,
    first_detected_at: datetime,
    break_at: datetime,
    entry_at: datetime | None,
    observed_at: datetime,
) -> dict[str, Any]:
    detection_to_break = max(0.0, (break_at - first_detected_at).total_seconds())
    break_to_observed = max(0.0, (observed_at - break_at).total_seconds())
    detection_to_observed = max(0.0, (observed_at - first_detected_at).total_seconds())
    out: dict[str, Any] = {
        "detection_to_break_seconds": round(detection_to_break, 3),
        "break_to_observed_seconds": round(break_to_observed, 3),
        "detection_to_observed_seconds": round(detection_to_observed, 3),
    }
    if entry_at is not None:
        out.update(
            {
                "break_to_entry_open_seconds": round(
                    max(0.0, (entry_at - break_at).total_seconds()), 3
                ),
                "entry_open_age_at_observation_seconds": round(
                    max(0.0, (observed_at - entry_at).total_seconds()), 3
                ),
                "entry_open_at": _iso(entry_at),
            }
        )
    return out


def _candidate_geometry(
    *,
    closed_5m: pd.DataFrame,
    all_5m: pd.DataFrame,
    closed_15m: pd.DataFrame,
    first_detected_at: datetime,
    observed_at: datetime,
) -> dict[str, Any]:
    """Find the first actionable candidate using decision-time frame prefixes only.

    Every possible break candle is evaluated against a 5m frame ending at that
    candle. Later pivots therefore cannot rewrite the HH/HL chain used for an
    earlier candidate. A candidate is actionable only while the next-5m-open
    execution reference is still operationally fresh.
    """
    if closed_5m.empty or closed_15m.empty:
        return {"status": "WAIT", "reason": "FRAME_INCOMPLETE"}

    detected_ts = pd.Timestamp(first_detected_at)
    observed_ts = pd.Timestamp(observed_at)
    stale_candidates = 0
    stale_samples: list[dict[str, Any]] = []
    last_chain5: dict[str, Any] | None = None

    for row_position in range(len(closed_5m)):
        break_row = closed_5m.iloc[row_position]
        break_at_value = break_row.get("close_time")
        if pd.isna(break_at_value):
            continue
        break_at = pd.Timestamp(break_at_value).to_pydatetime().astimezone(UTC)
        if pd.Timestamp(break_at) <= detected_ts or pd.Timestamp(break_at) >= observed_ts:
            continue

        # Critical V1.1 causality rule: reconstruct structure using only bars
        # closed at this candidate break timestamp.
        prefix5 = closed_5m.iloc[: row_position + 1].copy()
        chain5 = smc.alternating_swing_chain(prefix5, left=2, right=2)
        last_chain5 = chain5
        points = chain5.get("points") or []
        if len(points) < 4:
            continue

        low = points[-1]
        high = points[-2]
        if (
            low.get("kind") != "LOW"
            or low.get("label") != "HL"
            or high.get("kind") != "HIGH"
            or high.get("label") != "HH"
        ):
            continue

        high_confirmed = _point_time(high)
        low_confirmed = _point_time(low)
        if high_confirmed is None or low_confirmed is None:
            continue
        if high_confirmed > break_at or low_confirmed > break_at:
            continue
        if float(break_row["close"]) <= float(high["price"]):
            continue

        setup_15 = closed_15m[
            closed_15m["close_time"] <= pd.Timestamp(break_at)
        ].copy()
        chain15 = smc.alternating_swing_chain(setup_15, left=3, right=2)
        high15 = _latest_label(chain15, kind="HIGH")
        low15 = _latest_label(chain15, kind="LOW")
        if not (
            high15
            and low15
            and high15.get("label") == "HH"
            and low15.get("label") == "HL"
        ):
            continue

        high15_confirmed = _point_time(high15)
        low15_confirmed = _point_time(low15)
        if (
            high15_confirmed is not None
            and high15_confirmed > break_at
        ) or (
            low15_confirmed is not None
            and low15_confirmed > break_at
        ):
            continue

        next_rows = all_5m[
            (all_5m["open_time"] > break_row["close_time"])
            & (all_5m["open_time"] < observed_ts)
        ]
        if next_rows.empty:
            return {
                "status": "WAIT",
                "reason": "BREAK_CONFIRMED_WAIT_NEXT_5M_OPEN",
                "break_at": _iso(break_at),
                "latency_observability": _latency_observability(
                    first_detected_at=first_detected_at,
                    break_at=break_at,
                    entry_at=None,
                    observed_at=observed_at,
                ),
                "zigzag_5m_at_break": chain5,
                "zigzag_15m_at_break": chain15,
            }

        entry_row = next_rows.iloc[0]
        entry_at = entry_row["open_time"].to_pydatetime().astimezone(UTC)
        latency = _latency_observability(
            first_detected_at=first_detected_at,
            break_at=break_at,
            entry_at=entry_at,
            observed_at=observed_at,
        )
        entry_latency_seconds = float(
            latency["entry_open_age_at_observation_seconds"]
        )
        if entry_latency_seconds > MAX_ENTRY_OPEN_LATENCY_SECONDS:
            stale_candidates += 1
            stale_samples.append(
                {
                    "break_at": _iso(break_at),
                    "entry_at": _iso(entry_at),
                    "entry_price": float(entry_row["open"]),
                    "entry_open_age_at_observation_seconds": round(
                        entry_latency_seconds, 3
                    ),
                    "latency_observability": latency,
                }
            )
            continue

        return {
            "status": "CANDIDATE",
            "high": dict(high),
            "low": dict(low),
            "break_at": break_at,
            "break_close": float(break_row["close"]),
            "entry_at": entry_at,
            "entry_price": float(entry_row["open"]),
            "entry_latency_seconds": round(entry_latency_seconds, 3),
            "latency_observability": latency,
            "zigzag_5m": chain5,
            "zigzag_15m_at_break": chain15,
            "candidate_structure_cutoff_at": _iso(break_at),
            "causal_prefix_bars_5m": int(len(prefix5)),
            "causal_prefix_bars_15m": int(len(setup_15)),
        }

    if stale_candidates:
        return {
            "status": "WAIT",
            "reason": "MISSED_ENTRY_OPEN_LATENCY",
            "stale_candidate_count": stale_candidates,
            "max_entry_open_latency_seconds": MAX_ENTRY_OPEN_LATENCY_SECONDS,
            "first_stale_candidate": stale_samples[0] if stale_samples else None,
            "last_stale_candidate": stale_samples[-1] if stale_samples else None,
            "zigzag_5m_at_observed": last_chain5,
        }
    return {
        "status": "WAIT",
        "reason": "NO_CAUSAL_HH_HL_BREAK_CANDIDATE",
        "zigzag_5m_at_observed": last_chain5,
    }


def _candidate_facts(
    *,
    coin_5m: pd.DataFrame,
    coin_15m: pd.DataFrame,
    btc_5m: pd.DataFrame,
    entry_price: float,
    first_detected_price: float | None,
    break_at: datetime,
) -> dict[str, Any]:
    f5 = coin_5m[coin_5m["close_time"] <= pd.Timestamp(break_at)].copy()
    f15 = coin_15m[coin_15m["close_time"] <= pd.Timestamp(break_at)].copy()
    b5 = btc_5m[btc_5m["close_time"] <= pd.Timestamp(break_at)].copy()
    c5 = f5["close"].astype(float).tolist()
    c15 = f15["close"].astype(float).tolist()
    bc = b5["close"].astype(float).tolist()

    ema5 = _ema(c5, 13)
    ema15 = _ema(c15, 13)
    high5 = f5["high"].astype(float).tolist()

    coin15 = _horizon_return(c5, 3)
    coin1h = _horizon_return(c5, 12)
    coin4h = _horizon_return(c5, 48)
    btc15 = _horizon_return(bc, 3)
    btc1h = _horizon_return(bc, 12)
    btc4h = _horizon_return(bc, 48)

    def rs(coin: float | None, btc: float | None) -> float | None:
        return None if coin is None or btc is None else coin - btc

    return {
        "detection_at": _iso(break_at),
        "observer_detection_age_min": 0.0,
        "fill_move_pct": _pct(entry_price, first_detected_price),
        "ema5_hold": _strict_hold(c5, ema5),
        "ema15_hold": _strict_hold(c15, ema15),
        "higher_low_5m": True,
        "above_ema13_5m": bool(ema5 and entry_price >= ema5[-1]),
        "dist_ema13_5m_pct": _pct(entry_price, ema5[-1] if ema5 else None),
        "vs_prev1h_high_pct": _pct(entry_price, max(high5[-12:]) if high5 else None),
        "vs_prev4h_high_pct": _pct(entry_price, max(high5[-48:]) if high5 else None),
        "macro_available": False,
        "macro_regime": "UNAVAILABLE_AT_EARLY_SETUP_FREEZE",
        "btc_stress_state": None,
        "coin_ret_15m_pct": coin15,
        "coin_ret_1h_pct": coin1h,
        "coin_ret_4h_pct": coin4h,
        "rs_15m_vs_btc_pp": rs(coin15, btc15),
        "rs_1h_vs_btc_pp": rs(coin1h, btc1h),
        "rs_4h_vs_btc_pp": rs(coin4h, btc4h),
        "usdt_d_delta_1h_pp": None,
        "usdt_d_delta_4h_pp": None,
        "volume_accel_5m": _volume_accel(f5),
    }


def _strategy_projection(facts: Mapping[str, Any]) -> dict[str, Any]:
    matrix = evaluate_matrix(facts)
    matched = sorted(
        cell
        for cell, result in matrix.items()
        if isinstance(result, Mapping) and bool(result.get("matched"))
    )
    lanes = sorted({cell.split("_", 1)[0] for cell in matched if "_" in cell})
    families = sorted({cell.split("_", 1)[1] for cell in matched if "_" in cell})
    return {
        "matched_cells": matched,
        "matched_lanes": lanes,
        "matched_strategy_families": families,
        "selection_uses_outcome": False,
        "authority": "RESEARCH_HYPOTHESIS_ONLY",
    }


def _snr_snapshot(
    *,
    frame5: pd.DataFrame,
    frame15: pd.DataFrame,
    entry_price: float,
) -> dict[str, Any]:
    by_tf = {
        "5m": snr.build_zones_for_frame(frame5, timeframe="5m"),
        "15m": snr.build_zones_for_frame(frame15, timeframe="15m"),
    }
    return snr.recompute_support_resistance(by_tf, entry_reference=entry_price)


def _plan_geometry(*, entry_price: float, hl_price: float, break_close: float, hh_price: float) -> dict[str, Any]:
    invalid = float(hl_price) * (1.0 - ZIGZAG_INVALID_BUFFER_PCT / 100.0)
    if invalid <= 0 or invalid >= entry_price:
        return {"valid": False, "reason": "STRUCTURAL_INVALIDATION_INVALID"}
    risk_pct = (entry_price - invalid) / entry_price * 100.0
    tp1_distance_pct = max(MIN_TP1_PCT, 2.0 * risk_pct)
    return {
        "valid": True,
        "entry_reference": round(float(entry_price), 10),
        "structural_invalid": round(invalid, 10),
        "invalidation_source": "CONFIRMED_5M_HL_MINUS_0_10PCT_RESEARCH_BUFFER",
        "risk_pct": round(risk_pct, 6),
        "research_risk_cap_pct": RESEARCH_RISK_CAP_PCT,
        "research_risk_cap_pass": risk_pct <= RESEARCH_RISK_CAP_PCT + 1e-12,
        "tp1_distance_pct": round(tp1_distance_pct, 6),
        "tp1": round(entry_price * (1.0 + tp1_distance_pct / 100.0), 10),
        "tp1_contract": "MAX_4PCT_OR_2R_RESEARCH_ONLY",
        "break_extension_above_hh_pct": round((break_close / hh_price - 1.0) * 100.0, 6),
        "entry_extension_above_hh_pct": round((entry_price / hh_price - 1.0) * 100.0, 6),
    }


def build_candidate_snapshot_from_klines(
    *,
    symbol: str,
    episode_id: str,
    first_detected_at: Any,
    first_detected_price: Any,
    observed_at: Any,
    coin_5m_rows: Any,
    coin_15m_rows: Any,
    btc_5m_rows: Any,
) -> dict[str, Any]:
    detected = _ts(first_detected_at)
    observed = _ts(observed_at)
    if detected is None or observed is None or observed <= detected:
        return {"status": "FAILED", "reason": "TIMESTAMP_CONTRACT_INVALID"}

    closed5 = _frame_from_klines(coin_5m_rows, observed, closed_only=True)
    all5 = _frame_from_klines(coin_5m_rows, observed, closed_only=False)
    closed15 = _frame_from_klines(coin_15m_rows, observed, closed_only=True)
    btc5 = _frame_from_klines(btc_5m_rows, observed, closed_only=True)

    geometry = _candidate_geometry(
        closed_5m=closed5,
        all_5m=all5,
        closed_15m=closed15,
        first_detected_at=detected,
        observed_at=observed,
    )
    if geometry.get("status") != "CANDIDATE":
        return {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "authority": AUTHORITY,
            "symbol": str(symbol).upper(),
            "episode_id": str(episode_id),
            "first_detected_at": _iso(detected),
            "observed_at": _iso(observed),
            **MUTATION_CONTRACT,
            **geometry,
        }

    break_at = geometry["break_at"]
    entry_at = geometry["entry_at"]
    entry_price = float(geometry["entry_price"])
    first_price = _float(first_detected_price)
    facts = _candidate_facts(
        coin_5m=closed5,
        coin_15m=closed15,
        btc_5m=btc5,
        entry_price=entry_price,
        first_detected_price=first_price,
        break_at=break_at,
    )
    frame5_at_break = closed5[closed5["close_time"] <= pd.Timestamp(break_at)].copy()
    frame15_at_break = closed15[closed15["close_time"] <= pd.Timestamp(break_at)].copy()
    profile = elliott.classify_frame(frame15_at_break)
    strategy = _strategy_projection(facts)
    sr = _snr_snapshot(frame5=frame5_at_break, frame15=frame15_at_break, entry_price=entry_price)
    high = geometry["high"]
    low = geometry["low"]
    plan = _plan_geometry(
        entry_price=entry_price,
        hl_price=float(low["price"]),
        break_close=float(geometry["break_close"]),
        hh_price=float(high["price"]),
    )
    identity = "|".join(
        [
            str(symbol).upper(),
            str(episode_id),
            str(_iso(break_at)),
            str(_iso(entry_at)),
            f"{entry_price:.16g}",
        ]
    )
    candidate_id = "ESP-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": "CANDIDATE_FROZEN",
        "authority": AUTHORITY,
        "candidate_id": candidate_id,
        "symbol": str(symbol).upper(),
        "episode_id": str(episode_id),
        "first_detected_at": _iso(detected),
        "first_detected_price": first_price,
        "candidate_break_at": _iso(break_at),
        "entry_at": _iso(entry_at),
        "observed_at": _iso(observed),
        "causal_cutoff_rule": "STRUCTURE_REBUILT_ON_PREFIX_ENDING_AT_CANDIDATE_BREAK_AT",
        "entry_latency_seconds": geometry.get("entry_latency_seconds"),
        "latency_observability": geometry.get("latency_observability"),
        "max_entry_open_latency_seconds": MAX_ENTRY_OPEN_LATENCY_SECONDS,
        "entry_price_source": "NEXT_5M_OPEN_AFTER_CONFIRMED_BREAK",
        "selection_uses_outcome": False,
        "outcome_fields_frozen": False,
        **MUTATION_CONTRACT,
        "structure": {
            "policy": "5M_HH_HL_BREAK_RECLAIM_WITH_15M_HH_HL_SUPPORT_V1_1",
            "candidate_structure_cutoff_at": geometry.get("candidate_structure_cutoff_at"),
            "causal_prefix_bars_5m": geometry.get("causal_prefix_bars_5m"),
            "causal_prefix_bars_15m": geometry.get("causal_prefix_bars_15m"),
            "five_minute_hh": high,
            "five_minute_hl": low,
            "break_close": round(float(geometry["break_close"]), 10),
            "zigzag_5m": geometry["zigzag_5m"],
            "zigzag_15m_at_break": geometry["zigzag_15m_at_break"],
        },
        "candidate_time_facts": facts,
        "strategy_hypothesis": strategy,
        "early_profile_axis": {
            "owner": elliott.MODEL,
            "stage": profile.get("stage"),
            "structure_profile": profile.get("structure_profile"),
            "reason": profile.get("reason"),
            "entry_authority": False,
            "profile_authority": False,
            "raw": profile,
        },
        "support_resistance": {
            "policy": sr.get("policy"),
            "nearest_support": sr.get("nearest_support"),
            "support_maturity_gate_pass": sr.get("support_maturity_gate_pass"),
            "nearest_resistance": sr.get("nearest_resistance"),
            "inside_active_resistance": sr.get("inside_active_resistance"),
            "nearest_resistance_room_pct": sr.get("nearest_resistance_room_pct"),
            "room_gate_pass": sr.get("room_gate_pass"),
        },
        "research_plan": plan,
    }


def _tracker_observations(runtime_root: Path) -> dict[str, dict[str, Any]]:
    tracker = runtime_root / "state" / "forward_high_mover_v4.json"
    if not tracker.is_file():
        return {}
    return hm.canonical_observations(hm.read_forward_rows(tracker))


def _episode_id(symbol: str, observation: Mapping[str, Any]) -> str:
    identity = "|".join(
        [
            str(symbol).upper(),
            str(observation.get("first_discovered_at") or ""),
            str(observation.get("first_discovered_price") or ""),
        ]
    )
    return "EPI-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:18]


def _schedule_candidates(
    candidates: list[tuple[datetime, str, dict[str, Any], str]],
    *,
    episodes: Mapping[str, Any],
    configured_budget: int,
) -> tuple[list[tuple[datetime, str, dict[str, Any], str]], dict[str, Any]]:
    """Select unresolved episodes fairly while keeping Binance load bounded.

    Unseen episodes are first priority. Existing WATCH episodes are ordered by
    their oldest last_observed_at, preventing newer detections from permanently
    starving older episodes. A bounded burst raises the per-cycle budget to six
    when the active set is small enough to scan every episode in the same cycle.
    """

    epoch = datetime.min.replace(tzinfo=UTC)

    def key(row: tuple[datetime, str, dict[str, Any], str]) -> tuple[datetime, datetime, str]:
        detected, symbol, _observation, episode = row
        episode_state = episodes.get(episode) if isinstance(episodes, Mapping) else None
        last_observed = (
            _ts(episode_state.get("last_observed_at"))
            if isinstance(episode_state, Mapping)
            else None
        )
        return (last_observed or epoch, detected, symbol)

    ordered = sorted(candidates, key=key)
    configured = max(1, int(configured_budget))
    effective = min(
        len(ordered),
        max(
            configured,
            min(len(ordered), FAIRNESS_BURST_MAX_SYMBOLS_PER_CYCLE),
        ),
    )
    selected = ordered[:effective]
    return selected, {
        "active_watch_count": len(ordered),
        "configured_budget": configured,
        "effective_budget": effective,
        "fairness_burst_max_symbols_per_cycle": FAIRNESS_BURST_MAX_SYMBOLS_PER_CYCLE,
        "same_cycle_freshness_coverage": len(ordered) <= effective,
        "max_kline_requests_this_cycle": (1 + 2 * effective) if effective else 0,
        "max_kline_request_weight_this_cycle": (2 * (1 + 2 * effective))
        if effective
        else 0,
        "selection_policy": "UNSEEN_THEN_LEAST_RECENTLY_OBSERVED",
    }


def observe_from_tracker(
    *,
    runtime_root: Path,
    now: datetime | None = None,
    request_get: Callable[..., Any] = requests.get,
) -> dict[str, Any]:
    clock = (now or datetime.now(UTC)).astimezone(UTC)
    output_root = runtime_root / "research" / OUTPUT_DIRNAME
    state_path = output_root / "state.json"
    summary_path = output_root / "latest_summary.json"
    state = _load_json(state_path)

    if not state:
        state = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "authority": AUTHORITY,
            "cutover_at": _iso(clock),
            "forward_only": True,
            "historical_backfill": False,
            "selection_uses_outcome": False,
            "episodes": {},
            **MUTATION_CONTRACT,
        }
        _atomic_json(state_path, state)
        summary = {
            **{key: state[key] for key in state if key != "episodes"},
            "status": "ACTIVATED_NO_BACKFILL",
            "observed_at": _iso(clock),
            "registration_count": 0,
            "new_registration_count": 0,
        }
        _atomic_json(summary_path, summary)
        return summary

    last_cycle = _ts(state.get("last_cycle_at"))
    cadence = max(
        60,
        int(os.environ.get("SPOT_V4_EARLY_SETUP_PROFILE_CADENCE_SECONDS", DEFAULT_CADENCE_SECONDS)),
    )
    if last_cycle is not None and (clock - last_cycle).total_seconds() < cadence:
        return {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "authority": AUTHORITY,
            "status": "SKIP_CADENCE",
            "observed_at": _iso(clock),
            "last_cycle_at": _iso(last_cycle),
            **MUTATION_CONTRACT,
        }

    cutover = _ts(state.get("cutover_at"))
    if cutover is None:
        raise RuntimeError("CUTOVER_TIMESTAMP_INVALID")

    observations = _tracker_observations(runtime_root)
    candidates: list[tuple[datetime, str, dict[str, Any], str]] = []
    for symbol, raw in observations.items():
        observation = dict(raw)
        detected = _ts(observation.get("first_discovered_at"))
        if detected is None or detected <= cutover:
            continue
        episode = _episode_id(str(symbol), observation)
        episode_state = (state.get("episodes") or {}).get(episode) or {}
        if episode_state.get("candidate_id"):
            continue
        candidates.append((detected, str(symbol).upper(), observation, episode))

    configured_budget = max(
        1,
        int(
            os.environ.get(
                "SPOT_V4_EARLY_SETUP_PROFILE_MAX_SYMBOLS_PER_CYCLE",
                DEFAULT_MAX_SYMBOLS_PER_CYCLE,
            )
        ),
    )
    candidates, scheduler = _schedule_candidates(
        candidates,
        episodes=state.get("episodes") or {},
        configured_budget=configured_budget,
    )

    btc_rows: list[Any] | None = None
    scanned = 0
    frozen = 0
    waits: dict[str, int] = {}
    errors: list[dict[str, Any]] = []
    episodes = state.setdefault("episodes", {})

    for detected, symbol, observation, episode in candidates:
        try:
            if btc_rows is None:
                btc_rows = _fetch_klines(
                    symbol="BTCUSDT",
                    interval="5m",
                    cutoff=clock,
                    limit=FIVE_MIN_LIMIT,
                    request_get=request_get,
                )
            rows5 = _fetch_klines(
                symbol=symbol,
                interval="5m",
                cutoff=clock,
                limit=FIVE_MIN_LIMIT,
                request_get=request_get,
            )
            rows15 = _fetch_klines(
                symbol=symbol,
                interval="15m",
                cutoff=clock,
                limit=FIFTEEN_MIN_LIMIT,
                request_get=request_get,
            )
            snapshot = build_candidate_snapshot_from_klines(
                symbol=symbol,
                episode_id=episode,
                first_detected_at=detected,
                first_detected_price=observation.get("first_discovered_price"),
                observed_at=clock,
                coin_5m_rows=rows5,
                coin_15m_rows=rows15,
                btc_5m_rows=btc_rows,
            )
            scanned += 1
            if snapshot.get("status") == "CANDIDATE_FROZEN":
                candidate_id = str(snapshot["candidate_id"])
                registration_path = output_root / "registrations" / f"{candidate_id}.json"
                if not registration_path.exists():
                    _atomic_json(registration_path, snapshot)
                    frozen += 1
                episodes[episode] = {
                    "symbol": symbol,
                    "first_detected_at": _iso(detected),
                    "candidate_id": candidate_id,
                    "candidate_break_at": snapshot.get("candidate_break_at"),
                    "entry_at": snapshot.get("entry_at"),
                    "state": "FROZEN",
                }
            else:
                reason = str(snapshot.get("reason") or "WAIT")
                waits[reason] = waits.get(reason, 0) + 1
                episodes[episode] = {
                    "symbol": symbol,
                    "first_detected_at": _iso(detected),
                    "state": "WATCH",
                    "last_observed_at": _iso(clock),
                    "last_reason": reason,
                }
        except Exception as exc:
            errors.append(
                {
                    "symbol": symbol,
                    "episode_id": episode,
                    "error": f"{type(exc).__name__}:{exc}",
                }
            )

    state["schema_version"] = SCHEMA_VERSION
    state["last_cycle_at"] = _iso(clock)
    state["last_cycle_errors"] = errors[-20:]
    _atomic_json(state_path, state)
    registration_count = len(list((output_root / "registrations").glob("*.json"))) if (output_root / "registrations").exists() else 0
    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "authority": AUTHORITY,
        "status": "PASS_FORWARD_FEATURE_FREEZE" if not errors else "FORWARD_FEATURE_FREEZE_WITH_ERRORS",
        "observed_at": _iso(clock),
        "cutover_at": _iso(cutover),
        "forward_only": True,
        "historical_backfill": False,
        "selection_uses_outcome": False,
        **MUTATION_CONTRACT,
        "source": "FORWARD_HIGH_MOVER_V4_PERSISTENT_OBSERVATIONS",
        "scanned_this_cycle": scanned,
        "new_registration_count": frozen,
        "registration_count": registration_count,
        "wait_reasons": waits,
        "scheduler": scheduler,
        "error_count": len(errors),
        "errors": errors,
        "contract": {
            "primary_structure_tf": "15m",
            "execution_refinement_tf": "5m",
            "entry_archetype": "CAUSAL_PREFIX_5M_HH_HL_BREAK_RECLAIM",
            "setup_support": "CAUSAL_15M_HH_HL",
            "profile_axis": elliott.MODEL,
            "strategy_hypothesis_owner": "SPOT_V4_STRATEGY_MATRIX_SHADOW_V1",
            "full_plan_recomputed": True,
            "outcome_join": "FORBIDDEN_UNTIL_FEATURE_FREEZE_IS_CLOSED",
            "candidate_search_causality": "PREFIX_REPLAY_AT_EACH_BREAK_CANDLE",
            "max_entry_open_latency_seconds": MAX_ENTRY_OPEN_LATENCY_SECONDS,
            "latency_observability": "DETECTION_BREAK_ENTRY_OPEN_OBSERVER_DECOMPOSITION",
            "scheduler_fairness": "UNSEEN_THEN_LEAST_RECENTLY_OBSERVED_WITH_BOUNDED_BURST",
        },
    }
    _atomic_json(summary_path, summary)
    return summary


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "AUTHORITY",
    "build_candidate_snapshot_from_klines",
    "observe_from_tracker",
]
