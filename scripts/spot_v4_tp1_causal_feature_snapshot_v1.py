#!/usr/bin/env python3
from __future__ import annotations

"""Build immutable causal TP1 feature sidecars for Spot V4 multi-strategy paper.

This is observational/research-only.  Every market fetch is bounded to TP1.
No signal state, READY decision, Telegram message, strategy policy, or order
path is modified.
"""

import argparse
from datetime import UTC, datetime, timedelta
import hashlib
import json
from pathlib import Path
import sys
from typing import Any, Mapping

import pandas as pd

APP_ROOT = Path(__file__).resolve().parents[1]
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from screener_v33.client import BinancePublicClient
from screener_v33.support_resistance import extract_support_resistance
from screener_v33.spot_v4.tp1_causal_feature_snapshot_v1 import build_tp1_causal_snapshot

MODEL = "SPOT_V4_TP1_CAUSAL_FEATURE_SIDECAR_V1"
EXECUTION_EFFECT = "NONE"
DEFAULT_SIGNAL_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_multi_strategy_paper_v1")
DEFAULT_OUTPUT_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_tp1_causal_feature_snapshot_v1")
DEFAULT_MACRO_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_macro_context_v1/registrations")
DEFAULT_RISE_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_rise_profile_shadow_v3/registrations")
DEFAULT_USDTD_HISTORY = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_macro_context_v1/usdt_d_history.jsonl")
USDTD_MAX_SAMPLE_AGE_MIN = 15.0


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    try:
        parsed = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _iso(value: Any) -> str | None:
    stamp = _ts(value)
    return stamp.isoformat().replace("+00:00", "Z") if stamp is not None else None


def _load(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return dict(raw) if isinstance(raw, Mapping) else None


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def _atomic_create(path: Path, payload: Mapping[str, Any]) -> tuple[bool, str]:
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2, default=str) + "\n"
    digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
    if path.exists():
        existing = path.read_text(encoding="utf-8")
        if existing == body:
            return False, digest
        raise RuntimeError(f"IMMUTABLE_SNAPSHOT_COLLISION:{path.name}")
    tmp = path.with_name(f".{path.name}.{Path('/proc/self').resolve().name}.tmp")
    tmp.write_text(body, encoding="utf-8")
    tmp.replace(path)
    return True, digest


def _rows(frame: Any) -> list[dict[str, Any]]:
    if frame is None or getattr(frame, "empty", True):
        return []
    return [dict(row) for row in frame.to_dict(orient="records")]


def _fetch(client: BinancePublicClient, symbol: str, interval: str, start: datetime, end: datetime, max_rows: int) -> Any:
    if interval in {"1m", "3m", "5m", "15m", "1h"}:
        return client.get_klines_between_paginated(
            symbol, interval, pd.Timestamp(start), pd.Timestamp(end), max_rows=max_rows
        )
    # The canonical client does not paginate 4h.  The configured 120-day 4h
    # window is only ~720 bars, safely below Binance's 1000-row request cap.
    return client.get_klines_between(
        symbol, interval, pd.Timestamp(start), pd.Timestamp(end), limit=min(max_rows, 1000)
    )


def _fetch_point_in_time(client: BinancePublicClient, symbol: str, cutoff: datetime) -> dict[str, Any]:
    windows = {
        "1m": (timedelta(hours=6), 5000),
        "5m": (timedelta(days=3), 5000),
        "15m": (timedelta(days=7), 5000),
        "1h": (timedelta(days=30), 5000),
        "4h": (timedelta(days=120), 5000),
    }
    frames: dict[str, Any] = {}
    for tf, (lookback, max_rows) in windows.items():
        frames[tf] = _fetch(client, symbol, tf, cutoff - lookback, cutoff, max_rows)
    return frames


