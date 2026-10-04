from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from hashlib import sha256
import json
import pickle
from pathlib import Path
from statistics import median
from typing import Any

import pandas as pd

from screener_v33 import support_resistance as sr
from research import mtf_quality_timing_telemetry_v1 as telemetry
from research import mtf_structure_entry_abcd_replay_v1 as base
from research import spot_v4_timing_advisor_v3 as v3
from research import spot_v4_timing_advisor_v4 as v4

MODEL = "SPOT_V4_PARENT_REPAIR_EXPOSURE_AUDIT_V1"
SALT = "PARENT_REPAIR_EXPOSURE_AUDIT_V1|"
AUDIT_DEFINITION_SHA = "e8a4b81122dd8197a14512d0e701f6d0cde0165f"
CHECKPOINT_SEMANTICS_VERSION = "SPOT_V4_PARENT_REPAIR_EXPOSURE_AUDIT_V1_ROW_V1"

STRATA = {
    "10_60": {"population": 22, "sample": 22},
    "60_360": {"population": 36, "sample": 12},
    "360_720": {"population": 15, "sample": 7},
    "GT720": {"population": 29, "sample": 7},
}

FROZEN_AUDIT_SYMBOLS = (
    "AMATBUSDT","AAOIBUSDT","SUSDT","MMTUSDT","BMTUSDT","EDENUSDT",
    "NEIROUSDT","SFPUSDT","AGLDUSDT","CUSDT","INJUSDT","CGPTUSDT",
    "IOSTUSDT","NMRUSDT","AXLUSDT","LSKUSDT","WALUSDT","FIDAUSDT",
    "AIGENSYNUSDT","COWUSDT","VTHOUSDT","ORCAUSDT",
    "ATUSDT","IDUSDT","WUSDT","MRNABUSDT","JOEUSDT","RAYUSDT",
    "LISTAUSDT","QKCUSDT","PUNDIXUSDT","GENIUSUSDT","INTWBUSDT","ASRUSDT",
    "POLYXUSDT","VANAUSDT","HOMEUSDT","KERNELUSDT","DGBUSDT","APTUSDT","IMXUSDT",
    "HIVEUSDT","WDCBUSDT","OPGUSDT","RKLBBUSDT","AUDIOUSDT","THEUSDT","STGUSDT",
)

FORBIDDEN_OUTPUT_KEYS = {
    "TP1_first","SL_first","MFE_1h","MFE_4h","MFE_8h","MFE_24h",
    "MAE_1h","MAE_4h","MAE_8h","MAE_24h","hit_plus_4","hit_plus_8",
    "hit_plus_10","hit_plus_20","first_event",
}


