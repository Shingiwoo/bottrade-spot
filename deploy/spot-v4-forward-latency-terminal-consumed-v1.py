#!/usr/bin/env python3
from __future__ import annotations

"""Idempotent terminal-consumption reconciliation for Spot V4 Fast-Path.

This sidecar does not decide trading eligibility. It only mirrors deterministic
canonical Early Entry non-registration outcomes into the Fast-Path coordinator
state so later scheduler snapshots do not retrigger the same candidate forever.

The design follows the active bottradefuture state pattern: deterministic
consumption state is canonical, append-only evidence is reconciled idempotently,
and retryable/unknown failures remain eligible for a later attempt.
"""

import argparse
from datetime import UTC, datetime
import fcntl
import json
import os
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_FORWARD_LATENCY_TERMINAL_CONSUMED_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"
ROOT_DEFAULT = Path("/home/coin_screener_v4_0_0_rc1_1")

# These statuses are deterministic decisions by the canonical Early Entry
# owner. No canonical registration will appear later for the same detection id.
TERMINAL_EARLY_STATUSES = frozenset({"BOOTSTRAP_SUPPRESSED", "STALE_SUPPRESSED"})

# Explicitly retryable. Unknown statuses are also left retryable/fail-open.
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


def _journaled_detection_ids(path: Path) -> set[str]:
    ids: set[str] = set()
    try:
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(row, dict) and row.get("detection_id"):
                    ids.add(str(row["detection_id"]))
    except OSError:
        pass
    return ids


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

        newly_consumed: list[dict[str, Any]] = []
        retryable_pending: list[dict[str, Any]] = []
        unknown_pending: list[dict[str, Any]] = []

        for detection_id in sorted(attempts):
            if detection_id in processed:
                continue
            if (registration_dir / f"{detection_id}.json").is_file():
                # A canonical registration exists. Leave the detection retryable
                # for downstream P2/Owner/P3 completion if a prior chain failed.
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
            processed[detection_id] = {
                "symbol": decision["symbol"],
                "first_discovered_at": decision["first_discovered_at"],
                "source_observed_at": decision["last_attempt_source_observed_at"],
                "processed_at": consumed_at,
                "canonical_registration": False,
                "terminal_consumed": True,
                "terminal_reason": reason,
                "p2_route_present": False,
                "p2_promotable": None,
                "p2_primary_cell": None,
                "p3_state": None,
            }
            newly_consumed.append(decision)

        # Canonical state is committed before append-only evidence, matching the
        # active bottradefuture terminal-commit pattern. A later cycle reconciles
        # any journal row that was not written after a crash.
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
            if detection_id not in journaled and isinstance(value, Mapping)
        ]
        journal_error = None
        journal_written = 0
        try:
            journal_written = _append_journal(journal_path, reconcile_rows)
        except OSError as exc:
            # Audit journaling is eventually reconciled and must not turn a
            # deterministic canonical suppression into a new scheduler failure.
            journal_error = f"{type(exc).__name__}:{exc}"

        snapshot = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "observed_at": _iso(now),
            "state": "PASS_TERMINAL_RECONCILIATION",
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
