#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional

SCHEMA_VERSION = "1.0.0"
MODEL = "SPOT_CONTINUATION_REARM_RESEARCH_V1"
DEFAULT_POSITIVE_CONTROLS = (
    "DODOUSDT", "ZBTUSDT", "VICUSDT", "HMSTRUSDT", "POWRUSDT", "PYRUSDT",
    "TUTUSDT", "NOMUSDT", "BICOUSDT", "SYNUSDT", "HEIUSDT", "HFTUSDT",
)
HARD_REVALIDATION_CHECKS = (
    "market_guard_pass",
    "market_data_freshness_pass",
    "price_above_invalidation",
    "price_not_chasing",
    "price_in_or_above_entry_zone",
    "closed_trigger_confirmed",
    "closed_trigger_hold",
    "strategy_trigger_contract",
    "support_maturity_gate",
    "snr_room_gate",
    "smc_direction_consistency",
    "pre_pump_risk_geometry",
    "pre_pump_retest_acceptance",
    "final_ready_invariants",
)


def as_map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def as_list(value: Any) -> list[Any]:
    return list(value) if isinstance(value, list) else []


def fnum(value: Any) -> Optional[float]:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def parse_ts(value: Any) -> Optional[datetime]:
    if not value:
        return None
    text = str(value).strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def iso(value: Optional[datetime]) -> Optional[str]:
    return value.astimezone(UTC).isoformat() if value else None


def pct(current: Optional[float], reference: Optional[float]) -> Optional[float]:
    if current is None or reference is None or reference <= 0:
        return None
    return round((current / reference - 1.0) * 100.0, 6)


def stable_hash(payload: Any, length: int = 12) -> str:
    raw = json.dumps(payload, sort_keys=True, default=str, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:length]


def symbol_from_episode(episode_id: Any) -> str:
    return str(episode_id or "").split(":", 1)[0].upper()


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not path.exists():
        return rows
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(row, dict):
                rows.append(row)
    return rows


def read_origin_snapshots(library_path: Path, symbols: set[str]) -> list[dict[str, Any]]:
    origins: list[dict[str, Any]] = []
    for row in load_jsonl(library_path):
        if str(row.get("event") or "") != "CONTINUATION_ORIGIN_SNAPSHOT":
            continue
        episode_id = str(row.get("episode_id") or "")
        symbol = symbol_from_episode(episode_id)
        if symbols and symbol not in symbols:
            continue
        origin = dict(as_map(row.get("origin_snapshot")))
        origin.update({
            "symbol": symbol,
            "component_episode_id": episode_id,
            "captured_at": row.get("captured_at"),
            "model": row.get("model"),
            "schema_version": row.get("schema_version"),
        })
        origins.append(origin)
    return origins


def _same_nonempty(a: Any, b: Any) -> bool:
    return bool(a and b and str(a) == str(b))


def _stitch_reason(previous: Mapping[str, Any], current: Mapping[str, Any], gap_hours: float) -> Optional[str]:
    if _same_nonempty(previous.get("first_armed_at"), current.get("first_armed_at")):
        return "SAME_FIRST_ARMED"
    if _same_nonempty(previous.get("first_watch_at"), current.get("first_watch_at")):
        return "SAME_FIRST_WATCH"
    if gap_hours <= 4.0 and not previous.get("first_ready_at") and not current.get("first_ready_at"):
        return "CONTIGUOUS_CHECKPOINT_WINDOW"
    return None