class _CanonicalSnapshotCache:
    """Execution-only cache for causal slices and S/R zone construction."""

    def __init__(self, frames):
        self.frames = frames
        self._times = {}
        self._slice_cache = {}
        self._zone_cache = {}
        for tf, frame in frames.items():
            if frame is None or frame.empty:
                self._times[tf] = pd.DatetimeIndex([], tz="UTC")
                continue
            causal_col = "close_time" if "close_time" in frame.columns else "open_time"
            times = pd.to_datetime(frame[causal_col], utc=True, errors="coerce")
            self._times[tf] = pd.DatetimeIndex(times)

    def _idx(self, tf: str, cutoff) -> int:
        ts = base._ts(cutoff)
        times = self._times.get(tf, pd.DatetimeIndex([], tz="UTC"))
        if ts is None or len(times) == 0:
            return -1
        return int(times.searchsorted(ts, side="right") - 1)

    def _slice(self, tf: str, cutoff):
        frame = self.frames.get(tf, pd.DataFrame())
        idx = self._idx(tf, cutoff)
        if idx < 0:
            return base._slice(frame, cutoff)
        if tf == "5m":
            # 5M changes at every audit cutoff; do not retain O(n^2) prefixes.
            return base._slice(frame, cutoff)

        key = (tf, idx)
        if key not in self._slice_cache:
            effective_cutoff = self._times[tf][idx]
            self._slice_cache[key] = base._slice(frame, effective_cutoff)
        return self._slice_cache[key]

    def _zones(self, tf: str, cutoff):
        # Canonical base._causal_plan() deliberately exposes only
        # 15m/1h/4h to extract_support_resistance(), even if CONFIG lists
        # additional S/R timeframes. Preserve that exact input boundary.
        canonical_snr_frames = {"15m", "1h", "4h"}
        if tf not in canonical_snr_frames:
            key = (tf, "CANONICAL_EMPTY")
            frame = pd.DataFrame()
        else:
            idx = self._idx(tf, cutoff)
            key = (tf, idx)
            frame = self._slice(tf, cutoff)

        if key not in self._zone_cache:
            self._zone_cache[key] = sr.build_zones_for_frame(
                frame,
                timeframe=tf,
                include_pivots=True,
                include_donchian=tf
                in set(sr.CONFIG.get("SNR_DONCHIAN_TIMEFRAMES", ("5m", "15m"))),
            )
        return self._zone_cache[key]

    def snapshot(self, item, cutoff):
        sliced = {tf: self._slice(tf, cutoff) for tf in self.frames}
        entry = base._latest_close(sliced["5m"])
        if entry is None or entry <= 0:
            return None

        configured = tuple(sr.CONFIG.get("SNR_TIMEFRAMES", ("15m", "1h", "4h")))
        by_timeframe = {
            tf: self._zones(tf, cutoff)
            for tf in configured
        }
        snr = sr.recompute_support_resistance(
            by_timeframe,
            entry_reference=float(entry),
        )

        mode = (
            "CONTINUATION_RECLAIM"
            if item.strategy == "CONTINUATION_V4"
            else "PULLBACK"
        )
        symbol_base = item.symbol[:-4] if item.symbol.endswith("USDT") else item.symbol
        plan = base.structural_trade_reference(
            entry,
            symbol_base,
            sliced.get("1h", pd.DataFrame()),
            sliced.get("4h", pd.DataFrame()),
            sliced.get("1d", pd.DataFrame()),
            df_15m=sliced.get("15m", pd.DataFrame()),
            mode=mode,
            support_resistance=snr,
        )
        anti = base._anti_chase(sliced, entry)

        valid = bool(
            plan.get("complete")
            and not plan.get("plan_blockers")
            and snr.get("room_gate_pass", True)
            and not anti.get("blocked", False)
        )
        targets = plan.get("targets") or []
        target1 = base._f((targets[0] or {}).get("price")) if targets else None
        stop = base._f(plan.get("invalid_below"))
        if (
            not valid
            or stop is None
            or target1 is None
            or not (0 < stop < entry < target1)
        ):
            return None

        evidence = plan.get("support_resistance_evidence") or {}
        nearest = evidence.get("nearest_support") or {}
        fingerprint = (
            item.strategy,
            item.lane,
            nearest.get("zone_id"),
            plan.get("invalid_source"),
            plan.get("support_tier"),
            (targets[0] or {}).get("source"),
        )
        zone = plan.get("entry_zone") or []
        if len(zone) != 2:
            return None

        return {
            "cutoff": base._iso(cutoff),
            "entry": entry,
            "fingerprint": fingerprint,
            "geometry": {
                "entry_zone": [float(zone[0]), float(zone[1])],
                "invalid_below": stop,
                "tp1": target1,
            },
        }


class _TrendlineStackCache:
    """Execution-only cache keyed by last causally available candle index."""

    def __init__(self, frames):
        self.frames = frames
        self._times = {}
        self._states = {}
        for tf in v3.STACK_TFS:
            frame = frames.get(tf)
            if frame is None or frame.empty:
                self._times[tf] = pd.DatetimeIndex([], tz="UTC")
                continue
            causal_col = "close_time" if "close_time" in frame.columns else "open_time"
            times = pd.to_datetime(frame[causal_col], utc=True, errors="coerce")
            self._times[tf] = pd.DatetimeIndex(times)

    def _state_for(self, tf: str, cutoff):
        ts = base._ts(cutoff)
        times = self._times[tf]
        if ts is None or len(times) == 0:
            key = (tf, -1)
            if key not in self._states:
                payload = v3.trendline20_close_body_reference(
                    self.frames.get(tf, pd.DataFrame()),
                    decision_cutoff=cutoff,
                )
                self._states[key] = v3._tf_state(payload)
            return self._states[key]

        idx = int(times.searchsorted(ts, side="right") - 1)
        key = (tf, idx)
        if key not in self._states:
            effective_cutoff = times[idx] if idx >= 0 else ts
            payload = v3.trendline20_close_body_reference(
                self.frames.get(tf, pd.DataFrame()),
                decision_cutoff=effective_cutoff,
            )
            self._states[key] = v3._tf_state(payload)
        return self._states[key]

    def stack(self, cutoff):
        states = {tf: self._state_for(tf, cutoff) for tf in v3.STACK_TFS}
        return {
            "model": "SPOT_V4_MTF_TRENDLINE_PARENT_REPAIR_STACK_V1",
            "decision_cutoff": base._iso(cutoff),
            "timeframes": states,
            **v4._classify_states(states),
            "trendline_merge": False,
            "slope_telemetry_authority": "OBSERVATIONAL_ONLY",
        }


