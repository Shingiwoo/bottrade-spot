from __future__ import annotations

import hashlib
import json
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, Mapping, Sequence

from .capital_rotation_replay_v1 import end_of_day_ms
from .capital_rotation_sector_map_v1 import build_sector_map, normalize_symbol
from .capital_rotation_v1 import DailySeries, build_historical_memory_snapshot

MODEL = "SPOT_V4_GLOBAL_TAXONOMY_V2_T8_HISTORICAL_SECTOR_REPLAY"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"
TAXONOMY_APPLICATION_MODE = "FROZEN_RETROSPECTIVE_CANONICAL_PRIMARY_ONLY"
REQUIRED_INTERVALS = ("1d", "1h")
INTERVAL_MS = {"1d": 86400000, "1h": 3600000}


def _sha256_json(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _deepcopy_json(value: Any) -> Any:
    return json.loads(json.dumps(value))


def _iso_to_ms(value: Any) -> int | None:
    raw = str(value or "").strip()
    if not raw:
        return None
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return int(parsed.timestamp() * 1000)


def freeze_t6_primary_taxonomy(t6: Mapping[str, Any]) -> dict[str, Any]:
    audits = t6.get("audits") if isinstance(t6.get("audits"), Mapping) else {}
    if str(t6.get("breadth_policy") or "") != "PRIMARY_ONLY":
        raise ValueError("T6_PRIMARY_ONLY_REQUIRED")
    if bool(audits.get("secondary_used_in_breadth_denominator")):
        raise ValueError("T6_SECONDARY_BREADTH_CONTAMINATION")
    if int(audits.get("primary_double_count_count") or 0) != 0:
        raise ValueError("T6_PRIMARY_DOUBLE_COUNT_NOT_ZERO")
    for key in ("excluded_overlap_primary", "active_anchor_overlap_primary", "external_anchor_overlap_primary"):
        if audits.get(key):
            raise ValueError(f"T6_PRIMARY_OVERLAP:{key}")

    taxonomy = t6.get("primary_breadth_taxonomy")
    if not isinstance(taxonomy, Mapping):
        raise ValueError("T6_PRIMARY_BREADTH_TAXONOMY_REQUIRED")
    taxonomy = _deepcopy_json(taxonomy)
    if str(taxonomy.get("membership_policy") or "") != "PRIMARY_ONLY":
        raise ValueError("T6_TAXONOMY_PRIMARY_ONLY_REQUIRED")
    if str(taxonomy.get("secondary_membership_effect") or "") != "CONTEXT_ONLY_NO_BREADTH_DENOMINATOR":
        raise ValueError("T6_SECONDARY_POLICY_MISMATCH")
    if bool(taxonomy.get("exhaustive")):
        raise ValueError("T8_EXPECTS_PRE_T10_NON_EXHAUSTIVE_TAXONOMY")

    expected_hash = str(t6.get("primary_breadth_taxonomy_sha256") or "")
    actual_hash = _sha256_json(taxonomy)
    if expected_hash and expected_hash != actual_hash:
        raise ValueError("T6_PRIMARY_TAXONOMY_HASH_MISMATCH")

    return {
        "taxonomy": taxonomy,
        "taxonomy_sha256": actual_hash,
        "taxonomy_version": taxonomy.get("taxonomy_version") or t6.get("taxonomy_version"),
        "taxonomy_snapshot_at": t6.get("snapshot_at"),
        "taxonomy_snapshot_ms": _iso_to_ms(t6.get("snapshot_at")),
        "taxonomy_application_mode": TAXONOMY_APPLICATION_MODE,
        "taxonomy_point_in_time_claimed": False,
    }



def history_symbols_from_t1(t1: Mapping[str, Any]) -> list[str]:
    counts = t1.get("counts") if isinstance(t1.get("counts"), Mapping) else {}
    expected_active = int(counts.get("active_universe") or 0)
    rows = [
        row for row in (t1.get("registry") or [])
        if isinstance(row, Mapping) and bool(row.get("active_at_snapshot"))
    ]
    if expected_active <= 0 or len(rows) != expected_active:
        raise ValueError("T1_ACTIVE_UNIVERSE_MISMATCH")
    symbols = {
        normalize_symbol(str(row.get("symbol") or ""))
        for row in rows
        if str(row.get("symbol") or "").strip()
    }
    if len(symbols) != expected_active:
        raise ValueError("T1_ACTIVE_SYMBOL_DUPLICATE_OR_EMPTY")
    symbols.add("BTCUSDT")
    return sorted(symbols)


def _active_symbols(memory_snapshot: Mapping[str, Any]) -> set[str]:
    return {
        normalize_symbol(str(row.get("symbol") or ""))
        for row in (memory_snapshot.get("rows") or [])
        if isinstance(row, Mapping)
        and bool(row.get("active_at_snapshot"))
        and str(row.get("symbol") or "").strip()
    }


def historical_taxonomy_for_memory(
    *,
    frozen: Mapping[str, Any],
    memory_snapshot: Mapping[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    base = frozen.get("taxonomy")
    if not isinstance(base, Mapping):
        raise ValueError("FROZEN_TAXONOMY_REQUIRED")

    active = _active_symbols(memory_snapshot)
    taxonomy = _deepcopy_json(base)
    sectors = taxonomy.get("sectors") if isinstance(taxonomy.get("sectors"), Mapping) else {}

    membership: dict[str, str] = {}
    configured_sum = 0
    for sector_id in sorted(sectors):
        raw = sectors[sector_id]
        cfg = raw if isinstance(raw, Mapping) else {}
        filtered: list[str] = []
        for value in cfg.get("symbols") or []:
            symbol = normalize_symbol(str(value))
            if symbol not in active:
                continue
            previous = membership.get(symbol)
            if previous is not None and previous != str(sector_id):
                raise ValueError(f"T8_PRIMARY_DOUBLE_COUNT:{symbol}:{previous}:{sector_id}")
            membership[symbol] = str(sector_id)
            filtered.append(symbol)
        cfg["symbols"] = sorted(set(filtered))
        sectors[sector_id] = cfg
        configured_sum += len(cfg["symbols"])

    def filter_active(values: Any) -> list[str]:
        return sorted({
            normalize_symbol(str(value))
            for value in (values or [])
            if normalize_symbol(str(value)) in active
        })

    excluded = filter_active(taxonomy.get("excluded_symbols"))
    active_anchor = filter_active(taxonomy.get("active_anchor_only_symbols"))
    external_anchor = {
        normalize_symbol(str(value))
        for value in (taxonomy.get("external_anchor_symbols") or [])
        if str(value or "").strip()
    }

    classified = set(membership)
    excluded_set = set(excluded)
    active_anchor_set = set(active_anchor)
    eligible_active = active - excluded_set - active_anchor_set
    unclassified = sorted(eligible_active - classified)

    if classified & excluded_set:
        raise ValueError("T8_EXCLUDED_IN_PRIMARY")
    if classified & active_anchor_set:
        raise ValueError("T8_ACTIVE_ANCHOR_IN_PRIMARY")
    if classified & external_anchor:
        raise ValueError("T8_EXTERNAL_ANCHOR_IN_PRIMARY")
    if configured_sum != len(classified):
        raise ValueError("T8_SECTOR_DENOMINATOR_DOUBLE_COUNT")

    taxonomy["taxonomy_mode"] = TAXONOMY_APPLICATION_MODE
    taxonomy["status"] = "T8_HISTORICAL_REPLAY_FROZEN_MAPPING"
    taxonomy["source_taxonomy_sha256"] = frozen.get("taxonomy_sha256")
    taxonomy["exhaustive"] = False
    taxonomy["excluded_symbols"] = excluded
    taxonomy["active_anchor_only_symbols"] = active_anchor
    taxonomy["sectors"] = sectors

    audit = {
        "active_market_symbols": len(active),
        "historical_primary_members": len(classified),
        "historical_explicit_exclusions": len(excluded_set),
        "historical_active_anchor_only": len(active_anchor_set),
        "historical_eligible_active": len(eligible_active),
        "historical_unclassified": unclassified,
        "historical_unclassified_count": len(unclassified),
        "primary_member_sum": configured_sum,
        "primary_unique_member_count": len(classified),
        "primary_double_count_count": configured_sum - len(classified),
        "secondary_used_in_breadth_denominator": False,
    }
    return taxonomy, audit


def _sector_metrics_projection(sector_map: Mapping[str, Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    sectors = [row for row in (sector_map.get("sectors") or []) if isinstance(row, Mapping)]
    for row in sorted(sectors, key=lambda value: str(value.get("sector_id") or "")):
        out.append({
            "sector_id": row.get("sector_id"),
            "configured_member_count": row.get("configured_member_count"),
            "observed_member_count": row.get("observed_member_count"),
            "sector_coverage": row.get("sector_coverage"),
            "breadth_10": row.get("breadth_10"),
            "breadth_20": row.get("breadth_20"),
            "breadth_30": row.get("breadth_30"),
            "breadth_50": row.get("breadth_50"),
            "breadth_100": row.get("breadth_100"),
            "breadth_raw": row.get("breadth_raw"),
            "breadth_score": row.get("breadth_score"),
            "breadth_acceleration": row.get("breadth_acceleration"),
            "sector_median_rs30": row.get("sector_median_rs30"),
            "leader_density": row.get("leader_density"),
            "leader_reference": row.get("leader_reference"),
            "leaders": list(row.get("leaders") or []),
            "followers_activating": list(row.get("followers_activating") or []),
            "rotation_watch": list(row.get("rotation_watch") or []),
            "weak_laggards": list(row.get("weak_laggards") or []),
        })
    return out


def build_t8_replay_day(
    *,
    day: date,
    series_by_symbol: Mapping[str, DailySeries],
    t6: Mapping[str, Any],
) -> dict[str, Any]:
    frozen = freeze_t6_primary_taxonomy(t6)
    observed_at_ms = end_of_day_ms(day)
    memory = build_historical_memory_snapshot(series_by_symbol, observed_at_ms=observed_at_ms)
    if not bool(memory.get("no_lookahead")):
        raise AssertionError("T8_MEMORY_NO_LOOKAHEAD_FAIL")
    max_source_ms = memory.get("max_source_timestamp_ms")
    if max_source_ms is not None and int(max_source_ms) > observed_at_ms:
        raise AssertionError("T8_SOURCE_AFTER_SNAPSHOT")

    historical_taxonomy, membership_audit = historical_taxonomy_for_memory(
        frozen=frozen,
        memory_snapshot=memory,
    )
    sector_map = build_sector_map(memory, historical_taxonomy)
    sector_configured_sum = sum(
        int(row.get("configured_member_count") or 0)
        for row in (sector_map.get("sectors") or [])
        if isinstance(row, Mapping)
    )
    if sector_configured_sum != int(membership_audit["historical_primary_members"]):
        raise AssertionError("T8_SECTOR_CONFIGURED_DENOMINATOR_MISMATCH")
    if membership_audit["historical_unclassified_count"] != 0:
        raise AssertionError(
            "T8_HISTORICAL_UNCLASSIFIED:" + ",".join(membership_audit["historical_unclassified"])
        )

    metrics = _sector_metrics_projection(sector_map)
    taxonomy_snapshot_ms = frozen.get("taxonomy_snapshot_ms")
    taxonomy_known_at_market_snapshot = bool(
        taxonomy_snapshot_ms is not None and observed_at_ms >= int(taxonomy_snapshot_ms)
    )

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "snapshot_day": day.isoformat(),
        "snapshot_at": memory.get("snapshot_at"),
        "max_source_timestamp_ms": max_source_ms,
        "max_source_timestamp": memory.get("max_source_timestamp"),
        "historical_market_no_lookahead": True,
        "future_outcome_read": False,
        "taxonomy_version": frozen.get("taxonomy_version"),
        "taxonomy_sha256": frozen.get("taxonomy_sha256"),
        "taxonomy_snapshot_at": frozen.get("taxonomy_snapshot_at"),
        "taxonomy_application_mode": TAXONOMY_APPLICATION_MODE,
        "taxonomy_point_in_time_claimed": False,
        "taxonomy_known_at_market_snapshot": taxonomy_known_at_market_snapshot,
        "taxonomy_exhaustive": False,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "memory_counts": memory.get("counts"),
        "membership_audit": membership_audit,
        "sector_map_counts": sector_map.get("counts"),
        "sector_metrics": metrics,
        "sector_metrics_sha256": _sha256_json(metrics),
        "audit_pass": True,
    }


def replay_day_summary(payload: Mapping[str, Any]) -> dict[str, Any]:
    audit = payload.get("membership_audit") if isinstance(payload.get("membership_audit"), Mapping) else {}
    return {
        "snapshot_day": payload.get("snapshot_day"),
        "snapshot_at": payload.get("snapshot_at"),
        "historical_market_no_lookahead": payload.get("historical_market_no_lookahead"),
        "future_outcome_read": False,
        "taxonomy_version": payload.get("taxonomy_version"),
        "taxonomy_sha256": payload.get("taxonomy_sha256"),
        "taxonomy_application_mode": payload.get("taxonomy_application_mode"),
        "taxonomy_point_in_time_claimed": False,
        "taxonomy_known_at_market_snapshot": payload.get("taxonomy_known_at_market_snapshot"),
        "taxonomy_exhaustive": False,
        "active_market_symbols": audit.get("active_market_symbols"),
        "historical_primary_members": audit.get("historical_primary_members"),
        "historical_explicit_exclusions": audit.get("historical_explicit_exclusions"),
        "historical_unclassified_count": audit.get("historical_unclassified_count"),
        "sector_metrics_sha256": payload.get("sector_metrics_sha256"),
        "audit_pass": bool(payload.get("audit_pass")),
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
    }


def audit_history_manifests(
    *,
    data_root: Path,
    symbols: Sequence[str],
    intervals: Sequence[str] = REQUIRED_INTERVALS,
) -> dict[str, Any]:
    capital_root = data_root / "market/binance/spot/capital_rotation_v1"
    results: dict[str, Any] = {}

    for interval in intervals:
        if interval not in INTERVAL_MS:
            raise ValueError(f"UNSUPPORTED_T8_INTERVAL:{interval}")
        step_ms = INTERVAL_MS[interval]
        missing_manifest: list[str] = []
        invalid_manifest: list[str] = []
        missing_partition_files: list[str] = []
        gap_rows: list[dict[str, Any]] = []
        overlap_rows: list[dict[str, Any]] = []
        available = 0

        requested = sorted({normalize_symbol(str(x)) for x in symbols})
        for symbol in requested:
            path = capital_root / "manifests" / interval / f"{symbol}.json"
            if not path.is_file():
                missing_manifest.append(symbol)
                continue
            try:
                manifest = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                invalid_manifest.append(symbol)
                continue
            if str(manifest.get("interval") or "") != interval:
                invalid_manifest.append(symbol)
                continue
            partitions = [row for row in (manifest.get("partitions") or []) if isinstance(row, Mapping)]
            if not partitions:
                invalid_manifest.append(symbol)
                continue
            partitions = sorted(partitions, key=lambda row: int(row.get("first_open_time_ms") or 0))

            previous_last: int | None = None
            for part in partitions:
                first = int(part.get("first_open_time_ms") or 0)
                last = int(part.get("last_open_time_ms") or 0)
                rows = int(part.get("rows") or 0)
                if first <= 0 or last < first or rows <= 0:
                    invalid_manifest.append(symbol)
                    continue
                expected_rows = ((last - first) // step_ms) + 1
                if rows != expected_rows:
                    gap_rows.append({
                        "symbol": symbol,
                        "interval": interval,
                        "path": part.get("path"),
                        "manifest_rows": rows,
                        "expected_rows": expected_rows,
                        "missing_rows": max(0, expected_rows - rows),
                    })
                if previous_last is not None:
                    delta = first - previous_last
                    if delta > step_ms:
                        gap_rows.append({
                            "symbol": symbol,
                            "interval": interval,
                            "between_partitions": True,
                            "previous_last_open_time_ms": previous_last,
                            "next_first_open_time_ms": first,
                            "missing_rows": max(0, delta // step_ms - 1),
                        })
                    elif delta <= 0:
                        overlap_rows.append({
                            "symbol": symbol,
                            "interval": interval,
                            "previous_last_open_time_ms": previous_last,
                            "next_first_open_time_ms": first,
                        })
                previous_last = last
                partition_path = Path(str(part.get("path") or ""))
                if not partition_path.is_file():
                    missing_partition_files.append(f"{symbol}:{partition_path}")
            available += 1

        results[interval] = {
            "symbols_requested": len(requested),
            "manifests_available": available,
            "missing_manifest_count": len(set(missing_manifest)),
            "missing_manifests": sorted(set(missing_manifest)),
            "invalid_manifest_count": len(set(invalid_manifest)),
            "invalid_manifests": sorted(set(invalid_manifest)),
            "partition_gap_count": len(gap_rows),
            "partition_gaps": gap_rows[:100],
            "overlap_count": len(overlap_rows),
            "overlaps": overlap_rows[:100],
            "missing_partition_file_count": len(set(missing_partition_files)),
            "missing_partition_files": sorted(set(missing_partition_files))[:100],
            "pre_listing_is_gap": False,
            "pass": (
                not missing_manifest
                and not invalid_manifest
                and not gap_rows
                and not overlap_rows
                and not missing_partition_files
            ),
        }

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "required_intervals": list(intervals),
        "intervals": results,
        "pass": all(bool(row.get("pass")) for row in results.values()),
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
    }