def _frame_close_before(frame: Any, cutoff: datetime) -> tuple[float | None, datetime | None]:
    if frame is None or getattr(frame, "empty", True):
        return None, None
    time_col = "close_time" if "close_time" in frame.columns else "open_time"
    data = frame.copy()
    data[time_col] = pd.to_datetime(data[time_col], utc=True, errors="coerce")
    data = data[data[time_col] <= pd.Timestamp(cutoff)]
    if data.empty:
        return None, None
    row = data.iloc[-1]
    try:
        close = float(row["close"])
    except (TypeError, ValueError):
        return None, None
    stamp = row[time_col]
    if hasattr(stamp, "to_pydatetime"):
        stamp = stamp.to_pydatetime()
    return close, _ts(stamp)


def _return_pct(frame: Any, cutoff: datetime, minutes: int) -> float | None:
    latest, _ = _frame_close_before(frame, cutoff)
    if latest is None or frame is None or getattr(frame, "empty", True):
        return None
    time_col = "close_time" if "close_time" in frame.columns else "open_time"
    data = frame.copy()
    data[time_col] = pd.to_datetime(data[time_col], utc=True, errors="coerce")
    target = pd.Timestamp(cutoff - timedelta(minutes=minutes))
    prior = data[data[time_col] <= target]
    if prior.empty:
        return None
    try:
        old = float(prior.iloc[-1]["close"])
    except (TypeError, ValueError):
        return None
    return ((latest / old) - 1.0) * 100.0 if old else None


def _load_usdt_d_context(history_path: Path, cutoff: datetime) -> dict[str, Any]:
    rows: list[tuple[datetime, dict[str, Any]]] = []
    if history_path.is_file():
        with history_path.open("r", encoding="utf-8", errors="replace") as handle:
            for line in handle:
                try:
                    raw = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(raw, Mapping):
                    continue
                at = _ts(raw.get("observed_at"))
                if at is None or at > cutoff:
                    continue
                if raw.get("available") is False:
                    continue
                rows.append((at, dict(raw)))
    if not rows:
        return {"available": False, "reason": "NO_CAUSAL_USDTD_SAMPLE_AT_OR_BEFORE_TP1"}
    rows.sort(key=lambda pair: pair[0])
    latest_at, latest = rows[-1]
    age_min = max(0.0, (cutoff - latest_at).total_seconds() / 60.0)
    if age_min > USDTD_MAX_SAMPLE_AGE_MIN:
        return {
            "available": False,
            "reason": "CAUSAL_USDTD_SAMPLE_STALE_AT_TP1",
            "usdt_d_sample_at": _iso(latest_at),
            "usdt_d_sample_age_at_tp1_min": round(age_min, 6),
        }

    def prior(minutes: int):
        target = latest_at - timedelta(minutes=minutes)
        candidates = [(at, row) for at, row in rows if at <= target]
        return candidates[-1] if candidates else None

    out = {
        "available": True,
        "usdt_d_pct": latest.get("usdt_d_pct"),
        "usdt_d_pct_ema": latest.get("usdt_d_pct_ema"),
        "usdt_d_sample_at": _iso(latest_at),
        "usdt_d_sample_age_at_tp1_min": round(age_min, 6),
        "source": latest.get("source"),
        "source_mode": latest.get("source_mode"),
        "join_policy": "LATEST_SAMPLE_AT_OR_BEFORE_TP1_MAX_AGE_15M",
    }
    for minutes, key in ((15, "15m"), (60, "1h"), (240, "4h")):
        hit = prior(minutes)
        if hit is None:
            out[f"usdt_d_delta_{key}_pct_points"] = None
            out[f"usdt_d_delta_ema_{key}_pct_points"] = None
            out[f"usdt_d_delta_{key}_actual_lookback_min"] = None
            continue
        old_at, old = hit
        try:
            out[f"usdt_d_delta_{key}_pct_points"] = float(latest.get("usdt_d_pct")) - float(old.get("usdt_d_pct"))
        except (TypeError, ValueError):
            out[f"usdt_d_delta_{key}_pct_points"] = None
        try:
            out[f"usdt_d_delta_ema_{key}_pct_points"] = float(latest.get("usdt_d_pct_ema")) - float(old.get("usdt_d_pct_ema"))
        except (TypeError, ValueError):
            out[f"usdt_d_delta_ema_{key}_pct_points"] = None
        out[f"usdt_d_delta_{key}_actual_lookback_min"] = round((latest_at - old_at).total_seconds() / 60.0, 6)
    return out


