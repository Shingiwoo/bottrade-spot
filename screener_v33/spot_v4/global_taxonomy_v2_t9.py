from __future__ import annotations

import hashlib
import json
from datetime import date
from typing import Any, Mapping

from .capital_rotation_replay_v1 import end_of_day_ms
from .capital_rotation_v1 import DailySeries, build_historical_memory_snapshot
from .global_taxonomy_v2_t8 import build_t8_replay_day, freeze_t6_primary_taxonomy

MODEL = "SPOT_V4_GLOBAL_TAXONOMY_V2_T9_NEGATIVE_CONTROLS"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"


def _deepcopy_json(value: Any) -> Any:
    return json.loads(json.dumps(value))


def _sha256_json(value: Any) -> str:
    raw = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def validate_t8_gate(t8: Mapping[str, Any]) -> None:
    if str(t8.get("t8_status") or "") != "PASS":
        raise ValueError("T8_NOT_PASS")
    if not bool(t8.get("history_manifest_audit_pass")):
        raise ValueError("T8_HISTORY_MANIFEST_AUDIT_NOT_PASS")
    if not bool(t8.get("taxonomy_frozen_single_version")):
        raise ValueError("T8_TAXONOMY_NOT_FROZEN")
    if not bool(t8.get("historical_market_no_lookahead_all")):
        raise ValueError("T8_NO_LOOKAHEAD_NOT_PASS")
    if bool(t8.get("future_outcome_read_any")):
        raise ValueError("T8_FUTURE_OUTCOME_READ_PRESENT")
    if int(t8.get("historical_unclassified_max") or 0) != 0:
        raise ValueError("T8_HISTORICAL_UNCLASSIFIED_NOT_ZERO")
    if bool(t8.get("taxonomy_exhaustive")):
        raise ValueError("T8_PREMATURE_EXHAUSTIVE_TRUE")
    if str(t8.get("decision_authority") or "") != DECISION_AUTHORITY:
        raise ValueError("T8_DECISION_AUTHORITY_MISMATCH")
    if str(t8.get("execution_effect") or "") != EXECUTION_EFFECT:
        raise ValueError("T8_EXECUTION_EFFECT_MISMATCH")


def _rehash_t6(t6: Mapping[str, Any]) -> dict[str, Any]:
    out = _deepcopy_json(t6)
    taxonomy = out.get("primary_breadth_taxonomy")
    if not isinstance(taxonomy, Mapping):
        raise ValueError("T6_PRIMARY_BREADTH_TAXONOMY_REQUIRED")
    out["primary_breadth_taxonomy_sha256"] = _sha256_json(taxonomy)
    return out


def _primary_membership(t6: Mapping[str, Any]) -> tuple[dict[str, str], dict[str, list[str]]]:
    frozen = freeze_t6_primary_taxonomy(t6)
    taxonomy = frozen["taxonomy"]
    sectors = taxonomy.get("sectors") if isinstance(taxonomy.get("sectors"), Mapping) else {}
    by_symbol: dict[str, str] = {}
    by_sector: dict[str, list[str]] = {}
    for sector_id in sorted(sectors):
        raw = sectors[sector_id]
        cfg = raw if isinstance(raw, Mapping) else {}
        members = sorted({str(value).strip().upper() for value in (cfg.get("symbols") or []) if str(value).strip()})
        by_sector[str(sector_id)] = members
        for symbol in members:
            if symbol in by_symbol:
                raise ValueError(f"T9_SOURCE_PRIMARY_DUPLICATE:{symbol}")
            by_symbol[symbol] = str(sector_id)
    return by_symbol, by_sector


def _active_symbols_for_day(
    *,
    day: date,
    series_by_symbol: Mapping[str, DailySeries],
) -> tuple[set[str], set[str]]:
    memory = build_historical_memory_snapshot(
        series_by_symbol,
        observed_at_ms=end_of_day_ms(day),
    )
    active = {
        str(row.get("symbol") or "").upper()
        for row in (memory.get("rows") or [])
        if isinstance(row, Mapping) and bool(row.get("active_at_snapshot"))
    }
    observed_return = {
        str(row.get("symbol") or "").upper()
        for row in (memory.get("rows") or [])
        if isinstance(row, Mapping)
        and bool(row.get("active_at_snapshot"))
        and (row.get("history") or {}).get("return_30d_0") is not None
    }
    return active, observed_return