def _frame_cache_path(cache_dir: Path, symbol: str) -> Path:
    return cache_dir / f"{symbol}.pkl"


def _load_or_fetch_frames(client, item, cache_dir: Path | None):
    if cache_dir is not None:
        path = _frame_cache_path(cache_dir, item.symbol)
        if path.exists():
            with path.open("rb") as handle:
                cached = pickle.load(handle)
            return cached["frames"], cached["meta"], "CACHE"

    frames, meta = v3._fetch_frames_v3(client, item)
    if cache_dir is not None:
        cache_dir.mkdir(parents=True, exist_ok=True)
        path = _frame_cache_path(cache_dir, item.symbol)
        tmp = path.with_suffix(".tmp")
        with tmp.open("wb") as handle:
            pickle.dump(
                {"frames": frames, "meta": meta},
                handle,
                protocol=pickle.HIGHEST_PROTOCOL,
            )
        tmp.replace(path)
    return frames, meta, "FETCH"


def _checkpoint_path(checkpoint_dir: Path, symbol: str) -> Path:
    return checkpoint_dir / f"{symbol}.json"


def _checkpoint_frame_sha(meta: dict[str, Any]) -> dict[str, str]:
    payload = meta.get("frame_sha256") or {}
    return {str(k): str(v) for k, v in sorted(payload.items())}


def _save_row_checkpoint(
    checkpoint_dir: Path,
    symbol: str,
    row: dict[str, Any],
    fetch_meta: dict[str, Any],
) -> Path:
    _assert_outcome_blind({"row": row})
    checkpoint_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": "1.0.0",
        "audit_definition_sha": AUDIT_DEFINITION_SHA,
        "checkpoint_semantics_version": CHECKPOINT_SEMANTICS_VERSION,
        "symbol": symbol,
        "frame_sha256": _checkpoint_frame_sha(fetch_meta),
        "row_sha256": base._json_hash(row),
        "row": row,
    }
    path = _checkpoint_path(checkpoint_dir, symbol)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    tmp.replace(path)
    return path


def _load_row_checkpoint(
    checkpoint_dir: Path,
    symbol: str,
    fetch_meta: dict[str, Any],
) -> tuple[dict[str, Any] | None, str]:
    path = _checkpoint_path(checkpoint_dir, symbol)
    if not path.exists():
        return None, "MISS"
    try:
        payload = json.loads(path.read_text())
    except Exception:
        return None, "INVALID_JSON"

    if payload.get("audit_definition_sha") != AUDIT_DEFINITION_SHA:
        return None, "AUDIT_SHA_MISMATCH"
    if payload.get("checkpoint_semantics_version") != CHECKPOINT_SEMANTICS_VERSION:
        return None, "SEMANTICS_VERSION_MISMATCH"
    if payload.get("symbol") != symbol:
        return None, "SYMBOL_MISMATCH"
    if payload.get("frame_sha256") != _checkpoint_frame_sha(fetch_meta):
        return None, "FRAME_SHA_MISMATCH"

    row = payload.get("row")
    if not isinstance(row, dict) or row.get("symbol") != symbol:
        return None, "ROW_INVALID"
    if payload.get("row_sha256") != base._json_hash(row):
        return None, "ROW_SHA_MISMATCH"
    try:
        _assert_outcome_blind({"row": row})
    except RuntimeError:
        return None, "OUTCOME_BLIND_GUARD_FAIL"
    return row, "HIT"


def _window_minutes(item) -> float:
    return max(
        0.0,
        (base._ts(item.baseline_decision_at) - base._ts(item.decision_anchor_at))
        .total_seconds() / 60.0,
    )


