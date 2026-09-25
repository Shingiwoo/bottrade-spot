#!/usr/bin/env python3
from __future__ import annotations

"""F1 A3.0 runner: freeze point-in-time features for Canonical READY anchors."""

import argparse
from collections import Counter
from datetime import UTC, datetime, timedelta
import importlib.util
import json
from pathlib import Path
import sys
import time
from typing import Any, Mapping
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "screener_v33" / "spot_v4" / "causal_feature_snapshot_v1.py"
DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_READY_FEED = DEFAULT_RUNTIME_ROOT / "research" / "spot_v4_canonical_bs_plan_ready_v1" / "ready_feed.json"
DEFAULT_STATE_ROOT = DEFAULT_RUNTIME_ROOT / "research" / "spot_v4_causal_feature_snapshot_v1"
EXPECTED_READY_OWNER = "SPOT_V4_CANONICAL_BS_PLAN_READY_V1"
BINANCE_SPOT = "https://api.binance.com"
USER_AGENT = "bottrade-spot-f1-causal-feature-snapshot/1.0"
TF_API = {"W1":"1w","D1":"1d","12H":"12h","8H":"8h","6H":"6h","4H":"4h","1H":"1h","15M":"15m","5M":"5m"}
TF_MINUTES = {"W1":10080,"D1":1440,"12H":720,"8H":480,"6H":360,"4H":240,"1H":60,"15M":15,"5M":5}
TF_LIMITS = {"W1":80,"D1":80,"12H":90,"8H":90,"6H":90,"4H":100,"1H":120,"15M":140,"5M":160}


def _load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"MODULE_LOAD_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


MODEL = _load_module(MODEL_PATH, "spot_v4_causal_feature_snapshot_v1_model")


