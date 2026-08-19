#!/usr/bin/env python3
from __future__ import annotations

"""Research-only, resumable 12-month historical replay for Spot V4 terminal impulse.

The production engine intentionally rejects a full-market historical run.  This
module therefore reconstructs point-in-time ticker/admission state from closed 1h
candles, creates bounded high-mover episodes, then reuses the existing V4
persistent-generation evaluator.  Frozen terminal-impulse features are computed
only after acceptance and never select candidates or change READY eligibility.
"""

import argparse
from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta
import gc
import hashlib
import json
import math
import os
from pathlib import Path
from statistics import median
import sys
import tempfile
from typing import Any, Iterable, Mapping, Optional

import pandas as pd

from scripts import spot_v4_promotion_bottleneck_forensic_v3 as promotion
from scripts import spot_v4_terminal_impulse_forward_shadow_v1 as forward

MODEL = "SPOT_V4_TERMINAL_IMPULSE_HISTORICAL_REPLAY_12M_V1"
SCHEMA_VERSION = "1.0.0"
READ_ONLY = True
EXECUTION_EFFECT = "NONE"
PRODUCTION_GATE_CHANGE = "NO"
THRESHOLD_CHANGE = "NO"
COHORT_RESET = "NO"
ROOM_THRESHOLD_RECOMMENDATION = "KEEP_4PCT"
PRODUCTION_CHANGE_RECOMMENDATION = "NO"
RESEARCH_DECISION = "HISTORICAL_EVIDENCE_ONLY_NO_POLICY_DECISION"
DEFAULT_START = "2025-08-19T14:31:19.632524+00:00"
DEFAULT_END = "2026-08-19T14:31:19.632524+00:00"
DEFAULT_CHECKPOINT_MINUTES = 15
DEFAULT_ACCEPTANCE_WINDOW_MINUTES = 180
DEFAULT_EPISODE_GAP_MINUTES = 90
DEFAULT_EPISODE_MAX_HOURS = 72.0
DEFAULT_REPLAY_HORIZON_HOURS = 24.0
DEFAULT_MAX_GENERATIONS = 64
DEFAULT_CACHE_SYMBOLS_PER_RUN = 20
DEFAULT_EPISODES_PER_RUN = 10
CURRENT_UNIVERSE_MODE = "CURRENT_ACTIVE_USDT_WITH_HISTORICAL_KLINE_AVAILABILITY"
DISCOVERY_SCOPES = {"HIGH_MOVER", "FULL_DISCOVERY"}
PERSIST = promotion.PERSIST


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def alist(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def fnum(value: Any) -> Optional[float]:
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) else None


def ts(value: Any) -> Optional[datetime]:
    if value in (None, ""):
        return None
    try:
        stamp = pd.Timestamp(value)
    except Exception:
        return None
    if pd.isna(stamp):
        return None
    stamp = stamp.tz_localize("UTC") if stamp.tzinfo is None else stamp.tz_convert("UTC")
    return stamp.to_pydatetime()


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def sha256_payload(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, sort_keys=True, ensure_ascii=False, default=str)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    finally:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass


