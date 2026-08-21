from __future__ import annotations

"""Checkpoint-safe independent canonical full replay for Phase-D fallback.

D4B exposed a record-contract defect in the D4A helper: an acceptance-none
record was always marked non-finalizable even when a newer detected generation
already existed.  The checkpoint contract correctly permits only the unresolved
newest generation to remain pending.

This compatibility layer preserves the D4A canonical result semantics exactly
and normalizes only record finalization metadata:

* any non-tail record is finalized because a newer generation proves its
  acceptance window is closed for replay purposes;
* the newest unresolved record may remain non-finalizable/pending.

It remains independent from the Phase-D incremental replay core.
"""

from typing import Any, Mapping

from screener_v33.spot_v4 import canonical_generation_full_replay as BASE

MODEL = "SPOT_V4_CANONICAL_GENERATION_FULL_REPLAY_FALLBACK_V1_1"
SCHEMA_VERSION = "1.1.0"
EXECUTION_EFFECT = "PURE_PER_SYMBOL_CANONICAL_REPLAY"
PRODUCTION_INSTALLED = False
LIVE_OWNER = False


def status_payload() -> dict[str, Any]:
    payload = dict(BASE.status_payload())
    payload.update(
        {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "execution_effect": EXECUTION_EFFECT,
            "production_installed": PRODUCTION_INSTALLED,
            "live_owner": LIVE_OWNER,
            "base_canonical_model": BASE.MODEL,
            "record_finalization_contract": "ONLY_NEWEST_UNRESOLVED_GENERATION_PENDING",
            "independent_from_phase_d_incremental_replay": True,
        }
    )
    return payload


def normalize_checkpoint_records(records: Any) -> list[dict[str, Any]]:
    """Return checkpoint-safe ordered canonical records without changing result data."""
    rows = [dict(row) for row in (records or []) if isinstance(row, Mapping)]
    if not rows:
        return rows

    last_index = len(rows) - 1
    for index, row in enumerate(rows):
        if index >= last_index:
            continue
        if bool(row.get("finalizable")):
            continue

        # A non-tail acceptance-none record is no longer unresolved: the next
        # detected generation already bounds/closes its acceptance interval.
        # D4A's helper already populated prior_after/result_after for this case,
        # so promoting only the finalizable metadata matches the proven Phase-C
        # owner-record contract.
        if not isinstance(row.get("prior_after"), Mapping):
            raise ValueError("HISTORICAL_NONFINALIZABLE_PRIOR_AFTER_REQUIRED")
        if not isinstance(row.get("result_after"), Mapping):
            raise ValueError("HISTORICAL_NONFINALIZABLE_RESULT_AFTER_REQUIRED")
        row["finalizable"] = True

    return rows


def replay_symbol(**kwargs: Any) -> Mapping[str, Any]:
    payload = BASE.replay_symbol(**kwargs)
    if not isinstance(payload, Mapping):
        raise RuntimeError("BASE_CANONICAL_REPLAY_MAPPING_REQUIRED")

    result = payload.get("result")
    counters = payload.get("counters")
    records = normalize_checkpoint_records(payload.get("records"))

    if not isinstance(result, Mapping):
        raise RuntimeError("BASE_CANONICAL_RESULT_REQUIRED")

    return {
        "result": dict(result),
        "records": records,
        "counters": dict(counters) if isinstance(counters, Mapping) else {},
    }
