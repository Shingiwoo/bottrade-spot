#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import tempfile

from screener_v33.spot_v4.unified_opportunity_v1 import (
    DEFAULT_REENTRY_RESET_HOURS,
    MODEL,
    SCHEMA_VERSION,
    build_registry,
    classify_changes,
)

DEFAULT_PURE = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_bs_pure_discovery_refresh_v1/latest.json"
)
DEFAULT_FRESH = Path("/home/market-intelligence-research/fresh_rotation_top10_latest.json")
DEFAULT_FAST_STRENGTH = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_fast_strength_ingress_v1/latest.json")
DEFAULT_STATE_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_unified_opportunity_v1")


def _read_last_jsonl(path: Path) -> dict:
    """Read the newest valid JSONL row with bounded tail I/O.

    The scheduler ledger is append-only and may be observed while its newest
    line is still being written.  A partial tail line is therefore skipped in
    favor of the newest complete/valid JSON object.
    """
    with path.open("rb") as handle:
        handle.seek(0, os.SEEK_END)
        position = handle.tell()
        if position <= 0:
            raise ValueError("PURE_BS_LEDGER_EMPTY")
        buffer = b""
        while True:
            step = min(65536, position)
            position -= step
            handle.seek(position)
            buffer = handle.read(step) + buffer
            lines = buffer.splitlines()
            # If we have not reached BOF, the first line may itself be a
            # fragment from the middle of a prior record.
            candidates = lines if position == 0 else lines[1:]
            for raw in reversed(candidates):
                if not raw.strip():
                    continue
                try:
                    value = json.loads(raw.decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError):
                    continue
                if isinstance(value, dict):
                    return value
            if position == 0:
                break
    raise ValueError("PURE_BS_LEDGER_NO_VALID_JSON")


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _atomic_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as tmp:
        json.dump(payload, tmp, indent=2, sort_keys=True)
        tmp.write("\n")
        temp = Path(tmp.name)
    os.replace(temp, path)
    path.chmod(0o644)


def _append_events(path: Path, events: list[dict]) -> None:
    if not events:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        for event in events:
            handle.write(json.dumps(event, sort_keys=True, separators=(",", ":")) + "\n")
    path.chmod(0o644)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pure-bs-ledger", type=Path, default=DEFAULT_PURE)
    parser.add_argument("--fresh-rotation-snapshot", type=Path, default=DEFAULT_FRESH)
    parser.add_argument("--fast-strength-snapshot", type=Path, default=DEFAULT_FAST_STRENGTH)
    parser.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    parser.add_argument("--pure-max-age-minutes", type=float, default=20.0)
    parser.add_argument("--fresh-max-age-minutes", type=float, default=30.0)
    parser.add_argument("--fast-strength-max-age-minutes", type=float, default=10.0)
    parser.add_argument("--reentry-reset-hours", type=float, default=DEFAULT_REENTRY_RESET_HOURS)
    args = parser.parse_args()

    latest_path = args.state_root / "latest.json"
    events_path = args.state_root / "events.jsonl"
    rank_changes_path = args.state_root / "rank_changes.jsonl"
    summary_path = args.state_root / "latest_summary.json"

    prior = _read_json(latest_path) if latest_path.exists() else None
    if args.pure_bs_ledger.suffix.lower() == ".jsonl":
        pure = _read_last_jsonl(args.pure_bs_ledger)
    else:
        pure = _read_json(args.pure_bs_ledger)
    fresh = _read_json(args.fresh_rotation_snapshot)
    try:
        current = build_registry(
            pure_snapshot=pure,
            fresh_snapshot=fresh,
            fast_strength_snapshot=_read_json(args.fast_strength_snapshot) if args.fast_strength_snapshot.is_file() else None,
            prior_state=prior,
            pure_max_age_minutes=args.pure_max_age_minutes,
            fresh_max_age_minutes=args.fresh_max_age_minutes,
            fast_strength_max_age_minutes=args.fast_strength_max_age_minutes,
            reentry_reset_hours=args.reentry_reset_hours,
        )
    except ValueError as exc:
        fail_summary = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "status": "FAIL_CLOSED",
            "reason": str(exc),
            "execution_effect": "NONE",
            "state_write": False,
            "previous_latest_preserved": latest_path.exists(),
            "valid_empty_union": False,
            "empty_cycle": False,
            "downstream_policy": "SKIP",
            "strategy_mutation": False,
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "live_order_change": False,
        }
        _atomic_json(summary_path, fail_summary)
        print(json.dumps(fail_summary, sort_keys=True))
        return 2

    events = classify_changes(prior, current)
    rank_changes = [
        row
        for row in current.get("rank_change_telemetry") or []
        if isinstance(row, dict)
    ]

    _atomic_json(latest_path, current)
    _append_events(events_path, events)
    _append_events(rank_changes_path, rank_changes)
    valid_empty = bool(
        (current.get("empty_union_policy") or {}).get("valid_empty_union")
    )
    _atomic_json(
        summary_path,
        {
            "model": current["model"],
            "schema_version": current["schema_version"],
            "status": "PASS_EMPTY" if valid_empty else "PASS",
            "execution_effect": "NONE",
            "evaluated_at": current["evaluated_at"],
            "counts": current["counts"],
            "events_emitted": len(events),
            "rank_change_events_emitted": len(rank_changes),
            "rank_changes_path": str(rank_changes_path),
            "valid_empty_union": valid_empty,
            "empty_union_policy": current["empty_union_policy"],
            "source_combination_policy": current["source_combination_policy"],
            "source_freshness": current["source_freshness"],
            "identity_policy": current["identity_policy"],
            "lineage_record_count": current["counts"].get("lineage_records", 0),
            "reappeared_preserved": current["counts"].get("reappeared_preserved", 0),
            "new_episode_count": current["counts"].get("new_episode_count", 0),
            "strategy_mutation": False,
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "live_order_change": False,
        },
    )
    print(json.dumps(_read_json(summary_path), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