def _tp1_context(symbol_frames: Mapping[str, Any], btc_frames: Mapping[str, Any], cutoff: datetime, usdt_d_history: Path) -> dict[str, Any]:
    coin15 = _return_pct(symbol_frames.get("15m"), cutoff, 15)
    coin1h = _return_pct(symbol_frames.get("1h"), cutoff, 60)
    btc15 = _return_pct(btc_frames.get("15m"), cutoff, 15)
    btc1h = _return_pct(btc_frames.get("1h"), cutoff, 60)
    _, coin_at = _frame_close_before(symbol_frames.get("5m"), cutoff)
    _, btc_at = _frame_close_before(btc_frames.get("15m"), cutoff)
    source_at = max([stamp for stamp in (coin_at, btc_at) if stamp is not None], default=cutoff)
    return {
        "observed_at": _iso(source_at),
        "context_as_of": _iso(cutoff),
        "btc": {
            "btc_ret_15m_pct": btc15,
            "btc_ret_1h_pct": btc1h,
            "source": "BINANCE_PUBLIC_BTCUSDT_POINT_IN_TIME",
        },
        "relative_strength": {
            "coin_ret_15m_pct": coin15,
            "coin_ret_1h_pct": coin1h,
            "coin_vs_btc_15m_pct_points": (coin15 - btc15) if coin15 is not None and btc15 is not None else None,
            "coin_vs_btc_1h_pct_points": (coin1h - btc1h) if coin1h is not None and btc1h is not None else None,
            "source": "COIN_MINUS_BTC_POINT_IN_TIME",
        },
        "usdt_d": _load_usdt_d_context(usdt_d_history, cutoff),
    }


def _identity_from_rise(signal: Mapping[str, Any], rise: Mapping[str, Any] | None) -> dict[str, Any]:
    profile = rise.get("decision_profile") if isinstance(rise, Mapping) and isinstance(rise.get("decision_profile"), Mapping) else {}
    cells = profile.get("matched_strategy_cells") if isinstance(profile.get("matched_strategy_cells"), list) else []
    lanes = sorted({str(cell).split("_", 1)[0] for cell in cells if "_" in str(cell)})
    lane = lanes[0] if len(lanes) == 1 else None
    return {
        "detection_id": signal.get("detection_id"),
        "generation_id": signal.get("generation_id"),
        "lane": lane,
        "strategy_id": signal.get("strategy_id"),
        "entry_type": signal.get("entry_type"),
        "rise_profile": profile.get("primary_profile"),
        "rise_profile_confidence": profile.get("profile_confidence"),
        "rise_profile_matched_strategy_cells": cells,
        "rise_profile_selection_uses_outcome": profile.get("selection_uses_outcome"),
    }