def _stratum(minutes: float) -> str | None:
    if minutes < 10:
        return None
    if minutes <= 60:
        return "10_60"
    if minutes <= 360:
        return "60_360"
    if minutes <= 720:
        return "360_720"
    return "GT720"


def _select_symbols(dataset: dict[str, Any]) -> tuple[list[str], dict[str, Any]]:
    items = base.select_cohort(dataset, symbols=telemetry._plan_symbols(dataset))
    buckets: dict[str, list[tuple[str, float]]] = {k: [] for k in STRATA}
    lt10: list[tuple[str, float]] = []

    for item in items:
        minutes = _window_minutes(item)
        name = _stratum(minutes)
        if name is None:
            lt10.append((item.symbol, minutes))
        else:
            buckets[name].append((item.symbol, minutes))

    selected: list[str] = []
    for name, spec in STRATA.items():
        ordered = sorted(
            buckets[name],
            key=lambda pair: sha256((SALT + pair[0]).encode()).hexdigest(),
        )
        selected.extend(symbol for symbol, _ in ordered[: int(spec["sample"])])

    meta = {
        "plan_bearing_symbols": len(items),
        "insufficient_stability_window_lt_10m": len(lt10),
        "eligible_ge_10m": len(items) - len(lt10),
        "strata_population": {k: len(v) for k, v in buckets.items()},
    }
    return selected, meta


def _full_parent_repair(stack: dict[str, Any]) -> bool:
    states = stack.get("timeframes") or {}
    s12 = states.get("12h") or {}
    return bool(
        s12.get("available")
        and s12.get("adverse")
        and stack.get("four_hour_formally_repaired")
        and stack.get("setup_ready")
        and stack.get("entry_ready")
        and stack.get("execution_ready")
    )


def _pre_decision_audit(
    item,
    frames,
    stack_cache: _TrendlineStackCache,
    snapshot_cache: _CanonicalSnapshotCache,
) -> dict[str, Any]:
    previous_fp = None
    streak = 0
    frozen = None

    first_stable_at = None
    current_stable_at = None
    first_12h_adverse_at = None
    first_4h_repair_under_12h_adverse_at = None
    first_full_parent_repair_state_at = None
    first_actionable_parent_repair_at = None

    stable_episodes = 0
    latest_stack = None

    for cutoff in base._candidate_cutoffs(
        frames["5m"], item.decision_anchor_at, item.baseline_decision_at
    ):
        snapshot = snapshot_cache.snapshot(item, cutoff)
        if snapshot is None:
            previous_fp = None
            streak = 0
            frozen = None
            current_stable_at = None
            continue

        fingerprint = snapshot["fingerprint"]
        if frozen is None:
            if fingerprint == previous_fp:
                streak += 1
            else:
                previous_fp = fingerprint
                streak = 1

            if streak >= 2:
                frozen = {
                    "fingerprint": fingerprint,
                    "geometry": dict(snapshot["geometry"]),
                    "stabilized_at": snapshot["cutoff"],
                }
                stable_episodes += 1
                current_stable_at = base._ts(snapshot["cutoff"])
                if first_stable_at is None:
                    first_stable_at = current_stable_at
            else:
                continue
        elif fingerprint != frozen["fingerprint"]:
            frozen = None
            previous_fp = fingerprint
            streak = 1
            current_stable_at = None
            continue

        stack = stack_cache.stack(cutoff)
        latest_stack = stack
        states = stack.get("timeframes") or {}
        s12 = states.get("12h") or {}

        if s12.get("available") and s12.get("adverse"):
            if first_12h_adverse_at is None:
                first_12h_adverse_at = base._ts(cutoff)

            if stack.get("four_hour_formally_repaired"):
                if first_4h_repair_under_12h_adverse_at is None:
                    first_4h_repair_under_12h_adverse_at = base._ts(cutoff)

                if _full_parent_repair(stack):
                    if first_full_parent_repair_state_at is None:
                        first_full_parent_repair_state_at = base._ts(cutoff)

                    price = snapshot["entry"]
                    lo, hi = frozen["geometry"]["entry_zone"]
                    stop = frozen["geometry"]["invalid_below"]
                    target = frozen["geometry"]["tp1"]
                    actionable = bool(lo <= price <= hi and 0 < stop < price < target)
                    if actionable and first_actionable_parent_repair_at is None:
                        first_actionable_parent_repair_at = base._ts(cutoff)

    def delta_minutes(a, b):
        if a is None or b is None:
            return None
        return round((b - a).total_seconds() / 60.0, 3)

    baseline_at = base._ts(item.baseline_decision_at)
    return {
        "symbol": item.symbol,
        "pre_window_minutes": round(_window_minutes(item), 3),
        "stratum": _stratum(_window_minutes(item)),
        "stable_plan_found": first_stable_at is not None,
        "stable_episodes": stable_episodes,
        "first_stable_at": base._iso(first_stable_at),
        "first_12h_adverse_after_stability_at": base._iso(first_12h_adverse_at),
        "first_4h_formal_repair_under_12h_adverse_at": base._iso(
            first_4h_repair_under_12h_adverse_at
        ),
        "first_full_parent_repair_state_at": base._iso(
            first_full_parent_repair_state_at
        ),
        "first_actionable_parent_repair_at": base._iso(
            first_actionable_parent_repair_at
        ),
        "minutes_stability_to_4h_repair": delta_minutes(
            first_stable_at, first_4h_repair_under_12h_adverse_at
        ),
        "minutes_4h_repair_to_full_alignment": delta_minutes(
            first_4h_repair_under_12h_adverse_at,
            first_full_parent_repair_state_at,
        ),
        "minutes_full_alignment_relative_to_baseline": (
            round(
                (
                    first_full_parent_repair_state_at - baseline_at
                ).total_seconds() / 60.0,
                3,
            )
            if first_full_parent_repair_state_at is not None else None
        ),
        "latest_pre_maturity": (
            latest_stack.get("maturity") if latest_stack else None
        ),
        "latest_pre_alignment": (
            latest_stack.get("alignment") if latest_stack else None
        ),
    }


