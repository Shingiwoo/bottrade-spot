#!/usr/bin/env python3
from __future__ import annotations

"""Episode-aware forensic for SPOT V4 early-watch -> READY latency.

Read-only.  This tool fixes the invalid symbol-only join used by the first ad-hoc
forensic.  Tracker observations are partitioned into canonical episode windows;
Telegram delivery is joined by its material.episode_id; internal stage changes
are joined only when their trigger/observation timestamp falls inside one such
window.  Negative causal durations are rejected instead of being summarized.

No threshold, READY state, paper position, Telegram message, or forward tracker
is mutated.
"""

import argparse
from collections import Counter, defaultdict
from datetime import UTC, datetime
import json
import math
from pathlib import Path
import statistics
import sys
from typing import Any, Iterable, Mapping, Optional

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screener_v33.high_mover_continuation import tracker_rows  # noqa: E402

MODEL = "SPOT_V4_ENTRY_LATENCY_EPISODE_FORENSIC_V1"
SCHEMA_VERSION = "1.0.0"
READ_ONLY = True
EXECUTION_EFFECT = "NONE"
PRODUCTION_GATE_CHANGE = "NO"


def ts(value: Any) -> Optional[datetime]:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    try:
        stamp = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    return stamp.astimezone(UTC) if stamp.tzinfo else stamp.replace(tzinfo=UTC)


def fnum(value: Any) -> Optional[float]:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def iso(value: Optional[datetime]) -> Optional[str]:
    return value.isoformat() if value else None


def pct(start: Any, end: Any) -> Optional[float]:
    a, b = fnum(start), fnum(end)
    if a is None or b is None or a <= 0:
        return None
    return (b / a - 1.0) * 100.0


def median_or_none(values: Iterable[Optional[float]]) -> Optional[float]:
    clean = [float(value) for value in values if value is not None and math.isfinite(float(value))]
    return round(statistics.median(clean), 6) if clean else None


def load_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    try:
        with path.open("r", encoding="utf-8", errors="replace") as handle:
            for raw in handle:
                try:
                    item = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                if isinstance(item, Mapping):
                    rows.append(dict(item))
    except OSError:
        pass
    return rows


def episode_id(symbol: str, start: datetime) -> str:
    return f"{symbol.upper()}:{start.strftime('%Y%m%dT%H%MZ')}"


