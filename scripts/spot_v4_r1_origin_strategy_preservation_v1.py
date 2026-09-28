#!/usr/bin/env python3
from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
from datetime import UTC, datetime, timedelta
import hashlib
import json
import math
import os
from pathlib import Path
import sys
from typing import Any, Mapping

MODEL = "SPOT_V4_R1_ORIGIN_STRATEGY_PRESERVATION_V1"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"

DEFAULT_APP_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_FRESH = Path("/home/market-intelligence-research/fresh_rotation_top10_latest.json")
DEFAULT_STATE_ROOT = DEFAULT_APP_ROOT / "research/spot_v4_r1_origin_strategy_preservation_v1"

REVIEWABLE_CELLS = (
    "FAST_BREAKOUT",
    "FAST_PULLBACK",
    "FAST_MOMENTUM",
    "MEDIUM_BREAKOUT",
    "MEDIUM_PULLBACK",
    "MEDIUM_MOMENTUM",
    "MEDIUM_TREND_FOLLOWING",
    "SWING_BREAKOUT",
    "SWING_PULLBACK",
    "SWING_MOMENTUM",
    "SWING_TREND_FOLLOWING",
)
UNDER_SPECIFIED_PATTERN = {
    "FAST_MOMENTUM",
    "MEDIUM_MOMENTUM",
    "SWING_MOMENTUM",
}
OVERLAY_RULE_KEYS = frozenset(
    {"rs_15m_vs_btc_pp", "rs_1h_vs_btc_pp", "rs_4h_vs_btc_pp"}
)
LANE_HORIZON_H = {"FAST": 6, "MEDIUM": 48, "SWING": 168}

MUTATION_CONTRACT = {
    "production_mutation": False,
    "strategy_mutation": False,
    "profile_mutation": False,
    "ready_mutation": False,
    "paper_mutation": False,
    "telegram_mutation": False,
    "be_mutation": False,
    "live_order_change": False,
}


def canonical(value: Any) -> str:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str
    )


def sha(value: Any) -> str:
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def parse_dt(value: Any) -> datetime:
    parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def atomic_json(path: Path, value: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(dict(value), indent=2, sort_keys=True) + "\n")
    os.replace(tmp, path)


def append_jsonl(path: Path, row: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as handle:
        handle.write(json.dumps(dict(row), ensure_ascii=False, sort_keys=True) + "\n")


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        "".join(
            json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows
        )
    )
    os.replace(tmp, path)


def parse_cell(cell: str) -> tuple[str, str]:
    for lane in ("FAST", "MEDIUM", "SWING"):
        prefix = lane + "_"
        if cell.startswith(prefix):
            return lane, cell[len(prefix) :]
    return "UNKNOWN", cell