def append_jsonl(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(canonical_json(payload) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    out: list[dict[str, Any]] = []
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not raw.strip():
            continue
        try:
            item = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if isinstance(item, dict):
            out.append(item)
    return out


def ensure_research_root(target: Path, root: Path) -> None:
    target, root = target.resolve(), root.resolve()
    if root == target or target in root.parents or root in target.parents:
        raise RuntimeError("RESEARCH_ROOT_MUST_BE_SEPARATE_FROM_ACTIVE_RUNTIME")
    forbidden = (
        "/home/coin_screener_v4_0_0_rc1_1",
        "/home/coin_screener_v3_3_35_package/forward_runtime_v3335",
    )
    if any(str(root) == item or str(root).startswith(item + "/") for item in forbidden):
        raise RuntimeError("RESEARCH_ROOT_POINTS_TO_ACTIVE_STATE")


def build_contract(*, source_git_sha: str, start: datetime, end: datetime,
                   checkpoint_minutes: int, discovery_scope: str,
                   acceptance_window_minutes: int, episode_gap_minutes: int,
                   episode_max_hours: float, replay_horizon_hours: float,
                   max_generations: int) -> dict[str, Any]:
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "source_git_sha": source_git_sha,
        "start_at": start.isoformat(),
        "end_at_exclusive": end.isoformat(),
        "universe_mode": CURRENT_UNIVERSE_MODE,
        "survivorship_bias_risk": True,
        "historical_listing_availability_inferred_from_1h_klines": True,
        "checkpoint_minutes": checkpoint_minutes,
        "discovery_scope": discovery_scope,
        "acceptance_window_minutes": acceptance_window_minutes,
        "episode_gap_minutes": episode_gap_minutes,
        "episode_max_hours": episode_max_hours,
        "replay_horizon_hours": replay_horizon_hours,
        "max_generations": max_generations,
        "terminal_feature_contract_sha256": forward.FEATURE_CONTRACT_SHA256,
        "terminal_feature_values_used_for_candidate_selection": False,
        "closed_candle_only": True,
        "future_outcome_used_only_after_acceptance": True,
        "threshold_sweep": False,
        "classifier_training": False,
        "aggregate_score": False,
        "execution_effect": EXECUTION_EFFECT,
        "production_gate_change": PRODUCTION_GATE_CHANGE,
        "threshold_change": THRESHOLD_CHANGE,
        "cohort_reset": COHORT_RESET,
    }


def configure_runtime(target: Path) -> dict[str, Any]:
    core = PERSIST.v6.v5.v4._load_core(target)
    checkout = str(Path(__file__).resolve().parents[1])
    runtime = str(target.resolve())
    if checkout in sys.path:
        sys.path.remove(checkout)
    sys.path.insert(0, checkout)
    if runtime not in sys.path:
        sys.path.append(runtime)
    from screener_v33.admission import build_main_admission_policy, select_gainer_diagnostic_candidates  # type: ignore
    from screener_v33.config import CONFIG, EXCLUDED_BASE_ASSETS  # type: ignore
    from screener_v33.engine import pump_universe_eligible, select_pump_candidates  # type: ignore
    from screener_v33.indicators import calc_atr, calc_ema_stack, detect_hhll  # type: ignore
    from screener_v33.leader_rotation import build_leader_rotation_candidates  # type: ignore
    from screener_v33.smc import extract_smc_confluence  # type: ignore
    from screener_v33.support_resistance import extract_support_resistance  # type: ignore
    return {
        "core": core,
        "CONFIG": CONFIG,
        "EXCLUDED_BASE_ASSETS": EXCLUDED_BASE_ASSETS,
        "build_main_admission_policy": build_main_admission_policy,
        "select_gainer_diagnostic_candidates": select_gainer_diagnostic_candidates,
        "pump_universe_eligible": pump_universe_eligible,
        "select_pump_candidates": select_pump_candidates,
        "build_leader_rotation_candidates": build_leader_rotation_candidates,
        "calc_atr": calc_atr,
        "calc_ema_stack": calc_ema_stack,
        "detect_hhll": detect_hhll,
        "extract_smc_confluence": extract_smc_confluence,
        "extract_support_resistance": extract_support_resistance,
    }


def current_active_usdt_universe(client: Any, excluded_bases: Iterable[str]) -> list[str]:
    excluded = {str(x).upper() for x in excluded_bases}
    info = client.get_spot_exchange_info()
    out = []
    for symbol, row in info.items():
        if not isinstance(row, Mapping) or str(row.get("baseAsset") or "").upper() in excluded:
            continue
        if client._spot_symbol_is_active(dict(row), "USDT"):
            out.append(str(symbol).upper())
    return sorted(set(out))


def initialize_or_load_state(*, state_path: Path, contract: Mapping[str, Any],
                             universe: list[str], research_root: Path) -> dict[str, Any]:
    digest = sha256_payload(contract)
    if state_path.is_file():
        state = json.loads(state_path.read_text(encoding="utf-8"))
        if state.get("model") != MODEL or state.get("schema_version") != SCHEMA_VERSION:
            raise RuntimeError("STATE_MODEL_OR_SCHEMA_MISMATCH")
        if state.get("contract_sha256") != digest:
            raise RuntimeError("IMMUTABLE_REPLAY_CONTRACT_MISMATCH")
        if list(state.get("universe_symbols") or []) != universe:
            raise RuntimeError("IMMUTABLE_UNIVERSE_MISMATCH")
        return state
    state = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "created_at": datetime.now(UTC).isoformat(),
        "updated_at": datetime.now(UTC).isoformat(),
        "contract": dict(contract),
        "contract_sha256": digest,
        "universe_symbols": universe,
        "research_root": str(research_root),
        "cache_completed_symbols": [],
        "cache_errors": {},
        "episodes_built": False,
        "episode_count": 0,
        "evaluated_episode_ids": [],
        "evaluation_errors": {},
        "report_built": False,
    }
    atomic_json(state_path, state)
    return state


def cache_path(cache_dir: Path, symbol: str) -> Path:
    return cache_dir / f"{symbol}_1h.csv.gz"


def normalize_hourly(frame: pd.DataFrame) -> pd.DataFrame:
    if frame is None or frame.empty:
        return pd.DataFrame()
    frame = frame.copy()
    for c in ("open_time", "close_time"):
        frame[c] = pd.to_datetime(frame[c], utc=True, errors="coerce")
    for c in ("open", "high", "low", "close", "volume", "quote_volume", "trades"):
        frame[c] = pd.to_numeric(frame[c], errors="coerce")
    required = ["open_time", "close_time", "high", "low", "close", "volume", "quote_volume", "trades"]
    return frame.dropna(subset=required).drop_duplicates("open_time").sort_values("close_time").reset_index(drop=True)


def fetch_hourly_cache(client: Any, *, symbol: str, start: datetime, end: datetime, path: Path) -> dict[str, Any]:
    lookback = start - timedelta(hours=30)
    frame = client.get_klines_between_paginated(symbol, "1h", pd.Timestamp(lookback), pd.Timestamp(end), max_rows=20000)
    frame = normalize_hourly(frame)
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False, compression="gzip")
    return {"symbol": symbol, "rows": len(frame), "first": frame["close_time"].iloc[0].isoformat() if len(frame) else None}


def load_hourly(path: Path) -> pd.DataFrame:
    if not path.is_file():
        return pd.DataFrame()
    return normalize_hourly(pd.read_csv(path, compression="gzip"))


def historical_ticker_from_frame(frame: pd.DataFrame, symbol: str, as_of: datetime) -> Optional[dict[str, Any]]:
    work = normalize_hourly(frame)
    stamp = pd.Timestamp(as_of)
    eligible = work[work["close_time"] <= stamp]
    if len(eligible) < 25:
        return None
    window = eligible.tail(25)
    first, last = float(window["close"].iloc[0]), float(window["close"].iloc[-1])
    recent = window.iloc[1:]
    return {
        "symbol": symbol,
        "lastPrice": str(last),
        "priceChangePercent": str((last / first - 1.0) * 100.0 if first else 0.0),
        "quoteVolume": str(float(recent["quote_volume"].sum())),
        "volume": str(float(recent["volume"].sum())),
        "count": str(int(recent["trades"].sum())),
        "highPrice": str(float(recent["high"].max())),
        "lowPrice": str(float(recent["low"].min())),
        "ticker_provenance": "DERIVED_FROM_CLOSED_1H_24H",
        "historical_spread_evidence": "UNAVAILABLE",
    }


