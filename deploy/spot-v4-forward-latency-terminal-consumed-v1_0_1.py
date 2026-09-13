#!/usr/bin/env python3
from __future__ import annotations

"""Idempotent terminal-consumption reconciliation for Spot V4 Fast-Path.

V1.0.1 preserves the V1 terminal/retry policy and adds one compatibility
repair: the existing V1.2 Fast-Path runner rewrites state.json with its older
schema and therefore drops the V1.3 ``terminal_consumed`` key. The append-only
terminal journal is already durable and outcome-free, so this reconciler
validates journal rows and rehydrates canonical terminal state after each runner
cycle before evaluating new attempts.

This sidecar does not decide trading eligibility and has no READY/order
authority.
"""

import argparse
from datetime import UTC, datetime
import fcntl
import json
import os
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_FORWARD_LATENCY_TERMINAL_CONSUMED_V1"
SCHEMA_VERSION = "1.0.1"
EXECUTION_EFFECT = "NONE"
ROOT_DEFAULT = Path("/home/coin_screener_v4_0_0_rc1_1")

TERMINAL_EARLY_STATUSES = frozenset({"BOOTSTRAP_SUPPRESSED", "STALE_SUPPRESSED"})
RETRYABLE_EARLY_STATUSES = frozenset({"REGISTRATION_ERROR"})