def build_one(
    *,
    client: BinancePublicClient,
    signal: Mapping[str, Any],
    macro_root: Path,
    rise_root: Path,
    usdt_d_history: Path,
    snapshot_mode: str,
) -> dict[str, Any]:
    first_hit = signal.get("first_hit_at") if isinstance(signal.get("first_hit_at"), Mapping) else {}
    tp1_at = _ts(first_hit.get("TP1"))
    fill_at = _ts(signal.get("fill_at"))
    if tp1_at is None or fill_at is None:
        raise ValueError("SIGNAL_NOT_TP1_ELIGIBLE")
    symbol = str(signal.get("symbol") or "").upper()
    if not symbol:
        raise ValueError("SIGNAL_SYMBOL_MISSING")

    frames = _fetch_point_in_time(client, symbol, tp1_at)
    btc_frames = _fetch_point_in_time(client, "BTCUSDT", tp1_at)
    sr_frames = {tf: frames[tf] for tf in ("5m", "15m", "1h", "4h") if tf in frames}
    targets = signal.get("targets") if isinstance(signal.get("targets"), list) else []
    tp1_price = float(targets[0]["price"])
    sr = extract_support_resistance(sr_frames, entry_reference=tp1_price)

    detection_id = str(signal.get("detection_id") or "")
    macro = _load(macro_root / f"{detection_id}.json") if detection_id else None
    rise = _load(rise_root / f"{detection_id}.json") if detection_id else None
    structure = signal.get("structure_provenance") if isinstance(signal.get("structure_provenance"), Mapping) else None
    result = build_tp1_causal_snapshot(
        signal=signal,
        bars_1m=_rows(frames.get("1m")),
        bars_5m=_rows(frames.get("5m")),
        bars_15m=_rows(frames.get("15m")),
        structure_provenance=structure,
        identity_context=_identity_from_rise(signal, rise),
        decision_context=macro,
        tp1_event_context=_tp1_context(frames, btc_frames, tp1_at, usdt_d_history),
        support_resistance_at_tp1=sr,
        snapshot_mode=snapshot_mode,
    )
    result["sidecar_model"] = MODEL
    result["source_signal_state_is_read_only"] = True
    result["source_signal_sha256"] = hashlib.sha256(_canonical(signal).encode("utf-8")).hexdigest()
    event_ctx = result.get("tp1_event_context") if isinstance(result.get("tp1_event_context"), Mapping) else {}
    event_payload = event_ctx.get("payload") if isinstance(event_ctx.get("payload"), Mapping) else {}
    usdt_ctx = event_payload.get("usdt_d") if isinstance(event_payload.get("usdt_d"), Mapping) else None
    result["tp1_event_usdt_d_complete"] = bool(isinstance(usdt_ctx, Mapping) and usdt_ctx.get("available"))
    result["tp1_event_usdt_d_reason"] = None if result["tp1_event_usdt_d_complete"] else ((usdt_ctx or {}).get("reason") if isinstance(usdt_ctx, Mapping) else "TP1_EVENT_USDTD_CONTEXT_MISSING")
    return result