def stitch_macro_episodes(origins: Iterable[Mapping[str, Any]], max_gap_hours: float = 12.0) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for raw in origins:
        row = dict(raw)
        symbol = str(row.get("symbol") or "").upper()
        if symbol:
            grouped[symbol].append(row)

    macros: list[dict[str, Any]] = []
    for symbol, rows in grouped.items():
        rows.sort(key=lambda r: parse_ts(r.get("checkpoint_at")) or parse_ts(r.get("first_discovered_at")) or datetime.min.replace(tzinfo=UTC))
        groups: list[list[dict[str, Any]]] = []
        reasons: list[list[str]] = []
        for row in rows:
            if not groups:
                groups.append([row])
                reasons.append(["ANCHOR"])
                continue
            prev = groups[-1][-1]
            prev_ts = parse_ts(prev.get("checkpoint_at")) or parse_ts(prev.get("first_discovered_at"))
            cur_ts = parse_ts(row.get("checkpoint_at")) or parse_ts(row.get("first_discovered_at"))
            gap = ((cur_ts - prev_ts).total_seconds() / 3600.0) if prev_ts and cur_ts else 9999.0
            reason = _stitch_reason(prev, row, gap)
            if gap <= max_gap_hours and reason:
                groups[-1].append(row)
                reasons[-1].append(reason)
            else:
                groups.append([row])
                reasons.append(["NEW_MACRO_EPISODE"])

        for components, why in zip(groups, reasons):
            anchor = components[0]
            times = [parse_ts(c.get("checkpoint_at")) or parse_ts(c.get("first_discovered_at")) for c in components]
            times = [t for t in times if t]
            first_discovered = min((parse_ts(c.get("first_discovered_at")) for c in components if parse_ts(c.get("first_discovered_at"))), default=None)
            first_watch = min((parse_ts(c.get("first_watch_at")) for c in components if parse_ts(c.get("first_watch_at"))), default=None)
            first_armed = min((parse_ts(c.get("first_armed_at")) for c in components if parse_ts(c.get("first_armed_at"))), default=None)
            first_ready = min((parse_ts(c.get("first_ready_at")) for c in components if parse_ts(c.get("first_ready_at"))), default=None)
            macro_id = f"{symbol}:MACRO:{(times[0] if times else first_discovered or datetime.now(UTC)).strftime('%Y%m%dT%H%MZ')}"
            macros.append({
                "macro_episode_id": macro_id,
                "symbol": symbol,
                "component_episode_count": len(components),
                "component_episode_ids": [str(c.get("component_episode_id") or "") for c in components],
                "stitch_reasons": sorted(set(why)),
                "checkpoint_start": iso(min(times) if times else None),
                "checkpoint_end": iso(max(times) if times else None),
                "first_discovered_at": iso(first_discovered),
                "first_watch_at": iso(first_watch),
                "first_armed_at": iso(first_armed),
                "first_ready_at": iso(first_ready),
                "origin_price": fnum(anchor.get("price")),
                "origin_change_24h_pct": fnum(anchor.get("change_24h_pct")),
                "origin_quote_volume_usdt": fnum(anchor.get("quote_volume_usdt")),
                "anchor_observation_id": anchor.get("observation_id"),
                "components": components,
            })
    macros.sort(key=lambda m: (m["symbol"], m.get("checkpoint_start") or ""))
    return macros


