#!/usr/bin/env python3
from __future__ import annotations

"""H4 Historical Causal Replay — frozen Phase-A universe.

This adapter replays the current Unified BS Phase 1-6 research contracts on
historical H2.3 candles bounded by each H3 timestamp. It freezes the first
complete, exact-generation Entry Plan + Lane/Strategy/Profile research evidence
as HISTORICAL_CAUSAL_ANCHOR.

No outcome/future path, current pair list, current exchange status, READY,
PAPER, Telegram, BE or live-order authority is used.
"""

import argparse
from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta
import hashlib
import json
import math
import os
from pathlib import Path
from typing import Any, Iterable, Mapping

MODEL = "SPOT_V4_H4_HISTORICAL_CAUSAL_REPLAY_V1"
SCHEMA_VERSION = "1.0.0"
ANCHOR_MODEL = "HISTORICAL_CAUSAL_ANCHOR"
PHASE = "PHASE_A_TOP10"  # legacy/default Phase-A scope
PHASE_B = "PHASE_B_TOTAL40"
SUPPORTED_PHASES = {PHASE, PHASE_B}
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"
CURRENT_PAIRLIST_USED = False
OUTCOME_SOURCE_READ = False
FUTURE_SOURCE_READ = False
USDTD_POLICY = "NOT_AVAILABLE_NON_BLOCKING"

DEFAULT_DATA_ROOT = Path("/mnt/bottrade-data")
DEFAULT_H3_ROOT = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_h3_historical_universe_v1/full_phase_a"
)
DEFAULT_OUTPUT = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_h4_historical_causal_replay_v1"
)

FORBIDDEN_KEYS = {
    "mfe", "mae", "outcome", "settlement", "future_return", "future_high",
    "future_low", "tp_hit", "sl_hit", "time_to", "peak_move_pct",
}


def _iso_ms(value: int) -> str:
    return datetime.fromtimestamp(value / 1000.0, tz=UTC).isoformat().replace("+00:00", "Z")


def _parse_dt(value: Any) -> datetime:
    if isinstance(value, datetime):
        dt = value
    else:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _canonical_json(value: Any) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )


def _sha(value: Any) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()


def _anchor_id(opportunity_id: str, generation_id: str) -> str:
    raw = f"{ANCHOR_MODEL}|{opportunity_id}|{generation_id}".encode("utf-8")
    return "HCA-" + hashlib.sha256(raw).hexdigest()[:24]


def _assert_no_forbidden_keys(value: Any, path: str = "root") -> None:
    if isinstance(value, Mapping):
        for key, item in value.items():
            normalized = str(key).strip().lower()
            if normalized in FORBIDDEN_KEYS:
                raise ValueError(f"H4_FORBIDDEN_OUTCOME_KEY:{path}.{key}")
            _assert_no_forbidden_keys(item, f"{path}.{key}")
    elif isinstance(value, list):
        for idx, item in enumerate(value):
            _assert_no_forbidden_keys(item, f"{path}[{idx}]")


def _safe_source_provenance(row: Mapping[str, Any]) -> list[dict[str, Any]]:
    safe: list[dict[str, Any]] = []
    for item in row.get("source_provenance") or []:
        if not isinstance(item, Mapping):
            continue
        safe.append({
            "source": item.get("source"),
            "symbol": item.get("symbol"),
            "observed_at": item.get("observed_at"),
            "native_first_seen_at": item.get("native_first_seen_at"),
            "rank": item.get("rank"),
            "active": item.get("active"),
        })
    return safe


def _pick(rows: Iterable[Mapping[str, Any]], key: str, value: Any) -> dict[str, Any] | None:
    for row in rows:
        if row.get(key) == value:
            return dict(row)
    return None