def run(
    *, signal_root: Path, output_root: Path, macro_root: Path, rise_root: Path, usdt_d_history: Path,
    signal_id: str | None, snapshot_mode: str, forward_not_before: datetime | None = None,
) -> dict[str, Any]:
    client = BinancePublicClient()
    files = sorted((signal_root / "signals").glob("MSP-*.json"))
    if signal_id:
        files = [signal_root / "signals" / f"{signal_id}.json"]
    if snapshot_mode == "NATIVE_FORWARD" and forward_not_before is None:
        raise ValueError("NATIVE_FORWARD_REQUIRES_FORWARD_NOT_BEFORE")
    cutoff = _ts(forward_not_before) if forward_not_before is not None else None
    created = 0; reused = 0; skipped = 0; skipped_pre_forward = 0; errors: list[dict[str, Any]] = []
    snapshots: list[dict[str, Any]] = []
    for path in files:
        signal = _load(path)
        if signal is None:
            errors.append({"file": str(path), "error": "SIGNAL_JSON_INVALID"}); continue
        first_hit = signal.get("first_hit_at") if isinstance(signal.get("first_hit_at"), Mapping) else {}
        if not first_hit.get("TP1") or not signal.get("fill_at"):
            skipped += 1; continue
        tp1_at = _ts(first_hit.get("TP1"))
        if snapshot_mode == "NATIVE_FORWARD" and cutoff is not None and (tp1_at is None or tp1_at < cutoff):
            skipped_pre_forward += 1
            continue
        sid = str(signal.get("signal_id") or path.stem)
        snapshot_path = output_root / "snapshots" / f"{sid}.json"
        try:
            # Immutable TP1 snapshots must be reused before any market-data fetch.
            # Scheduled forward runs therefore pay fetch cost only once per signal.
            if snapshot_path.is_file():
                payload = _load(snapshot_path)
                if payload is None:
                    raise RuntimeError("EXISTING_SNAPSHOT_JSON_INVALID")
                digest = hashlib.sha256(snapshot_path.read_bytes()).hexdigest()
                reused += 1
                snapshots.append({"signal_id": sid, "symbol": signal.get("symbol"), "created": False, "snapshot_sha256": digest, "rich_feature_complete": payload.get("rich_feature_complete"), "missing_feature_groups": payload.get("missing_feature_groups")})
                continue
            payload = build_one(client=client, signal=signal, macro_root=macro_root, rise_root=rise_root, usdt_d_history=usdt_d_history, snapshot_mode=snapshot_mode)
            made, digest = _atomic_create(snapshot_path, payload)
            created += int(made); reused += int(not made)
            snapshots.append({"signal_id": sid, "symbol": signal.get("symbol"), "created": made, "snapshot_sha256": digest, "rich_feature_complete": payload.get("rich_feature_complete"), "missing_feature_groups": payload.get("missing_feature_groups")})
        except Exception as exc:
            errors.append({"signal_id": sid, "symbol": signal.get("symbol"), "error": f"{type(exc).__name__}:{exc}"})
    summary = {
        "model": MODEL,
        "execution_effect": EXECUTION_EFFECT,
        "generated_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "snapshot_mode": snapshot_mode,
        "forward_not_before": _iso(cutoff) if cutoff is not None else None,
        "created": created, "reused": reused, "skipped_no_tp1": skipped,
        "skipped_pre_forward_start": skipped_pre_forward,
        "errors": errors, "snapshots": snapshots,
        "safety": {"ready_mutation": False, "paper_execution_mutation": False, "telegram_mutation": False, "live_order_change": False, "strategy_mutation": False},
    }
    output_root.mkdir(parents=True, exist_ok=True)
    (output_root / "latest_summary.json").write_text(json.dumps(summary, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--signal-root", type=Path, default=DEFAULT_SIGNAL_ROOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--macro-root", type=Path, default=DEFAULT_MACRO_ROOT)
    parser.add_argument("--rise-root", type=Path, default=DEFAULT_RISE_ROOT)
    parser.add_argument("--usdt-d-history", type=Path, default=DEFAULT_USDTD_HISTORY)
    parser.add_argument("--signal-id")
    parser.add_argument("--snapshot-mode", choices=("CAUSAL_RECONSTRUCTION", "NATIVE_FORWARD"), default="CAUSAL_RECONSTRUCTION")
    parser.add_argument("--forward-not-before", help="UTC/ISO activation watermark required for NATIVE_FORWARD")
    args = parser.parse_args()
    forward_not_before = _ts(args.forward_not_before) if args.forward_not_before else None
    summary = run(signal_root=args.signal_root, output_root=args.output_root, macro_root=args.macro_root, rise_root=args.rise_root, usdt_d_history=args.usdt_d_history, signal_id=args.signal_id, snapshot_mode=args.snapshot_mode, forward_not_before=forward_not_before)
    print("MODEL=" + MODEL)
    print("EXECUTION_EFFECT=NONE")
    print(f"CREATED={summary['created']}")
    print(f"REUSED={summary['reused']}")
    print(f"SKIPPED_NO_TP1={summary['skipped_no_tp1']}")
    print(f"SKIPPED_PRE_FORWARD_START={summary['skipped_pre_forward_start']}")
    print(f"ERROR_COUNT={len(summary['errors'])}")
    print("READY_MUTATION=NO")
    print("PAPER_EXECUTION_MUTATION=NO")
    print("TELEGRAM_MUTATION=NO")
    print("LIVE_ORDER_CHANGE=NO")
    return 0 if not summary["errors"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