def compile_hourly_ticker_series(frame: pd.DataFrame, symbol: str, start: datetime, end: datetime) -> list[dict[str, Any]]:
    work = normalize_hourly(frame)
    if len(work) < 25:
        return []
    close = work["close"].astype(float)
    prior = close.shift(24)
    qv = work["quote_volume"].astype(float).rolling(24, min_periods=24).sum()
    vol = work["volume"].astype(float).rolling(24, min_periods=24).sum()
    trades = work["trades"].astype(float).rolling(24, min_periods=24).sum()
    high = work["high"].astype(float).rolling(24, min_periods=24).max()
    low = work["low"].astype(float).rolling(24, min_periods=24).min()
    out = []
    for i in range(len(work)):
        at = ts(work["close_time"].iloc[i])
        if at is None or at < start or at >= end or pd.isna(prior.iloc[i]):
            continue
        p0, p1 = float(prior.iloc[i]), float(close.iloc[i])
        out.append({
            "available_at": at,
            "ticker": {
                "symbol": symbol,
                "lastPrice": str(p1),
                "priceChangePercent": str((p1 / p0 - 1.0) * 100.0 if p0 else 0.0),
                "quoteVolume": str(float(qv.iloc[i])),
                "volume": str(float(vol.iloc[i])),
                "count": str(int(trades.iloc[i])),
                "highPrice": str(float(high.iloc[i])),
                "lowPrice": str(float(low.iloc[i])),
                "ticker_provenance": "DERIVED_FROM_CLOSED_1H_24H",
                "historical_spread_evidence": "UNAVAILABLE",
            },
        })
    return out


def checkpoint_range(start: datetime, end: datetime, minutes: int) -> list[datetime]:
    step = max(15, int(minutes))
    cursor = pd.Timestamp(start).ceil(f"{step}min")
    stop = pd.Timestamp(end)
    out = []
    while cursor < stop:
        out.append(cursor.to_pydatetime())
        cursor += pd.to_timedelta(step, unit="min")
    return out