def _market_summary(row: Mapping[str, Any]) -> dict[str, Any]:
    btc = row.get("btc") if isinstance(row.get("btc"), Mapping) else {}
    coin = row.get("coin_context") if isinstance(row.get("coin_context"), Mapping) else {}
    rs = row.get("relative_strength") if isinstance(row.get("relative_strength"), Mapping) else {}
    usdt = row.get("usdt_d") if isinstance(row.get("usdt_d"), Mapping) else {}
    return {
        "market_context_id": row.get("market_context_id"),
        "observed_at": row.get("observed_at"),
        "market_data_as_of": row.get("market_data_as_of"),
        "context_complete": row.get("context_complete"),
        "causal_boundary_verified": row.get("causal_boundary_verified"),
        "macro_regime": row.get("macro_regime"),
        "btc": {
            k: btc.get(k)
            for k in (
                "btc_ret_5m_pct", "btc_ret_15m_pct", "btc_ret_1h_pct",
                "btc_ret_4h_pct", "btc_stress_state",
                "btc_closed_bar_cutoff_at",
            )
        },
        "coin_context": {
            k: coin.get(k)
            for k in (
                "latest_closed_5m_price", "ret_5m_pct", "ret_15m_pct",
                "ret_1h_pct", "ret_4h_pct", "vs_ema13_5m_pct",
                "vs_ema13_15m_pct", "from_1h_high_pct", "from_4h_high_pct",
                "closed_bar_cutoff_at",
            )
        },
        "relative_strength": {
            k: rs.get(k)
            for k in (
                "coin_ret_5m_pct", "coin_ret_15m_pct", "coin_ret_1h_pct",
                "coin_ret_4h_pct", "coin_vs_btc_5m_pct_points",
                "coin_vs_btc_15m_pct_points", "coin_vs_btc_1h_pct_points",
                "coin_vs_btc_4h_pct_points", "relative_strength_complete",
            )
        },
        "usdt_d": {
            "usdt_d_available": usdt.get("usdt_d_available", False),
            "usdt_d_context_complete": usdt.get("usdt_d_context_complete", False),
            "usdt_d_riskoff_policy": usdt.get("usdt_d_riskoff_policy"),
            "usdt_d_gate_applied": row.get("usdt_d_gate_applied", False),
        },
        "source_cutoffs": dict(row.get("source_cutoffs") or {}),
    }


def _structure_summary(row: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "invalidation_research_id": row.get("invalidation_research_id"),
        "entry_reference_observed": row.get("entry_reference_observed"),
        "generation_invalidation": row.get("generation_invalidation"),
        "thesis_invalidation": row.get("thesis_invalidation"),
        "micro_invalidation_guard": row.get("micro_invalidation_guard"),
        "research_disposition": row.get("research_disposition"),
        "geometry_complete": row.get("geometry_complete"),
        "causal_boundary_verified": row.get("causal_boundary_verified"),
        "source_cutoffs": dict(row.get("source_cutoffs") or {}),
    }


def _entry_summary(row: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "entry_policy_id": row.get("entry_policy_id"),
        "entry_policy_status": row.get("entry_policy_status"),
        "entry_method_candidate": row.get("entry_method_candidate"),
        "entry_reference_type": row.get("entry_reference_type"),
        "candidate_entry_reference": row.get("candidate_entry_reference"),
        "candidate_invalidation": row.get("candidate_invalidation"),
        "thesis_invalidation_reference": row.get("thesis_invalidation_reference"),
        "generation_risk_pct": row.get("generation_risk_pct"),
        "thesis_risk_pct": row.get("thesis_risk_pct"),
        "entry_drift_pct_from_origin": row.get("entry_drift_pct_from_origin"),
        "reason_codes": list(row.get("reason_codes") or []),
    }


def _strategy_summary(row: Mapping[str, Any] | None) -> dict[str, Any]:
    if not isinstance(row, Mapping):
        return {
            "evidence_status": "NOT_AVAILABLE",
            "causal_identity_verified": False,
            "lane": None,
            "strategy_id": None,
            "profile_id": None,
        }
    return {
        "evidence_status": row.get("evidence_status"),
        "causal_identity_verified": row.get("causal_identity_verified"),
        "lane": row.get("lane"),
        "strategy_id": row.get("strategy_id"),
        "profile_id": row.get("profile_id"),
        "primary_cell": row.get("primary_cell"),
        "matched_cells": list(row.get("matched_cells") or []),
        "reviewable_matches": list(row.get("reviewable_matches") or []),
        "facts_snapshot": row.get("facts_snapshot"),
        "feature_status": row.get("feature_status"),
        "identity_frozen": row.get("identity_frozen"),
        "identity_frozen_at": row.get("identity_frozen_at"),
        "reason_codes": list(row.get("reason_codes") or []),
    }