def finite(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def ema(values: list[float], period: int = 13) -> list[float]:
    if not values:
        return []
    alpha = 2.0 / (period + 1.0)
    out = [float(values[0])]
    for value in values[1:]:
        out.append(alpha * float(value) + (1.0 - alpha) * out[-1])
    return out


def hold_above(values: list[float], period: int = 13) -> tuple[int, float | None]:
    averages = ema(values, period)
    if not averages:
        return 0, None
    count = 0
    for close, average in zip(reversed(values), reversed(averages)):
        if close >= average:
            count += 1
        else:
            break
    return count, averages[-1]


def closed(frame: Any, as_of: datetime):
    import pandas as pd

    if frame is None or getattr(frame, "empty", True):
        return frame
    cutoff = pd.Timestamp(as_of)
    return frame[frame["close_time"] <= cutoff].copy()


def ret_from_closed(frame: Any, bars_back: int = 1) -> float | None:
    if frame is None or len(frame) <= bars_back:
        return None
    start = float(frame.iloc[-1 - bars_back]["close"])
    end = float(frame.iloc[-1]["close"])
    return (end / start - 1.0) * 100.0 if start > 0 else None


def build_facts(
    client: Any,
    symbol: str,
    as_of: datetime,
    btc1: Any,
    btc4: Any,
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    try:
        f5 = closed(client.get_klines(symbol, "5m", 120), as_of)
        f15 = closed(client.get_klines(symbol, "15m", 80), as_of)
        f1 = closed(client.get_klines(symbol, "1h", 8), as_of)
        f4 = closed(client.get_klines(symbol, "4h", 6), as_of)
    except Exception as exc:
        return None, {"status": "FETCH_ERROR", "error": f"{type(exc).__name__}:{exc}"}

    if (
        min(len(f5), len(f15), len(f1), len(f4)) <= 0
        or len(f5) < 48
        or len(f15) < 13
        or len(f1) < 2
        or len(f4) < 2
    ):
        return None, {"status": "INSUFFICIENT_CLOSED_BARS"}

    closes5 = [float(value) for value in f5["close"].tolist()]
    highs5 = [float(value) for value in f5["high"].tolist()]
    lows5 = [float(value) for value in f5["low"].tolist()]
    closes15 = [float(value) for value in f15["close"].tolist()]
    hold5, ema5 = hold_above(closes5)
    hold15, _ = hold_above(closes15)
    latest = closes5[-1]
    if ema5 in (None, 0):
        return None, {"status": "EMA_MISSING"}

    coin1 = ret_from_closed(f1)
    coin4 = ret_from_closed(f4)
    btc_ret1 = ret_from_closed(btc1)
    btc_ret4 = ret_from_closed(btc4)

    facts = {
        "detection_id": f"R1-{symbol}-{int(as_of.timestamp() * 1000)}",
        "symbol": symbol,
        "detection_at": iso(as_of),
        "observer_detection_age_min": 0.0,
        "fill_move_pct": 0.0,
        "ema5_hold": hold5,
        "ema15_hold": hold15,
        "higher_low_5m": bool(len(lows5) >= 3 and lows5[-1] > lows5[-2]),
        "above_ema13_5m": latest >= float(ema5),
        "dist_ema13_5m_pct": (latest / float(ema5) - 1.0) * 100.0,
        "vs_prev1h_high_pct": (latest / max(highs5[-12:]) - 1.0) * 100.0,
        "vs_prev4h_high_pct": (latest / max(highs5[-48:]) - 1.0) * 100.0,
        "macro_available": False,
        "macro_regime": None,
        "btc_stress_state": None,
        "btc_ret_1h_pct": btc_ret1,
        "btc_ret_4h_pct": btc_ret4,
        "coin_ret_15m_pct": None,
        "coin_ret_1h_pct": coin1,
        "coin_ret_4h_pct": coin4,
        "rs_15m_vs_btc_pp": None,
        "rs_1h_vs_btc_pp": (
            coin1 - btc_ret1
            if coin1 is not None and btc_ret1 is not None
            else None
        ),
        "rs_4h_vs_btc_pp": (
            coin4 - btc_ret4
            if coin4 is not None and btc_ret4 is not None
            else None
        ),
        "usdt_d_delta_1h_pp": None,
        "usdt_d_delta_4h_pp": None,
    }
    meta = {
        "status": "PASS",
        "closed_bar_cutoff_5m": str(f5.iloc[-1]["close_time"]),
        "closed_bar_cutoff_15m": str(f15.iloc[-1]["close_time"]),
        "closed_bar_cutoff_1h": str(f1.iloc[-1]["close_time"]),
        "closed_bar_cutoff_4h": str(f4.iloc[-1]["close_time"]),
    }
    return facts, meta


def rule_passes(rule: Any, facts: Mapping[str, Any]) -> bool:
    actual = facts.get(rule.key)
    if actual is None:
        return False
    if rule.op == "is":
        return actual is rule.value
    if rule.op == ">=":
        return float(actual) >= float(rule.value)
    if rule.op == ">":
        return float(actual) > float(rule.value)
    if rule.op == "<=":
        return float(actual) <= float(rule.value)
    if rule.op == "between":
        low, high = rule.value
        return float(low) <= float(actual) <= float(high)
    raise ValueError(rule.op)


def split_eval(
    cell: str, facts: Mapping[str, Any], rules: Mapping[str, Any]
) -> dict[str, Any]:
    cell_rules = list(rules[cell])
    pattern_rules = [rule for rule in cell_rules if rule.key not in OVERLAY_RULE_KEYS]
    overlay_rules = [rule for rule in cell_rules if rule.key in OVERLAY_RULE_KEYS]
    pattern_match = all(rule_passes(rule, facts) for rule in pattern_rules)
    overlay_pass = (
        all(rule_passes(rule, facts) for rule in overlay_rules)
        if overlay_rules
        else True
    )
    return {
        "pattern_match": pattern_match,
        "overlay_pass": overlay_pass,
        "full_match": pattern_match and overlay_pass,
        "pattern_completeness": (
            "UNDER_SPECIFIED_AFTER_RS_SPLIT"
            if cell in UNDER_SPECIFIED_PATTERN
            else "MEANINGFUL_EXISTING_TECHNICAL_RULES"
        ),
    }


def source_union(fresh: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}

    def add(symbol: str, stage: str, payload: Any) -> None:
        symbol = str(symbol or "").upper().strip()
        if not symbol:
            return
        row = out.setdefault(
            symbol, {"symbol": symbol, "source_stages": [], "source_payloads": {}}
        )
        if stage not in row["source_stages"]:
            row["source_stages"].append(stage)
        row["source_payloads"][stage] = deepcopy(payload)

    for item in fresh.get("candidate_pool") or []:
        add(item.get("symbol"), "FRESH_ROTATION_FLOW_ADMITTED", item)

    funnel = (
        fresh.get("funnel_evidence")
        if isinstance(fresh.get("funnel_evidence"), Mapping)
        else {}
    )
    for item in funnel.get("flow_rejections") or []:
        add(item.get("symbol"), "FRESH_ROTATION_FLOW_REJECTED", item)

    for item in fresh.get("early_spot_expansion_candidates") or []:
        add(item.get("symbol"), "EARLY_SPOT_EXPANSION", item)

    return out


def _first_not_none(*values: Any) -> Any:
    for value in values:
        if value is not None:
            return value
    return None


def build_selection_overlays(
    source_row: Mapping[str, Any], facts: Mapping[str, Any]
) -> dict[str, Any]:
    payloads = (
        source_row.get("source_payloads")
        if isinstance(source_row.get("source_payloads"), Mapping)
        else {}
    )
    admitted = payloads.get("FRESH_ROTATION_FLOW_ADMITTED")
    admitted = admitted if isinstance(admitted, Mapping) else {}
    rejected = payloads.get("FRESH_ROTATION_FLOW_REJECTED")
    rejected = rejected if isinstance(rejected, Mapping) else {}
    rejected_metrics = rejected.get("metrics")
    rejected_metrics = rejected_metrics if isinstance(rejected_metrics, Mapping) else {}
    early = payloads.get("EARLY_SPOT_EXPANSION")
    early = early if isinstance(early, Mapping) else {}

    quote_volume = _first_not_none(
        admitted.get("quote_volume_24h"),
        early.get("quote_volume_24h"),
    )
    flow_available = bool(admitted or rejected or early)

    usdt1 = finite(facts.get("usdt_d_delta_1h_pp"))
    usdt4 = finite(facts.get("usdt_d_delta_4h_pp"))
    return {
        "relative_strength_vs_btc": {
            "rs_15m_pp": finite(facts.get("rs_15m_vs_btc_pp")),
            "rs_1h_pp": finite(facts.get("rs_1h_vs_btc_pp")),
            "rs_4h_pp": finite(facts.get("rs_4h_vs_btc_pp")),
            "role": "SELECTION_OVERLAY",
        },
        "flow": {
            "status": "AVAILABLE" if flow_available else "UNAVAILABLE",
            "source_stages": list(source_row.get("source_stages") or []),
            "flow_state": admitted.get("flow_state"),
            "flow_admission_count": admitted.get("flow_admission_count"),
            "flow_votes": rejected_metrics.get("flow_votes"),
            "immediate_flow": rejected_metrics.get("immediate_flow"),
            "taker_buy_ratio_1h": _first_not_none(
                admitted.get("taker_buy_ratio_1h"),
                rejected_metrics.get("taker_buy_ratio_1h"),
            ),
            "volume_accel_1h": _first_not_none(
                admitted.get("volume_accel_1h"),
                rejected_metrics.get("volume_accel_1h"),
            ),
            "volume_accel_4h": _first_not_none(
                admitted.get("volume_accel_4h"),
                rejected_metrics.get("volume_accel_4h"),
            ),
            "rejection_reason_codes": list(rejected.get("reason_codes") or []),
        },
        "liquidity": {
            "status": "AVAILABLE" if quote_volume is not None else "UNAVAILABLE",
            "quote_volume_24h": finite(quote_volume),
            "score_liquidity": finite(admitted.get("score_liquidity")),
        },
        "market_regime": {
            "status": (
                "AVAILABLE"
                if facts.get("macro_regime") is not None
                else "UNAVAILABLE_AT_ORIGIN_SNAPSHOT"
            ),
            "value": facts.get("macro_regime"),
        },
        "btc_context": {
            "status": "AVAILABLE",
            "return_1h_pct": finite(facts.get("btc_ret_1h_pct")),
            "return_4h_pct": finite(facts.get("btc_ret_4h_pct")),
            "stress_state": facts.get("btc_stress_state"),
        },
        "usdt_d_context": {
            "status": (
                "AVAILABLE"
                if usdt1 is not None or usdt4 is not None
                else "UNAVAILABLE_AT_ORIGIN_SNAPSHOT"
            ),
            "delta_1h_pp": usdt1,
            "delta_4h_pp": usdt4,
        },
    }


def source_snapshot_id(
    metadata: Mapping[str, Any], snapshot_sha256: str, captured_at: datetime
) -> str:
    model = str(metadata.get("model") or "UNKNOWN_SOURCE")
    return f"{model}:{iso(captured_at)}:{snapshot_sha256[:16]}"


def latest_closed_cutoff(feature_meta: Mapping[str, Any]) -> str | None:
    values: list[datetime] = []
    for key, value in feature_meta.items():
        if not str(key).startswith("closed_bar_cutoff_") or value is None:
            continue
        try:
            values.append(parse_dt(value))
        except Exception:
            continue
    return iso(max(values)) if values else None


def make_origin_record(
    *,
    symbol: str,
    matched_cells: list[str],
    captured_at: datetime,
    snapshot_id: str,
    snapshot_sha256: str,
    source_row: Mapping[str, Any],
    facts: Mapping[str, Any],
    feature_meta: Mapping[str, Any],
    split_rows: Mapping[str, Mapping[str, Any]],
    matrix_rows: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    matched_cells = sorted(set(matched_cells))
    evidence = []
    valid_until_values = []
    for cell in matched_cells:
        lane, strategy = parse_cell(cell)
        valid_until = captured_at + timedelta(hours=LANE_HORIZON_H[lane])
        valid_until_values.append(valid_until)
        evidence.append(
            {
                "cell": cell,
                "lane": lane,
                "strategy": strategy,
                "origin_first_seen_at": iso(captured_at),
                "origin_valid_until": iso(valid_until),
                "pattern_match": bool(split_rows[cell]["pattern_match"]),
                "selection_overlay_pass": bool(split_rows[cell]["overlay_pass"]),
                "full_match": bool(split_rows[cell]["full_match"]),
                "pattern_completeness": split_rows[cell]["pattern_completeness"],
            }
        )

    record_core = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "symbol": symbol,
        "origin_strategy_matches": matched_cells,
        "origin_strategy_families": sorted(
            {parse_cell(cell)[1] for cell in matched_cells}
        ),
        "origin_strategy_first_seen_at": iso(captured_at),
        "origin_strategy_last_valid_at": iso(max(valid_until_values)),
        "origin_strategy_evidence": evidence,
        "origin_pattern_snapshot": {
            "facts": deepcopy(dict(facts)),
            "facts_sha256": sha(dict(facts)),
            "cells": {
                cell: deepcopy(dict(split_rows[cell])) for cell in matched_cells
            },
        },
        "origin_matrix_snapshot": {
            "cells": {
                cell: deepcopy(dict(matrix_rows[cell])) for cell in REVIEWABLE_CELLS
            },
            "matched_cells": matched_cells,
        },
        "selection_overlays": build_selection_overlays(source_row, facts),
        "source_snapshot_id": snapshot_id,
        "source_snapshot_sha256": snapshot_sha256,
        "closed_bar_cutoff": latest_closed_cutoff(feature_meta),
        "closed_bar_cutoffs_by_tf": deepcopy(dict(feature_meta)),
        "entry_state_strategy": None,
        "entry_state_observed_at": None,
        "future_source_read": False,
        "outcome_source_read": False,
        "outcome_used_for_origin": False,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        **MUTATION_CONTRACT,
    }
    event_id = hashlib.sha256(
        (
            symbol
            + "|"
            + "|".join(matched_cells)
            + "|"
            + iso(captured_at)
            + "|ORIGIN_STRATEGY_PRESERVED"
        ).encode()
    ).hexdigest()[:24]
    return {
        "origin_event_id": event_id,
        "event_type": "ORIGIN_STRATEGY_PRESERVED",
        **record_core,
        "origin_record_sha256": sha(record_core),
    }


def attach_entry_state(
    preserved_origin: Mapping[str, Any],
    entry_state_strategy: str,
    observed_at: str,
) -> dict[str, Any]:
    """Pure helper for the R1 regression contract; no live READY join occurs here."""
    out = deepcopy(dict(preserved_origin))
    out["entry_state_strategy"] = str(entry_state_strategy).upper()
    out["entry_state_observed_at"] = observed_at
    return out


def load_state(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {
            "schema_version": SCHEMA_VERSION,
            "last_snapshot_sha256": None,
            "cells": {},
            "known_origin_event_ids": [],
        }
    return json.loads(path.read_text())


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--app-root", type=Path, default=DEFAULT_APP_ROOT)
    parser.add_argument("--fresh", type=Path, default=DEFAULT_FRESH)
    parser.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    parser.add_argument("--max-source-age-min", type=float, default=20.0)
    args = parser.parse_args()

    sys.path.insert(0, str(args.app_root / "app"))
    from screener_v33.client import BinancePublicClient
    from screener_v33.spot_v4.strategy_matrix_shadow import CELL_RULES, evaluate_matrix

    raw = args.fresh.read_bytes()
    fresh = json.loads(raw)
    metadata = (
        fresh.get("metadata") if isinstance(fresh.get("metadata"), Mapping) else {}
    )
    captured_at = parse_dt(metadata.get("captured_at_utc"))
    now = datetime.now(UTC)
    source_age_min = (now - captured_at).total_seconds() / 60.0
    if source_age_min < -2 or source_age_min > args.max_source_age_min:
        print(
            json.dumps(
                {
                    "status": "SKIP_STALE_OR_FUTURE_SOURCE",
                    "source_age_min": source_age_min,
                    "captured_at": iso(captured_at),
                },
                sort_keys=True,
            )
        )
        return 3

    snapshot_sha256 = hashlib.sha256(raw).hexdigest()
    snapshot_id = source_snapshot_id(metadata, snapshot_sha256, captured_at)
    sources = source_union(fresh)

    client = BinancePublicClient()
    btc1 = closed(client.get_klines("BTCUSDT", "1h", 8), captured_at)
    btc4 = closed(client.get_klines("BTCUSDT", "4h", 6), captured_at)
    if len(btc1) < 2 or len(btc4) < 2:
        raise RuntimeError("BTC_REFERENCE_CLOSED_BARS_MISSING")

    root = args.state_root
    root.mkdir(parents=True, exist_ok=True)
    state_path = root / "state.json"
    event_path = root / "origin_events.jsonl"
    state = load_state(state_path)

    if state.get("last_snapshot_sha256") == snapshot_sha256:
        print(
            json.dumps(
                {
                    "status": "NOOP_SAME_SOURCE_SNAPSHOT",
                    "source_snapshot_id": snapshot_id,
                    "source_snapshot_sha256": snapshot_sha256,
                },
                sort_keys=True,
            )
        )
        return 0

    known = set(state.get("known_origin_event_ids") or [])
    cells_state = state.setdefault("cells", {})
    current_rows: list[dict[str, Any]] = []
    new_events: list[dict[str, Any]] = []
    stage_counts: Counter[str] = Counter()
    feature_errors: Counter[str] = Counter()
    full_counts: Counter[str] = Counter()

    for symbol, source_row in sorted(sources.items()):
        for stage in source_row["source_stages"]:
            stage_counts[stage] += 1

        facts, feature_meta = build_facts(client, symbol, captured_at, btc1, btc4)
        if facts is None:
            feature_errors[str(feature_meta.get("status"))] += 1
            current_rows.append(
                {
                    "symbol": symbol,
                    "source_stages": source_row["source_stages"],
                    "feature_status": feature_meta,
                    "origin_strategy_matches": [],
                }
            )
            continue

        matrix_rows = evaluate_matrix(facts)
        split_rows: dict[str, dict[str, Any]] = {}
        new_cells: list[str] = []

        for cell in REVIEWABLE_CELLS:
            split = split_eval(cell, facts, CELL_RULES)
            split_rows[cell] = split
            key = f"{symbol}|{cell}"
            previous = cells_state.get(key) or {"full_match": False}

            if previous.get("full_match") and previous.get("origin_valid_until"):
                try:
                    if parse_dt(previous["origin_valid_until"]) < captured_at:
                        previous = {**previous, "full_match": False}
                except Exception:
                    previous = {**previous, "full_match": False}

            if split["full_match"]:
                full_counts[cell] += 1

            if split["full_match"] and not previous.get("full_match"):
                lane, _ = parse_cell(cell)
                valid_until = captured_at + timedelta(hours=LANE_HORIZON_H[lane])
                new_cells.append(cell)
                cells_state[key] = {
                    "full_match": True,
                    "pattern_match": split["pattern_match"],
                    "origin_first_seen_at": iso(captured_at),
                    "origin_valid_until": iso(valid_until),
                    "last_seen_at": iso(captured_at),
                }
            else:
                updated = dict(previous)
                updated.update(
                    {
                        "full_match": split["full_match"],
                        "pattern_match": split["pattern_match"],
                        "last_seen_at": iso(captured_at),
                    }
                )
                cells_state[key] = updated

        if new_cells:
            record = make_origin_record(
                symbol=symbol,
                matched_cells=new_cells,
                captured_at=captured_at,
                snapshot_id=snapshot_id,
                snapshot_sha256=snapshot_sha256,
                source_row=source_row,
                facts=facts,
                feature_meta=feature_meta,
                split_rows=split_rows,
                matrix_rows=matrix_rows,
            )
            if record["origin_event_id"] not in known:
                append_jsonl(event_path, record)
                new_events.append(record)
                known.add(record["origin_event_id"])

        active_matches = []
        for cell in REVIEWABLE_CELLS:
            previous = cells_state.get(f"{symbol}|{cell}") or {}
            if (
                previous.get("origin_valid_until")
                and parse_dt(previous["origin_valid_until"]) >= captured_at
            ):
                active_matches.append(cell)

        current_rows.append(
            {
                "symbol": symbol,
                "source_stages": source_row["source_stages"],
                "feature_status": feature_meta,
                "current_full_matches": sorted(
                    cell for cell, row in split_rows.items() if row["full_match"]
                ),
                "active_preserved_origin_matches": sorted(set(active_matches)),
                "new_preserved_origin_matches": sorted(new_cells),
                "future_source_read": False,
                "outcome_source_read": False,
            }
        )

    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": "PASS",
        "observed_at": iso(now),
        "source_captured_at": iso(captured_at),
        "source_age_min": round(source_age_min, 6),
        "source_snapshot_id": snapshot_id,
        "source_snapshot_sha256": snapshot_sha256,
        "source_model": metadata.get("model"),
        "source_schema_version": metadata.get("schema_version"),
        "source_symbol_count": len(sources),
        "source_stage_counts": dict(stage_counts),
        "current_full_match_counts": dict(full_counts),
        "new_origin_event_count": len(new_events),
        "feature_error_counts": dict(feature_errors),
        "closed_bar_policy": "close_time <= source_captured_at",
        "origin_strategy_role": "MULTI_LABEL_PRESERVED_PRE_ADMISSION",
        "entry_state_strategy_role": "SEPARATE_NOT_JOINED_IN_R1",
        "future_source_read": False,
        "outcome_source_read": False,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        **MUTATION_CONTRACT,
    }

    write_jsonl(root / "current.jsonl", current_rows)
    atomic_json(root / "latest.json", summary)
    state.update(
        {
            "last_snapshot_sha256": snapshot_sha256,
            "last_captured_at": iso(captured_at),
            "known_origin_event_ids": sorted(known),
            "cells": cells_state,
        }
    )
    atomic_json(state_path, state)
    print(json.dumps(summary, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