def _iso(value: datetime | None = None) -> str:
    dt = value or datetime.now(UTC)
    return dt.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _load_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def _atomic_json(path: Path, value: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    os.replace(tmp, path)


def _valid_terminal_row(row: Any) -> bool:
    if not isinstance(row, Mapping):
        return False
    if not row.get("detection_id"):
        return False
    if str(row.get("early_index_status") or "").upper() not in TERMINAL_EARLY_STATUSES:
        return False
    if row.get("retryable") is not False:
        return False
    if row.get("historical_backfill") is not False:
        return False
    if row.get("selection_uses_outcome") is not False:
        return False
    if row.get("execution_effect") not in (None, "NONE"):
        return False
    return True


def _terminal_journal_rows(path: Path) -> dict[str, dict[str, Any]]:
    rows: dict[str, dict[str, Any]] = {}
    try:
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not _valid_terminal_row(row):
                    continue
                detection_id = str(row["detection_id"])
                rows.setdefault(detection_id, dict(row))
    except OSError:
        pass
    return rows


def _journaled_detection_ids(path: Path) -> set[str]:
    return set(_terminal_journal_rows(path))


def _processed_from_terminal(decision: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "symbol": str(decision.get("symbol") or "").upper(),
        "first_discovered_at": decision.get("first_discovered_at"),
        "source_observed_at": decision.get("last_attempt_source_observed_at"),
        "processed_at": decision.get("consumed_at"),
        "canonical_registration": False,
        "terminal_consumed": True,
        "terminal_reason": decision.get("terminal_reason"),
        "p2_route_present": False,
        "p2_promotable": None,
        "p2_primary_cell": None,
        "p3_state": None,
    }


def _append_journal(path: Path, rows: list[Mapping[str, Any]]) -> int:
    if not rows:
        return 0
    path.parent.mkdir(parents=True, exist_ok=True)
    written = 0
    with path.open("a", encoding="utf-8") as handle:
        for row in rows:
            handle.write(
                json.dumps(dict(row), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
                + "\n"
            )
            written += 1
        handle.flush()
        os.fsync(handle.fileno())
    return written


def reconcile_terminal_consumption(
    *,
    state_root: Path,
    early_index_path: Path,
    registration_dir: Path,
    observed_at: datetime | None = None,
) -> dict[str, Any]:
    now = observed_at or datetime.now(UTC)
    state_root.mkdir(parents=True, exist_ok=True)
    state_path = state_root / "state.json"
    journal_path = state_root / "terminal_consumed.jsonl"
    latest_path = state_root / "terminal_consumed_latest.json"

    with (state_root / "fastpath.lock").open("a+") as lock_handle:
        fcntl.flock(lock_handle.fileno(), fcntl.LOCK_EX)

        state = _load_json(state_path, {})
        if not isinstance(state, dict):
            state = {}
        early_index = _load_json(early_index_path, {})
        if not isinstance(early_index, dict):
            early_index = {}

        attempts = dict(state.get("attempts") or {})
        processed = dict(state.get("processed") or {})
        terminal_consumed = dict(state.get("terminal_consumed") or {})

        # V1.3.1 compatibility repair: V1.2 runner writes an older state schema
        # and can drop terminal_consumed. Rehydrate only previously validated,
        # durable terminal rows. This does not discover or classify new trades.
        journal_rows = _terminal_journal_rows(journal_path)
        recovered_from_journal: list[str] = []
        restored_processed_from_journal: list[str] = []
        for detection_id, decision in sorted(journal_rows.items()):
            if detection_id not in terminal_consumed:
                terminal_consumed[detection_id] = decision
                recovered_from_journal.append(detection_id)
            if detection_id not in processed:
                processed[detection_id] = _processed_from_terminal(decision)
                restored_processed_from_journal.append(detection_id)

        newly_consumed: list[dict[str, Any]] = []
        retryable_pending: list[dict[str, Any]] = []
        unknown_pending: list[dict[str, Any]] = []

        for detection_id in sorted(attempts):
            if detection_id in processed:
                continue
            if (registration_dir / f"{detection_id}.json").is_file():
                continue

            early = early_index.get(detection_id)
            if not isinstance(early, dict):
                unknown_pending.append(
                    {"detection_id": detection_id, "reason": "EARLY_INDEX_STATUS_UNAVAILABLE"}
                )
                continue

            status = str(early.get("status") or "").upper()
            if status in RETRYABLE_EARLY_STATUSES:
                retryable_pending.append(
                    {
                        "detection_id": detection_id,
                        "symbol": str(early.get("symbol") or "").upper(),
                        "early_index_status": status,
                    }
                )
                continue
            if status not in TERMINAL_EARLY_STATUSES:
                unknown_pending.append(
                    {
                        "detection_id": detection_id,
                        "symbol": str(early.get("symbol") or "").upper(),
                        "early_index_status": status or None,
                    }
                )
                continue

            consumed_at = _iso(now)
            reason = f"EARLY_{status}"
            decision = {
                "model": MODEL,
                "schema_version": SCHEMA_VERSION,
                "detection_id": detection_id,
                "symbol": str(early.get("symbol") or "").upper(),
                "first_discovered_at": early.get("first_discovered_at"),
                "early_seen_at": early.get("seen_at"),
                "early_index_status": status,
                "terminal_reason": reason,
                "consumed_at": consumed_at,
                "last_attempt_source_observed_at": attempts.get(detection_id),
                "canonical_registration": False,
                "retryable": False,
                "historical_backfill": False,
                "selection_uses_outcome": False,
                "execution_effect": EXECUTION_EFFECT,
            }
            terminal_consumed[detection_id] = decision
            processed[detection_id] = _processed_from_terminal(decision)
            newly_consumed.append(decision)

        state["processed"] = processed
        state["terminal_consumed"] = terminal_consumed
        state["updated_at"] = _iso(now)
        state["historical_backfill"] = False
        state["canonical_service_ownership_preserved"] = True
        state["shared_host_cron_locks"] = True
        state["execution_effect"] = EXECUTION_EFFECT
        _atomic_json(state_path, state)

        journaled = _journaled_detection_ids(journal_path)
        reconcile_rows = [
            value
            for detection_id, value in sorted(terminal_consumed.items())
            if detection_id not in journaled and _valid_terminal_row(value)
        ]
        journal_error = None
        journal_written = 0
        try:
            journal_written = _append_journal(journal_path, reconcile_rows)
        except OSError as exc:
            journal_error = f"{type(exc).__name__}:{exc}"

        snapshot = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "observed_at": _iso(now),
            "state": "PASS_TERMINAL_RECONCILIATION",
            "recovered_from_journal_count": len(recovered_from_journal),
            "recovered_from_journal": recovered_from_journal,
            "restored_processed_from_journal_count": len(restored_processed_from_journal),
            "restored_processed_from_journal": restored_processed_from_journal,
            "newly_consumed_count": len(newly_consumed),
            "newly_consumed": newly_consumed,
            "terminal_consumed_total": len(terminal_consumed),
            "journal_rows_reconciled": journal_written,
            "journal_error": journal_error,
            "retryable_pending_count": len(retryable_pending),
            "retryable_pending": retryable_pending,
            "unknown_pending_count": len(unknown_pending),
            "unknown_pending": unknown_pending,
            "terminal_statuses": sorted(TERMINAL_EARLY_STATUSES),
            "retryable_statuses": sorted(RETRYABLE_EARLY_STATUSES),
            "historical_backfill": False,
            "selection_uses_outcome": False,
            "canonical_service_ownership_preserved": True,
            "production_mutation": False,
            "strategy_mutation": False,
            "ready_mutation": False,
            "paper_execution_mutation": False,
            "telegram_mutation": False,
            "live_order_change": False,
            "execution_effect": EXECUTION_EFFECT,
        }
        _atomic_json(latest_path, snapshot)
        return snapshot


def main() -> int:
    parser = argparse.ArgumentParser(description=MODEL)
    parser.add_argument("--root", type=Path, default=ROOT_DEFAULT)
    parser.add_argument("--state-root", type=Path)
    args = parser.parse_args()

    root = args.root.resolve()
    state_root = (
        args.state_root.resolve()
        if args.state_root
        else root / "research/spot_v4_forward_latency_fastpath_v1_1"
    )
    snapshot = reconcile_terminal_consumption(
        state_root=state_root,
        early_index_path=root / "research/spot_v4_early_entry_shadow_v1/index.json",
        registration_dir=root / "research/spot_v4_early_entry_shadow_v1/registrations",
    )
    print(json.dumps(snapshot, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
