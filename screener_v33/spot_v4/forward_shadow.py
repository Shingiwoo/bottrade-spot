from __future__ import annotations

"""SPOT V4 forward pre-entry-frozen shadow ledger.

Research-only.  A canonical READY record is frozen before outcome evidence is
allowed to exist.  The frozen snapshot is immutable; later settlement is stored
separately.  P1 ranking is not an input to P2/P3 management.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
import hashlib
import json
import math
import os
from pathlib import Path
from typing import Any, Iterable, Mapping

from screener_v33.spot_v4.lifecycle_v2 import (
    POLICIES,
    full_tp1_or_stop_benchmark,
    normalized_net_return_pct,
    replay_as_dict as runner_replay_as_dict,
    replay_post_tp1_runner,
)
from screener_v33.spot_v4.targets_v2 import (
    build_adaptive_target_ladder_v2,
)

VERSION = "SPOT_V4_FORWARD_PRE_ENTRY_FROZEN_SHADOW_P4_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"
COHORT_PROVENANCE = "FORWARD_PRE_ENTRY_FROZEN"
EPSILON = 1e-12

FORBIDDEN_OUTCOME_FIELDS = frozenset({
    "outcome",
    "ordered_tp1_replay",
    "multi_target_depth_replay",
    "highest_tp_hit",
    "mfe",
    "mfe_pct",
    "mfe_r",
    "mae",
    "mae_pct",
    "mae_r",
    "exit_price",
    "exit_at",
    "net_pnl",
    "net_return_pct",
    "profit_factor",
    "runner_exit_price",
    "runner_exit_at",
    "settlement",
})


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
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    text = str(value).strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)


def _sha256(value: Any) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()


def _is_nonempty(value: Any) -> bool:
    return value not in (None, "", [], {}, ())


def outcome_fields_present(record: Mapping[str, Any]) -> list[str]:
    return sorted(
        field for field in FORBIDDEN_OUTCOME_FIELDS
        if field in record and _is_nonempty(record.get(field))
    )


def _canonical_ready(record: Mapping[str, Any]) -> bool:
    state = str(record.get("status") or record.get("execution_state") or "").upper()
    return bool(
        record.get("canonical_ready")
        or record.get("strategy_ready_executable_shadow")
        or state in {"READY", "READY_SIGNAL"}
    )


def _geometry(record: Mapping[str, Any]) -> tuple[float | None, float | None, float | None, list[float]]:
    plan = record.get("research_plan") if isinstance(record.get("research_plan"), Mapping) else {}
    entry = _float(record.get("entry_reference") or plan.get("entry_reference"))
    invalid = _float(record.get("invalid_below") or record.get("invalid") or plan.get("invalid_below"))
    tp1 = _float(record.get("tp1") or plan.get("tp1"))
    if tp1 is None:
        targets = record.get("targets")
        if isinstance(targets, list) and targets:
            first = targets[0]
            tp1 = _float(first.get("price")) if isinstance(first, Mapping) else _float(first)
    zone_raw = record.get("entry_zone") or plan.get("entry_zone")
    zone = [float(x) for x in zone_raw] if isinstance(zone_raw, list) and len(zone_raw) == 2 else []
    return entry, invalid, tp1, zone


def freeze_ready_snapshot(
    record: Mapping[str, Any],
    *,
    frozen_at: Any = None,
    tp1_fraction: float = 0.50,
    fee_rate: float = 0.001,
    extension_cap_pct: float = 150.0,
) -> dict[str, Any]:
    """Create an immutable forward snapshot from pre-outcome READY evidence."""

    forbidden = outcome_fields_present(record)
    if forbidden:
        return {
            "version": VERSION,
            "valid": False,
            "reason": "OUTCOME_EVIDENCE_PRESENT_AT_FREEZE",
            "forbidden_outcome_fields": forbidden,
        }
    if not _canonical_ready(record):
        return {"version": VERSION, "valid": False, "reason": "CANONICAL_READY_REQUIRED"}

    entry, invalid, tp1, zone = _geometry(record)
    if entry is None or invalid is None or tp1 is None or not (0 < invalid < entry < tp1) or len(zone) != 2:
        return {"version": VERSION, "valid": False, "reason": "CANONICAL_GEOMETRY_INCOMPLETE"}

    trigger_at = _ts(record.get("trigger_at") or record.get("ready_at") or record.get("created_at"))
    frozen_stamp = _ts(frozen_at) or datetime.now(UTC)
    if trigger_at is None:
        return {"version": VERSION, "valid": False, "reason": "TRIGGER_TIMESTAMP_REQUIRED"}
    if frozen_stamp + timedelta(seconds=1) < trigger_at:
        return {"version": VERSION, "valid": False, "reason": "FREEZE_BEFORE_TRIGGER_INVALID"}

    ladder_record = dict(record)
    ladder_record["canonical_ready"] = True
    ladder_record["status"] = "READY_SIGNAL"
    ladder_record["entry_reference"] = entry
    ladder_record["invalid_below"] = invalid
    ladder_record["tp1"] = tp1
    ladder_record["targets"] = [{"price": tp1, "source": "CANONICAL_TP1"}]
    ladder = build_adaptive_target_ladder_v2(
        ladder_record,
        extension_cap_pct=extension_cap_pct,
    )
    if not bool(ladder.get("valid")) or not bool(ladder.get("canonical_tp1_preserved")):
        return {
            "version": VERSION,
            "valid": False,
            "reason": "P2_LADDER_FREEZE_FAILED",
            "ladder_reason": ladder.get("reason"),
        }

    symbol = str(record.get("symbol") or "").upper()
    if not symbol:
        return {"version": VERSION, "valid": False, "reason": "SYMBOL_REQUIRED"}
    generation_id = str(
        record.get("rearm_generation_id")
        or record.get("generation_id")
        or record.get("signal_id")
        or f"{symbol}:{trigger_at.isoformat()}"
    )
    policy_pack = {
        "policies": list(POLICIES),
        "tp1_fraction": round(min(1.0, max(0.0, float(tp1_fraction))), 6),
        "fee_rate": round(max(0.0, float(fee_rate)), 8),
        "extension_cap_pct": round(max(0.0, float(extension_cap_pct)), 6),
        "p2_engine_version": ladder.get("version"),
        "p3_runner_version": "SPOT_V4_POST_TP1_STAGED_RUNNER_V2",
    }
    policy_hash = _sha256(policy_pack)
    identity = {
        "symbol": symbol,
        "generation_id": generation_id,
        "trigger_at": trigger_at.isoformat(),
        "entry_reference": entry,
        "invalid_below": invalid,
        "canonical_tp1": tp1,
        "policy_hash": policy_hash,
    }
    snapshot_id = "P4F-" + _sha256(identity)[:24]
    source_fingerprint_fields = {
        "symbol": symbol,
        "generation_id": generation_id,
        "trigger_at": trigger_at.isoformat(),
        "entry_reference": entry,
        "invalid_below": invalid,
        "canonical_tp1": tp1,
        "entry_zone": zone,
        "support_resistance": record.get("support_resistance"),
        "atr_15m_pct": record.get("atr_15m_pct"),
        "mode": record.get("mode") or record.get("best_mode") or record.get("normalized_mode"),
        "structure_valid": record.get("structure_valid"),
        "trigger_valid": record.get("trigger_valid"),
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "version": VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "valid": True,
        "snapshot_id": snapshot_id,
        "cohort_provenance": COHORT_PROVENANCE,
        "frozen_at": frozen_stamp.isoformat(),
        "symbol": symbol,
        "generation_id": generation_id,
        "signal_id": record.get("signal_id"),
        "trigger_at": trigger_at.isoformat(),
        "entry_reference": entry,
        "entry_zone": zone,
        "invalid_below": invalid,
        "canonical_tp1": tp1,
        "p2_target_ladder": ladder,
        "policy_pack": policy_pack,
        "policy_hash": policy_hash,
        "source_fingerprint": _sha256(source_fingerprint_fields),
        "outcome_fields_present_at_freeze": [],
        "p1_ranking_used": False,
        "ready_mutated": False,
        "canonical_tp1_mutated": False,
    }


def write_frozen_snapshot(state_dir: Path, snapshot: Mapping[str, Any]) -> tuple[Path, bool]:
    if not bool(snapshot.get("valid")):
        raise ValueError(f"cannot persist invalid snapshot: {snapshot.get('reason')}")
    root = Path(state_dir)
    frozen_dir = root / "frozen"
    frozen_dir.mkdir(parents=True, exist_ok=True)
    path = frozen_dir / f"{snapshot['snapshot_id']}.json"
    payload = _canonical_json(snapshot) + "\n"
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    except FileExistsError:
        existing = json.loads(path.read_text(encoding="utf-8"))
        if _sha256(existing) != _sha256(dict(snapshot)):
            raise RuntimeError(f"IMMUTABLE_SNAPSHOT_COLLISION:{path}")
        return path, False
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
    except Exception:
        try:
            path.unlink(missing_ok=True)
        finally:
            raise
    return path, True


def load_frozen_snapshots(state_dir: Path) -> list[dict[str, Any]]:
    root = Path(state_dir) / "frozen"
    if not root.exists():
        return []
    rows: list[dict[str, Any]] = []
    for path in sorted(root.glob("P4F-*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(payload, dict):
            rows.append(payload)
    return rows


def _bar_time(row: Mapping[str, Any]) -> datetime | None:
    return _ts(row.get("close_time") or row.get("closed_at") or row.get("open_time"))


def _sorted_bars(bars: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    rows = [dict(row) for row in bars]
    rows.sort(key=lambda row: _bar_time(row) or datetime.max.replace(tzinfo=UTC))
    return rows


def resolve_canonical_path(
    snapshot: Mapping[str, Any], bars: Iterable[Mapping[str, Any]]
) -> dict[str, Any]:
    entry = _float(snapshot.get("entry_reference"))
    stop = _float(snapshot.get("invalid_below"))
    tp1 = _float(snapshot.get("canonical_tp1"))
    zone = snapshot.get("entry_zone")
    if entry is None or stop is None or tp1 is None or not isinstance(zone, list) or len(zone) != 2:
        return {"state": "INVALID_GEOMETRY", "resolved": False}
    lower, upper = float(zone[0]), float(zone[1])
    rows = _sorted_bars(bars)
    filled = False
    fill_index: int | None = None
    fill_price: float | None = None
    for index, row in enumerate(rows):
        high = _float(row.get("high"))
        low = _float(row.get("low"))
        op = _float(row.get("open"))
        at = _bar_time(row)
        if high is None or low is None or at is None:
            continue
        if not filled:
            if low <= upper and high >= lower:
                filled = True
                fill_index = index
                if op is not None and lower <= op <= upper:
                    fill_price = op
                elif low <= entry <= high:
                    fill_price = entry
                elif op is not None and op < lower:
                    fill_price = lower
                elif op is not None and op > upper:
                    fill_price = upper
                else:
                    fill_price = entry
            # Fill-bar high/low never resolves TP1/stop.
            continue

        stop_touch = low <= stop + EPSILON
        tp1_touch = high + EPSILON >= tp1
        if stop_touch and tp1_touch:
            return {
                "state": "AMBIGUOUS_TP1_STOP_SAME_BAR",
                "resolved": False,
                "filled": True,
                "fill_bar_index": fill_index,
                "fill_price_proxy": fill_price,
                "ambiguous_at": at.isoformat(),
            }
        if stop_touch:
            return {
                "state": "STOP_FIRST",
                "resolved": True,
                "filled": True,
                "fill_bar_index": fill_index,
                "fill_price_proxy": fill_price,
                "event_at": at.isoformat(),
            }
        if tp1_touch:
            return {
                "state": "TP1_FIRST",
                "resolved": True,
                "filled": True,
                "fill_bar_index": fill_index,
                "fill_price_proxy": fill_price,
                "event_at": at.isoformat(),
            }
    return {
        "state": "WINDOW_OPEN" if filled else "NO_FILL_YET",
        "resolved": False,
        "filled": filled,
        "fill_bar_index": fill_index,
        "fill_price_proxy": fill_price,
    }


def settle_frozen_snapshot(
    snapshot: Mapping[str, Any],
    bars: Iterable[Mapping[str, Any]],
    *,
    as_of: Any,
    horizon_hours: float = 168.0,
) -> dict[str, Any]:
    """Evaluate a frozen snapshot without mutating the frozen record."""

    asof = _ts(as_of) or datetime.now(UTC)
    trigger = _ts(snapshot.get("trigger_at"))
    rows = _sorted_bars(bars)
    canonical = resolve_canonical_path(snapshot, rows)
    horizon_end = trigger + timedelta(hours=max(1.0, float(horizon_hours))) if trigger else None
    horizon_complete = bool(horizon_end and asof >= horizon_end)
    entry = _float(snapshot.get("entry_reference"))
    stop = _float(snapshot.get("invalid_below"))
    tp1 = _float(snapshot.get("canonical_tp1"))
    targets = snapshot.get("p2_target_ladder", {}).get("targets", []) if isinstance(snapshot.get("p2_target_ladder"), Mapping) else []
    pack = snapshot.get("policy_pack") if isinstance(snapshot.get("policy_pack"), Mapping) else {}
    policies = [str(item) for item in pack.get("policies", POLICIES)]
    fraction = float(pack.get("tp1_fraction", 0.50))
    fee_rate = float(pack.get("fee_rate", 0.001))

    result: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "version": VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "snapshot_id": snapshot.get("snapshot_id"),
        "cohort_provenance": COHORT_PROVENANCE,
        "evaluated_at": asof.isoformat(),
        "horizon_hours": float(horizon_hours),
        "horizon_complete": horizon_complete,
        "canonical_resolution": canonical,
        "policy_hash": snapshot.get("policy_hash"),
        "frozen_source_fingerprint": snapshot.get("source_fingerprint"),
        "policies": {},
        "finalized": False,
        "scored": False,
    }
    if not canonical.get("resolved"):
        result["state"] = canonical.get("state")
        return result
    if entry is None or stop is None or tp1 is None:
        result["state"] = "INVALID_FROZEN_GEOMETRY"
        return result

    outcome = str(canonical.get("state") or "")
    benchmark = full_tp1_or_stop_benchmark(
        entry=entry,
        stop=stop,
        tp1=tp1,
        canonical_outcome=outcome,
        fee_rate=fee_rate,
    )
    result["benchmark"] = benchmark

    if outcome == "STOP_FIRST":
        for policy in policies:
            score = normalized_net_return_pct(
                entry=entry,
                stop=stop,
                tp1=tp1,
                canonical_outcome=outcome,
                runner_exit=None,
                tp1_fraction=fraction,
                fee_rate=fee_rate,
            )
            result["policies"][policy] = {
                "state": "NOT_ACTIVATED_STOP_FIRST",
                "runner": None,
                "score": score,
                "finalized": True,
            }
        result["state"] = "FINAL_STOP_FIRST"
        result["finalized"] = True
        result["scored"] = True
        return result

    all_final = True
    for policy in policies:
        replay = replay_post_tp1_runner(
            rows,
            entry=entry,
            stop=stop,
            targets=[dict(item) for item in targets if isinstance(item, Mapping)],
            policy=policy,
        )
        replay_dict = runner_replay_as_dict(replay)
        terminal_runner = replay.state == "RUNNER_LOCK_EXIT" or (replay.state == "WINDOW_END" and horizon_complete)
        policy_score = None
        if terminal_runner and replay.runner_exit_price is not None:
            policy_score = normalized_net_return_pct(
                entry=entry,
                stop=stop,
                tp1=tp1,
                canonical_outcome=outcome,
                runner_exit=replay.runner_exit_price,
                tp1_fraction=fraction,
                fee_rate=fee_rate,
            )
        if not terminal_runner:
            all_final = False
        result["policies"][policy] = {
            "state": replay.state,
            "runner": replay_dict,
            "score": policy_score,
            "finalized": terminal_runner,
        }

    result["finalized"] = all_final
    result["scored"] = bool(
        all_final
        and benchmark.get("scored")
        and all(isinstance(item.get("score"), Mapping) and item["score"].get("scored") for item in result["policies"].values())
    )
    result["state"] = "FINALIZED" if result["finalized"] else "RUNNER_OPEN"
    return result


def write_settlement(state_dir: Path, settlement: Mapping[str, Any]) -> Path:
    root = Path(state_dir) / "settlements"
    root.mkdir(parents=True, exist_ok=True)
    snapshot_id = str(settlement.get("snapshot_id") or "")
    if not snapshot_id:
        raise ValueError("snapshot_id required")
    path = root / f"{snapshot_id}.json"
    tmp = root / f".{snapshot_id}.{os.getpid()}.tmp"
    tmp.write_text(_canonical_json(settlement) + "\n", encoding="utf-8")
    os.replace(tmp, path)
    return path


def summarize_forward_settlements(settlements: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    rows = [dict(row) for row in settlements if bool(row.get("scored")) and bool(row.get("finalized"))]
    policy_names = sorted({name for row in rows for name in (row.get("policies") or {}).keys()})
    policies: dict[str, Any] = {}
    for policy in policy_names:
        scores: list[float] = []
        benchmark_scores: list[float] = []
        wins = 0
        losses = 0
        for row in rows:
            item = row.get("policies", {}).get(policy, {})
            score = item.get("score") if isinstance(item, Mapping) else None
            benchmark = row.get("benchmark") if isinstance(row.get("benchmark"), Mapping) else None
            value = _float(score.get("net_return_pct")) if isinstance(score, Mapping) else None
            base = _float(benchmark.get("net_return_pct")) if isinstance(benchmark, Mapping) else None
            if value is None or base is None:
                continue
            scores.append(value)
            benchmark_scores.append(base)
            if value > 0:
                wins += 1
            elif value < 0:
                losses += 1
        gross_win = sum(value for value in scores if value > 0)
        gross_loss = abs(sum(value for value in scores if value < 0))
        pf = gross_win / gross_loss if gross_loss > 0 else (float("inf") if gross_win > 0 else 0.0)
        total = sum(scores)
        reference = sum(benchmark_scores)
        count = len(scores)
        win_rate = wins / count * 100.0 if count else 0.0
        promotion_pass = bool(
            count >= 50
            and win_rate + EPSILON >= 65.0
            and (pf + EPSILON >= 2.0 or math.isinf(pf))
            and total > reference + EPSILON
        )
        policies[policy] = {
            "forward_trade_count": count,
            "net_win_rate_pct": round(win_rate, 6),
            "profit_factor": "INF" if math.isinf(pf) else round(pf, 6),
            "total_net_return_pct": round(total, 6),
            "reference_total_net_return_pct": round(reference, 6),
            "delta_vs_reference_pct": round(total - reference, 6),
            "promotion_gate_pass": promotion_pass,
        }
    return {
        "version": VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "cohort_provenance": COHORT_PROVENANCE,
        "finalized_scored_snapshot_count": len(rows),
        "policies": policies,
        "production_promotion_allowed": False,
        "decision": "FORWARD_EVIDENCE_COLLECTION_CONTINUE",
    }


__all__ = [
    "COHORT_PROVENANCE",
    "FORBIDDEN_OUTCOME_FIELDS",
    "freeze_ready_snapshot",
    "outcome_fields_present",
    "write_frozen_snapshot",
    "load_frozen_snapshots",
    "resolve_canonical_path",
    "settle_frozen_snapshot",
    "write_settlement",
    "summarize_forward_settlements",
]