def _target_sector(by_sector: Mapping[str, list[str]], source_sector: str) -> str:
    candidates = [
        sector_id
        for sector_id, members in sorted(by_sector.items())
        if sector_id != source_sector and members
    ]
    if not candidates:
        raise ValueError("T9_TARGET_SECTOR_UNAVAILABLE")
    return candidates[0]


def _move_symbol(
    *,
    t6: Mapping[str, Any],
    symbol: str,
    source_sector: str,
    target_sector: str,
) -> dict[str, Any]:
    out = _deepcopy_json(t6)
    taxonomy = out["primary_breadth_taxonomy"]
    sectors = taxonomy["sectors"]
    source = sectors[source_sector]
    target = sectors[target_sector]
    source["symbols"] = sorted({
        str(value).upper()
        for value in (source.get("symbols") or [])
        if str(value).upper() != symbol
    })
    target["symbols"] = sorted({
        *(str(value).upper() for value in (target.get("symbols") or [])),
        symbol,
    })
    return _rehash_t6(out)


def _duplicate_symbol(
    *,
    t6: Mapping[str, Any],
    symbol: str,
    target_sector: str,
) -> dict[str, Any]:
    out = _deepcopy_json(t6)
    target = out["primary_breadth_taxonomy"]["sectors"][target_sector]
    target["symbols"] = sorted({
        *(str(value).upper() for value in (target.get("symbols") or [])),
        symbol,
    })
    return _rehash_t6(out)


def _expect_rejected(fn, accepted_markers: tuple[str, ...]) -> tuple[bool, str]:
    try:
        fn()
    except (ValueError, AssertionError) as exc:
        message = str(exc)
        return any(marker in message for marker in accepted_markers), message
    return False, "NOT_REJECTED"