class HistoricalKlineClient:
    """BinancePublicClient-compatible local H2.3 closed-candle adapter."""

    def __init__(self, root: Path):
        self.root = Path(root)
        self._cache: dict[tuple[str, str], Any] = {}

    def _load(self, symbol: str, interval: str):
        import pandas as pd
        import pyarrow as pa
        import pyarrow.parquet as pq

        key = (str(symbol).upper(), str(interval))
        if key in self._cache:
            return self._cache[key]

        directory = (
            self.root / "market/binance/spot/derived" / interval / key[0]
        )
        files = sorted(directory.glob(f"{key[0]}-{interval}-*.parquet"))
        if not files:
            raise FileNotFoundError(f"H4_HISTORICAL_KLINE_MISSING:{key[0]}:{interval}")

        cols = [
            "open_time_ms", "close_time_ms", "open", "high", "low", "close",
            "volume", "quote_asset_volume", "taker_buy_base_volume",
            "taker_buy_quote_volume",
        ]
        table = pa.concat_tables([pq.read_table(path, columns=cols) for path in files])
        frame = table.to_pandas()
        frame = frame.sort_values("open_time_ms").reset_index(drop=True)
        frame["open_time"] = pd.to_datetime(frame["open_time_ms"], unit="ms", utc=True)
        frame["close_time"] = pd.to_datetime(frame["close_time_ms"], unit="ms", utc=True)
        frame["quote_volume"] = frame["quote_asset_volume"].astype(float)
        frame["taker_buy_quote"] = frame["taker_buy_quote_volume"].astype(float)
        self._cache[key] = frame
        return frame

    def get_klines(self, symbol: str, interval: str, limit: int, as_of: Any = None):
        import pandas as pd

        frame = self._load(symbol, interval)
        if as_of is None:
            raise ValueError("H4_AS_OF_REQUIRED")
        cutoff = pd.Timestamp(as_of)
        if cutoff.tzinfo is None:
            cutoff = cutoff.tz_localize("UTC")
        else:
            cutoff = cutoff.tz_convert("UTC")

        close_ns = frame["close_time"].array.asi8
        idx = int(close_ns.searchsorted(cutoff.value, side="right"))
        start = max(0, idx - int(limit))
        result = frame.iloc[start:idx].copy()
        if not result.empty and result["close_time"].iloc[-1] > cutoff:
            raise ValueError("H4_FUTURE_BAR_LEAK")
        return result