def _parse_dt(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        result = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if result.tzinfo is None:
        result = result.replace(tzinfo=UTC)
    return result.astimezone(UTC)


def _iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _bar(row: list[Any]) -> dict[str, Any]:
    return {
        "open_time": int(row[0]), "open": float(row[1]), "high": float(row[2]),
        "low": float(row[3]), "close": float(row[4]), "base_volume": float(row[5]),
        "close_time": int(row[6]), "quote_volume": float(row[7]), "trade_count": int(row[8]),
        "taker_buy_base": float(row[9]), "taker_buy_quote": float(row[10]),
    }


def fetch_klines(symbol: str, tf_label: str, decision_at: datetime, *, timeout: float = 12.0) -> list[dict[str, Any]]:
    interval = TF_API[tf_label]
    limit = TF_LIMITS[tf_label]
    minutes = TF_MINUTES[tf_label]
    start_at = decision_at - timedelta(minutes=minutes * (limit + 4))
    params = urlencode({
        "symbol": symbol,
        "interval": interval,
        "startTime": int(start_at.timestamp() * 1000),
        "endTime": int(decision_at.timestamp() * 1000),
        "limit": min(1000, limit + 4),
    })
    req = Request(f"{BINANCE_SPOT}/api/v3/klines?{params}", headers={"User-Agent":USER_AGENT,"Accept":"application/json"})
    with urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    if not isinstance(payload, list):
        raise RuntimeError(f"BINANCE_KLINES_NON_LIST:{symbol}:{tf_label}")
    return [_bar(row) for row in payload if isinstance(row, list) and len(row) >= 11]


def _read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("JSON_OBJECT_REQUIRED")
    return value


def extract_anchor(row: Mapping[str, Any]) -> tuple[dict[str, Any] | None, Mapping[str, Any] | None, str | None]:
    plan = row.get("plan") if isinstance(row.get("plan"), Mapping) else {}
    entry = plan.get("entry_plan") if isinstance(plan.get("entry_plan"), Mapping) else {}
    signal_id = str(row.get("signal_id") or "")
    lane = str(plan.get("lane") or "").upper()
    decision = _parse_dt(row.get("decision_at") or row.get("ready_at"))
    entry_reference = entry.get("entry_reference")
    if not signal_id.startswith("BSP-"): return None, None, "SIGNAL_ID_INVALID"
    if not row.get("opportunity_id"): return None, None, "OPPORTUNITY_ID_MISSING"
    if not row.get("generation_id"): return None, None, "GENERATION_ID_MISSING"
    if lane not in MODEL.LANES: return None, None, "LANE_INVALID"
    if decision is None: return None, None, "DECISION_AT_INVALID"
    try: entry_reference = float(entry_reference)
    except (TypeError, ValueError): return None, None, "ENTRY_REFERENCE_INVALID"
    if entry_reference <= 0: return None, None, "ENTRY_REFERENCE_INVALID"
    if row.get("canonical_ready") is not True or row.get("immutable") is not True: return None, None, "ROW_NOT_IMMUTABLE_READY"
    if str(row.get("ready_owner") or "") != EXPECTED_READY_OWNER: return None, None, "READY_OWNER_MISMATCH"
    return {
        "signal_id": signal_id,
        "opportunity_id": row.get("opportunity_id"),
        "generation_id": row.get("generation_id"),
        "plan_hash": row.get("plan_hash"),
        "symbol": str(row.get("symbol") or plan.get("symbol") or "").upper(),
        "decision_at": _iso(decision),
        "lane": lane,
        "entry_reference": entry_reference,
    }, plan, None


def ready_rows(feed: Mapping[str, Any]) -> list[dict[str, Any]]:
    if str(feed.get("ready_owner") or "") != EXPECTED_READY_OWNER: raise ValueError("READY_OWNER_MISMATCH")
    if str(feed.get("authority_mode") or "") != "CANONICAL_ACTIVE": raise ValueError("READY_AUTHORITY_NOT_CANONICAL_ACTIVE")
    rows = feed.get("signals")
    if not isinstance(rows, list): raise ValueError("READY_SIGNALS_MISSING")
    return [dict(x) for x in rows if isinstance(x, Mapping)]


def main() -> int:
    parser = argparse.ArgumentParser(description="Build F1 A3.0 causal feature snapshots from Canonical READY anchors.")
    parser.add_argument("--ready-feed", type=Path, default=DEFAULT_READY_FEED)
    parser.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    parser.add_argument("--max-signals", type=int, default=10, help="Newest eligible anchors to process; 0=all.")
    parser.add_argument("--sleep", type=float, default=0.02)
    parser.add_argument("--source-git-sha", default=None)
    args = parser.parse_args()

    feed = _read_json(args.ready_feed)
    source_rows = ready_rows(feed)
    candidates: list[tuple[dict[str, Any], Mapping[str, Any]]] = []
    exclusions = Counter()
    for row in source_rows:
        anchor, plan, reason = extract_anchor(row)
        if anchor is None or plan is None:
            exclusions[reason or "UNKNOWN"] += 1
            continue
        candidates.append((anchor, plan))
    all_eligible_count = len(candidates)
    candidates.sort(key=lambda item: item[0]["decision_at"])
    if args.max_signals > 0:
        candidates = candidates[-args.max_signals:]

    rows: list[dict[str, Any]] = []
    errors: dict[str, list[str]] = {}
    for anchor, plan in candidates:
        symbol = str(anchor["symbol"])
        decision_at = _parse_dt(anchor["decision_at"])
        assert decision_at is not None
        coin_bars: dict[str, list[dict[str, Any]]] = {}
        btc_bars: dict[str, list[dict[str, Any]]] = {}
        source_errors: list[dict[str, Any]] = []
        for tf in MODEL.TF_ORDER:
            try:
                coin_bars[tf] = fetch_klines(symbol, tf, decision_at)
            except Exception as exc:
                coin_bars[tf] = []
                source_errors.append({"source":f"binance.spot.{symbol}.{tf}","error":str(exc)[:400]})
            if args.sleep > 0: time.sleep(args.sleep)
        for tf in ("4H","1H","15M"):
            try:
                btc_bars[tf] = fetch_klines("BTCUSDT", tf, decision_at)
            except Exception as exc:
                btc_bars[tf] = []
                source_errors.append({"source":f"binance.spot.BTCUSDT.{tf}","error":str(exc)[:400]})
            if args.sleep > 0: time.sleep(args.sleep)
        try:
            snapshot = MODEL.build_feature_snapshot(anchor=anchor, plan=plan, coin_bars=coin_bars, btc_bars=btc_bars, source_errors=source_errors)
            MODEL.validate_feature_snapshot(snapshot)
            rows.append(snapshot)
        except Exception as exc:
            errors.setdefault(symbol, []).append(f"{type(exc).__name__}:{exc}")

    args.state_root.mkdir(parents=True, exist_ok=True)
    dataset_path = args.state_root / "feature_snapshots.jsonl"
    dataset_path.write_text("".join(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    summary = {
        "model": MODEL.MODEL,
        "schema_version": MODEL.SCHEMA_VERSION,
        "source_git_sha": args.source_git_sha,
        "generated_at": _iso(datetime.now(UTC)),
        "source_ready_feed": str(args.ready_feed),
        "source_signal_count": len(source_rows),
        "eligible_anchor_count": all_eligible_count,
        "processed_anchor_count": len(candidates),
        "snapshot_row_count": len(rows),
        "unique_symbol_count": len({row["identity"]["symbol"] for row in rows}),
        "lane_counts": dict(Counter(row["decision"]["lane"] for row in rows)),
        "exclusions": dict(exclusions),
        "errors": errors,
        "future_data_read": False,
        "outcome_source_read": False,
        "decision_authority": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "sop_analysis_data_packet_v2_compatible": True,
        "dataset_path": str(dataset_path),
    }
    (args.state_root / "latest_summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0 if rows and not errors else 2


if __name__ == "__main__":
    raise SystemExit(main())