def run_t9_negative_controls(
    *,
    evaluation_day: date,
    prelisting_day: date,
    series_by_symbol: Mapping[str, DailySeries],
    t6: Mapping[str, Any],
    t8_gate: Mapping[str, Any],
) -> dict[str, Any]:
    validate_t8_gate(t8_gate)
    frozen = freeze_t6_primary_taxonomy(t6)
    t8_hashes = [str(value) for value in (t8_gate.get("taxonomy_hashes") or [])]
    if len(t8_hashes) != 1 or t8_hashes[0] != str(frozen.get("taxonomy_sha256") or ""):
        raise ValueError("T8_T9_TAXONOMY_HASH_MISMATCH")

    by_symbol, by_sector = _primary_membership(t6)
    active_eval, observed_eval = _active_symbols_for_day(
        day=evaluation_day,
        series_by_symbol=series_by_symbol,
    )
    active_pre, _ = _active_symbols_for_day(
        day=prelisting_day,
        series_by_symbol=series_by_symbol,
    )

    baseline = build_t8_replay_day(
        day=evaluation_day,
        series_by_symbol=series_by_symbol,
        t6=t6,
    )
    baseline_pre = build_t8_replay_day(
        day=prelisting_day,
        series_by_symbol=series_by_symbol,
        t6=t6,
    )

    controls: dict[str, dict[str, Any]] = {}

    secondary_poison = _deepcopy_json(t6)
    secondary = secondary_poison.setdefault("secondary_context", {})
    if not isinstance(secondary, dict):
        raise ValueError("T9_SECONDARY_CONTEXT_INVALID")
    secondary["T9_POISON_CONTEXT"] = sorted(by_symbol)
    secondary_result = build_t8_replay_day(
        day=evaluation_day,
        series_by_symbol=series_by_symbol,
        t6=secondary_poison,
    )
    controls["secondary_context_no_breadth_effect"] = {
        "pass": secondary_result["sector_metrics_sha256"] == baseline["sector_metrics_sha256"],
        "baseline_sha256": baseline["sector_metrics_sha256"],
        "poison_sha256": secondary_result["sector_metrics_sha256"],
        "poison_assignments": len(by_symbol),
    }

    active_primary = sorted(set(by_symbol) & active_eval & observed_eval)
    if not active_primary:
        raise ValueError("T9_ACTIVE_PRIMARY_CANDIDATE_UNAVAILABLE")
    duplicate_symbol = active_primary[0]
    duplicate_source = by_symbol[duplicate_symbol]
    duplicate_target = _target_sector(by_sector, duplicate_source)
    duplicate_t6 = _duplicate_symbol(
        t6=t6,
        symbol=duplicate_symbol,
        target_sector=duplicate_target,
    )
    duplicate_pass, duplicate_error = _expect_rejected(
        lambda: build_t8_replay_day(
            day=evaluation_day,
            series_by_symbol=series_by_symbol,
            t6=duplicate_t6,
        ),
        ("T8_PRIMARY_DOUBLE_COUNT", "PRIMARY_ONLY_MEMBERSHIP_VIOLATION"),
    )
    controls["duplicate_primary_rejected"] = {
        "pass": duplicate_pass,
        "symbol": duplicate_symbol,
        "source_sector": duplicate_source,
        "poison_target_sector": duplicate_target,
        "rejection": duplicate_error,
    }

    taxonomy = frozen["taxonomy"]
    excluded = {
        str(value).upper()
        for value in (taxonomy.get("excluded_symbols") or [])
    }
    active_excluded = sorted(excluded & active_eval)
    if not active_excluded:
        raise ValueError("T9_ACTIVE_EXCLUDED_CANDIDATE_UNAVAILABLE")
    excluded_symbol = active_excluded[0]
    excluded_target = sorted(by_sector)[0]
    excluded_t6 = _duplicate_symbol(
        t6=t6,
        symbol=excluded_symbol,
        target_sector=excluded_target,
    )
    excluded_pass, excluded_error = _expect_rejected(
        lambda: build_t8_replay_day(
            day=evaluation_day,
            series_by_symbol=series_by_symbol,
            t6=excluded_t6,
        ),
        ("T8_EXCLUDED_IN_PRIMARY", "EXCLUDED_SYMBOL_IN_SECTOR"),
    )
    controls["excluded_primary_rejected"] = {
        "pass": excluded_pass,
        "symbol": excluded_symbol,
        "poison_target_sector": excluded_target,
        "rejection": excluded_error,
    }

    relabel_symbol = active_primary[-1]
    relabel_source = by_symbol[relabel_symbol]
    relabel_target = _target_sector(by_sector, relabel_source)
    relabel_t6 = _move_symbol(
        t6=t6,
        symbol=relabel_symbol,
        source_sector=relabel_source,
        target_sector=relabel_target,
    )
    relabel_result = build_t8_replay_day(
        day=evaluation_day,
        series_by_symbol=series_by_symbol,
        t6=relabel_t6,
    )
    controls["cross_sector_relabel_detected"] = {
        "pass": relabel_result["sector_metrics_sha256"] != baseline["sector_metrics_sha256"],
        "symbol": relabel_symbol,
        "source_sector": relabel_source,
        "poison_target_sector": relabel_target,
        "baseline_sha256": baseline["sector_metrics_sha256"],
        "poison_sha256": relabel_result["sector_metrics_sha256"],
    }

    inactive_primary = sorted(set(by_symbol) - active_pre)
    if not inactive_primary:
        raise ValueError("T9_PRELISTING_PRIMARY_CANDIDATE_UNAVAILABLE")
    prelisting_symbol = inactive_primary[0]
    prelisting_source = by_symbol[prelisting_symbol]
    prelisting_target = _target_sector(by_sector, prelisting_source)
    prelisting_t6 = _move_symbol(
        t6=t6,
        symbol=prelisting_symbol,
        source_sector=prelisting_source,
        target_sector=prelisting_target,
    )
    prelisting_result = build_t8_replay_day(
        day=prelisting_day,
        series_by_symbol=series_by_symbol,
        t6=prelisting_t6,
    )
    controls["prelisting_relabel_no_historical_effect"] = {
        "pass": prelisting_result["sector_metrics_sha256"] == baseline_pre["sector_metrics_sha256"],
        "symbol": prelisting_symbol,
        "source_sector": prelisting_source,
        "poison_target_sector": prelisting_target,
        "baseline_sha256": baseline_pre["sector_metrics_sha256"],
        "poison_sha256": prelisting_result["sector_metrics_sha256"],
    }

    control_pass_count = sum(bool(row.get("pass")) for row in controls.values())
    all_pass = control_pass_count == len(controls)
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluation_day": evaluation_day.isoformat(),
        "prelisting_day": prelisting_day.isoformat(),
        "source_t8_replay_sha256": t8_gate.get("sector_replay_sha256"),
        "taxonomy_version": frozen.get("taxonomy_version"),
        "taxonomy_sha256": frozen.get("taxonomy_sha256"),
        "negative_control_count": len(controls),
        "negative_control_pass_count": control_pass_count,
        "negative_controls_all_pass": all_pass,
        "controls": controls,
        "taxonomy_exhaustive": False,
        "t9_status": "PASS" if all_pass else "FAIL",
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
    }