def run_timestamp_from_dir(path: Path) -> Optional[datetime]:
    match = re.search(r"run_(\d{8}T\d{6}Z)", path.name)
    if not match:
        return None
    try:
        return datetime.strptime(match.group(1), "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC)
    except ValueError:
        return None


def list_run_dirs(shadow_root: Path, earliest: Optional[datetime] = None) -> list[Path]:
    out = []
    for path in shadow_root.glob("run_*"):
        if not path.is_dir():
            continue
        stamp = run_timestamp_from_dir(path)
        if earliest and stamp and stamp < earliest - timedelta(hours=2):
            continue
        out.append(path)
    out.sort(key=lambda p: run_timestamp_from_dir(p) or datetime.min.replace(tzinfo=UTC))
    return out


def iter_scan_rows(run_dir: Path) -> Iterable[dict[str, Any]]:
    preferred = [
        run_dir / "scan_incremental_v3_3.jsonl",
        run_dir / "scan_incremental.jsonl",
    ]
    seen_paths: set[Path] = set()
    for path in preferred + sorted(run_dir.glob("*.jsonl")):
        if path in seen_paths or not path.exists():
            continue
        seen_paths.add(path)
        try:
            with path.open("r", encoding="utf-8", errors="replace") as handle:
                for line in handle:
                    if not line.strip() or "USDT" not in line:
                        continue
                    try:
                        row = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if isinstance(row, dict) and row.get("symbol"):
                        yield row
        except OSError:
            continue


def flatten_zones(sr: Mapping[str, Any]) -> list[dict[str, Any]]:
    zones: list[dict[str, Any]] = []
    by_tf = as_map(sr.get("by_timeframe"))
    for frame in by_tf.values():
        if not isinstance(frame, Mapping):
            continue
        for zone in as_list(frame.get("zones")):
            if isinstance(zone, Mapping):
                zones.append(dict(zone))
    return zones


def _all_blockers(record: Mapping[str, Any]) -> list[str]:
    blockers: list[str] = []
    for key in ("blockers", "plan_blockers", "risk_flags"):
        blockers.extend(str(x) for x in as_list(record.get(key)))
    pre = as_map(record.get("pre_pump_structure"))
    blockers.extend(str(x) for x in as_list(pre.get("blockers")))
    lane_results = as_map(record.get("lane_results"))
    for lane in lane_results.values():
        if isinstance(lane, Mapping):
            blockers.extend(str(x) for x in as_list(lane.get("blockers")))
    return sorted(set(blockers))


def _feature(record: Mapping[str, Any], name: str) -> Mapping[str, Any]:
    return as_map(as_map(record.get("feature_snapshot")).get(name))


def local_reference(record: Mapping[str, Any]) -> tuple[Optional[float], Optional[str], Optional[float]]:
    pre = as_map(record.get("pre_pump_structure"))
    max_chase = fnum(pre.get("max_chase_distance_pct")) or 2.5
    candidates = [
        (fnum(pre.get("trigger_reference")), "PRE_PUMP_TRIGGER_REFERENCE"),
        (fnum(_feature(record, "initial_impulse_15m").get("trigger_reference")), "INITIAL_IMPULSE_TRIGGER_REFERENCE"),
        (fnum(_feature(record, "continuation_reclaim").get("micro_lh")), "CONTINUATION_MICRO_LH"),
    ]
    for value, label in candidates:
        if value and value > 0:
            return value, label, max_chase
    return None, None, max_chase


def snapshot_from_record(run_dir: Path, row: Mapping[str, Any], record: Mapping[str, Any], source: str) -> dict[str, Any]:
    sr = as_map(record.get("support_resistance"))
    smc = as_map(record.get("smc_confluence"))
    direction = as_map(smc.get("ready_direction_gate"))
    market_guard = as_map(record.get("market_guard"))
    freshness = as_map(record.get("market_data_freshness"))
    pre = as_map(record.get("pre_pump_structure"))
    initial = _feature(record, "initial_impulse_15m")
    continuation = _feature(record, "continuation_reclaim")
    reval = as_map(record.get("revalidation")) or as_map(row.get("revalidation"))
    checks = dict(as_map(reval.get("checks")))
    local_ref, local_ref_source, local_max = local_reference(record)
    price = fnum(record.get("price"))
    nearest_res = dict(as_map(sr.get("nearest_resistance")))
    trigger_state = {
        "pre_pump_eligible": bool(pre.get("eligible", False)),
        "initial_impulse_detected": bool(initial.get("detected", False)),
        "initial_impulse_status": initial.get("status"),
        "continuation_detected": bool(continuation.get("detected", False)),
        "smc_direction_pass": bool(direction.get("passed", False)),
    }
    fresh_structure = any((
        trigger_state["pre_pump_eligible"],
        trigger_state["initial_impulse_detected"],
        trigger_state["continuation_detected"],
        trigger_state["smc_direction_pass"],
    ))
    return {
        "run_dir": str(run_dir),
        "run_at": iso(run_timestamp_from_dir(run_dir)),
        "snapshot_as_of": record.get("snapshot_as_of") or row.get("screened_at") or row.get("finalized_at") or iso(run_timestamp_from_dir(run_dir)),
        "symbol": str(record.get("symbol") or row.get("symbol") or "").upper(),
        "source": source,
        "status": str(record.get("status") or "UNKNOWN"),
        "mode": str(record.get("best_mode") or record.get("watch_lane") or "UNKNOWN"),
        "score": fnum(record.get("score")),
        "price": price,
        "change_24h_pct": fnum(record.get("change_24h") or record.get("change_24h_pct")),
        "diagnostic_only": bool(record.get("diagnostic_only", False)),
        "production_eligible": record.get("production_eligible"),
        "blockers": _all_blockers(record),
        "room_pct": fnum(sr.get("nearest_resistance_room_pct")),
        "room_min_pct": fnum(sr.get("minimum_room_pct")) or 4.0,
        "room_pass": bool(sr.get("room_gate_pass", False)),
        "support_mature": bool(sr.get("support_maturity_gate_pass", False)),
        "nearest_resistance": nearest_res,
        "zones": flatten_zones(sr),
        "structural_invalid": fnum(sr.get("structural_invalid")),
        "smc_direction_pass": bool(direction.get("passed", False)),
        "smc_direction_conflicts": list(as_list(direction.get("conflicts"))),
        "fresh_structure_candidate": fresh_structure,
        "trigger_state": trigger_state,
        "local_reference": local_ref,
        "local_reference_source": local_ref_source,
        "local_max_chase_pct": local_max,
        "local_chase_pct": pct(price, local_ref),
        "market_guard_pass": True if not market_guard or market_guard.get("applicable") is False else bool(market_guard.get("passed", False)),
        "market_freshness_pass": True if not freshness else bool(freshness.get("passed", False)),
        "revalidation_performed": bool(reval.get("performed", bool(checks))),
        "revalidation_reason": reval.get("reason"),
        "revalidation_checks": checks,
        "ready_signal_count": reval.get("ready_signal_count"),
        "trade_plan": dict(as_map(record.get("trade_plan") or record.get("plan"))),
    }


def read_run_snapshots(shadow_root: Path, symbols: set[str], earliest: Optional[datetime]) -> list[dict[str, Any]]:
    snapshots: list[dict[str, Any]] = []
    seen: set[str] = set()
    for run_dir in list_run_dirs(shadow_root, earliest):
        for row in iter_scan_rows(run_dir):
            symbol = str(row.get("symbol") or "").upper()
            if symbols and symbol not in symbols:
                continue
            for source in ("main", "pump"):
                record = as_map(row.get(source))
                if not record:
                    continue
                snap = snapshot_from_record(run_dir, row, record, source.upper())
                key = stable_hash((snap["run_dir"], snap["symbol"], snap["source"], snap["status"], snap["mode"], snap["price"], snap["room_pct"], snap["snapshot_as_of"]), 24)
                if key not in seen:
                    seen.add(key)
                    snapshots.append(snap)
    snapshots.sort(key=lambda s: parse_ts(s.get("snapshot_as_of")) or parse_ts(s.get("run_at")) or datetime.min.replace(tzinfo=UTC))
    return snapshots


def zone_resolution(old_zone: Mapping[str, Any], later: Mapping[str, Any]) -> tuple[bool, Optional[str], Optional[dict[str, Any]]]:
    old_id = str(old_zone.get("zone_id") or "")
    old_top = fnum(old_zone.get("top")) or fnum(old_zone.get("base_price"))
    if not old_id and old_top is None:
        return False, None, None
    for zone in as_list(later.get("zones")):
        if not isinstance(zone, Mapping):
            continue
        if old_id and str(zone.get("zone_id") or "") == old_id and str(zone.get("state") or "").upper() == "BROKEN":
            return True, "BLOCKING_RESISTANCE_BROKEN", dict(zone)
        if old_id and str(zone.get("role_reversed_from") or "") == old_id and str(zone.get("direction") or "").upper() == "SUPPORT":
            return True, "BLOCKING_RESISTANCE_ROLE_REVERSED_TO_SUPPORT", dict(zone)
    current_res = as_map(later.get("nearest_resistance"))
    current_id = str(current_res.get("zone_id") or "")
    current_price = fnum(later.get("price"))
    if bool(later.get("room_pass")) and (not current_id or current_id != old_id):
        if old_top is None or (current_price is not None and current_price > old_top):
            return True, "ROOM_REVALIDATED_AGAINST_NEW_OR_NO_RESISTANCE", dict(current_res)
    return False, None, None


def audit_blocker_expiry(snapshots: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_symbol: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for snap in snapshots:
        by_symbol[snap["symbol"]].append(snap)
    events: list[dict[str, Any]] = []
    for symbol, rows in by_symbol.items():
        rows.sort(key=lambda s: parse_ts(s.get("snapshot_as_of")) or datetime.min.replace(tzinfo=UTC))
        for idx, snap in enumerate(rows):
            room = fnum(snap.get("room_pct"))
            room_min = fnum(snap.get("room_min_pct")) or 4.0
            blocked = (room is not None and room + 1e-9 < room_min and not bool(snap.get("room_pass"))) or "NEAREST_RESISTANCE_ROOM_BELOW_MIN" in snap.get("blockers", [])
            old_zone = as_map(snap.get("nearest_resistance"))
            if not blocked or not old_zone:
                continue
            expiry = None
            for later in rows[idx + 1:]:
                resolved, reason, evidence = zone_resolution(old_zone, later)
                if resolved:
                    expiry = {
                        "expired_at": later.get("snapshot_as_of"),
                        "expiry_reason": reason,
                        "expiry_price": later.get("price"),
                        "new_room_pct": later.get("room_pct"),
                        "new_room_pass": later.get("room_pass"),
                        "new_nearest_resistance": later.get("nearest_resistance"),
                        "resolution_evidence": evidence,
                        "later_snapshot": later,
                    }
                    break
            events.append({
                "symbol": symbol,
                "blocked_at": snap.get("snapshot_as_of"),
                "blocked_price": snap.get("price"),
                "blocked_room_pct": room,
                "minimum_room_pct": room_min,
                "blocking_resistance": dict(old_zone),
                "blocker_expired": expiry is not None,
                **(expiry or {}),
            })
    return events


def applicable_revalidation_failures(snapshot: Mapping[str, Any]) -> list[str]:
    checks = as_map(snapshot.get("revalidation_checks"))
    failures = []
    for key in HARD_REVALIDATION_CHECKS:
        if key in checks and checks.get(key) is False:
            failures.append(key)
    return failures


def explicit_ready_evidence(snapshot: Mapping[str, Any]) -> bool:
    checks = as_map(snapshot.get("revalidation_checks"))
    if not checks:
        return False
    required_present = [key for key in HARD_REVALIDATION_CHECKS if key in checks]
    if not required_present:
        return False
    if any(checks.get(key) is False for key in required_present):
        return False
    # Require the core's own final invariant check when exposed. If absent,
    # research remains PRE_READY rather than inventing READY.
    if "final_ready_invariants" not in checks:
        return False
    return bool(checks.get("final_ready_invariants"))


def counterfactual_state(snapshot: Mapping[str, Any], macro: Mapping[str, Any], blocker_expired: bool) -> tuple[str, list[str], dict[str, Any]]:
    pending: list[str] = []
    origin_price = fnum(macro.get("origin_price"))
    price = fnum(snapshot.get("price"))
    macro_move = pct(price, origin_price)
    local_chase = fnum(snapshot.get("local_chase_pct"))
    local_max = fnum(snapshot.get("local_max_chase_pct")) or 2.5
    local_chase_pass = local_chase is not None and local_chase <= local_max + 1e-9
    room_pass = bool(snapshot.get("room_pass"))
    support_pass = bool(snapshot.get("support_mature"))
    fresh_structure = bool(snapshot.get("fresh_structure_candidate"))
    market_safe = bool(snapshot.get("market_guard_pass")) and bool(snapshot.get("market_freshness_pass"))

    if not blocker_expired:
        pending.append("BLOCKER_NOT_PROVEN_EXPIRED")
    if not room_pass:
        pending.append("ROOM_NOT_REVALIDATED")
    if not support_pass:
        pending.append("SUPPORT_NOT_MATURE")
    if not fresh_structure:
        pending.append("FRESH_STRUCTURE_MISSING")
    if not local_chase_pass:
        pending.append("LOCAL_CHASE_NOT_PROVEN_SAFE")
    if not market_safe:
        pending.append("MARKET_SAFETY_NOT_PROVEN")

    initial_status = str(as_map(snapshot.get("trigger_state")).get("initial_impulse_status") or "")
    if initial_status == "WAIT_RETEST":
        pending.append("RETEST_ACCEPTANCE_PENDING")
    failures = applicable_revalidation_failures(snapshot)
    pending.extend(f"REVALIDATION_FAIL:{x}" for x in failures)

    if not pending and explicit_ready_evidence(snapshot):
        state = "COUNTERFACTUAL_READY_ELIGIBLE"
    elif blocker_expired and room_pass and support_pass and fresh_structure and local_chase_pass and market_safe:
        state = "COUNTERFACTUAL_PRE_READY"
        if not explicit_ready_evidence(snapshot):
            pending.append("FINAL_READY_REVALIDATION_UNPROVEN")
    elif blocker_expired:
        state = "REARM_EVIDENCE_ONLY"
    else:
        state = "TRACK_ONLY"
    context = {
        "macro_move_pct": macro_move,
        "local_chase_pct": local_chase,
        "local_chase_limit_pct": local_max,
        "local_chase_pass": local_chase_pass,
        "local_reference": snapshot.get("local_reference"),
        "local_reference_source": snapshot.get("local_reference_source"),
    }
    return state, sorted(set(pending)), context


def associate_macros(macros: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    by_symbol: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for macro in macros:
        by_symbol[macro["symbol"]].append(macro)
    for rows in by_symbol.values():
        rows.sort(key=lambda m: parse_ts(m.get("checkpoint_start")) or datetime.min.replace(tzinfo=UTC))
    return by_symbol


def macro_for_snapshot(snapshot: Mapping[str, Any], macro_rows: list[dict[str, Any]]) -> Optional[dict[str, Any]]:
    ts = parse_ts(snapshot.get("snapshot_as_of"))
    if not macro_rows:
        return None
    if ts is None:
        return macro_rows[0]
    eligible = []
    for macro in macro_rows:
        start = parse_ts(macro.get("checkpoint_start")) or parse_ts(macro.get("first_discovered_at"))
        if start and start <= ts:
            eligible.append(macro)
    return eligible[-1] if eligible else macro_rows[0]


def snapshot_outcome(candidate: Mapping[str, Any], all_rows: list[dict[str, Any]]) -> dict[str, Any]:
    ts = parse_ts(candidate.get("snapshot_as_of"))
    entry = fnum(candidate.get("price"))
    if not ts or not entry or entry <= 0:
        return {"snapshot_outcome_available": False}
    future = [r for r in all_rows if parse_ts(r.get("snapshot_as_of")) and parse_ts(r.get("snapshot_as_of")) > ts and fnum(r.get("price"))]
    if not future:
        return {"snapshot_outcome_available": False}
    prices = [(parse_ts(r.get("snapshot_as_of")), fnum(r.get("price"))) for r in future]
    prices = [(t, p) for t, p in prices if t and p]
    max_price = max(p for _, p in prices)
    min_price = min(p for _, p in prices)
    tp1 = entry * 1.04
    invalid = fnum(candidate.get("structural_invalid"))
    first_tp = next((t for t, p in prices if p >= tp1), None)
    first_stop = next((t for t, p in prices if invalid is not None and p <= invalid), None)
    if first_tp and first_stop:
        ordered = "TP1_SNAPSHOT_FIRST" if first_tp < first_stop else "STOP_SNAPSHOT_FIRST"
    elif first_tp:
        ordered = "TP1_SNAPSHOT_FIRST"
    elif first_stop:
        ordered = "STOP_SNAPSHOT_FIRST"
    else:
        ordered = "NO_SNAPSHOT_EVENT"
    return {
        "snapshot_outcome_available": True,
        "snapshot_mfe_pct": pct(max_price, entry),
        "snapshot_mae_pct": pct(min_price, entry),
        "tp1_4pct_snapshot_reached": first_tp is not None,
        "structural_stop_snapshot_touched": first_stop is not None,
        "snapshot_order": ordered,
        "ordering_quality": "PERIODIC_SCAN_SNAPSHOT_ONLY_NOT_EXCHANGE_REPLAY",
        "first_tp1_snapshot_at": iso(first_tp),
        "first_stop_snapshot_at": iso(first_stop),
    }


def build_report(target: Path, symbols: set[str], macro_gap_hours: float) -> dict[str, Any]:
    library = target / ".screener_state" / "high_mover_continuation_library_v1.jsonl"
    shadow = target / "shadow_acceptance_v3335"
    origins = read_origin_snapshots(library, symbols)
    macros = stitch_macro_episodes(origins, macro_gap_hours)
    earliest = min((parse_ts(m.get("checkpoint_start")) for m in macros if parse_ts(m.get("checkpoint_start"))), default=None)
    snapshots = read_run_snapshots(shadow, symbols, earliest)
    blocker_events = audit_blocker_expiry(snapshots)
    blocker_by_symbol: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for event in blocker_events:
        blocker_by_symbol[event["symbol"]].append(event)
    macros_by_symbol = associate_macros(macros)
    rows_by_symbol: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for snap in snapshots:
        rows_by_symbol[snap["symbol"]].append(snap)

    candidates: list[dict[str, Any]] = []
    for symbol, rows in rows_by_symbol.items():
        for snap in rows:
            macro = macro_for_snapshot(snap, macros_by_symbol.get(symbol, []))
            if not macro:
                continue
            expired_events = [e for e in blocker_by_symbol.get(symbol, []) if e.get("blocker_expired") and parse_ts(e.get("expired_at")) and parse_ts(e.get("expired_at")) <= (parse_ts(snap.get("snapshot_as_of")) or datetime.min.replace(tzinfo=UTC))]
            blocker_expired = bool(expired_events)
            state, pending, chase = counterfactual_state(snap, macro, blocker_expired)
            if state == "TRACK_ONLY":
                continue
            outcome = snapshot_outcome(snap, rows)
            candidates.append({
                "symbol": symbol,
                "macro_episode_id": macro["macro_episode_id"],
                "snapshot_at": snap.get("snapshot_as_of"),
                "price": snap.get("price"),
                "status": snap.get("status"),
                "mode": snap.get("mode"),
                "counterfactual_state": state,
                "pending_gates": pending,
                "room_pct": snap.get("room_pct"),
                "room_pass": snap.get("room_pass"),
                "support_mature": snap.get("support_mature"),
                "fresh_structure_candidate": snap.get("fresh_structure_candidate"),
                "smc_direction_pass": snap.get("smc_direction_pass"),
                "diagnostic_only": snap.get("diagnostic_only"),
                "production_eligible": snap.get("production_eligible"),
                "blockers": snap.get("blockers"),
                "blocker_expiry_count_before_snapshot": len(expired_events),
                **chase,
                **outcome,
            })

    state_counts = Counter(c["counterfactual_state"] for c in candidates)
    macro_component_counts = {m["macro_episode_id"]: m["component_episode_count"] for m in macros}
    symbol_summary: dict[str, Any] = {}
    for symbol in sorted(symbols):
        smacros = [m for m in macros if m["symbol"] == symbol]
        sevents = blocker_by_symbol.get(symbol, [])
        scands = [c for c in candidates if c["symbol"] == symbol]
        best = None
        rank = {"TRACK_ONLY": 0, "REARM_EVIDENCE_ONLY": 1, "COUNTERFACTUAL_PRE_READY": 2, "COUNTERFACTUAL_READY_ELIGIBLE": 3}
        for c in scands:
            if best is None or (rank.get(c["counterfactual_state"], 0), c.get("snapshot_mfe_pct") or -999) > (rank.get(best["counterfactual_state"], 0), best.get("snapshot_mfe_pct") or -999):
                best = c
        symbol_summary[symbol] = {
            "origin_snapshot_count": sum(m["component_episode_count"] for m in smacros),
            "macro_episode_count": len(smacros),
            "macro_component_counts": [m["component_episode_count"] for m in smacros],
            "room_block_event_count": len(sevents),
            "expired_room_blocker_count": sum(1 for e in sevents if e.get("blocker_expired")),
            "rearm_candidate_count": len(scands),
            "best_counterfactual": best,
        }

    tut = symbol_summary.get("TUTUSDT")
    report = {
        "schema_version": SCHEMA_VERSION,
        "model": MODEL,
        "read_only": True,
        "target": str(target),
        "generated_at": datetime.now(UTC).isoformat(),
        "symbols": sorted(symbols),
        "inputs": {
            "continuation_library": str(library),
            "shadow_root": str(shadow),
            "origin_snapshot_count": len(origins),
            "run_snapshot_count": len(snapshots),
        },
        "macro_episode": {
            "count": len(macros),
            "component_episode_counts": macro_component_counts,
            "episodes": macros,
        },
        "blocker_expiry": {
            "room_block_event_count": len(blocker_events),
            "expired_count": sum(1 for e in blocker_events if e.get("blocker_expired")),
            "events": blocker_events,
        },
        "counterfactual": {
            "state_counts": dict(state_counts),
            "candidate_count": len(candidates),
            "candidates": candidates,
            "ready_creation_changed": False,
            "executor_changed": False,
            "warning": "COUNTERFACTUAL labels are research-only. Snapshot outcomes are not exact trade replay.",
        },
        "symbol_summary": symbol_summary,
        "tut_positive_control": tut,
        "safety": {
            "core_strategy_changed": False,
            "core_thresholds_changed": False,
            "ready_creation_changed": False,
            "executor_changed": False,
            "telegram_state_touched": False,
            "lifecycle_state_touched": False,
        },
    }
    return report


def print_compact(report: Mapping[str, Any]) -> None:
    inputs = as_map(report.get("inputs"))
    macro = as_map(report.get("macro_episode"))
    expiry = as_map(report.get("blocker_expiry"))
    cf = as_map(report.get("counterfactual"))
    print("SPOT_CONTINUATION_REARM_RESEARCH_V1")
    print(f"READ_ONLY={str(bool(report.get('read_only'))).upper()}")
    print(f"ORIGIN_SNAPSHOT_COUNT={inputs.get('origin_snapshot_count', 0)}")
    print(f"RUN_SNAPSHOT_COUNT={inputs.get('run_snapshot_count', 0)}")
    print(f"MACRO_EPISODE_COUNT={macro.get('count', 0)}")
    print(f"ROOM_BLOCK_EVENT_COUNT={expiry.get('room_block_event_count', 0)}")
    print(f"ROOM_BLOCKER_EXPIRED_COUNT={expiry.get('expired_count', 0)}")
    states = as_map(cf.get("state_counts"))
    for key in ("REARM_EVIDENCE_ONLY", "COUNTERFACTUAL_PRE_READY", "COUNTERFACTUAL_READY_ELIGIBLE"):
        print(f"{key}={states.get(key, 0)}")
    tut = as_map(report.get("tut_positive_control"))
    if tut:
        print("TUT_POSITIVE_CONTROL=FOUND")
        print(f"TUT_ORIGIN_SNAPSHOTS={tut.get('origin_snapshot_count', 0)}")
        print(f"TUT_MACRO_EPISODES={tut.get('macro_episode_count', 0)}")
        print(f"TUT_EXPIRED_ROOM_BLOCKERS={tut.get('expired_room_blocker_count', 0)}")
        best = as_map(tut.get("best_counterfactual"))
        if best:
            print(f"TUT_BEST_COUNTERFACTUAL={best.get('counterfactual_state')}")
            print(f"TUT_BEST_AT={best.get('snapshot_at')}")
            print(f"TUT_BEST_PRICE={best.get('price')}")
            print(f"TUT_MACRO_MOVE_PCT={best.get('macro_move_pct')}")
            print(f"TUT_LOCAL_CHASE_PCT={best.get('local_chase_pct')}")
            print(f"TUT_ROOM_PCT={best.get('room_pct')}")
            print(f"TUT_SNAPSHOT_MFE_PCT={best.get('snapshot_mfe_pct')}")
            print("TUT_PENDING_GATES=" + ",".join(best.get("pending_gates") or []))
    print("READY_CREATION_CHANGED=NO")
    print("EXECUTOR_CHANGED=NO")


def parse_symbols(raw: str) -> set[str]:
    if not raw.strip():
        return set(DEFAULT_POSITIVE_CONTROLS)
    return {item.strip().upper() for item in raw.split(",") if item.strip()}


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only macro episode / blocker expiry / continuation re-arm research audit")
    parser.add_argument("--target", default="/home/coin_screener_v3_3_35_package")
    parser.add_argument("--symbols", default=",".join(DEFAULT_POSITIVE_CONTROLS))
    parser.add_argument("--macro-gap-hours", type=float, default=12.0)
    parser.add_argument("--json-out")
    parser.add_argument("--full-json", action="store_true")
    args = parser.parse_args()

    target = Path(args.target).resolve()
    if not target.is_dir():
        print(json.dumps({"error": "TARGET_NOT_FOUND", "target": str(target)}, indent=2))
        return 2
    symbols = parse_symbols(args.symbols)
    report = build_report(target, symbols, max(1.0, args.macro_gap_hours))
    if args.json_out:
        out = Path(args.json_out).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"FULL_REPORT={out}")
    if args.full_json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print_compact(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
