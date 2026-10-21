"""Offline L1/L2 native receipt provenance audit, without collector or trading action.

Reads existing original BS native WATCH receipt JSONL shards. Never makes API
requests and does not reinterpret observational lane/pass as a ready entry.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import re
from pathlib import Path
from typing import Any

EXPECTED = frozenset({
    "DOUBLE_BOTTOM", "INVERSE_HEAD_AND_SHOULDERS", "FALLING_WEDGE",
    "DOUBLE_TOP", "HEAD_AND_SHOULDERS", "RISING_WEDGE",
    "BULLISH_FLAG", "ASCENDING_TRIANGLE", "CUP_AND_HANDLE",
    "BEARISH_FLAG", "DESCENDING_TRIANGLE", "BEARISH_PENNANT",
    "SYMMETRICAL_TRIANGLE", "SYMMETRICAL_PENNANT",
})
TIMEFRAMES = frozenset({"15m", "1h", "4h", "1d"})
STATUSES = frozenset({
    "UNAVAILABLE", "FORMING", "CONFIRMING", "CONFIRMED", "FAILED", "INVALIDATED"
})
DENIED_FLAGS = (
    "ready_mutation", "paper_mutation", "telegram_mutation", "be_mutation",
    "live_order_change", "canonical_ready_authorized",
    "historical_stage_promoted", "stage_carryover_authorized",
)


def _time(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.astimezone(timezone.utc) if parsed.tzinfo else None
    except (TypeError, ValueError, OverflowError):
        return None


def audit_receipts(paths: list[Path]) -> dict[str, Any]:
    if not paths:
        raise ValueError("NO_RECEIPT_INPUT")
    statuses: Counter = Counter()
    by_label: Counter = Counter()
    timeframe_counts: Counter = Counter()
    unique_ids: set[str] = set()
    unique_opportunities: set[str] = set()
    unique_generations: set[str] = set()
    first_at: datetime | None = None
    last_at: datetime | None = None
    n = 0
    for path in sorted(paths):
        if not path.is_file() or not path.name.startswith("native_pattern_lane_watch_receipts") or path.suffix != ".jsonl":
            raise ValueError(f"UNTRUSTED_RECEIPT_PATH:{path}")
        before = path.stat()
        if before.st_size == 0:
            raise ValueError(f"EMPTY_RECEIPT_SHARD:{path.name}")
        with path.open(encoding="utf-8") as reader:
            for lineno, line in enumerate(reader, 1):
                loc = f"{path.name}:{lineno}"
                try:
                    row = json.loads(line)
                    if not isinstance(row, dict):
                        raise ValueError("RECEIPT_NOT_OBJECT")
                    rid = row["receipt_id"]
                    copy = dict(row)
                    copy.pop("receipt_id")
                    actual = hashlib.sha256(
                        json.dumps(copy, sort_keys=True, separators=(",", ":"),
                                   allow_nan=False).encode("utf-8")
                    ).hexdigest()
                    if rid != actual or not isinstance(rid, str) or rid in unique_ids:
                        raise ValueError("RECEIPT_HASH_OR_DUPLICATE_INVALID")
                    unique_ids.add(rid)
                    oid, gid, symbol = (
                        row.get("opportunity_id"), row.get("generation_id"),
                        row.get("symbol"))
                    if (not isinstance(oid, str) or not oid.startswith("UO-")
                        or not isinstance(gid, str) or not gid.startswith("UG-")
                        or not isinstance(symbol, str) or not symbol.endswith("USDT")
                        or not isinstance(row.get("market_context_id"), str)
                        or not row["market_context_id"].startswith("MC-")
                        or type(row.get("episode_index")) is not int
                        or row["episode_index"] < 1):
                        raise ValueError("BAD_EXACT_LINEAGE")
                    if row.get("schema_version") not in ("1.0.0", "1.1.0"):
                        raise ValueError("UNSUPPORTED_NATIVE_WATCH_RECEIPT_SCHEMA")
                    if (row.get("status") != "PASS_NATIVE_PATTERN_LANE_WATCH_ONLY"
                        or row.get("decision_authority") != "NONE"
                        or row.get("execution_effect") != "NONE"
                        or row.get("single_canonical_owner_preserved") is not True
                        or any(row.get(k) is not False for k in DENIED_FLAGS)):
                        raise ValueError("UNAUTHORIZED_RECEIPT")
                    asof, now = _time(row.get("market_data_as_of")), _time(row.get("evaluated_at"))
                    if not asof or not now or not asof <= now or (now-asof).total_seconds() > 900:
                        raise ValueError("RECEIPT_SOURCE_CHRONOLOGY_INVALID")
                    if first_at is None or now < first_at:
                        first_at = now
                    if last_at is None or now > last_at:
                        last_at = now
                    if set(row.get("lanes") or {}) != {"FAST", "MEDIUM", "SWING"}:
                        raise ValueError("MISSING_LANE_WATCH_OWNER")
                    frames = row.get("pattern_timeframes")
                    if not isinstance(frames, dict) or not frames or not set(frames).issubset(TIMEFRAMES):
                        raise ValueError("TIMEFRAME_SCOPE_INVALID")
                    unique_opportunities.add(oid)
                    unique_generations.add(gid)
                    for tf, frame in frames.items():
                        if not isinstance(frame, dict):
                            raise ValueError("FRAME_NOT_OBJECT")
                        tf_at = _time(frame.get("closed_bar_cutoff"))
                        if tf_at is None or tf_at > asof:
                            raise ValueError("FUTURE_OR_MISSING_FRAME_CUTOFF")
                        patterns = frame.get("patterns")
                        if not isinstance(patterns, dict) or set(patterns) != EXPECTED:
                            raise ValueError("14_PATTERN_LABEL_SET_INCOMPLETE")
                        timeframe_counts[tf] += 1
                        for label, item in patterns.items():
                            if not isinstance(item, dict) or item.get("pattern_status") not in STATUSES:
                                raise ValueError("BAD_PATTERN_STATE")
                            # v1.1 adds source detector rejection/confirmation
                            # reason, never an inferred trade instruction. v1.0
                            # immutable historical receipts remain valid.
                            if row.get("schema_version") == "1.1.0":
                                reason = item.get("status_reason", "__MISSING__")
                                if (reason is not None and
                                    (not isinstance(reason, str) or
                                     re.fullmatch(r"[A-Z][A-Z0-9_]{1,95}", reason) is None)):
                                    raise ValueError("GEOMETRY_REASON_NOT_SOURCE_CODE")
                            status = item["pattern_status"]
                            source = _time(item.get("source_close_time"))
                            if source is None or source > tf_at:
                                raise ValueError("PATTERN_SOURCE_FROM_FUTURE")
                            confirm_value = item.get("confirmation_close_time")
                            confirmed_at = _time(confirm_value) if confirm_value is not None else None
                            if confirm_value is not None and (confirmed_at is None or confirmed_at > tf_at):
                                raise ValueError("CONFIRMATION_FROM_FUTURE")
                            statuses[(tf, status)] += 1
                            by_label[(label, status)] += 1
                    n += 1
                except (KeyError, TypeError, ValueError, OverflowError) as exc:
                    raise ValueError(f"RECEIPT_VALIDATION_FAILED:{loc}:{exc}") from exc
        after = path.stat()
        if (before.st_size, before.st_mtime_ns, before.st_ino) != (
            after.st_size, after.st_mtime_ns, after.st_ino
        ):
            raise ValueError(f"RECEIPT_SHARD_CHANGED_DURING_AUDIT:{path.name}")
    if not n:
        raise ValueError("NO_VALID_RECEIPTS")
    statuses_flat = {f"{tf}:{status}": count for (tf, status), count in sorted(statuses.items())}
    label_states = {
        label: {state: by_label[(label, state)] for state in sorted(STATUSES) if by_label[(label, state)]}
        for label in sorted(EXPECTED)
    }
    observed = [label for label, states in label_states.items()
                if any(states.get(state, 0) for state in STATUSES - {"UNAVAILABLE"})]
    positively_confirmed = [label for label, states in label_states.items()
                             if states.get("CONFIRMED", 0)]
    return {
        "model": "SPOT_V4_L1_L2_NATIVE_PATTERN_RECEIPT_INTEGRITY_OFFLINE_V1",
        "result": "PASS_RECEIPT_INTEGRITY_OBSERVATIONAL_ONLY",
        "source_files": [p.name for p in sorted(paths)],
        "receipts": n,
        "distinct_receipt_ids": len(unique_ids),
        "distinct_opportunities": len(unique_opportunities),
        "distinct_generations": len(unique_generations),
        "earliest_receipt_at": first_at.isoformat() if first_at else None,
        "latest_receipt_at": last_at.isoformat() if last_at else None,
        "timeframe_counts": dict(sorted(timeframe_counts.items())),
        "status_counts_by_timeframe": statuses_flat,
        "labels_total": len(EXPECTED),
        "labels_with_non_unavailable_evidence": len(observed),
        "labels_with_confirmed_observations": len(positively_confirmed),
        "labels_with_no_non_unavailable_evidence": sorted(EXPECTED - set(observed)),
        "labels_without_confirmed_observations": sorted(EXPECTED - set(positively_confirmed)),
        "per_label_state_counts": label_states,
        "observational_only_not_qualified": True,
        "ready_paper_be_live_authority": "NONE",
        "trade_pnl_or_forward_validation": "NOT_ESTABLISHED",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    paths = sorted(args.source_dir.glob("native_pattern_lane_watch_receipts*.jsonl"))
    result = audit_receipts(paths)
    if args.output.exists():
        parser.error("OUTPUT_ALREADY_EXISTS_NO_OVERWRITE")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")
    args.output.chmod(0o600)
    print(json.dumps({k: result[k] for k in (
        "result", "receipts", "labels_total",
        "labels_with_non_unavailable_evidence",
        "labels_with_confirmed_observations",
        "labels_with_no_non_unavailable_evidence",
        "labels_without_confirmed_observations")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
