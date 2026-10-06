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
USER_AGENT = "bottrade-spot-f1-causal-feature-snapshot/1.1"
COLLECTOR_MODEL = "SPOT_V4_CAUSAL_FEATURE_SNAPSHOT_COLLECTOR_V1"
COLLECTOR_SCHEMA_VERSION = "1.0.0"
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


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        value = json.loads(line)
        if not isinstance(value, Mapping):
            raise ValueError(f"JSONL_OBJECT_REQUIRED:{path}:{line_no}")
        rows.append(dict(value))
    return rows


def _atomic_text(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(value, encoding="utf-8")
    tmp.replace(path)


def _atomic_json(path: Path, value: Mapping[str, Any]) -> None:
    _atomic_text(path, json.dumps(value, indent=2, sort_keys=True) + "\n")


def _anchor_identity(anchor: Mapping[str, Any]) -> tuple[str, str, str, str, str, str]:
    return (
        str(anchor.get("signal_id") or ""),
        str(anchor.get("opportunity_id") or ""),
        str(anchor.get("generation_id") or ""),
        str(anchor.get("plan_hash") or ""),
        str(anchor.get("symbol") or "").upper(),
        str(anchor.get("decision_at") or ""),
    )


def _snapshot_identity(snapshot: Mapping[str, Any]) -> tuple[str, str, str, str, str, str]:
    identity = snapshot.get("identity") if isinstance(snapshot.get("identity"), Mapping) else {}
    decision = snapshot.get("decision") if isinstance(snapshot.get("decision"), Mapping) else {}
    return (
        str(identity.get("signal_id") or ""),
        str(identity.get("opportunity_id") or ""),
        str(identity.get("generation_id") or ""),
        str(identity.get("plan_hash") or ""),
        str(identity.get("symbol") or "").upper(),
        str(decision.get("decision_at") or ""),
    )


def prepare_incremental_candidates(
    candidates: list[tuple[dict[str, Any], Mapping[str, Any]]],
    existing_rows: list[dict[str, Any]],
    *,
    activation_at: datetime | None,
) -> tuple[
    list[tuple[dict[str, Any], Mapping[str, Any]]],
    list[dict[str, Any]],
    Counter[str],
]:
    """Return missing eligible anchors while preserving exact prior snapshots.

    Existing snapshots are immutable by exact identity. A repeated signal_id with
    different opportunity/generation/plan/symbol/decision identity is rejected.
    """
    existing_exact: dict[tuple[str, str, str, str, str, str], dict[str, Any]] = {}
    existing_by_signal: dict[str, tuple[str, str, str, str, str, str]] = {}
    preserved: list[dict[str, Any]] = []
    exclusions: Counter[str] = Counter()

    for row in existing_rows:
        MODEL.validate_feature_snapshot(row)
        key = _snapshot_identity(row)
        if not all(key):
            raise ValueError("F1_INCREMENTAL_EXISTING_IDENTITY_INCOMPLETE")
        signal_id = key[0]
        previous = existing_by_signal.get(signal_id)
        if previous is not None and previous != key:
            raise ValueError(f"F1_INCREMENTAL_EXISTING_SIGNAL_COLLISION:{signal_id}")
        if key in existing_exact:
            raise ValueError(f"F1_INCREMENTAL_DUPLICATE_EXISTING_IDENTITY:{signal_id}")
        existing_by_signal[signal_id] = key
        existing_exact[key] = row
        preserved.append(row)

    missing: list[tuple[dict[str, Any], Mapping[str, Any]]] = []
    seen_feed_exact: set[tuple[str, str, str, str, str, str]] = set()
    seen_feed_signal: dict[str, tuple[str, str, str, str, str, str]] = {}

    for anchor, plan in candidates:
        decision_at = _parse_dt(anchor.get("decision_at"))
        if decision_at is None:
            exclusions["DECISION_AT_INVALID"] += 1
            continue
        if activation_at is not None and decision_at < activation_at:
            exclusions["PRE_ACTIVATION"] += 1
            continue

        key = _anchor_identity(anchor)
        signal_id = key[0]
        prior_feed = seen_feed_signal.get(signal_id)
        if prior_feed is not None and prior_feed != key:
            raise ValueError(f"F1_INCREMENTAL_FEED_SIGNAL_COLLISION:{signal_id}")
        if key in seen_feed_exact:
            exclusions["DUPLICATE_FEED_EXACT_IDENTITY"] += 1
            continue
        seen_feed_signal[signal_id] = key
        seen_feed_exact.add(key)

        previous = existing_by_signal.get(signal_id)
        if previous is not None and previous != key:
            raise ValueError(f"F1_INCREMENTAL_IDENTITY_DRIFT:{signal_id}")
        if key in existing_exact:
            exclusions["ALREADY_COLLECTED"] += 1
            continue
        missing.append((anchor, plan))

    return missing, preserved, exclusions


def merge_snapshots(
    preserved: list[dict[str, Any]], new_rows: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    merged = [*preserved, *new_rows]
    exact: set[tuple[str, str, str, str, str, str]] = set()
    signal_map: dict[str, tuple[str, str, str, str, str, str]] = {}
    for row in merged:
        key = _snapshot_identity(row)
        signal_id = key[0]
        if key in exact:
            raise ValueError(f"F1_INCREMENTAL_DUPLICATE_MERGED_IDENTITY:{signal_id}")
        previous = signal_map.get(signal_id)
        if previous is not None and previous != key:
            raise ValueError(f"F1_INCREMENTAL_MERGED_SIGNAL_COLLISION:{signal_id}")
        exact.add(key)
        signal_map[signal_id] = key
    merged.sort(key=lambda row: (_snapshot_identity(row)[5], _snapshot_identity(row)[0]))
    return merged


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
    parser = argparse.ArgumentParser(
        description="Build F1 A3.0 causal feature snapshots from Canonical READY anchors."
    )
    parser.add_argument("--ready-feed", type=Path, default=DEFAULT_READY_FEED)
    parser.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    parser.add_argument(
        "--max-signals",
        type=int,
        default=10,
        help=(
            "Anchors to process in this run; 0=all selected. In incremental "
            "mode the limit applies only to missing exact identities."
        ),
    )
    parser.add_argument(
        "--selection-order",
        choices=("oldest", "newest"),
        default="newest",
        help="Order used before --max-signals is applied.",
    )
    parser.add_argument(
        "--incremental",
        action="store_true",
        help="Preserve validated existing snapshots and fetch only missing exact identities.",
    )
    parser.add_argument(
        "--activation-at",
        default=None,
        help="Optional ISO-8601 causal collection watermark; earlier READY anchors are excluded.",
    )
    parser.add_argument(
        "--runtime-max-sec",
        type=float,
        default=0.0,
        help="Graceful per-run budget. 0 disables the budget.",
    )
    parser.add_argument("--request-timeout", type=float, default=12.0)
    parser.add_argument("--sleep", type=float, default=0.02)
    parser.add_argument("--source-git-sha", default=None)
    args = parser.parse_args()

    activation_at = _parse_dt(args.activation_at) if args.activation_at else None
    if args.activation_at and activation_at is None:
        raise SystemExit("ACTIVATION_AT_INVALID")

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

    args.state_root.mkdir(parents=True, exist_ok=True)
    dataset_path = args.state_root / "feature_snapshots.jsonl"
    existing_rows = _read_jsonl(dataset_path) if args.incremental else []

    if args.incremental:
        missing, preserved_rows, incremental_exclusions = prepare_incremental_candidates(
            candidates,
            existing_rows,
            activation_at=activation_at,
        )
        exclusions.update(incremental_exclusions)
        selected_pool = missing
    else:
        preserved_rows = []
        selected_pool = []
        for anchor, plan in candidates:
            decision_at = _parse_dt(anchor.get("decision_at"))
            if activation_at is not None and decision_at is not None and decision_at < activation_at:
                exclusions["PRE_ACTIVATION"] += 1
                continue
            selected_pool.append((anchor, plan))

    missing_eligible_count = len(selected_pool)
    selected_pool.sort(key=lambda item: (item[0]["decision_at"], item[0]["signal_id"]))
    if args.selection_order == "newest":
        if args.max_signals > 0:
            selected = selected_pool[-args.max_signals:]
        else:
            selected = selected_pool
    else:
        if args.max_signals > 0:
            selected = selected_pool[: args.max_signals]
        else:
            selected = selected_pool

    new_rows: list[dict[str, Any]] = []
    errors: dict[str, list[str]] = {}
    source_request_count = 0
    runtime_budget_exhausted = False
    started_monotonic = time.monotonic()

    for anchor, plan in selected:
        if (
            args.runtime_max_sec > 0
            and new_rows
            and time.monotonic() - started_monotonic >= args.runtime_max_sec
        ):
            runtime_budget_exhausted = True
            break

        symbol = str(anchor["symbol"])
        decision_at = _parse_dt(anchor["decision_at"])
        assert decision_at is not None
        coin_bars: dict[str, list[dict[str, Any]]] = {}
        btc_bars: dict[str, list[dict[str, Any]]] = {}
        source_errors: list[dict[str, Any]] = []

        for tf in MODEL.TF_ORDER:
            source_request_count += 1
            try:
                coin_bars[tf] = fetch_klines(
                    symbol, tf, decision_at, timeout=args.request_timeout
                )
            except Exception as exc:
                coin_bars[tf] = []
                source_errors.append(
                    {
                        "source": f"binance.spot.{symbol}.{tf}",
                        "error": str(exc)[:400],
                    }
                )
            if args.sleep > 0:
                time.sleep(args.sleep)

        for tf in ("4H", "1H", "15M"):
            source_request_count += 1
            try:
                btc_bars[tf] = fetch_klines(
                    "BTCUSDT", tf, decision_at, timeout=args.request_timeout
                )
            except Exception as exc:
                btc_bars[tf] = []
                source_errors.append(
                    {
                        "source": f"binance.spot.BTCUSDT.{tf}",
                        "error": str(exc)[:400],
                    }
                )
            if args.sleep > 0:
                time.sleep(args.sleep)

        try:
            snapshot = MODEL.build_feature_snapshot(
                anchor=anchor,
                plan=plan,
                coin_bars=coin_bars,
                btc_bars=btc_bars,
                source_errors=source_errors,
            )
            MODEL.validate_feature_snapshot(snapshot)
            new_rows.append(snapshot)
        except Exception as exc:
            errors.setdefault(symbol, []).append(f"{type(exc).__name__}:{exc}")

    if args.incremental:
        output_rows = merge_snapshots(preserved_rows, new_rows)
    else:
        output_rows = merge_snapshots([], new_rows)

    _atomic_text(
        dataset_path,
        "".join(
            json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n"
            for row in output_rows
        ),
    )

    processed_anchor_count = len(new_rows) + sum(len(v) for v in errors.values())
    remaining_missing_count = max(0, missing_eligible_count - len(new_rows))
    summary = {
        "model": MODEL.MODEL,
        "schema_version": MODEL.SCHEMA_VERSION,
        "collector_model": COLLECTOR_MODEL,
        "collector_schema_version": COLLECTOR_SCHEMA_VERSION,
        "collection_mode": "INCREMENTAL" if args.incremental else "REBUILD",
        "source_git_sha": args.source_git_sha,
        "generated_at": _iso(datetime.now(UTC)),
        "activation_at": _iso(activation_at) if activation_at is not None else None,
        "selection_order": args.selection_order,
        "source_ready_feed": str(args.ready_feed),
        "source_signal_count": len(source_rows),
        "eligible_anchor_count": all_eligible_count,
        "existing_snapshot_count": len(existing_rows),
        "missing_eligible_count": missing_eligible_count,
        "selected_anchor_count": len(selected),
        "processed_anchor_count": processed_anchor_count,
        "new_snapshot_count": len(new_rows),
        "preserved_snapshot_count": len(preserved_rows),
        "remaining_missing_count": remaining_missing_count,
        "snapshot_row_count": len(output_rows),
        "unique_symbol_count": len({row["identity"]["symbol"] for row in output_rows}),
        "lane_counts": dict(Counter(row["decision"]["lane"] for row in output_rows)),
        "source_request_count": source_request_count,
        "runtime_max_sec": args.runtime_max_sec,
        "runtime_budget_exhausted": runtime_budget_exhausted,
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
    _atomic_json(args.state_root / "latest_summary.json", summary)
    print(json.dumps(summary, indent=2, sort_keys=True))

    if errors:
        return 2
    if not output_rows:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