def build_episode_index(rows: Iterable[Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for raw in rows:
        if not isinstance(raw, Mapping):
            continue
        row = dict(raw)
        symbol = str(row.get("symbol") or "").upper()
        start = ts(row.get("first_discovered_at") or row.get("checkpoint_at"))
        if not symbol or start is None:
            continue
        grouped[episode_id(symbol, start)].append(row)

    episodes: dict[str, dict[str, Any]] = {}
    by_symbol: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for eid, items in grouped.items():
        symbol = str(items[0].get("symbol") or "").upper()
        starts = [ts(item.get("first_discovered_at") or item.get("checkpoint_at")) for item in items]
        starts = [stamp for stamp in starts if stamp is not None]
        if not starts:
            continue
        start = min(starts)
        items.sort(key=lambda item: str(item.get("checkpoint_at") or ""))
        checkpoint = items[0]
        price = fnum(checkpoint.get("checkpoint_price"))
        if price is None:
            for item in items:
                price = fnum(item.get("checkpoint_price"))
                if price is not None:
                    checkpoint = item
                    break
        newest = max(items, key=lambda item: str(item.get("last_observed_at") or item.get("checkpoint_at") or ""))
        max_moves = [fnum(item.get("max_forward_return_pct")) for item in items]
        max_moves = [value for value in max_moves if value is not None]
        episode = {
            "episode_id": eid,
            "symbol": symbol,
            "start_at": start,
            "end_at": None,
            "checkpoint_at": ts(checkpoint.get("checkpoint_at")),
            "checkpoint_price": price,
            "checkpoint_change_24h_pct": fnum(checkpoint.get("checkpoint_change_24h_pct")),
            "last_observed_at": ts(newest.get("last_observed_at") or newest.get("checkpoint_at")),
            "last_price": fnum(newest.get("last_price")),
            "last_forward_return_pct": fnum(newest.get("last_forward_return_pct")),
            "max_forward_return_pct": max(max_moves) if max_moves else None,
            "tracker_row_count": len(items),
        }
        episodes[eid] = episode
        by_symbol[symbol].append(episode)

    for symbol, items in by_symbol.items():
        items.sort(key=lambda item: item["start_at"])
        for index, item in enumerate(items):
            item["end_at"] = items[index + 1]["start_at"] if index + 1 < len(items) else None

    return episodes


def episodes_by_symbol(episodes: Mapping[str, Mapping[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    result: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for raw in episodes.values():
        item = dict(raw)
        result[str(item.get("symbol") or "").upper()].append(item)
    for items in result.values():
        items.sort(key=lambda item: item["start_at"])
    return result


def map_stage_event(
    event: Mapping[str, Any],
    by_symbol: Mapping[str, list[dict[str, Any]]],
) -> tuple[Optional[dict[str, Any]], Optional[str]]:
    symbol = str(event.get("symbol") or "").upper()
    candidates = by_symbol.get(symbol) or []
    anchors = [
        ("trigger_at", ts(event.get("trigger_at"))),
        ("observed_at", ts(event.get("observed_at"))),
    ]
    for mode, anchor in anchors:
        if anchor is None:
            continue
        for episode in reversed(candidates):
            start = episode["start_at"]
            end = episode.get("end_at")
            if anchor >= start and (end is None or anchor < end):
                return episode, mode
    return None, None


def delivery_rows(state: Mapping[str, Any]) -> list[dict[str, Any]]:
    raw = state.get("delivered")
    if not isinstance(raw, Mapping):
        return []
    return [dict(item) for item in raw.values() if isinstance(item, Mapping)]


def _first_delivery_by_episode(rows: Iterable[Mapping[str, Any]], family: str) -> dict[str, dict[str, Any]]:
    selected: dict[str, dict[str, Any]] = {}
    for raw in rows:
        if str(raw.get("family") or "") != family:
            continue
        material = raw.get("material") if isinstance(raw.get("material"), Mapping) else {}
        eid = str(material.get("episode_id") or "")
        at = ts(raw.get("delivered_at"))
        if not eid or at is None:
            continue
        prior = selected.get(eid)
        if prior is None or at < ts(prior.get("delivered_at")):
            selected[eid] = dict(raw)
    return selected


def build_report(
    *,
    tracker: Iterable[Mapping[str, Any]],
    stage_events: Iterable[Mapping[str, Any]],
    delivery_state: Mapping[str, Any],
) -> dict[str, Any]:
    episodes = build_episode_index(tracker)
    by_symbol = episodes_by_symbol(episodes)
    deliveries = delivery_rows(delivery_state)
    early_delivery = _first_delivery_by_episode(deliveries, "HM_EARLY_WATCH")
    ready_delivery = _first_delivery_by_episode(deliveries, "HM_SMC_CONFIRMED")

    internal_ready: dict[str, dict[str, Any]] = {}
    stale_events: list[dict[str, Any]] = []
    latest_stage: dict[str, dict[str, Any]] = {}
    unmatched_stage = 0
    stage_match_modes: Counter[str] = Counter()

    ordered_events = sorted(
        (dict(row) for row in stage_events if isinstance(row, Mapping)),
        key=lambda row: str(row.get("observed_at") or ""),
    )
    for event in ordered_events:
        if event.get("event") not in (None, "V4_STAGE_CHANGE"):
            continue
        episode, mode = map_stage_event(event, by_symbol)
        if episode is None:
            unmatched_stage += 1
            continue
        eid = str(episode["episode_id"])
        stage_match_modes[str(mode)] += 1
        latest_stage[eid] = event
        state = str(event.get("state") or "")
        if state == "V4_SHADOW_READY" and eid not in internal_ready:
            internal_ready[eid] = event
        if state == "V4_READY_STALE_NOT_FROZEN":
            trigger = ts(event.get("trigger_at"))
            observed = ts(event.get("observed_at"))
            age = None
            if trigger is not None and observed is not None and observed >= trigger:
                age = (observed - trigger).total_seconds() / 60.0
            stale_events.append({
                "episode_id": eid,
                "symbol": episode["symbol"],
                "trigger_at": iso(trigger),
                "observed_at": iso(observed),
                "acceptance_age_minutes": round(age, 6) if age is not None else None,
                "generation_id": event.get("generation_id"),
            })

    valid_pairs: list[dict[str, Any]] = []
    causal_rejects = 0
    for eid, event in internal_ready.items():
        episode = episodes.get(eid)
        if episode is None:
            continue
        ready_at = ts(event.get("trigger_at") or event.get("observed_at"))
        start_at = episode["start_at"]
        if ready_at is None or ready_at < start_at:
            causal_rejects += 1
            continue
        latency = (ready_at - start_at).total_seconds() / 60.0
        entry = fnum(event.get("entry_reference"))
        move = pct(episode.get("checkpoint_price"), entry)
        valid_pairs.append({
            "episode_id": eid,
            "symbol": episode["symbol"],
            "detected_at": iso(start_at),
            "checkpoint_price": episode.get("checkpoint_price"),
            "ready_at": iso(ready_at),
            "ready_entry": entry,
            "latency_minutes": round(latency, 6),
            "move_before_ready_pct": round(move, 6) if move is not None else None,
            "ready_topic_delivered": eid in ready_delivery,
            "max_forward_return_pct": episode.get("max_forward_return_pct"),
        })

    early_ids = {eid for eid in early_delivery if eid in episodes}
    ready_topic_ids = {eid for eid in ready_delivery if eid in episodes}
    internal_ready_ids = set(internal_ready)
    internal_not_delivered = sorted(internal_ready_ids - ready_topic_ids)
    early_without_internal = sorted(early_ids - internal_ready_ids)

    blocker_counts: Counter[str] = Counter()
    missed_rows: list[dict[str, Any]] = []
    for eid in early_without_internal:
        episode = episodes[eid]
        stage = latest_stage.get(eid) or {}
        blockers = stage.get("blockers") if isinstance(stage.get("blockers"), list) else []
        blocker = str(blockers[0]) if blockers else "NO_BLOCKER_RECORDED"
        blocker_counts[blocker] += 1
        missed_rows.append({
            "episode_id": eid,
            "symbol": episode["symbol"],
            "detected_at": iso(episode["start_at"]),
            "checkpoint_price": episode.get("checkpoint_price"),
            "max_forward_return_pct": episode.get("max_forward_return_pct"),
            "latest_state": stage.get("state"),
            "primary_blocker": blocker,
        })
    missed_rows.sort(
        key=lambda row: fnum(row.get("max_forward_return_pct")) if fnum(row.get("max_forward_return_pct")) is not None else -999.0,
        reverse=True,
    )

    moves = [row.get("move_before_ready_pct") for row in valid_pairs]
    latencies = [row.get("latency_minutes") for row in valid_pairs]
    stale_ages = [row.get("acceptance_age_minutes") for row in stale_events]

    unmatched_delivery = sum(
        1
        for row in deliveries
        if str(row.get("family") or "") in {"HM_EARLY_WATCH", "HM_SMC_CONFIRMED"}
        and str((row.get("material") or {}).get("episode_id") or "") not in episodes
    )

    pending = delivery_state.get("pending_stage_events_v1")
    pending = pending if isinstance(pending, Mapping) else {}
    pending_ready = sum(
        1
        for item in pending.values()
        if isinstance(item, Mapping)
        and isinstance(item.get("event"), Mapping)
        and str(item["event"].get("state") or "") == "V4_SHADOW_READY"
    )

    summary = {
        "episode_count": len(episodes),
        "early_topic_episode_count": len(early_ids),
        "ready_topic_episode_count": len(ready_topic_ids),
        "internal_ready_episode_count": len(internal_ready_ids),
        "internal_ready_not_delivered_episode_count": len(internal_not_delivered),
        "early_without_internal_ready_episode_count": len(early_without_internal),
        "valid_detection_ready_pair_count": len(valid_pairs),
        "causal_negative_duration_reject_count": causal_rejects,
        "median_detection_to_ready_minutes": median_or_none(latencies),
        "median_move_before_ready_pct": median_or_none(moves),
        "ready_after_move_ge_4pct_count": sum(1 for value in moves if value is not None and value >= 4.0),
        "ready_after_move_ge_8pct_count": sum(1 for value in moves if value is not None and value >= 8.0),
        "ready_after_move_ge_12pct_count": sum(1 for value in moves if value is not None and value >= 12.0),
        "stale_qualified_event_count": len(stale_events),
        "stale_qualified_episode_count": len({row["episode_id"] for row in stale_events}),
        "median_stale_acceptance_age_minutes": median_or_none(stale_ages),
        "unmatched_stage_event_count": unmatched_stage,
        "unmatched_topic_delivery_count": unmatched_delivery,
        "pending_delivery_queue_count": len(pending),
        "pending_ready_delivery_count": pending_ready,
    }
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "read_only": READ_ONLY,
        "execution_effect": EXECUTION_EFFECT,
        "production_gate_change": PRODUCTION_GATE_CHANGE,
        "generated_at": datetime.now(UTC).isoformat(),
        "methodology": {
            "join_key": "EPISODE_ID_OR_CAUSAL_EPISODE_WINDOW_NOT_SYMBOL_ONLY",
            "telegram_join": "MATERIAL_EPISODE_ID",
            "stage_join": "TRIGGER_AT_THEN_OBSERVED_AT_WITHIN_EPISODE_WINDOW",
            "negative_duration_policy": "REJECT_NOT_SUMMARIZE",
            "threshold_change": False,
            "freshness_threshold_change": False,
        },
        "summary": summary,
        "stage_match_modes": dict(stage_match_modes),
        "blocker_counts_early_without_internal_ready": dict(blocker_counts.most_common()),
        "internal_ready_not_delivered_episode_ids": internal_not_delivered,
        "valid_detection_ready_pairs": sorted(valid_pairs, key=lambda row: row["ready_at"] or "", reverse=True),
        "stale_qualified_events": stale_events,
        "largest_early_misses": missed_rows[:50],
    }


def print_report(report: Mapping[str, Any], limit: int) -> None:
    summary = report["summary"]
    print(MODEL)
    print("READ_ONLY=TRUE")
    print("EXECUTION_EFFECT=NONE")
    print("JOIN_KEY=EPISODE_AWARE_NOT_SYMBOL_ONLY")
    for key, value in summary.items():
        print(f"{key.upper()}={value}")
    print("BLOCKER_COUNTS=" + json.dumps(report["blocker_counts_early_without_internal_ready"], sort_keys=True))
    print("STAGE_MATCH_MODES=" + json.dumps(report["stage_match_modes"], sort_keys=True))
    print()
    print("=== INTERNAL READY NOT DELIVERED ===")
    for eid in report["internal_ready_not_delivered_episode_ids"][: max(0, limit)]:
        print(eid)
    print()
    print("=== VALID DETECTION -> READY PAIRS ===")
    for row in report["valid_detection_ready_pairs"][: max(0, limit)]:
        print(json.dumps(row, sort_keys=True, ensure_ascii=False))
    print()
    print("=== STALE QUALIFIED ===")
    for row in report["stale_qualified_events"][: max(0, limit)]:
        print(json.dumps(row, sort_keys=True, ensure_ascii=False))
    print()
    print("=== LARGEST EARLY MISSES ===")
    for row in report["largest_early_misses"][: max(0, limit)]:
        print(json.dumps(row, sort_keys=True, ensure_ascii=False))


def main() -> int:
    parser = argparse.ArgumentParser(description="Episode-aware SPOT V4 entry-latency forensic")
    parser.add_argument("--runtime-root", type=Path, default=Path("/home/coin_screener_v4_0_0_rc1_1"))
    parser.add_argument("--json-out", type=Path, default=None)
    parser.add_argument("--limit", type=int, default=30)
    args = parser.parse_args()

    runtime = args.runtime_root.resolve()
    tracker_path = runtime / "state" / "forward_high_mover_v4.json"
    events_path = runtime / "paper" / "events.jsonl"
    delivery_path = runtime / "paper" / "telegram_delivery_v4.json"
    if not tracker_path.is_file():
        raise RuntimeError(f"TRACKER_REQUIRED:{tracker_path}")
    tracker = tracker_rows(tracker_path)
    events = load_jsonl(events_path)
    delivery = load_json(delivery_path, {})
    if not isinstance(delivery, Mapping):
        delivery = {}

    report = build_report(
        tracker=tracker,
        stage_events=events,
        delivery_state=delivery,
    )
    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(
            json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False, default=str) + "\n",
            encoding="utf-8",
        )
        print(f"FULL_REPORT={args.json_out}")
    print_report(report, max(0, args.limit))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