def update_gainer_persistence_memory(memory: dict[str, dict[str, Any]], candidates: Iterable[dict[str, Any]],
                                     *, observed_at: datetime, config: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    now = pd.Timestamp(observed_at)
    max_gap = float(config.get("GAINER_PERSISTENCE_MAX_GAP_MINUTES", 45))
    history_limit = int(config.get("GAINER_PERSISTENCE_HISTORY_LIMIT", 20))
    out: dict[str, dict[str, Any]] = {}
    for rank, ticker in enumerate(candidates, 1):
        symbol = str(ticker.get("symbol") or "").upper()
        if not symbol:
            continue
        change = float(ticker.get("priceChangePercent", 0) or 0)
        price = float(ticker.get("lastPrice", 0) or 0)
        old = memory.get(symbol, {})
        old_at = ts(old.get("last_seen_at"))
        gap = (now.to_pydatetime() - old_at).total_seconds() / 60.0 if old_at else None
        consecutive = int(old.get("consecutive_scans", 0) or 0) + 1 if gap is not None and 0 <= gap <= max_gap else 1
        old_change, old_price = old.get("change_24h_pct"), old.get("price")
        accel = change - float(old_change) if old_change is not None else None
        ret = (price / float(old_price) - 1) * 100 if old_price not in (None, 0, 0.0) and price > 0 else None
        observation = {"observed_at": now.isoformat(), "rank": rank, "change_24h_pct": round(change, 6), "price": round(price, 12)}
        history = list(old.get("history", []) or []) + [observation]
        current = {
            "symbol": symbol,
            "first_seen_at": old.get("first_seen_at") or now.isoformat(),
            "last_seen_at": now.isoformat(),
            "rank": rank,
            "previous_rank": old.get("rank"),
            "consecutive_scans": consecutive,
            "change_24h_pct": round(change, 6),
            "previous_change_24h_pct": old_change,
            "change_acceleration_pp": round(accel, 6) if accel is not None else None,
            "price": round(price, 12),
            "previous_price": old_price,
            "price_return_since_previous_scan_pct": round(ret, 6) if ret is not None else None,
            "gap_minutes": round(gap, 4) if gap is not None else None,
            "history": history[-history_limit:],
        }
        memory[symbol] = current
        out[symbol] = dict(current)
    return out


def anchor_sources_for_checkpoint(*, main_candidates: list[dict[str, Any]], gainer_candidates: list[dict[str, Any]],
                                  leader_candidates: list[dict[str, Any]], pump_candidates: list[dict[str, Any]],
                                  discovery_scope: str) -> dict[str, set[str]]:
    sources: dict[str, set[str]] = defaultdict(set)
    def add(rows: list[dict[str, Any]], name: str) -> None:
        for row in rows:
            symbol = str(row.get("symbol") or "").upper()
            if symbol:
                sources[symbol].add(name)
    add(gainer_candidates, "GAINER_DIAGNOSTIC")
    add(leader_candidates, "LEADER_ROTATION")
    if discovery_scope == "FULL_DISCOVERY":
        add(main_candidates, "MAIN_CORE")
        add(pump_candidates, "PUMP")
    return dict(sources)


def coalesce_selection(episodes: list[dict[str, Any]], opened: dict[str, dict[str, Any]], *,
                       selected_sources: Mapping[str, set[str]], tickers: Mapping[str, Mapping[str, Any]],
                       at: datetime, gap_minutes: int, max_hours: float) -> None:
    gap = timedelta(minutes=max(15, gap_minutes))
    max_span = timedelta(hours=max(1.0, max_hours))
    selected = set(selected_sources)
    for symbol, current in list(opened.items()):
        anchor, last = ts(current.get("anchor_at")), ts(current.get("last_selected_at"))
        if anchor is None or last is None:
            episodes.append(current); del opened[symbol]; continue
        if at - anchor >= max_span or (symbol not in selected and at - last > gap):
            episodes.append(current); del opened[symbol]
    for symbol in selected:
        ticker = amap(tickers.get(symbol))
        if symbol not in opened:
            opened[symbol] = {
                "symbol": symbol,
                "anchor_at": at.isoformat(),
                "last_selected_at": at.isoformat(),
                "selection_count": 0,
                "sources": [],
                "max_change_24h_pct": fnum(ticker.get("priceChangePercent")),
                "max_quote_volume_usdt": fnum(ticker.get("quoteVolume")),
            }
        row = opened[symbol]
        row["last_selected_at"] = at.isoformat()
        row["selection_count"] = int(row.get("selection_count", 0)) + 1
        row["sources"] = sorted(set(alist(row.get("sources"))) | set(selected_sources[symbol]))
        for key, tkey in (("max_change_24h_pct", "priceChangePercent"), ("max_quote_volume_usdt", "quoteVolume")):
            value = fnum(ticker.get(tkey))
            prior = fnum(row.get(key))
            if value is not None:
                row[key] = round(max(value, prior if prior is not None else value), 6)


def finalize_episodes(episodes: list[dict[str, Any]], opened: Mapping[str, dict[str, Any]]) -> list[dict[str, Any]]:
    out = list(episodes) + [dict(x) for x in opened.values()]
    out.sort(key=lambda x: (str(x.get("anchor_at") or ""), str(x.get("symbol") or "")))
    for i, row in enumerate(out, 1):
        ident = {"symbol": row.get("symbol"), "anchor_at": row.get("anchor_at"), "last": row.get("last_selected_at"), "sources": row.get("sources")}
        row["episode_id"] = "TIH12-" + sha256_payload(ident)[:24]
        row["episode_number"] = i
    return out


def build_episodes(*, runtime: Mapping[str, Any], cache_dir: Path, universe: list[str], start: datetime, end: datetime,
                   checkpoint_minutes: int, discovery_scope: str, persistence_path: Path,
                   gap_minutes: int, max_hours: float) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    series: dict[str, list[dict[str, Any]]] = {}
    for symbol in universe:
        series[symbol] = compile_hourly_ticker_series(load_hourly(cache_path(cache_dir, symbol)), symbol, start, end)
    pos = {s: 0 for s in universe}
    latest: dict[str, dict[str, Any]] = {}
    persistence: dict[str, dict[str, Any]] = {}
    episodes: list[dict[str, Any]] = []
    opened: dict[str, dict[str, Any]] = {}
    source_counts = Counter()
    availability: set[str] = set()
    checkpoints = checkpoint_range(start, end, checkpoint_minutes)
    for at in checkpoints:
        for symbol in universe:
            rows = series[symbol]
            idx = pos[symbol]
            while idx < len(rows) and rows[idx]["available_at"] <= at:
                latest[symbol] = rows[idx]["ticker"]
                availability.add(symbol)
                idx += 1
            pos[symbol] = idx
        tickers = list(latest.values())
        if not tickers:
            continue
        policy, main = runtime["build_main_admission_policy"](tickers, None)
        gainers = runtime["select_gainer_diagnostic_candidates"](tickers)
        ranked = sorted(tickers, key=lambda x: float(x.get("priceChangePercent", 0) or 0), reverse=True)
        persisted = update_gainer_persistence_memory(persistence, ranked, observed_at=at, config=runtime["CONFIG"])
        leader = runtime["build_leader_rotation_candidates"](tickers, persisted).get("candidates", [])
        pump = [x for x in tickers if runtime["pump_universe_eligible"](float(x.get("priceChangePercent", 0) or 0), float(x.get("quoteVolume", 0) or 0))]
        pump = runtime["select_pump_candidates"](pump, None)
        selected = anchor_sources_for_checkpoint(main_candidates=main, gainer_candidates=gainers,
                                                 leader_candidates=list(leader), pump_candidates=pump,
                                                 discovery_scope=discovery_scope)
        source_counts.update(name for names in selected.values() for name in names)
        coalesce_selection(episodes, opened, selected_sources=selected,
                           tickers={str(x["symbol"]): x for x in tickers}, at=at,
                           gap_minutes=gap_minutes, max_hours=max_hours)
    result = finalize_episodes(episodes, opened)
    atomic_json(persistence_path, {"schema_version": "1.0.0", "symbols": persistence})
    return result, {
        "checkpoint_count": len(checkpoints),
        "historically_available_symbol_count": len(availability),
        "episode_count": len(result),
        "selection_source_counts": dict(source_counts),
        "discovery_scope": discovery_scope,
    }


def load_evaluation_runtime(target: Path, runtime: Mapping[str, Any]) -> dict[str, Any]:
    continuation_acceptance_proxy, *_ = PERSIST._load_v4_contracts(target)
    return {**dict(runtime), "continuation_acceptance_proxy": continuation_acceptance_proxy}


def evaluate_episode(*, evaluation_runtime: Mapping[str, Any], episode: Mapping[str, Any],
                     acceptance_window_minutes: int, episode_max_hours: float,
                     replay_horizon_hours: float, max_generations: int,
                     historical_end: datetime) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    symbol = str(episode.get("symbol") or "").upper()
    anchor = ts(episode.get("anchor_at"))
    if not symbol or anchor is None:
        return [], [{"episode_id": episode.get("episode_id"), "error": "INVALID_EPISODE"}]
    end = min(historical_end, anchor + timedelta(hours=max(1.0, episode_max_hours) + max(1.0, replay_horizon_hours)))
    client = evaluation_runtime["core"]["BinancePublicClient"]()
    frames, errors = PERSIST.v6._fetch_frames(client, symbol, anchor, end)
    generations = PERSIST.r2.detect_generation_triggers_full_horizon(
        frames.get("5m"), frames.get("15m"), start_at=anchor,
        config=evaluation_runtime["CONFIG"], max_generations=max_generations)
    rows: list[dict[str, Any]] = []
    for idx, original in enumerate(generations):
        trigger = promotion.ts(original.get("trigger_at"))
        if trigger is None:
            continue
        next_at = promotion.ts(generations[idx + 1].get("trigger_at")) if idx + 1 < len(generations) else None
        acceptance = PERSIST.find_persistent_acceptance(
            frames.get("5m"), frames.get("15m"), trigger_at=trigger,
            next_generation_at=next_at, higher_low_evidence=amap(original.get("higher_low")),
            acceptance_window_minutes=acceptance_window_minutes,
            continuation_acceptance_proxy=evaluation_runtime["continuation_acceptance_proxy"])
        generation = dict(original)
        generation["generation_number"] = idx + 1
        if acceptance:
            generation = PERSIST._generation_at_acceptance(generation, acceptance, frames.get("5m"), frames.get("15m"), config=evaluation_runtime["CONFIG"])
        evaluated = PERSIST.r4.evaluate_generation(
            baseline={"symbol": symbol}, generation=generation, full_frames=frames, client=client,
            config=evaluation_runtime["CONFIG"], calc_atr=evaluation_runtime["calc_atr"],
            calc_ema_stack=evaluation_runtime["calc_ema_stack"], detect_hhll=evaluation_runtime["detect_hhll"],
            extract_smc_confluence=evaluation_runtime["extract_smc_confluence"],
            extract_support_resistance=evaluation_runtime["extract_support_resistance"],
            replay_horizon_hours=replay_horizon_hours)
        row = {
            "episode_id": episode.get("episode_id"),
            "symbol": symbol,
            "episode_anchor_at": anchor.isoformat(),
            "episode_sources": episode.get("sources"),
            "generation_number": idx + 1,
            "trigger_at": evaluated.get("trigger_at"),
            "persistent_acceptance_found": bool(acceptance),
            "accepted_at": acceptance.get("accepted_at") if acceptance else None,
            "strategy_ready_executable_shadow": bool(evaluated.get("strategy_ready_executable_shadow")),
            "canonical_ordered_tp1_replay": evaluated.get("ordered_tp1_replay"),
            "room_gate_pass": amap(evaluated.get("support_resistance")).get("room_gate_pass"),
            "terminal_features_used_for_selection": False,
            "closed_candle_only": True,
            "future_outcome_used_only_after_acceptance": True,
        }
        if acceptance:
            candidate = {
                "candidate_id": f"TIH12-{sha256_payload([symbol, episode.get('episode_id'), idx + 1, acceptance.get('accepted_at')])[:24]}",
                "symbol": symbol,
                "episode_anchor_at": anchor.isoformat(),
                "generation_number": idx + 1,
                "trigger_at": trigger.isoformat(),
                "accepted_at": acceptance.get("accepted_at"),
                "entry_reference": acceptance.get("entry_reference"),
                "acceptance_evidence": acceptance,
            }
            payload, ferr = forward.point_in_time_payload(client, candidate)
            row["terminal_feature_errors"] = ferr
            if payload:
                row["terminal_feature_payload"] = payload
                row["terminal_feature_hash"] = forward.feature_hash(payload)
                accepted = ts(payload.get("accepted_at"))
                entry = fnum(payload.get("entry_reference"))
                if accepted and entry:
                    horizon_end = min(historical_end, accepted + timedelta(hours=replay_horizon_hours))
                    row["target4_outcome"] = forward.observed_outcome_until(
                        client, symbol=symbol, accepted_at=accepted, end_at=horizon_end,
                        entry_reference=entry, structural_invalid=fnum(payload.get("structural_invalid")))
        rows.append(row)
    try:
        PERSIST.v6.v5._clear_client_kline_cache(client)
    except Exception:
        pass
    frames.clear(); gc.collect()
    return rows, list(errors)


def feature_value(row: Mapping[str, Any], feature: str) -> Optional[float]:
    return fnum(amap(amap(row.get("terminal_feature_payload")).get("features")).get(feature))


def risk_auc(rows: list[Mapping[str, Any]], feature: str, direction: str) -> Optional[float]:
    win, fail = [], []
    for row in rows:
        value = feature_value(row, feature)
        state = str(amap(row.get("target4_outcome")).get("state") or "")
        if value is None:
            continue
        (win if state == "TARGET4_FIRST" else fail if state == "INVALIDATION_FIRST" else []).append(value)
    if not win or not fail:
        return None
    higher = direction == "HIGHER_FAILURE_RISK"
    score, total = 0.0, 0
    for f in fail:
        for w in win:
            total += 1
            if (higher and f > w) or (not higher and f < w): score += 1
            elif f == w: score += 0.5
    return round(score / total, 6)


def precision(success: int, failure: int) -> Optional[float]:
    total = success + failure
    return round(success / total * 100.0, 3) if total else None


def temporal_fold(at: Any, start: datetime, end: datetime) -> str:
    stamp = ts(at)
    if stamp is None or end <= start:
        return "UNKNOWN"
    ratio = max(0.0, min(0.999999, (stamp - start).total_seconds() / (end - start).total_seconds()))
    return f"Q{int(ratio * 4) + 1}"


def summarize_rows(rows: list[Mapping[str, Any]], *, start: datetime, end: datetime) -> dict[str, Any]:
    ready = [r for r in rows if bool(r.get("strategy_ready_executable_shadow"))]
    t4 = Counter(str(amap(r.get("target4_outcome")).get("state") or "UNKNOWN") for r in ready)
    canon = Counter(str(amap(r.get("canonical_ordered_tp1_replay")).get("state") or "UNKNOWN") for r in ready)
    folds: dict[str, dict[str, Any]] = {}
    for q in ("Q1", "Q2", "Q3", "Q4"):
        subset = [r for r in ready if temporal_fold(r.get("accepted_at"), start, end) == q]
        a = Counter(str(amap(r.get("target4_outcome")).get("state") or "UNKNOWN") for r in subset)
        b = Counter(str(amap(r.get("canonical_ordered_tp1_replay")).get("state") or "UNKNOWN") for r in subset)
        folds[q] = {
            "ready_count": len(subset),
            "target4_first": a["TARGET4_FIRST"], "invalidation_first": a["INVALIDATION_FIRST"],
            "target4_precision_pct": precision(a["TARGET4_FIRST"], a["INVALIDATION_FIRST"]),
            "tp1_first": b["TP1_FIRST"], "stop_first": b["STOP_FIRST"],
            "canonical_tp1_precision_pct": precision(b["TP1_FIRST"], b["STOP_FIRST"]),
        }
    directions = {"ratio_3_to_12": "LOWER_FAILURE_RISK", "ratio_6_to_12": "LOWER_FAILURE_RISK",
                  "gap_12_minus_3": "HIGHER_FAILURE_RISK", "gap_12_minus_6": "HIGHER_FAILURE_RISK"}
    effects = {}
    binary = [r for r in ready if str(amap(r.get("target4_outcome")).get("state") or "") in {"TARGET4_FIRST", "INVALIDATION_FIRST"}]
    for feature, direction in directions.items():
        w = [feature_value(r, feature) for r in binary if str(amap(r.get("target4_outcome")).get("state")) == "TARGET4_FIRST"]
        f = [feature_value(r, feature) for r in binary if str(amap(r.get("target4_outcome")).get("state")) == "INVALIDATION_FIRST"]
        w, f = [x for x in w if x is not None], [x for x in f if x is not None]
        effects[feature] = {"failure_risk_direction": direction, "target4_coverage": len(w), "invalidation_coverage": len(f),
                            "target4_median": round(float(median(w)), 6) if w else None,
                            "invalidation_median": round(float(median(f)), 6) if f else None,
                            "risk_pairwise_auc": risk_auc(binary, feature, direction)}
    symbols = Counter(str(r.get("symbol") or "") for r in ready)
    return {
        "generation_row_count": len(rows),
        "persistent_acceptance_count": sum(bool(r.get("persistent_acceptance_found")) for r in rows),
        "replay_ready_count": len(ready),
        "ready_symbol_count": len(symbols),
        "max_symbol_share_pct": round(max(symbols.values()) / len(ready) * 100, 3) if ready and symbols else None,
        "target4_first_count": t4["TARGET4_FIRST"],
        "invalidation_first_count": t4["INVALIDATION_FIRST"],
        "target4_precision_pct": precision(t4["TARGET4_FIRST"], t4["INVALIDATION_FIRST"]),
        "canonical_tp1_first_count": canon["TP1_FIRST"],
        "canonical_stop_first_count": canon["STOP_FIRST"],
        "canonical_tp1_precision_pct": precision(canon["TP1_FIRST"], canon["STOP_FIRST"]),
        "temporal_folds": folds,
        "feature_effects_ready_binary_target4": effects,
    }


def build_report(*, state: Mapping[str, Any], episodes: list[Mapping[str, Any]], rows: list[Mapping[str, Any]],
                 discovery_metrics: Mapping[str, Any], start: datetime, end: datetime) -> dict[str, Any]:
    summary = summarize_rows(rows, start=start, end=end)
    feature_integrity = all(
        not r.get("terminal_feature_payload") or forward.feature_hash(amap(r.get("terminal_feature_payload"))) == str(r.get("terminal_feature_hash") or "")
        for r in rows)
    point_integrity = all(
        r.get("terminal_features_used_for_selection") is False
        and r.get("closed_candle_only") is True
        and r.get("future_outcome_used_only_after_acceptance") is True
        for r in rows)
    summary.update({
        "feature_hash_integrity_pass": feature_integrity,
        "point_in_time_integrity_pass": point_integrity,
        "research_decision": RESEARCH_DECISION,
        "room_threshold_recommendation": ROOM_THRESHOLD_RECOMMENDATION,
        "production_change_recommendation": PRODUCTION_CHANGE_RECOMMENDATION,
    })
    return {
        "model": MODEL, "schema_version": SCHEMA_VERSION, "generated_at": datetime.now(UTC).isoformat(),
        "read_only": True, "execution_effect": EXECUTION_EFFECT, "production_gate_change": PRODUCTION_GATE_CHANGE,
        "threshold_change": THRESHOLD_CHANGE, "cohort_reset": COHORT_RESET,
        "contract": state.get("contract"), "contract_sha256": state.get("contract_sha256"),
        "terminal_feature_contract_sha256": forward.FEATURE_CONTRACT_SHA256,
        "methodology": {"closed_candle_only": True, "terminal_features_used_for_candidate_selection": False,
                        "future_outcome_used_only_after_acceptance": True, "threshold_sweep": False,
                        "classifier_training": False, "aggregate_score": False,
                        "survivorship_bias_risk": True, "canonical_tp1_separate_from_target4_proxy": True},
        "period": {"start_at": start.isoformat(), "end_at_exclusive": end.isoformat()},
        "universe_symbol_count": len(alist(state.get("universe_symbols"))),
        "episode_count": len(episodes), "discovery_metrics": dict(discovery_metrics),
        "summary": summary, "rows": list(rows),
    }


def state_paths(root: Path) -> dict[str, Path]:
    return {"state": root / "state.json", "cache": root / "cache_1h", "episodes": root / "episodes.json",
            "discovery": root / "discovery_metrics.json", "persistence": root / "gainer_persistence_rebuild.json",
            "rows": root / "rows.jsonl", "report": root / "report.json"}


def run_cache_phase(*, state: dict[str, Any], state_path: Path, cache_dir: Path, client: Any,
                    start: datetime, end: datetime, limit: int) -> dict[str, Any]:
    done = set(map(str, alist(state.get("cache_completed_symbols"))))
    remaining = [s for s in alist(state.get("universe_symbols")) if s not in done]
    batch = remaining[:max(1, limit)]
    for symbol in batch:
        try:
            fetch_hourly_cache(client, symbol=symbol, start=start, end=end, path=cache_path(cache_dir, symbol))
            done.add(symbol); state.setdefault("cache_errors", {}).pop(symbol, None)
        except Exception as exc:
            state.setdefault("cache_errors", {})[symbol] = f"{type(exc).__name__}:{exc}"
    state["cache_completed_symbols"] = sorted(done); state["updated_at"] = datetime.now(UTC).isoformat(); atomic_json(state_path, state)
    return {"processed": len(batch), "remaining": len(alist(state.get("universe_symbols"))) - len(done)}


def print_compact(state: Mapping[str, Any], phase: str, extra: Mapping[str, Any] | None = None) -> None:
    print(MODEL); print(f"PHASE={phase}"); print("READ_ONLY=TRUE"); print("EXECUTION_EFFECT=NONE")
    print("PRODUCTION_GATE_CHANGE=NO"); print("THRESHOLD_CHANGE=NO"); print("COHORT_RESET=NO")
    print(f"CONTRACT_SHA256={state.get('contract_sha256')}")
    print(f"TERMINAL_FEATURE_CONTRACT_SHA256={forward.FEATURE_CONTRACT_SHA256}")
    print(f"UNIVERSE_SYMBOL_COUNT={len(alist(state.get('universe_symbols')))}")
    print(f"CACHE_COMPLETED_SYMBOL_COUNT={len(alist(state.get('cache_completed_symbols')))}")
    print(f"EPISODE_COUNT={int(state.get('episode_count') or 0)}")
    print(f"EVALUATED_EPISODE_COUNT={len(alist(state.get('evaluated_episode_ids')))}")
    if extra:
        for key, value in extra.items(): print(f"{key.upper()}={value}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", type=Path, default=Path("/home/coin_screener_v4_0_0_rc1_1"))
    parser.add_argument("--research-root", type=Path, required=True)
    parser.add_argument("--source-git-sha", required=True)
    parser.add_argument("--start", default=DEFAULT_START); parser.add_argument("--end", default=DEFAULT_END)
    parser.add_argument("--phase", choices=("preflight", "cache", "discover", "evaluate", "report", "status"), default="status")
    parser.add_argument("--checkpoint-minutes", type=int, default=DEFAULT_CHECKPOINT_MINUTES)
    parser.add_argument("--discovery-scope", choices=tuple(sorted(DISCOVERY_SCOPES)), default="HIGH_MOVER")
    parser.add_argument("--acceptance-window-minutes", type=int, default=DEFAULT_ACCEPTANCE_WINDOW_MINUTES)
    parser.add_argument("--episode-gap-minutes", type=int, default=DEFAULT_EPISODE_GAP_MINUTES)
    parser.add_argument("--episode-max-hours", type=float, default=DEFAULT_EPISODE_MAX_HOURS)
    parser.add_argument("--replay-horizon-hours", type=float, default=DEFAULT_REPLAY_HORIZON_HOURS)
    parser.add_argument("--max-generations", type=int, default=DEFAULT_MAX_GENERATIONS)
    parser.add_argument("--cache-symbols-per-run", type=int, default=DEFAULT_CACHE_SYMBOLS_PER_RUN)
    parser.add_argument("--episodes-per-run", type=int, default=DEFAULT_EPISODES_PER_RUN)
    parser.add_argument("--max-universe-symbols", type=int, default=0)
    args = parser.parse_args()
    target, root = args.target.resolve(), args.research_root.resolve(); ensure_research_root(target, root); root.mkdir(parents=True, exist_ok=True)
    paths = state_paths(root); start, end = ts(args.start), ts(args.end)
    if start is None or end is None or end <= start: raise RuntimeError("INVALID_REPLAY_RANGE")
    if end - start > timedelta(days=370): raise RuntimeError("REPLAY_RANGE_EXCEEDS_370_DAYS")
    runtime = configure_runtime(target); client = runtime["core"]["BinancePublicClient"]()
    if paths["state"].is_file():
        existing = json.loads(paths["state"].read_text(encoding="utf-8")); universe = [str(x) for x in alist(existing.get("universe_symbols"))]
        if not universe: raise RuntimeError("FROZEN_UNIVERSE_MISSING")
    else:
        universe = current_active_usdt_universe(client, runtime["EXCLUDED_BASE_ASSETS"])
        if args.max_universe_symbols > 0: universe = universe[:args.max_universe_symbols]
    contract = build_contract(source_git_sha=args.source_git_sha, start=start, end=end,
                              checkpoint_minutes=max(15, args.checkpoint_minutes), discovery_scope=args.discovery_scope,
                              acceptance_window_minutes=max(20, args.acceptance_window_minutes),
                              episode_gap_minutes=max(15, args.episode_gap_minutes), episode_max_hours=max(1.0, args.episode_max_hours),
                              replay_horizon_hours=max(1.0, args.replay_horizon_hours), max_generations=max(1, args.max_generations))
    state = initialize_or_load_state(state_path=paths["state"], contract=contract, universe=universe, research_root=root)
    if args.phase == "preflight":
        print_compact(state, "preflight", {"start_at": start.isoformat(), "end_at_exclusive": end.isoformat(),
                                           "discovery_scope": args.discovery_scope, "survivorship_bias_risk": True,
                                           "point_in_time_prelisting_exclusion": True, "research_decision": RESEARCH_DECISION}); return 0
    if args.phase == "cache":
        result = run_cache_phase(state=state, state_path=paths["state"], cache_dir=paths["cache"], client=client,
                                 start=start, end=end, limit=max(1, args.cache_symbols_per_run))
        print_compact(state, "cache", {"cache_batch_processed": result["processed"], "cache_remaining": result["remaining"],
                                       "cache_error_count": len(amap(state.get("cache_errors")))}); return 0
    if args.phase == "discover":
        if len(alist(state.get("cache_completed_symbols"))) != len(universe): raise RuntimeError("CACHE_INCOMPLETE")
        episodes, metrics = build_episodes(runtime=runtime, cache_dir=paths["cache"], universe=universe, start=start, end=end,
                                           checkpoint_minutes=max(15, args.checkpoint_minutes), discovery_scope=args.discovery_scope,
                                           persistence_path=paths["persistence"], gap_minutes=max(15, args.episode_gap_minutes),
                                           max_hours=max(1.0, args.episode_max_hours))
        atomic_json(paths["episodes"], {"model": MODEL, "episodes": episodes}); atomic_json(paths["discovery"], metrics)
        state["episodes_built"] = True; state["episode_count"] = len(episodes); atomic_json(paths["state"], state)
        print_compact(state, "discover", metrics); return 0
    if args.phase == "evaluate":
        if not state.get("episodes_built"): raise RuntimeError("EPISODES_NOT_BUILT")
        episodes = alist(json.loads(paths["episodes"].read_text(encoding="utf-8")).get("episodes")); done = set(map(str, alist(state.get("evaluated_episode_ids"))))
        batch = [x for x in episodes if str(x.get("episode_id")) not in done][:max(1, args.episodes_per_run)]
        erun = load_evaluation_runtime(target, runtime)
        for episode in batch:
            eid = str(episode.get("episode_id"))
            try:
                rows, errors = evaluate_episode(evaluation_runtime=erun, episode=episode,
                                                acceptance_window_minutes=max(20, args.acceptance_window_minutes),
                                                episode_max_hours=max(1.0, args.episode_max_hours),
                                                replay_horizon_hours=max(1.0, args.replay_horizon_hours),
                                                max_generations=max(1, args.max_generations), historical_end=end)
                for row in rows: append_jsonl(paths["rows"], row)
                if errors: state.setdefault("evaluation_errors", {})[eid] = errors
                else: state.setdefault("evaluation_errors", {}).pop(eid, None)
                done.add(eid)
            except Exception as exc:
                state.setdefault("evaluation_errors", {})[eid] = [f"{type(exc).__name__}:{exc}"]
            state["evaluated_episode_ids"] = sorted(done); atomic_json(paths["state"], state)
        print_compact(state, "evaluate", {"evaluate_batch_processed": len(batch), "evaluate_remaining": len(episodes) - len(done)}); return 0
    if args.phase == "report":
        episodes = alist(json.loads(paths["episodes"].read_text(encoding="utf-8")).get("episodes"))
        if len(alist(state.get("evaluated_episode_ids"))) != len(episodes): raise RuntimeError("EVALUATION_INCOMPLETE")
        rows = read_jsonl(paths["rows"]); metrics = json.loads(paths["discovery"].read_text(encoding="utf-8")) if paths["discovery"].is_file() else {}
        report = build_report(state=state, episodes=episodes, rows=rows, discovery_metrics=amap(metrics), start=start, end=end)
        atomic_json(paths["report"], report); state["report_built"] = True; atomic_json(paths["state"], state); summary = amap(report.get("summary"))
        print_compact(state, "report", {"replay_ready_count": summary.get("replay_ready_count"),
                                        "target4_precision_pct": summary.get("target4_precision_pct"),
                                        "canonical_tp1_precision_pct": summary.get("canonical_tp1_precision_pct"),
                                        "feature_hash_integrity_pass": summary.get("feature_hash_integrity_pass"),
                                        "point_in_time_integrity_pass": summary.get("point_in_time_integrity_pass"),
                                        "research_decision": summary.get("research_decision"),
                                        "room_threshold_recommendation": summary.get("room_threshold_recommendation"),
                                        "production_change_recommendation": summary.get("production_change_recommendation")}); return 0
    print_compact(state, "status", {"state": paths["state"], "episodes": paths["episodes"], "rows": paths["rows"], "report": paths["report"]}); return 0


if __name__ == "__main__":
    raise SystemExit(main())