def _load_h3_contract(root: Path) -> dict[str, Any]:
    root = Path(root)
    manifest_path = root / "manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"H4_H3_MANIFEST_MISSING:{manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    phase = str(manifest.get("phase") or "")
    if phase not in SUPPORTED_PHASES:
        raise ValueError(f"H4_H3_PHASE_UNSUPPORTED:{phase}")

    if phase == PHASE:
        if manifest.get("status") != "PASS":
            raise ValueError("H4_H3_PHASE_A_NOT_PASS")
        pattern = "h3_phase_a_*.parquet"
        rank_field = "fresh_rotation_rank_phase_a"
        discovery_source = "H3_PHASE_A_FRESH_ROTATION_RECONSTRUCTION"
        reconstruction = "CLOSED_BAR_PHASE_A_APPROXIMATION_V1"
        expected_symbol_count = 10
    else:
        if manifest.get("status") != "PASS_PHASE_B_H3_COMPLETE":
            raise ValueError("H4_H3_PHASE_B_NOT_COMPLETE")
        if int(manifest.get("symbol_count") or 0) != 40:
            raise ValueError("H4_H3_PHASE_B_SYMBOL_COUNT")
        if manifest.get("current_pairlist_used") is not False:
            raise ValueError("H4_H3_PHASE_B_CURRENT_PAIRLIST_USED")
        if manifest.get("current_exchangeinfo_used") is not False:
            raise ValueError("H4_H3_PHASE_B_CURRENT_EXCHANGEINFO_USED")
        if manifest.get("full_market_parity") is not False:
            raise ValueError("H4_H3_PHASE_B_PARITY_INVALID")
        pattern = "h3_phase_b_40_*.parquet"
        rank_field = "fresh_rotation_rank_phase_b"
        discovery_source = "H3_PHASE_B_40_FRESH_ROTATION_RECONSTRUCTION"
        reconstruction = "CLOSED_BAR_PHASE_B_40_APPROXIMATION_V1"
        expected_symbol_count = 40

    files = sorted(root.glob(pattern))
    if not files:
        raise FileNotFoundError("H4_H3_INPUT_MISSING")
    return {
        "manifest": manifest,
        "phase": phase,
        "files": files,
        "rank_field": rank_field,
        "discovery_source": discovery_source,
        "fresh_rotation_reconstruction": reconstruction,
        "expected_symbol_count": expected_symbol_count,
    }


def _load_h3_rows(root: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    import pyarrow as pa
    import pyarrow.parquet as pq

    contract = _load_h3_contract(root)
    table = pa.concat_tables([pq.read_table(path) for path in contract["files"]])
    rows = table.to_pylist()
    rows.sort(key=lambda r: (int(r["snapshot_at_ms"]), str(r["symbol"])))
    phases = {str(r.get("universe_scope") or "") for r in rows}
    if phases != {contract["phase"]}:
        raise ValueError(f"H4_H3_ROW_PHASE_MISMATCH:{sorted(phases)}")
    symbols = {str(r.get("symbol") or "") for r in rows}
    if len(symbols) != int(contract["expected_symbol_count"]):
        raise ValueError(
            f"H4_H3_ROW_SYMBOL_COUNT:{len(symbols)}:{contract['expected_symbol_count']}"
        )
    return contract, rows


def _snapshot_inputs(
    rows: list[Mapping[str, Any]],
    timestamp_ms: int,
    *,
    phase: str = PHASE,
    rank_field: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    observed = _iso_ms(timestamp_ms)
    if phase not in SUPPORTED_PHASES:
        raise ValueError(f"H4_SNAPSHOT_PHASE_UNSUPPORTED:{phase}")
    if rank_field is None:
        rank_field = "fresh_rotation_rank_phase_b" if phase == PHASE_B else "fresh_rotation_rank_phase_a"
    eligible = [
        row for row in rows
        if row.get("fresh_rotation_eligible") is True
        and str(row.get("symbol") or "") != "BTCUSDT"
    ]
    eligible.sort(
        key=lambda r: (
            int(r.get(rank_field) or 999),
            str(r.get("symbol") or ""),
        )
    )
    pure = {
        "model": "SPOT_V4_SCHEDULER_POINT_IN_TIME_LEDGER_V1",
        "observed_at": observed,
        "candidates": [],
    }
    fresh = {
        "metadata": {
            "model": "FRESH_ROTATION_TOP10_V1_2",
            "captured_at_utc": observed,
            "historical_replay": True,
            "universe_scope": phase,
            "full_market_parity": False,
        },
        "candidates": [
            {
                "symbol": row.get("symbol"),
                "price": None,
                "total_score": row.get("fresh_rotation_score"),
                "status": row.get("fresh_rotation_status"),
                "rotation_state": row.get("fresh_rotation_status"),
                "change_24h_pct": row.get("return_24h_pct"),
                "structure_1h": None,
                "structure_4h": None,
                "reasons": list(row.get("fresh_rotation_reasons") or []),
            }
            for row in eligible
        ],
        "early_spot_expansion_candidates": [],
        "market_movers": {"rank_index": {}},
    }
    return pure, fresh


def _empty_market_state(opportunity_state: Mapping[str, Any], observed: str) -> dict[str, Any]:
    return {
        "model": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
        "schema_version": "1.3.0",
        "observed_at": observed,
        "evaluated_at": observed,
        "market_data_as_of": observed,
        "counts": {"opportunities": 0},
        "contexts": [],
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }


def _write_jsonl(path: Path, rows: Iterable[Mapping[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(_canonical_json(row) + "\n")
    os.replace(tmp, path)


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def replay(
    *,
    data_root: Path,
    h3_root: Path,
    output: Path,
    start_ms: int | None = None,
    end_ms: int | None = None,
    checkpoint_in: Path | None = None,
    checkpoint_out: Path | None = None,
) -> dict[str, Any]:
    from screener_v33.spot_v4.unified_opportunity_v1 import build_registry as build_opportunity
    from screener_v33.spot_v4.unified_market_context_v1 import build_market_context_registry
    from screener_v33.spot_v4.unified_invalidation_research_v1 import build_invalidation_registry
    from screener_v33.spot_v4.unified_generation_requalification_v1 import build_generation_registry
    from screener_v33.spot_v4.final_entry_policy_research_v1 import build_entry_policy_registry
    from screener_v33.spot_v4.final_qualification_evidence_v1 import (
        build_qualification_evidence_registry,
    )

    h3_contract, h3_rows = _load_h3_rows(h3_root)
    phase = str(h3_contract["phase"])
    h3_manifest = h3_contract["manifest"]
    rank_field = str(h3_contract["rank_field"])
    discovery_source = str(h3_contract["discovery_source"])
    global_timeline = sorted({int(row["snapshot_at_ms"]) for row in h3_rows})
    if not global_timeline:
        raise RuntimeError("H4_H3_GLOBAL_TIMELINE_EMPTY")

    grouped: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for row in h3_rows:
        ts = int(row["snapshot_at_ms"])
        if start_ms is not None and ts < start_ms:
            continue
        if end_ms is not None and ts > end_ms:
            continue
        grouped[ts].append(row)

    timeline = sorted(grouped)
    if not timeline:
        raise RuntimeError("H4_EMPTY_TIMELINE")

    replay_activation = _parse_dt(_iso_ms(global_timeline[0])) - timedelta(days=1)
    client = HistoricalKlineClient(data_root)
    usdt_empty = output / "empty_usdt_history.jsonl"
    output.mkdir(parents=True, exist_ok=True)
    usdt_empty.write_text("", encoding="utf-8")

    checkpoint: dict[str, Any] = {}
    if checkpoint_in is not None:
        if not checkpoint_in.is_file():
            raise FileNotFoundError(f"H4_CHECKPOINT_IN_MISSING:{checkpoint_in}")
        checkpoint = json.loads(checkpoint_in.read_text(encoding="utf-8"))
        if checkpoint.get("model") != MODEL:
            raise ValueError("H4_CHECKPOINT_MODEL_MISMATCH")
        if checkpoint.get("phase") != phase:
            raise ValueError("H4_CHECKPOINT_PHASE_MISMATCH")
        prior_end_ms = checkpoint.get("last_processed_snapshot_ms")
        if prior_end_ms is not None and int(prior_end_ms) >= int(timeline[0]):
            raise ValueError("H4_CHECKPOINT_NOT_STRICTLY_BEFORE_SHARD")

    prior_opportunity = checkpoint.get("prior_opportunity")
    prior_generation = checkpoint.get("prior_generation")
    prior_entry = checkpoint.get("prior_entry")
    prior_evidence = checkpoint.get("prior_evidence")
    preexisting_anchor_keys = {
        (str(item[0]), str(item[1]))
        for item in checkpoint.get("anchored_exact_generation_keys") or []
        if isinstance(item, list) and len(item) == 2
    }

    anchors_by_key: dict[tuple[str, str], dict[str, Any]] = {}
    decision_rows: list[dict[str, Any]] = []
    stage_counts: Counter[str] = Counter()
    processed_snapshots = 0
    skipped_inactive_snapshots = 0
    evidence_counts: Counter[str] = Counter()
    future_violations = 0

    for ts in timeline:
        observed = _iso_ms(ts)
        pure, fresh = _snapshot_inputs(grouped[ts], ts, phase=phase, rank_field=rank_field)
        has_discovery = bool(fresh.get("candidates"))
        prior_had_active = bool(
            isinstance(prior_opportunity, Mapping)
            and prior_opportunity.get("opportunities")
        )
        if not has_discovery and not prior_had_active:
            skipped_inactive_snapshots += 1
            continue
        processed_snapshots += 1
        opportunity = build_opportunity(
            pure_snapshot=pure,
            fresh_snapshot=fresh,
            prior_state=prior_opportunity,
            evaluated_at=observed,
            pure_max_age_minutes=1.0,
            fresh_max_age_minutes=1.0,
            reentry_reset_hours=24.0,
        )
        prior_opportunity = opportunity

        if not opportunity.get("opportunities"):
            market = _empty_market_state(opportunity, observed)
        else:
            market = build_market_context_registry(
                unified_state=opportunity,
                client=client,
                usdt_history_path=usdt_empty,
                evaluated_at=observed,
                upstream_max_age_minutes=1.0,
            )

        invalidation = build_invalidation_registry(
            market_context_state=market,
            client=client,
            evaluated_at=observed,
            upstream_max_age_minutes=1.0,
            max_workers=1,
        )
        generation = build_generation_registry(
            invalidation_state=invalidation,
            opportunity_state=opportunity,
            prior_state=prior_generation,
            evaluated_at=observed,
            upstream_max_age_minutes=1.0,
        )
        prior_generation = generation

        entry = build_entry_policy_registry(
            generation_state=generation,
            prior_state=prior_entry,
            evaluated_at=observed,
            activation_watermark=replay_activation,
            upstream_max_age_minutes=1.0,
        )
        prior_entry = entry

        evidence = build_qualification_evidence_registry(
            entry_policy_state=entry,
            market_context_state=market,
            client=client,
            prior_state=prior_evidence,
            evaluated_at=observed,
            upstream_max_age_minutes=1.0,
        )
        prior_evidence = evidence

        market_index = {
            str(x.get("opportunity_id")): x
            for x in market.get("contexts") or []
            if isinstance(x, Mapping)
        }
        invalid_index = {
            str(x.get("opportunity_id")): x
            for x in invalidation.get("contexts") or []
            if isinstance(x, Mapping)
        }
        opp_index = {
            str(x.get("opportunity_id")): x
            for x in opportunity.get("opportunities") or []
            if isinstance(x, Mapping)
        }
        evidence_index = {
            (str(x.get("opportunity_id")), str(x.get("generation_id"))): x
            for x in evidence.get("contexts") or []
            if isinstance(x, Mapping)
        }
        h3_index = {str(x.get("symbol")): x for x in grouped[ts]}

        for entry_row in entry.get("contexts") or []:
            if not isinstance(entry_row, Mapping):
                continue
            status = str(entry_row.get("entry_policy_status") or "UNKNOWN")
            stage_counts[status] += 1
            oid = str(entry_row.get("opportunity_id") or "")
            gid = str(entry_row.get("generation_id") or "")
            ev = evidence_index.get((oid, gid))
            ev_status = (
                str(ev.get("evidence_status") or "NOT_AVAILABLE")
                if isinstance(ev, Mapping)
                else "NOT_AVAILABLE"
            )
            evidence_counts[ev_status] += 1

            compact = {
                "model": MODEL,
                "schema_version": SCHEMA_VERSION,
                "decision_at": observed,
                "opportunity_id": oid or None,
                "generation_id": gid or None,
                "symbol": entry_row.get("symbol"),
                "entry_policy_status": status,
                "strategy_profile_evidence_status": ev_status,
                "lane": ev.get("lane") if isinstance(ev, Mapping) else None,
                "strategy_id": ev.get("strategy_id") if isinstance(ev, Mapping) else None,
                "profile_id": ev.get("profile_id") if isinstance(ev, Mapping) else None,
                "anchor_created": False,
                "decision_authority": DECISION_AUTHORITY,
                "execution_effect": EXECUTION_EFFECT,
                "future_source_read": False,
                "outcome_source_read": False,
            }

            if (
                status == "ENTRYABLE_RESEARCH_CANDIDATE"
                and oid
                and gid
                and isinstance(ev, Mapping)
                and ev.get("causal_identity_verified") is True
                and ev.get("lane") in {"FAST", "MEDIUM", "SWING"}
            ):
                key = (oid, gid)
                if key not in anchors_by_key and key not in preexisting_anchor_keys:
                    opp = opp_index.get(oid) or {}
                    market_row = market_index.get(oid) or {}
                    structure = invalid_index.get(oid) or {}
                    source_h3 = h3_index.get(str(entry_row.get("symbol") or "")) or {}

                    anchor = {
                        "model": ANCHOR_MODEL,
                        "schema_version": SCHEMA_VERSION,
                        "anchor_id": _anchor_id(oid, gid),
                        "replay_model": MODEL,
                        "phase": phase,
                        "decision_at": observed,
                        "market_data_as_of": market_row.get("market_data_as_of"),
                        "identity": {
                            "opportunity_id": oid,
                            "generation_id": gid,
                            "generation_seq": entry_row.get("generation_seq"),
                            "entry_policy_id": entry_row.get("entry_policy_id"),
                            "symbol": entry_row.get("symbol"),
                            "side": entry_row.get("side"),
                        },
                        "discovery": {
                            "source": discovery_source,
                            "h3_phase": phase,
                            "h3_fresh_rotation_reconstruction": h3_contract["fresh_rotation_reconstruction"],
                            "fresh_rotation_status": source_h3.get("fresh_rotation_status"),
                            "fresh_rotation_score": source_h3.get("fresh_rotation_score"),
                            "fresh_rotation_rank": source_h3.get(rank_field),
                            "gainer_rank_1h": source_h3.get("gainer_rank_1h"),
                            "gainer_rank_4h": source_h3.get("gainer_rank_4h"),
                            "gainer_rank_24h": source_h3.get("gainer_rank_24h"),
                            "breadth_positive_1h_pct": source_h3.get("breadth_positive_1h_pct"),
                            "breadth_positive_4h_pct": source_h3.get("breadth_positive_4h_pct"),
                            "breadth_positive_24h_pct": source_h3.get("breadth_positive_24h_pct"),
                            "full_market_parity": False,
                        },
                        "opportunity": {
                            "opportunity_id": opp.get("opportunity_id"),
                            "episode_index": opp.get("episode_index"),
                            "first_seen_at": opp.get("first_seen_at"),
                            "source_class": opp.get("source_class"),
                            "sources": list(opp.get("sources") or []),
                            "source_provenance": _safe_source_provenance(opp),
                        },
                        "market_context": _market_summary(market_row),
                        "structure": _structure_summary(structure),
                        "lane_strategy_profile_research": _strategy_summary(ev),
                        "entry_plan": _entry_summary(entry_row),
                        "freeze": {
                            "immutable": True,
                            "first_complete_exact_generation_snapshot": True,
                            "future_source_read": False,
                            "outcome_source_read": False,
                            "retrospective_join": False,
                            "current_pairlist_used": False,
                            "usdt_d_policy": USDTD_POLICY,
                            "historical_executability_metadata": "NOT_USED_IN_H4_ANCHOR",
                        },
                        "decision_authority": DECISION_AUTHORITY,
                        "execution_effect": EXECUTION_EFFECT,
                        "ready_mutation": False,
                        "paper_mutation": False,
                        "telegram_mutation": False,
                        "be_mutation": False,
                        "live_order_change": False,
                    }
                    _assert_no_forbidden_keys(anchor)
                    anchor["anchor_sha256"] = _sha(anchor)
                    anchors_by_key[key] = anchor
                    compact["anchor_created"] = True
                    compact["anchor_id"] = anchor["anchor_id"]
            decision_rows.append(compact)

        # Strict source-cutoff audit for all active market rows.
        for row in market.get("contexts") or []:
            if not isinstance(row, Mapping):
                continue
            as_of = _parse_dt(row.get("market_data_as_of") or observed)
            cutoffs = row.get("source_cutoffs") if isinstance(row.get("source_cutoffs"), Mapping) else {}
            for cutoff in cutoffs.values():
                if cutoff and _parse_dt(cutoff) > as_of:
                    future_violations += 1

    anchors = sorted(
        anchors_by_key.values(),
        key=lambda r: (str(r.get("decision_at")), str((r.get("identity") or {}).get("symbol"))),
    )
    _write_jsonl(output / "historical_causal_anchors.jsonl", anchors)
    _write_jsonl(output / "decision_ledger.jsonl", decision_rows)

    all_anchor_keys = sorted(
        [list(key) for key in (preexisting_anchor_keys | set(anchors_by_key))]
    )
    checkpoint_payload = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "phase": phase,
        "created_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "global_replay_activation": replay_activation.isoformat().replace("+00:00", "Z"),
        "last_processed_snapshot_ms": int(timeline[-1]),
        "last_processed_snapshot_at": _iso_ms(timeline[-1]),
        "prior_opportunity": prior_opportunity,
        "prior_generation": prior_generation,
        "prior_entry": prior_entry,
        "prior_evidence": prior_evidence,
        "anchored_exact_generation_keys": all_anchor_keys,
        "current_pairlist_used": False,
        "future_source_read": False,
        "outcome_source_read": False,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
    }
    checkpoint_sha256 = None
    if checkpoint_out is not None:
        _atomic_json(checkpoint_out, checkpoint_payload)
        checkpoint_sha256 = hashlib.sha256(checkpoint_out.read_bytes()).hexdigest()

    manifest = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": "PASS" if future_violations == 0 else "FAIL_FUTURE_SOURCE",
        "phase": phase,
        "created_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "timeline_start": _iso_ms(timeline[0]),
        "timeline_end": _iso_ms(timeline[-1]),
        "source_snapshot_count": len(timeline),
        "processed_snapshot_count": processed_snapshots,
        "skipped_inactive_snapshot_count": skipped_inactive_snapshots,
        "decision_rows": len(decision_rows),
        "historical_causal_anchor_count": len(anchors),
        "unique_anchor_exact_generation_keys": len(anchors_by_key),
        "preexisting_anchor_exact_generation_keys": len(preexisting_anchor_keys),
        "checkpoint_in": str(checkpoint_in) if checkpoint_in is not None else None,
        "checkpoint_out": str(checkpoint_out) if checkpoint_out is not None else None,
        "checkpoint_out_sha256": checkpoint_sha256,
        "checkpoint_chain_continuity": "PASS",
        "entry_policy_statuses": dict(sorted(stage_counts.items())),
        "strategy_profile_evidence_statuses": dict(sorted(evidence_counts.items())),
        "future_cutoff_violations": future_violations,
        "current_pairlist_used": CURRENT_PAIRLIST_USED,
        "future_source_read": FUTURE_SOURCE_READ,
        "outcome_source_read": OUTCOME_SOURCE_READ,
        "usdt_d_policy": USDTD_POLICY,
        "historical_executability_metadata": "NOT_USED_IN_H4_ANCHOR",
        "pipeline": [
            "H3_DISCOVERY",
            "UNIFIED_OPPORTUNITY_V1",
            "UNIFIED_MARKET_CONTEXT_V1",
            "UNIFIED_INVALIDATION_RESEARCH_V1",
            "UNIFIED_GENERATION_REQUALIFICATION_V1",
            "FINAL_ENTRY_POLICY_RESEARCH_V1",
            "FINAL_QUALIFICATION_EVIDENCE_V1",
            "HISTORICAL_CAUSAL_ANCHOR_FREEZE",
        ],
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "h3_source_phase": phase,
        "h3_source_manifest": str(Path(h3_root) / "manifest.json"),
        "h3_source_status": h3_manifest.get("status"),
        "h3_source_row_count": h3_manifest.get("row_count"),
        "h3_source_snapshot_count": h3_manifest.get("snapshot_count"),
        "h3_source_cohort_digest_sha256": h3_manifest.get("cohort_symbol_digest_sha256"),
        "h5_required_before_h6": True,
        "artifacts": {
            "anchors": str(output / "historical_causal_anchors.jsonl"),
            "decision_ledger": str(output / "decision_ledger.jsonl"),
        },
    }
    for name, path in (
        ("anchors", output / "historical_causal_anchors.jsonl"),
        ("decision_ledger", output / "decision_ledger.jsonl"),
    ):
        manifest["artifacts"][f"{name}_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    _atomic_json(output / "manifest.json", manifest)
    return manifest


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="H4 Historical Causal Replay Phase A")
    p.add_argument("--data-root", default=str(DEFAULT_DATA_ROOT))
    p.add_argument("--h3-root", default=str(DEFAULT_H3_ROOT))
    p.add_argument("--output", default=str(DEFAULT_OUTPUT))
    p.add_argument("--start-ms", type=int)
    p.add_argument("--end-ms", type=int)
    p.add_argument("--checkpoint-in")
    p.add_argument("--checkpoint-out")
    p.add_argument("--lock-file")
    p.add_argument("--dry-run", action="store_true")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    if args.dry_run:
        contract = _load_h3_contract(Path(args.h3_root))
        payload = contract["manifest"]
        result = {
            "model": MODEL,
            "status": "DRY_RUN_PASS",
            "h3_status": payload.get("status"),
            "h3_rows": payload.get("row_count"),
            "h3_snapshots": payload.get("snapshot_count"),
            "phase": contract["phase"],
            "h3_rank_field": contract["rank_field"],
            "h3_discovery_source": contract["discovery_source"],
            "current_pairlist_used": False,
            "future_source_read": False,
            "outcome_source_read": False,
            "decision_authority": DECISION_AUTHORITY,
        }
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    output = Path(args.output)
    lock_path = (
        Path(args.lock_file)
        if args.lock_file
        else output.parent / ".spot_v4_h4_historical_causal_replay_v1.lock"
    )
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        lock_fd = os.open(
            lock_path,
            os.O_CREAT | os.O_EXCL | os.O_WRONLY,
            0o644,
        )
    except FileExistsError as exc:
        holder = None
        try:
            holder = lock_path.read_text(encoding="utf-8").strip()
        except Exception:
            pass
        raise RuntimeError(
            f"H4_REPLAY_LOCK_BUSY:{lock_path}:holder={holder}"
        ) from exc

    try:
        payload = json.dumps({
            "pid": os.getpid(),
            "acquired_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
            "output": str(output),
        }) + "\n"
        os.write(lock_fd, payload.encode("utf-8"))
        os.fsync(lock_fd)
        result = replay(
            data_root=Path(args.data_root),
            h3_root=Path(args.h3_root),
            output=output,
            start_ms=args.start_ms,
            end_ms=args.end_ms,
            checkpoint_in=Path(args.checkpoint_in) if args.checkpoint_in else None,
            checkpoint_out=Path(args.checkpoint_out) if args.checkpoint_out else None,
        )
    finally:
        os.close(lock_fd)
        try:
            lock_path.unlink()
        except FileNotFoundError:
            pass
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result.get("status") == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