def _post_decision_state_only(item, frames, stack_cache: _TrendlineStackCache) -> dict[str, Any]:
    baseline = base._ts(item.baseline_decision_at)
    end = baseline + base.pd.Timedelta(hours=24)
    all_cutoffs = base._candidate_cutoffs(frames["5m"], baseline, end)
    sampled = all_cutoffs[::3]

    first_full = None
    first_4h_repair = None

    for cutoff in sampled:
        if base._ts(cutoff) <= baseline:
            continue
        stack = stack_cache.stack(cutoff)
        states = stack.get("timeframes") or {}
        s12 = states.get("12h") or {}
        if (
            s12.get("available")
            and s12.get("adverse")
            and stack.get("four_hour_formally_repaired")
            and first_4h_repair is None
        ):
            first_4h_repair = base._ts(cutoff)
        if _full_parent_repair(stack):
            first_full = base._ts(cutoff)
            break

    return {
        "first_post_4h_formal_repair_under_12h_adverse_at": base._iso(
            first_4h_repair
        ),
        "first_post_full_parent_repair_state_at": base._iso(first_full),
        "minutes_post_baseline_to_full_parent_repair_state": (
            round((first_full - baseline).total_seconds() / 60.0, 3)
            if first_full is not None else None
        ),
        "post_scan_cadence_minutes": 15,
        "post_scan_trade_eligibility_asserted": False,
    }


def _audit_one(job):
    item, frames, fetch_meta = job
    stack_cache = _TrendlineStackCache(frames)
    snapshot_cache = _CanonicalSnapshotCache(frames)
    row = _pre_decision_audit(item, frames, stack_cache, snapshot_cache)
    if row["stable_plan_found"] and row["first_full_parent_repair_state_at"] is None:
        row.update(_post_decision_state_only(item, frames, stack_cache))
    else:
        row.update({
            "first_post_4h_formal_repair_under_12h_adverse_at": None,
            "first_post_full_parent_repair_state_at": None,
            "minutes_post_baseline_to_full_parent_repair_state": None,
            "post_scan_cadence_minutes": 15,
            "post_scan_trade_eligibility_asserted": False,
        })
    row["fetch_meta"] = fetch_meta
    return row


def _median(values):
    vals = [float(v) for v in values if v is not None]
    return round(median(vals), 3) if vals else None


