#!/usr/bin/env python3
from __future__ import annotations

"""Signal-time causal planner evidence refresh for Spot V4.

Forward/research-only.  It never replaces an already-complete baseline plan,
never reads outcome fields for selection, and never creates READY or orders.
Geometry is recomputed only at the exact native signal decision timestamp using
closed Binance candles and the pinned Entry Planner V1.1 geometry/planner engine.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime
import hashlib
import json
import os
from pathlib import Path
import sys
from typing import Any, Mapping, Sequence

MODEL = "SPOT_V4_ENTRY_PLANNER_SHADOW_V1_2"
SCHEMA_VERSION = "1.2.0"
AUTHORITY = "SIGNAL_TIME_CAUSAL_EVIDENCE_REFRESH"
P3_MODEL = "SPOT_V4_CAUSAL_PROVENANCE_GATE_V1"
P3_PASS_STATE = "PROVENANCE_GATE_PASS_SHADOW"
EXECUTION_EFFECT = "NONE"
ORIGIN_OBSERVABILITY_VERSION = "1.0.0"

APP_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/app")
DEFAULT_P3 = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_causal_provenance_gate_v1/latest.json")
DEFAULT_SIGNAL_ROOTS = (
    Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_strategy_owner_native_provenance_v1/signals"),
    Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_native_signal_union_v1/signals"),
)
DEFAULT_EARLY_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_early_entry_shadow_v1/registrations")
DEFAULT_MACRO_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_macro_context_v1/registrations")
DEFAULT_BASELINE_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_entry_planner_persistent_episode_shadow_v1_1")
DEFAULT_OUTPUT_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_p3_p4_shadow_intake_v1/planner_refresh_v1_2")

PINNED_SOURCE = {
    "entry_planner_v11_source_pin_sha": "420e2ab3b5a4e8470e60057292f314bc14490d87",
    "entry_planner_shadow_v11_sha256": "7d7c59b4fc83fe22a035a7c8853585fc09ceec65ada9fce0ae3ab80354e84c99",
    "causal_geometry_freezer_v11_sha256": "a534b193f60f4a9eb7443b82a587e576cc784b08415295196af1632b3c8d630c",
    "entry_planner_shadow_v1_sha256": "13a3b6d857a6833d76980c5720656d7bd98c97464aedb4c5c17f70806a4b8643",
    "causal_geometry_freezer_v1_sha256": "e88ca4d8c0a29ad7ef2c2165d186149f8213cce9a89d3262aafa047ab5433d17",
}

SAFETY = {
    "execution_effect": "NONE",
    "production_mutation": False,
    "strategy_mutation": False,
    "ready_mutation": False,
    "paper_execution_mutation": False,
    "telegram_mutation": False,
    "live_order_change": False,
    "selection_uses_outcome": False,
    "historical_backfill": False,
    "historical_structure_reconstruction": False,
    "canonical_ready_eligible": False,
    "ready_allowed": False,
}


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        result = value if isinstance(value, datetime) else datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if result.tzinfo is None:
        result = result.replace(tzinfo=UTC)
    return result.astimezone(UTC)


def _iso(value: Any) -> str | None:
    stamp = _ts(value)
    return stamp.isoformat().replace("+00:00", "Z") if stamp else None


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def _sha(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number and abs(number) != float("inf") else None


def _pct_move(current: Any, base: Any) -> float | None:
    current_f = _float(current)
    base_f = _float(base)
    if current_f is None or base_f is None or base_f <= 0:
        return None
    return round((current_f / base_f - 1.0) * 100.0, 6)


def _origin_observability(
    early: Mapping[str, Any],
    plan: Mapping[str, Any],
) -> dict[str, Any]:
    source_checkpoint = _float(early.get("checkpoint_price"))
    source_detection = _float(early.get("detection_executable_fill_price"))
    source_declared_move = _float(
        early.get("detection_fill_move_from_checkpoint_pct")
    )
    source_age = _float(early.get("observer_detection_age_min"))
    planner_entry = _float(plan.get("entry_reference"))

    recomputed_detection_move = _pct_move(source_detection, source_checkpoint)
    planner_entry_chase = _pct_move(planner_entry, source_checkpoint)
    planner_entry_drift = _pct_move(planner_entry, source_detection)

    consistent = None
    if source_declared_move is not None and recomputed_detection_move is not None:
        consistent = abs(source_declared_move - recomputed_detection_move) <= 1e-6

    return {
        "version": ORIGIN_OBSERVABILITY_VERSION,
        "scope": "MUTABLE_REFRESH_SUMMARY_ONLY",
        "immutable_plan_bytes_mutated": False,
        "source_checkpoint_price": source_checkpoint,
        "source_detection_executable_fill_price": source_detection,
        "source_detection_fill_move_declared_pct": source_declared_move,
        "source_detection_fill_move_recomputed_pct": recomputed_detection_move,
        "source_detection_fill_move_consistent": consistent,
        "source_observer_detection_age_min": source_age,
        "planner_entry_reference": planner_entry,
        "planner_entry_chase_from_source_checkpoint_pct": planner_entry_chase,
        "planner_entry_drift_from_source_detection_fill_pct": planner_entry_drift,
        "legacy_local_chase_semantics": (
            "SOURCE_DETECTION_MOVE_FROM_CHECKPOINT_NOT_PLANNER_ENTRY_CHASE"
        ),
        "selection_uses_outcome": False,
    }


def _load(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return dict(value) if isinstance(value, Mapping) else None


def _atomic_json(path: Path, payload: Mapping[str, Any], *, immutable: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(dict(payload), ensure_ascii=False, sort_keys=True, indent=2, default=str) + "\n"
    if immutable and path.exists():
        if path.read_text(encoding="utf-8") != body:
            raise RuntimeError(f"IMMUTABLE_COLLISION:{path.name}")
        return
    tmp = path.with_name(f".{path.name}.tmp")
    with tmp.open("w", encoding="utf-8") as handle:
        handle.write(body)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)


def _load_dependencies(app_root: Path = APP_ROOT):
    paths = {
        "entry_planner_shadow_v11": app_root / "screener_v33/spot_v4/entry_planner_shadow_v11.py",
        "causal_geometry_freezer_v11": app_root / "screener_v33/spot_v4/causal_geometry_freezer_v11.py",
        "entry_planner_shadow_v1": app_root / "screener_v33/spot_v4/entry_planner_shadow.py",
        "causal_geometry_freezer_v1": app_root / "screener_v33/spot_v4/causal_geometry_freezer.py",
    }
    expected = {
        "entry_planner_shadow_v11": PINNED_SOURCE["entry_planner_shadow_v11_sha256"],
        "causal_geometry_freezer_v11": PINNED_SOURCE["causal_geometry_freezer_v11_sha256"],
        "entry_planner_shadow_v1": PINNED_SOURCE["entry_planner_shadow_v1_sha256"],
        "causal_geometry_freezer_v1": PINNED_SOURCE["causal_geometry_freezer_v1_sha256"],
    }
    errors = []
    actual = {}
    for name, path in paths.items():
        if not path.is_file():
            errors.append(f"DEPENDENCY_MISSING:{name}")
            continue
        actual[name] = _sha256_file(path)
        if actual[name] != expected[name]:
            errors.append(f"DEPENDENCY_SHA256_MISMATCH:{name}")
    if errors:
        raise RuntimeError(";".join(errors))
    if str(app_root) not in sys.path:
        sys.path.insert(0, str(app_root))
    from screener_v33.client import BinancePublicClient
    from screener_v33.spot_v4 import causal_geometry_freezer_v11 as geometry
    from screener_v33.spot_v4 import entry_planner_shadow_v11 as planner
    return geometry, planner, BinancePublicClient, actual


def _validate_p3(payload: Mapping[str, Any]) -> list[str]:
    errors: list[str] = []
    if payload.get("model") != P3_MODEL:
        errors.append("P3_MODEL_MISMATCH")
    if payload.get("source_integrity") != "PASS":
        errors.append("P3_SOURCE_INTEGRITY_NOT_PASS")
    if payload.get("execution_effect") != "NONE":
        errors.append("P3_EXECUTION_EFFECT_UNSAFE")
    if payload.get("ready_allowed") is not False:
        errors.append("P3_READY_ALLOWED_UNSAFE")
    if payload.get("p4_shadow_only") is not True:
        errors.append("P3_P4_SHADOW_ONLY_REQUIRED")
    if payload.get("selection_uses_outcome") is not False:
        errors.append("P3_OUTCOME_SELECTION_UNSAFE")
    if payload.get("historical_structure_reconstruction") is not False:
        errors.append("P3_HISTORICAL_RECONSTRUCTION_UNSAFE")
    for key in ("production_mutation", "strategy_mutation", "ready_mutation", "paper_execution_mutation", "telegram_mutation", "live_order_change"):
        if payload.get(key) is not False:
            errors.append(f"P3_{key.upper()}_UNSAFE")
    if not isinstance(payload.get("routes"), list):
        errors.append("P3_ROUTES_INVALID")
    return sorted(set(errors))


def _baseline_complete(plan: Mapping[str, Any] | None) -> bool:
    if not isinstance(plan, Mapping):
        return False
    state = str(plan.get("entry_plan_state") or plan.get("status") or "")
    if state == "EVIDENCE_MISSING" or list(plan.get("evidence_missing") or []):
        return False
    return all((plan.get("entry_reference_price") is not None or plan.get("fill_price") is not None,
                plan.get("invalidation_price") is not None,
                bool(plan.get("targets")),
                plan.get("risk_pct") is not None,
                plan.get("rr_to_tp1") is not None))


def _signal_candidates(signal_roots: Sequence[Path], signal_id: str) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    for root in signal_roots:
        payload = _load(root / f"{signal_id}.json")
        if payload is not None:
            found.append(payload)
    return found


def _select_signal(signal_roots: Sequence[Path], *, signal_id: str) -> dict[str, Any] | None:
    candidates = _signal_candidates(signal_roots, signal_id)
    if not candidates:
        return None
    fingerprints = {_sha(row) for row in candidates}
    if len(fingerprints) != 1:
        raise RuntimeError(f"SIGNAL_ID_COLLISION:{signal_id}")
    return candidates[0]


def _identity_errors(route: Mapping[str, Any], signal: Mapping[str, Any]) -> list[str]:
    errors: list[str] = []
    provenance = signal.get("structure_provenance") if isinstance(signal.get("structure_provenance"), Mapping) else {}
    identity = provenance.get("identity") if isinstance(provenance.get("identity"), Mapping) else {}
    expected = {
        "detection_id": str(route.get("detection_id") or ""),
        "signal_id": str(route.get("signal_id") or ""),
        "symbol": str(route.get("symbol") or "").upper(),
        "lane": str(route.get("primary_lane") or "").upper(),
        "cell": str(route.get("primary_cell") or "").upper(),
        "strategy": str(route.get("primary_strategy") or "").upper(),
        "provenance": str(route.get("provenance_sha256") or ""),
    }
    actual_detection = str(signal.get("detection_id") or identity.get("detection_id") or "")
    actual_symbol = str(signal.get("symbol") or identity.get("symbol") or "").upper()
    actual_lane = str(signal.get("lane") or identity.get("lane") or "").upper()
    actual_cell = str(signal.get("matrix_cell") or identity.get("matrix_cell") or "").upper()
    actual_strategy = str(signal.get("strategy_id") or identity.get("strategy_id") or "").upper()
    if str(signal.get("signal_id") or "") != expected["signal_id"]:
        errors.append("SIGNAL_IDENTITY_MISMATCH")
    if actual_detection != expected["detection_id"]:
        errors.append("DETECTION_IDENTITY_MISMATCH")
    if actual_symbol != expected["symbol"]:
        errors.append("SYMBOL_IDENTITY_MISMATCH")
    if actual_lane and actual_lane != expected["lane"]:
        errors.append("LANE_IDENTITY_MISMATCH")
    if actual_cell and actual_cell != expected["cell"]:
        errors.append("CELL_IDENTITY_MISMATCH")
    if actual_strategy and actual_strategy != expected["strategy"]:
        errors.append("STRATEGY_IDENTITY_MISMATCH")
    if not isinstance(provenance, Mapping) or str(provenance.get("provenance_sha256") or "") != expected["provenance"]:
        errors.append("PROVENANCE_SHA256_MISMATCH")
    return sorted(set(errors))


def _force_geometry_blockers(plan: dict[str, Any], geometry: Mapping[str, Any]) -> dict[str, Any]:
    reasons = [str(x) for x in plan.get("evidence_missing") or []]
    reasons.extend(str(x) for x in geometry.get("evidence_missing") or [])
    geometry_status = str(geometry.get("status") or "")
    if geometry_status != "READY_FOR_PLANNER" and not list(geometry.get("evidence_missing") or []):
        reasons.append(f"GEOMETRY_STATUS_NOT_READY:{geometry_status or 'UNKNOWN'}")
    reasons = sorted(set(reasons))
    if reasons:
        plan["entry_plan_state"] = "EVIDENCE_MISSING"
        plan["status"] = "EVIDENCE_MISSING"
        plan["evidence_missing"] = reasons
        plan["terminal_reason"] = reasons[0]
    return plan


def build_refresh_plan(
    route: Mapping[str, Any], signal: Mapping[str, Any], early: Mapping[str, Any], macro: Mapping[str, Any] | None,
    *, geometry_module: Any, planner_module: Any, client: Any,
) -> tuple[dict[str, Any], dict[str, Any]]:
    decision = _ts(signal.get("decision_at"))
    entry_reference = signal.get("entry_reference")
    if decision is None:
        raise ValueError("SIGNAL_DECISION_TIMESTAMP_INVALID")
    try:
        entry_value = float(entry_reference)
    except (TypeError, ValueError):
        entry_value = 0.0
    if entry_value <= 0:
        raise ValueError("SIGNAL_ENTRY_REFERENCE_INVALID")
    symbol = str(route.get("symbol") or "").upper()
    cell = str(route.get("primary_cell") or "").upper()
    surrogate = dict(early)
    surrogate["detection_executable_fill_at"] = _iso(decision)
    surrogate["detection_executable_fill_price"] = entry_value
    surrogate["observer_market_price"] = entry_value
    surrogate["checkpoint_price"] = entry_value
    frames = geometry_module.v1.fetch_detection_frames(client, symbol=symbol, cutoff_at=_iso(decision))
    geometry = geometry_module.freeze_cell_geometry(
        early_registration=surrogate,
        macro_registration=macro,
        matrix_cell=cell,
        frames=frames,
        frozen_at=_iso(decision),
    )
    plan = planner_module.build_entry_plan(
        early_registration=surrogate,
        macro_registration=macro,
        matrix_cell=cell,
        decision_at=_iso(decision),
        causal_geometry=geometry,
    )
    plan = _force_geometry_blockers(dict(plan), geometry)
    provenance = signal.get("structure_provenance") if isinstance(signal.get("structure_provenance"), Mapping) else {}
    plan.update({
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "entry_plan_version": "SPOT_V4_ENTRY_PLANNER_CONTRACT_V1_2",
        "planner_refresh_authority": AUTHORITY,
        "current_generation_id": str(route.get("detection_id") or ""),
        "source_signal_id": str(route.get("signal_id") or ""),
        "source_provenance_sha256": str(route.get("provenance_sha256") or ""),
        "signal_decision_at": _iso(decision),
        "geometry_cutoff_at": _iso(decision),
        "market_fetch": True,
        "market_fetch_scope": "BINANCE_SPOT_CLOSED_CANDLES_AT_OR_BEFORE_SIGNAL_DECISION",
        "geometry_status": geometry.get("status"),
        "geometry_evidence_missing": sorted(set(str(x) for x in geometry.get("evidence_missing") or [])),
        "geometry_snapshot_sha256": _sha(geometry),
        "source_structure_provenance_complete": provenance.get("structure_provenance_complete") is True,
        **SAFETY,
    })
    plan["entry_plan_id"] = "EPLR-" + _sha({
        "detection_id": plan["current_generation_id"],
        "signal_id": plan["source_signal_id"],
        "cell": plan.get("matrix_cell"),
        "provenance": plan["source_provenance_sha256"],
        "geometry": plan["geometry_snapshot_sha256"],
    })[:24]
    plan["plan_sha256"] = None
    plan["plan_sha256"] = _sha({k: v for k, v in plan.items() if k != "plan_sha256"})
    return plan, dict(geometry)


def run_refresh(
    *, p3_path: Path, signal_roots: Sequence[Path], early_root: Path, macro_root: Path,
    baseline_root: Path, output_root: Path, observed_at: Any | None = None,
    geometry_module: Any = None, planner_module: Any = None, client: Any = None,
    dependency_actual: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    now = _ts(observed_at) or datetime.now(UTC)
    p3 = _load(p3_path)
    if p3 is None:
        raise RuntimeError("P3_LATEST_MISSING")
    p3_errors = _validate_p3(p3)
    if p3_errors:
        raise RuntimeError("UNSAFE_P3:" + ",".join(p3_errors))
    if geometry_module is None or planner_module is None or client is None:
        geometry_module, planner_module, Client, actual = _load_dependencies()
        client = Client()
        dependency_actual = actual
    states: Counter[str] = Counter()
    rows: list[dict[str, Any]] = []
    plan_dir = output_root / "plan_attempts"
    for raw in p3.get("routes") or []:
        if not isinstance(raw, Mapping):
            continue
        route = dict(raw)
        det = str(route.get("detection_id") or "")
        sig = str(route.get("signal_id") or "")
        cell = str(route.get("primary_cell") or "").upper()
        symbol = str(route.get("symbol") or "").upper()
        if route.get("state") != P3_PASS_STATE or route.get("p4_shadow_eligible") is not True:
            states["SKIP_UPSTREAM_NOT_P3_PASS"] += 1
            continue
        base_path = baseline_root / "plan_attempts" / f"{det}__{cell}.json"
        baseline = _load(base_path)
        baseline_complete = _baseline_complete(baseline)
        signal = _select_signal(signal_roots, signal_id=sig)
        if signal is None:
            states["WAIT_SIGNAL_ARTIFACT"] += 1
            rows.append({"detection_id": det, "signal_id": sig, "symbol": symbol, "cell": cell, "state": "WAIT_SIGNAL_ARTIFACT"})
            continue
        identity_errors = _identity_errors(route, signal)
        if identity_errors:
            states["REJECT_SIGNAL_IDENTITY"] += 1
            rows.append({"detection_id": det, "signal_id": sig, "symbol": symbol, "cell": cell, "state": "REJECT_SIGNAL_IDENTITY", "errors": identity_errors})
            continue
        decision = _ts(signal.get("decision_at"))
        if decision is None or decision > now:
            states["WAIT_SIGNAL_DECISION_CAUSALITY"] += 1
            rows.append({"detection_id": det, "signal_id": sig, "symbol": symbol, "cell": cell, "state": "WAIT_SIGNAL_DECISION_CAUSALITY"})
            continue
        early = _load(early_root / f"{det}.json")
        if early is None:
            states["WAIT_EARLY_REGISTRATION"] += 1
            rows.append({"detection_id": det, "signal_id": sig, "symbol": symbol, "cell": cell, "state": "WAIT_EARLY_REGISTRATION"})
            continue
        if str(early.get("detection_id") or "") != det or str(early.get("symbol") or "").upper() != symbol:
            states["REJECT_EARLY_IDENTITY"] += 1
            rows.append({"detection_id": det, "signal_id": sig, "symbol": symbol, "cell": cell, "state": "REJECT_EARLY_IDENTITY"})
            continue
        macro = _load(macro_root / f"{det}.json")
        plan, geometry = build_refresh_plan(route, signal, early, macro, geometry_module=geometry_module, planner_module=planner_module, client=client)
        path = plan_dir / f"{det}__{cell}__{sig}.json"
        _atomic_json(path, plan, immutable=True)
        state = "REFRESH_PLAN_COMPLETE" if not plan.get("evidence_missing") and str(plan.get("entry_plan_state") or "") != "EVIDENCE_MISSING" else "REFRESH_PLAN_EVIDENCE_MISSING"
        states[state] += 1
        rows.append({
            "detection_id": det, "signal_id": sig, "symbol": symbol, "cell": cell, "state": state,
            "plan_path": str(path), "entry_plan_state": plan.get("entry_plan_state"),
            "evidence_missing": list(plan.get("evidence_missing") or []), "geometry_status": geometry.get("status"),
            "remaining_room_pct": plan.get("remaining_room_pct"), "plan_sha256": plan.get("plan_sha256"),
            "baseline_path": str(base_path), "baseline_present": baseline is not None,
            "baseline_complete_at_refresh": baseline_complete,
            "origin_observability": _origin_observability(early, plan),
        })
    summary = {
        "model": "SPOT_V4_PLANNER_EVIDENCE_REFRESH_V1_2",
        "schema_version": SCHEMA_VERSION,
        "observed_at": _iso(now),
        "integrity": "PASS",
        "source_p3_observed_at": p3.get("observed_at"),
        "route_count": len(rows),
        "state_counts": dict(sorted(states.items())),
        "rows": rows,
        "dependency_source_pin": dict(PINNED_SOURCE),
        "dependency_runtime_sha256": dict(dependency_actual or {}),
        "origin_observability_contract": {
            "version": ORIGIN_OBSERVABILITY_VERSION,
            "scope": "MUTABLE_REFRESH_SUMMARY_ONLY",
            "immutable_plan_bytes_mutated": False,
            "selection_uses_outcome": False,
        },
        **SAFETY,
    }
    summary["snapshot_sha256"] = _sha(summary)
    _atomic_json(output_root / "latest.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--p3-latest", type=Path, default=DEFAULT_P3)
    parser.add_argument("--signal-root", type=Path, action="append")
    parser.add_argument("--early-root", type=Path, default=DEFAULT_EARLY_ROOT)
    parser.add_argument("--macro-root", type=Path, default=DEFAULT_MACRO_ROOT)
    parser.add_argument("--baseline-root", type=Path, default=DEFAULT_BASELINE_ROOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    args = parser.parse_args()
    roots = tuple(args.signal_root or DEFAULT_SIGNAL_ROOTS)
    try:
        result = run_refresh(p3_path=args.p3_latest, signal_roots=roots, early_root=args.early_root, macro_root=args.macro_root, baseline_root=args.baseline_root, output_root=args.output_root)
    except Exception as exc:
        fail = {
            "model": "SPOT_V4_PLANNER_EVIDENCE_REFRESH_V1_2", "schema_version": SCHEMA_VERSION,
            "observed_at": _iso(datetime.now(UTC)), "integrity": "FAIL", "errors": [f"{type(exc).__name__}:{exc}"], **SAFETY,
        }
        _atomic_json(args.output_root / "latest.json", fail)
        print(json.dumps(fail, sort_keys=True))
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
