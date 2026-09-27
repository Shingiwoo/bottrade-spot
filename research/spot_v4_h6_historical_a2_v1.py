#!/usr/bin/env python3
from __future__ import annotations

"""H6 Historical A2 V1.

Consumes immutable H4 HISTORICAL_CAUSAL_ANCHOR rows and measures only the
subsequent 1m market path from H2.3 normalized Binance Spot archive data.

Outcome semantics intentionally reuse A2 Forward compute_outcome_row() so
horizons, MFE/MAE, close return, coverage, maturity, and time-to-threshold
definitions remain directly comparable.
"""

import argparse
from collections import Counter, defaultdict, OrderedDict
from datetime import UTC, datetime, timedelta
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import statistics
import sys
from typing import Any, Iterable, Mapping

MODEL = "SPOT_V4_H6_HISTORICAL_A2_V1"
SCHEMA_VERSION = "1.0.0"
SOURCE_ANCHOR_MODEL = "HISTORICAL_CAUSAL_ANCHOR"
PHASE = "PHASE_A_TOP10"  # legacy/default Phase-A scope
PHASE_B = "PHASE_B_TOTAL40"
SUPPORTED_PHASES = {PHASE, PHASE_B}
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"

DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_DATA_ROOT = Path("/mnt/bottrade-data")
DEFAULT_H4_ANCHORS = (
    DEFAULT_RUNTIME_ROOT
    / "research"
    / "spot_v4_h4_historical_causal_replay_v1"
    / "full_phase_a_qtr"
    / "merged_full_phase_a"
    / "historical_causal_anchors.jsonl"
)
DEFAULT_OUTPUT = (
    DEFAULT_RUNTIME_ROOT
    / "research"
    / "spot_v4_h6_historical_a2_v1"
)

MUTATION_CONTRACT = {
    "decision_authority": DECISION_AUTHORITY,
    "execution_effect": EXECUTION_EFFECT,
    "automatic_promotion": False,
    "ready_mutation": False,
    "paper_mutation": False,
    "telegram_mutation": False,
    "be_mutation": False,
    "live_order_change": False,
}


def _load_a2(repo_root: Path):
    path = repo_root / "scripts" / "spot_v4_multi_horizon_outcome_dataset_v1.py"
    spec = importlib.util.spec_from_file_location("spot_v4_a2_forward_for_h6", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("H6_A2_IMPORT_SPEC_FAIL")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _canonical(value: Any) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )


def _sha(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(dict(payload), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _write_jsonl(path: Path, rows: Iterable[Mapping[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(dict(row), ensure_ascii=False, sort_keys=True) + "\n")
    os.replace(tmp, path)


def _parse_dt(value: Any) -> datetime:
    dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _load_phase_contract(
    *,
    phase: str,
    h4_anchors_path: Path,
    h4_manifest_path: Path | None,
    h5_closeout_path: Path | None,
) -> dict[str, Any]:
    if phase not in SUPPORTED_PHASES:
        raise ValueError(f"H6_PHASE_UNSUPPORTED:{phase}")

    contract: dict[str, Any] = {
        "phase": phase,
        "h4_manifest_path": str(h4_manifest_path) if h4_manifest_path else None,
        "h4_manifest_sha256": None,
        "h5_closeout_path": str(h5_closeout_path) if h5_closeout_path else None,
        "h5_closeout_sha256": None,
    }

    if phase == PHASE:
        return contract

    if h4_manifest_path is None or not h4_manifest_path.is_file():
        raise FileNotFoundError("H6_PHASE_B_H4_MANIFEST_REQUIRED")
    h4 = json.loads(h4_manifest_path.read_text(encoding="utf-8"))
    h4_future = h4.get("future_cutoff_violations")
    h4_duplicates = h4.get("exact_duplicate_decision_rows")
    if (
        h4.get("status") != "PASS"
        or h4.get("phase") != PHASE_B
        or int(h4.get("historical_causal_anchor_count") or 0) <= 0
        or h4_future is None
        or int(h4_future) != 0
        or h4_duplicates is None
        or int(h4_duplicates) != 0
        or h4.get("checkpoint_chain_verified") is not True
        or h4.get("h5_ready") is not True
    ):
        raise ValueError("H6_PHASE_B_H4_CONTRACT_INVALID")
    expected_anchor_path = h4_manifest_path.parent / "historical_causal_anchors.jsonl"
    if expected_anchor_path.resolve() != h4_anchors_path.resolve():
        raise ValueError("H6_PHASE_B_H4_ANCHOR_PATH_MISMATCH")
    contract["h4_manifest_sha256"] = _sha_file(h4_manifest_path)
    contract["h4_anchor_count"] = int(h4["historical_causal_anchor_count"])
    contract["h4_anchor_sha256"] = _sha_file(h4_anchors_path)

    if h5_closeout_path is None or not h5_closeout_path.is_file():
        raise FileNotFoundError("H6_PHASE_B_H5_CLOSEOUT_REQUIRED")
    h5 = json.loads(h5_closeout_path.read_text(encoding="utf-8"))
    if (
        h5.get("status") != "LOOKAHEAD_PASS_PHASE_B"
        or h5.get("phase") != PHASE_B
        or h5.get("h6_gate") != "READY_TO_START"
        or int(h5.get("decision_mismatches") or 0) != 0
        or int(h5.get("anchor_mismatches") or 0) != 0
        or int(h5.get("stage_mismatches") or 0) != 0
        or int(h5.get("physical_future_row_violations") or 0) != 0
        or (h5.get("missing_combos") or [])
        or (h5.get("missing_years") or [])
    ):
        raise ValueError("H6_PHASE_B_H5_CONTRACT_INVALID")
    contract["h5_closeout_sha256"] = _sha_file(h5_closeout_path)
    contract["h5_audit_count"] = int(h5.get("audit_count") or 0)
    contract["h5_covered_combo_count"] = len(h5.get("covered_combos") or [])
    return contract


def _load_h4_anchors(path: Path) -> list[dict[str, Any]]:
    rows = [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if not rows:
        raise RuntimeError("H6_H4_ANCHORS_EMPTY")
    rows.sort(
        key=lambda r: (
            str(r.get("decision_at") or ""),
            str((r.get("identity") or {}).get("symbol") or ""),
            str(r.get("anchor_id") or ""),
        )
    )
    return rows


def _anchor_to_a2(anchor: Mapping[str, Any], a2: Any) -> dict[str, Any]:
    if str(anchor.get("model") or "") != SOURCE_ANCHOR_MODEL:
        raise ValueError("H6_SOURCE_ANCHOR_MODEL_MISMATCH")
    if (anchor.get("freeze") or {}).get("immutable") is not True:
        raise ValueError("H6_SOURCE_ANCHOR_NOT_IMMUTABLE")
    if (anchor.get("freeze") or {}).get("future_source_read") is not False:
        raise ValueError("H6_H4_FUTURE_SOURCE_ALREADY_READ")
    if (anchor.get("freeze") or {}).get("outcome_source_read") is not False:
        raise ValueError("H6_H4_OUTCOME_SOURCE_ALREADY_READ")

    identity = anchor.get("identity") if isinstance(anchor.get("identity"), Mapping) else {}
    evidence = (
        anchor.get("lane_strategy_profile_research")
        if isinstance(anchor.get("lane_strategy_profile_research"), Mapping)
        else {}
    )
    entry_plan = anchor.get("entry_plan") if isinstance(anchor.get("entry_plan"), Mapping) else {}

    decision_at = _parse_dt(anchor.get("decision_at"))
    entry = entry_plan.get("candidate_entry_reference")
    try:
        entry_f = float(entry)
    except (TypeError, ValueError) as exc:
        raise ValueError("H6_ENTRY_REFERENCE_INVALID") from exc
    if not math.isfinite(entry_f) or entry_f <= 0:
        raise ValueError("H6_ENTRY_REFERENCE_INVALID")

    symbol = str(identity.get("symbol") or "").upper()
    side = str(identity.get("side") or "").upper()
    lane = str(evidence.get("lane") or "").upper()
    strategy = evidence.get("strategy_id")
    profile = evidence.get("profile_id")
    if not symbol.endswith("USDT"):
        raise ValueError("H6_SYMBOL_INVALID")
    if side != "LONG":
        raise ValueError("H6_SIDE_UNSUPPORTED")
    if lane not in {"FAST", "MEDIUM", "SWING"}:
        raise ValueError("H6_LANE_INVALID")
    if not strategy or not profile:
        raise ValueError("H6_STRATEGY_PROFILE_MISSING")

    return {
        "signal_id": anchor.get("anchor_id"),
        "opportunity_id": identity.get("opportunity_id"),
        "generation_id": identity.get("generation_id"),
        "plan_hash": anchor.get("anchor_sha256"),
        "symbol": symbol,
        "side": side,
        "lane": lane,
        "strategy": strategy,
        "profile": profile,
        "ready_at": _iso(decision_at),
        "decision_at": _iso(decision_at),
        "entry_reference": entry_f,
        "anchor_policy": "HISTORICAL_CAUSAL_ENTRY_REFERENCE",
        "first_full_bar_at": _iso(a2._ceil_minute(decision_at)),
        "historical_causal_anchor_id": anchor.get("anchor_id"),
        "historical_causal_anchor_sha256": anchor.get("anchor_sha256"),
    }


def _discover_data_end(data_root: Path, symbols: set[str]) -> datetime:
    import pyarrow.parquet as pq

    maxima: list[int] = []
    for symbol in sorted(symbols):
        directory = data_root / "market/binance/spot/normalized/parquet" / symbol
        files = sorted(directory.glob(f"{symbol}-1m-*.parquet"))
        if not files:
            raise FileNotFoundError(f"H6_1M_DATA_MISSING:{symbol}")
        table = pq.read_table(files[-1], columns=["close_time_ms"])
        vals = table["close_time_ms"].to_pylist()
        if not vals:
            raise RuntimeError(f"H6_1M_LAST_PARTITION_EMPTY:{symbol}")
        maxima.append(max(int(x) for x in vals))
    common_end_ms = min(maxima)
    return datetime.fromtimestamp((common_end_ms + 1) / 1000.0, tz=UTC)


def _month_keys(start_at: datetime, end_at: datetime) -> list[str]:
    cur = start_at.astimezone(UTC).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    end_month = end_at.astimezone(UTC).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    out = []
    while cur <= end_month:
        out.append(f"{cur.year:04d}-{cur.month:02d}")
        if cur.month == 12:
            cur = cur.replace(year=cur.year + 1, month=1)
        else:
            cur = cur.replace(month=cur.month + 1)
    return out


class HistoricalOneMinuteProvider:
    """Local H2.3 1m provider with explicit post-anchor time windows."""

    def __init__(self, root: Path, *, max_cache_months: int = 128):
        self.root = Path(root)
        if max_cache_months <= 0:
            raise ValueError("H6_CACHE_LIMIT_INVALID")
        self.max_cache_months = int(max_cache_months)
        self.cache: OrderedDict[tuple[str, str], Any] = OrderedDict()
        self.read_audit: list[dict[str, Any]] = []

    def _load_month(self, symbol: str, month: str):
        import pyarrow.parquet as pq

        key = (symbol, month)
        if key in self.cache:
            value = self.cache.pop(key)
            self.cache[key] = value
            return value
        path = (
            self.root
            / "market/binance/spot/normalized/parquet"
            / symbol
            / f"{symbol}-1m-{month}.parquet"
        )
        if not path.is_file():
            self.cache[key] = None
            while len(self.cache) > self.max_cache_months:
                self.cache.popitem(last=False)
            return None
        table = pq.read_table(
            path,
            columns=["open_time_ms", "close_time_ms", "high", "low", "close"],
        )
        self.cache[key] = table
        while len(self.cache) > self.max_cache_months:
            self.cache.popitem(last=False)
        return table

    def __call__(
        self,
        symbol: str,
        start_at: datetime,
        end_at: datetime,
    ) -> list[dict[str, Any]]:
        import pyarrow as pa
        import pyarrow.compute as pc

        start_ms = int(start_at.timestamp() * 1000)
        end_ms = int(end_at.timestamp() * 1000)
        if end_ms <= start_ms:
            return []

        parts = []
        source_files = 0
        for month in _month_keys(start_at, end_at):
            table = self._load_month(symbol, month)
            if table is None:
                continue
            source_files += 1
            mask = pc.and_(
                pc.greater_equal(
                    table["open_time_ms"],
                    pa.scalar(start_ms, type=pa.int64()),
                ),
                pc.less(
                    table["close_time_ms"],
                    pa.scalar(end_ms, type=pa.int64()),
                ),
            )
            selected = table.filter(mask)
            if selected.num_rows:
                parts.append(selected)

        rows: list[dict[str, Any]] = []
        if parts:
            combined = pa.concat_tables(parts)
            for raw in combined.to_pylist():
                rows.append(
                    {
                        "open_ms": int(raw["open_time_ms"]),
                        "close_ms": int(raw["close_time_ms"]),
                        "high": float(raw["high"]),
                        "low": float(raw["low"]),
                        "close": float(raw["close"]),
                    }
                )
            rows.sort(key=lambda r: r["open_ms"])

        future_before_anchor = sum(int(row["open_ms"]) < start_ms for row in rows)
        beyond_requested_end = sum(int(row["close_ms"]) >= end_ms for row in rows)
        self.read_audit.append({
            "symbol": symbol,
            "start_at": _iso(start_at),
            "end_at": _iso(end_at),
            "source_files": source_files,
            "row_count": len(rows),
            "future_before_anchor_violations": future_before_anchor,
            "requested_end_violations": beyond_requested_end,
        })
        if future_before_anchor or beyond_requested_end:
            raise RuntimeError("H6_PROVIDER_BOUNDARY_VIOLATION")
        return rows


def _summarize(dataset: list[dict[str, Any]], a2: Any) -> dict[str, Any]:
    lane_counts = Counter(str(r["decision"]["lane"]) for r in dataset)
    strategy_counts = Counter(str(r["decision"]["strategy"]) for r in dataset)
    profile_counts = Counter(str(r["decision"]["profile"]) for r in dataset)
    horizon_summary: dict[str, Any] = {}
    for label, _hours in a2.HORIZONS:
        complete = [r for r in dataset if r["horizons"][label]["data_complete"] is True]
        incomplete = [
            r for r in dataset if r["horizons"][label]["state"] == "MATURE_INCOMPLETE"
        ]
        partial = [r for r in dataset if r["horizons"][label]["state"] == "PARTIAL"]
        mfes = [
            float(r["horizons"][label]["mfe_pct"])
            for r in complete
            if r["horizons"][label]["mfe_pct"] is not None
        ]
        maes = [
            float(r["horizons"][label]["mae_pct"])
            for r in complete
            if r["horizons"][label]["mae_pct"] is not None
        ]
        horizon_summary[label] = {
            "mature_complete": len(complete),
            "mature_incomplete": len(incomplete),
            "partial": len(partial),
            "median_mfe_pct": round(statistics.median(mfes), 8) if mfes else None,
            "median_mae_pct": round(statistics.median(maes), 8) if maes else None,
        }

    threshold_summary: dict[str, Any] = {}
    for pct in a2.THRESHOLDS_PCT:
        key = f"plus_{pct}pct"
        states = Counter(str(r["thresholds"][key]["status"]) for r in dataset)
        hit_times = [
            float(r["thresholds"][key]["time_to_hit_bar_close_min"])
            for r in dataset
            if r["thresholds"][key]["time_to_hit_bar_close_min"] is not None
        ]
        threshold_summary[key] = {
            "hit": states["HIT"],
            "not_hit_7d": states["NOT_HIT_7D"],
            "pending_7d": states["PENDING_7D"],
            "unresolved_data_incomplete": states["UNRESOLVED_DATA_INCOMPLETE"],
            "median_time_to_hit_bar_close_min": (
                round(statistics.median(hit_times), 6) if hit_times else None
            ),
        }
    return {
        "lane_counts": dict(sorted(lane_counts.items())),
        "strategy_counts": dict(sorted(strategy_counts.items())),
        "profile_counts": dict(sorted(profile_counts.items())),
        "horizons": horizon_summary,
        "thresholds": threshold_summary,
    }


def build(
    *,
    repo_root: Path,
    data_root: Path,
    h4_anchors_path: Path,
    output_root: Path,
    phase: str = PHASE,
    h4_manifest_path: Path | None = None,
    h5_closeout_path: Path | None = None,
    max_anchors: int | None = None,
) -> dict[str, Any]:
    a2 = _load_a2(repo_root)
    phase_contract = _load_phase_contract(
        phase=phase,
        h4_anchors_path=h4_anchors_path,
        h4_manifest_path=h4_manifest_path,
        h5_closeout_path=h5_closeout_path,
    )
    h4_anchors = _load_h4_anchors(h4_anchors_path)
    if max_anchors is not None:
        if max_anchors <= 0:
            raise ValueError("H6_MAX_ANCHORS_INVALID")
        h4_anchors = h4_anchors[:max_anchors]

    exact_keys = [
        (
            str((row.get("identity") or {}).get("opportunity_id") or ""),
            str((row.get("identity") or {}).get("generation_id") or ""),
        )
        for row in h4_anchors
    ]
    if len(exact_keys) != len(set(exact_keys)):
        raise ValueError("H6_DUPLICATE_H4_EXACT_GENERATION")

    mapped = [_anchor_to_a2(row, a2) for row in h4_anchors]
    symbols = {str(row["symbol"]) for row in mapped}
    evaluated_at = _discover_data_end(data_root, symbols)
    provider = HistoricalOneMinuteProvider(data_root)

    dataset: list[dict[str, Any]] = []
    fetch_errors: dict[str, str] = {}
    for anchor in mapped:
        symbol = str(anchor["symbol"])
        start_at = _parse_dt(anchor["first_full_bar_at"])
        end_at = min(
            evaluated_at,
            _parse_dt(anchor["ready_at"]) + timedelta(hours=168),
        )
        try:
            bars = provider(symbol, start_at, end_at)
        except Exception as exc:
            fetch_errors[str(anchor["historical_causal_anchor_id"])] = (
                f"{type(exc).__name__}:{exc}"
            )
            continue

        base = a2.compute_outcome_row(
            anchor,
            bars,
            evaluated_at=evaluated_at,
        )
        base["model"] = MODEL
        base["schema_version"] = SCHEMA_VERSION
        base["forward_schema_model"] = a2.MODEL
        base["identity"]["historical_causal_anchor_id"] = anchor["historical_causal_anchor_id"]
        base["identity"]["historical_causal_anchor_sha256"] = anchor[
            "historical_causal_anchor_sha256"
        ]
        base["decision"]["decision_at"] = anchor["decision_at"]
        base["outcome_source"].update({
            "provider": "BINANCE_SPOT_PUBLIC_ARCHIVE_H2_3_LOCAL",
            "archive_normalization": "H2_3_CANONICAL_MILLISECONDS",
            "historical_future_only": True,
            "h4_anchor_fields_mutated": False,
            "paper_fill_read": False,
            "paper_lifecycle_read": False,
        })
        base["research_boundary"] = {
            "source_anchor_model": SOURCE_ANCHOR_MODEL,
            "source_anchor_immutable": True,
            "future_data_allowed_only_after_anchor": True,
            "feeds_back_into_h4": False,
            "calibration_authority": False,
            "phase": phase,
        }
        base.pop("row_sha256", None)
        base["row_sha256"] = _sha(base)
        dataset.append(base)

    dataset.sort(
        key=lambda row: (
            str(row["decision"]["ready_at"]),
            str(row["identity"]["historical_causal_anchor_id"]),
        )
    )

    ids = [
        (
            str(row["identity"]["opportunity_id"]),
            str(row["identity"]["generation_id"]),
        )
        for row in dataset
    ]
    duplicate_rows = len(ids) - len(set(ids))
    provider_boundary_violations = sum(
        int(x["future_before_anchor_violations"]) + int(x["requested_end_violations"])
        for x in provider.read_audit
    )
    summary_bits = _summarize(dataset, a2)

    output_root.mkdir(parents=True, exist_ok=True)
    dataset_path = output_root / "dataset.jsonl"
    _write_jsonl(dataset_path, dataset)

    status = "PASS" if (
        len(dataset) == len(h4_anchors)
        and not fetch_errors
        and duplicate_rows == 0
        and provider_boundary_violations == 0
    ) else "FAIL"

    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": status,
        "phase": phase,
        "generated_at": _iso(datetime.now(UTC)),
        "evaluated_at": _iso(evaluated_at),
        "source_h4_anchor_path": str(h4_anchors_path),
        "source_h4_anchor_sha256": _sha_file(h4_anchors_path),
        "source_h4_manifest_path": phase_contract.get("h4_manifest_path"),
        "source_h4_manifest_sha256": phase_contract.get("h4_manifest_sha256"),
        "source_h5_closeout_path": phase_contract.get("h5_closeout_path"),
        "source_h5_closeout_sha256": phase_contract.get("h5_closeout_sha256"),
        "source_h5_audit_count": phase_contract.get("h5_audit_count"),
        "source_h5_covered_combo_count": phase_contract.get("h5_covered_combo_count"),
        "source_h4_anchor_count": len(h4_anchors),
        "eligible_anchor_count": len(mapped),
        "dataset_row_count": len(dataset),
        "unique_exact_generation_count": len(set(ids)),
        "duplicate_exact_generation_rows": duplicate_rows,
        "unique_symbol_count": len({row["identity"]["symbol"] for row in dataset}),
        "fetch_error_anchor_count": len(fetch_errors),
        "fetch_errors": fetch_errors,
        "provider_read_count": len(provider.read_audit),
        "provider_cache_max_months": provider.max_cache_months,
        "provider_cache_final_months": len(provider.cache),
        "provider_boundary_violations": provider_boundary_violations,
        "outcome_schema_parity": {
            "forward_model": a2.MODEL,
            "horizons": [label for label, _ in a2.HORIZONS],
            "thresholds_pct": list(a2.THRESHOLDS_PCT),
            "compute_function_reused": "compute_outcome_row",
            "first_partial_minute_excluded": True,
            "closed_bar_only": True,
        },
        "research_only": True,
        "future_values_used_for_evaluation_only": True,
        "feeds_back_into_h4": False,
        **summary_bits,
        **MUTATION_CONTRACT,
    }
    summary["dataset_sha256"] = _sha(dataset)
    summary["dataset_file_sha256"] = _sha_file(dataset_path)

    _atomic_json(output_root / "provider_read_audit.json", {
        "model": MODEL,
        "evaluated_at": _iso(evaluated_at),
        "reads": provider.read_audit,
        "provider_boundary_violations": provider_boundary_violations,
    })
    _atomic_json(output_root / "summary.json", summary)
    _atomic_json(output_root / "manifest.json", {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": status,
        "phase": PHASE,
        "generated_at": summary["generated_at"],
        "evaluated_at": summary["evaluated_at"],
        "dataset_path": str(dataset_path),
        "dataset_row_count": len(dataset),
        "dataset_sha256": summary["dataset_sha256"],
        "dataset_file_sha256": summary["dataset_file_sha256"],
        "source_h4_anchor_sha256": summary["source_h4_anchor_sha256"],
        "source_h4_manifest_sha256": summary.get("source_h4_manifest_sha256"),
        "source_h5_closeout_sha256": summary.get("source_h5_closeout_sha256"),
        "provider_boundary_violations": provider_boundary_violations,
        "fetch_error_anchor_count": len(fetch_errors),
        "h7_gate": "READY_TO_START" if status == "PASS" else "BLOCKED",
        **MUTATION_CONTRACT,
    })
    return summary


def main() -> int:
    p = argparse.ArgumentParser(description="H6 Historical A2 V1")
    p.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[1])
    p.add_argument("--data-root", type=Path, default=DEFAULT_DATA_ROOT)
    p.add_argument("--h4-anchors", type=Path, default=DEFAULT_H4_ANCHORS)
    p.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT)
    p.add_argument("--phase", choices=sorted(SUPPORTED_PHASES), default=PHASE)
    p.add_argument("--h4-manifest", type=Path)
    p.add_argument("--h5-closeout", type=Path)
    p.add_argument("--max-anchors", type=int)
    args = p.parse_args()
    result = build(
        repo_root=args.repo_root,
        data_root=args.data_root,
        h4_anchors_path=args.h4_anchors,
        output_root=args.output_root,
        phase=args.phase,
        h4_manifest_path=args.h4_manifest,
        h5_closeout_path=args.h5_closeout,
        max_anchors=args.max_anchors,
    )
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