def _summary(rows, population_meta):
    stable = [r for r in rows if r["stable_plan_found"]]
    adverse = [
        r for r in stable if r["first_12h_adverse_after_stability_at"] is not None
    ]
    repair = [
        r for r in stable
        if r["first_4h_formal_repair_under_12h_adverse_at"] is not None
    ]
    full_pre = [
        r for r in stable if r["first_full_parent_repair_state_at"] is not None
    ]
    actionable_pre = [
        r for r in stable if r["first_actionable_parent_repair_at"] is not None
    ]
    post = [
        r for r in stable
        if r["first_full_parent_repair_state_at"] is None
        and r["first_post_full_parent_repair_state_at"] is not None
    ]

    by_stratum = {}
    for name, spec in STRATA.items():
        group = [r for r in rows if r["stratum"] == name]
        s = [r for r in group if r["stable_plan_found"]]
        f = [r for r in group if r["first_full_parent_repair_state_at"] is not None]
        by_stratum[name] = {
            "population": int(spec["population"]),
            "sample": len(group),
            "stable_plan_found": len(s),
            "full_parent_repair_pre": len(f),
        }

    return {
        "population": population_meta,
        "sample_n": len(rows),
        "stable_plan_found_n": len(stable),
        "stable_plan_found_pct": round(100 * len(stable) / len(rows), 3),
        "12h_adverse_after_stability_n": len(adverse),
        "12h_adverse_after_stability_pct_of_stable": (
            round(100 * len(adverse) / len(stable), 3) if stable else None
        ),
        "4h_formal_repair_under_12h_adverse_n": len(repair),
        "4h_formal_repair_under_12h_adverse_pct_of_stable": (
            round(100 * len(repair) / len(stable), 3) if stable else None
        ),
        "full_parent_repair_state_pre_n": len(full_pre),
        "full_parent_repair_state_pre_pct_of_stable": (
            round(100 * len(full_pre) / len(stable), 3) if stable else None
        ),
        "actionable_parent_repair_pre_n": len(actionable_pre),
        "actionable_parent_repair_pre_pct_of_stable": (
            round(100 * len(actionable_pre) / len(stable), 3) if stable else None
        ),
        "full_parent_repair_state_post_24h_n": len(post),
        "full_parent_repair_state_post_24h_pct_of_stable_without_pre": (
            round(
                100 * len(post) / max(1, len(stable) - len(full_pre)),
                3,
            )
            if stable else None
        ),
        "median_minutes_stability_to_4h_repair": _median(
            [r["minutes_stability_to_4h_repair"] for r in rows]
        ),
        "median_minutes_4h_repair_to_full_alignment": _median(
            [r["minutes_4h_repair_to_full_alignment"] for r in rows]
        ),
        "median_minutes_full_alignment_relative_to_baseline": _median(
            [r["minutes_full_alignment_relative_to_baseline"] for r in rows]
        ),
        "median_minutes_post_baseline_to_full_parent_repair_state": _median(
            [r["minutes_post_baseline_to_full_parent_repair_state"] for r in rows]
        ),
        "by_stratum": by_stratum,
    }


def _assert_outcome_blind(payload):
    def walk(value, *, path="root"):
        if isinstance(value, dict):
            for key, child in value.items():
                if key in FORBIDDEN_OUTPUT_KEYS:
                    raise RuntimeError(
                        f"forbidden outcome key present: {path}.{key}"
                    )
                walk(child, path=f"{path}.{key}")
        elif isinstance(value, list):
            for index, child in enumerate(value):
                walk(child, path=f"{path}[{index}]")

    walk(payload)


def run(
    dataset_path: Path,
    output: Path,
    workers: int = 3,
    frame_cache_dir: Path | None = None,
    checkpoint_dir: Path | None = None,
):
    dataset = json.loads(dataset_path.read_text())
    selected, population_meta = _select_symbols(dataset)
    if tuple(selected) != FROZEN_AUDIT_SYMBOLS:
        raise RuntimeError(
            f"audit cohort mismatch expected={FROZEN_AUDIT_SYMBOLS} actual={tuple(selected)}"
        )

    items = base.select_cohort(dataset, symbols=FROZEN_AUDIT_SYMBOLS)
    client = base.BinancePublicClient()
    jobs = []
    failures = []
    frame_sources = {"CACHE": 0, "FETCH": 0}
    checkpoint_status: dict[str, int] = {}
    rows_by_symbol: dict[str, dict[str, Any]] = {}
    fetch_meta_by_symbol: dict[str, dict[str, Any]] = {}

    for item in items:
        try:
            frames, meta, source = _load_or_fetch_frames(
                client, item, frame_cache_dir
            )
            frame_sources[source] = frame_sources.get(source, 0) + 1
            fetch_meta_by_symbol[item.symbol] = meta

            if checkpoint_dir is not None:
                checkpoint_row, status = _load_row_checkpoint(
                    checkpoint_dir,
                    item.symbol,
                    meta,
                )
                checkpoint_status[status] = checkpoint_status.get(status, 0) + 1
                if checkpoint_row is not None:
                    rows_by_symbol[item.symbol] = checkpoint_row
                    continue

            jobs.append((item, frames, meta))
        except Exception as exc:
            failures.append({
                "symbol": item.symbol,
                "error": f"{type(exc).__name__}: {exc}",
            })

    worker_count = max(1, min(int(workers), 3))
    if worker_count == 1:
        for job in jobs:
            row = _audit_one(job)
            symbol = row["symbol"]
            rows_by_symbol[symbol] = row
            if checkpoint_dir is not None:
                _save_row_checkpoint(
                    checkpoint_dir,
                    symbol,
                    row,
                    fetch_meta_by_symbol[symbol],
                )
    else:
        with ProcessPoolExecutor(max_workers=worker_count) as executor:
            futures = {
                executor.submit(_audit_one, job): job[0].symbol
                for job in jobs
            }
            for future in as_completed(futures):
                symbol = futures[future]
                row = future.result()
                if row.get("symbol") != symbol:
                    raise RuntimeError(
                        f"worker symbol mismatch expected={symbol} "
                        f"actual={row.get('symbol')}"
                    )
                rows_by_symbol[symbol] = row
                if checkpoint_dir is not None:
                    _save_row_checkpoint(
                        checkpoint_dir,
                        symbol,
                        row,
                        fetch_meta_by_symbol[symbol],
                    )

    missing = [
        symbol for symbol in FROZEN_AUDIT_SYMBOLS
        if symbol not in rows_by_symbol
    ]
    if missing:
        raise RuntimeError(
            "audit incomplete; final result prohibited until all frozen symbols "
            f"are present. missing={missing}"
        )

    rows = [rows_by_symbol[symbol] for symbol in FROZEN_AUDIT_SYMBOLS]

    payload = {
        "model": MODEL,
        "schema_version": "1.0.0",
        "outcome_blind": True,
        "forbidden_outcome_metrics": sorted(FORBIDDEN_OUTPUT_KEYS),
        "audit_symbols": list(FROZEN_AUDIT_SYMBOLS),
        "rows": rows,
        "summary": _summary(rows, population_meta),
        "fetch_failures": failures,
        "execution": {
            "fetch": "CACHE_OR_SEQUENTIAL",
            "compute": "PROCESS_POOL" if worker_count > 1 else "SERIAL",
            "workers": worker_count,
            "frame_sources": frame_sources,
            "trendline_state_cache": True,
            "canonical_snapshot_cache": True,
            "frame_cache_dir": str(frame_cache_dir) if frame_cache_dir else None,
            "checkpoint_dir": str(checkpoint_dir) if checkpoint_dir else None,
            "checkpoint_semantics_version": CHECKPOINT_SEMANTICS_VERSION,
            "checkpoint_status": checkpoint_status,
            "checkpoint_rows_resumed": checkpoint_status.get("HIT", 0),
            "checkpoint_rows_computed": len(jobs),
            "semantics": "EXECUTION_ONLY_NO_AUDIT_DEFINITION_CHANGE",
        },
    }
    _assert_outcome_blind(payload)
    payload["result_sha256"] = base._json_hash({
        k: v for k, v in payload.items()
        if k not in {"result_sha256", "execution"}
    })
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    return payload


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--dataset",
        default="research/fixtures/spot_v4_p2_v3_1_point_in_time_full_plan_dataset_v1.json",
    )
    ap.add_argument("--output", required=True)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--frame-cache-dir")
    ap.add_argument("--checkpoint-dir")
    args = ap.parse_args()
    payload = run(
        Path(args.dataset),
        Path(args.output),
        args.workers,
        Path(args.frame_cache_dir) if args.frame_cache_dir else None,
        Path(args.checkpoint_dir) if args.checkpoint_dir else None,
    )
    print(json.dumps({
        "result_sha256": payload["result_sha256"],
        "summary": payload["summary"],
        "failures": payload["fetch_failures"],
    }, indent=2))


if __name__ == "__main__":
    main()
