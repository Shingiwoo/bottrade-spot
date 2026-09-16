#!/usr/bin/env python3
from __future__ import annotations

"""Audit signal-time planner blockers without changing BS decisions.

For exact P3 PASS routes blocked by INSIDE_ACTIVE_RESISTANCE, this observer
replays Planner Evidence Refresh V1.2 at the same signal decision cutoff and
persists the blocking-zone provenance in a separate immutable audit artifact.
The planner attempt remains immutable and no READY/PAPER/LIVE/BE authority is
added.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path
from typing import Any, Mapping, Sequence

MODEL = "SPOT_V4_PLANNER_CAUSAL_GEOMETRY_AUDIT_V1"
SCHEMA_VERSION = "1.0.0"
P3_MODEL = "SPOT_V4_CAUSAL_PROVENANCE_GATE_V1"
P3_PASS_STATE = "PROVENANCE_GATE_PASS_SHADOW"
PLANNER_MODEL = "SPOT_V4_ENTRY_PLANNER_SHADOW_V1_2"
BLOCKER = "TARGET_RISK_OWNER_BLOCKED:INSIDE_ACTIVE_RESISTANCE"
R = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_P3 = R / "research/spot_v4_causal_provenance_gate_v1/latest.json"
DEFAULT_SIGNAL_ROOTS = (
    R / "research/spot_v4_strategy_owner_native_provenance_v1/signals",
    R / "research/spot_v4_native_signal_union_v1/signals",
)
DEFAULT_EARLY_ROOT = R / "research/spot_v4_early_entry_shadow_v1/registrations"
DEFAULT_MACRO_ROOT = R / "research/spot_v4_macro_context_v1/registrations"
DEFAULT_PLAN_ROOT = R / "research/spot_v4_p3_p4_shadow_intake_v1/planner_refresh_v1_2/plan_attempts"
DEFAULT_OUTPUT_ROOT = R / "research/spot_v4_planner_causal_geometry_audit_v1"
DEFAULT_REFRESH = R / "research/spot_v4_planner_evidence_refresh_v1_2/observer.py"
DEFAULT_REFRESH_SHA256 = "023f93019e5bfb5ab1e6b24e697f8d852059350684ff7fa436196faf195c3d43"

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
    "be_authority": "NO_CHANGE",
}


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        result = value if isinstance(value, datetime) else datetime.fromisoformat(str(value).replace("Z", "+00:00"))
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


def _file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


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
            raise RuntimeError(f"IMMUTABLE_AUDIT_COLLISION:{path.name}")
        return
    tmp = path.with_name(f".{path.name}.tmp")
    with tmp.open("w", encoding="utf-8") as handle:
        handle.write(body)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)


def _load_refresh(path: Path = DEFAULT_REFRESH, expected_sha256: str = DEFAULT_REFRESH_SHA256):
    if not path.is_file():
        raise RuntimeError("PLANNER_REFRESH_OBSERVER_MISSING")
    actual = _file_sha256(path)
    if actual != expected_sha256:
        raise RuntimeError(f"PLANNER_REFRESH_OBSERVER_SHA256_MISMATCH:{actual}")
    spec = importlib.util.spec_from_file_location("planner_refresh_v12_for_audit", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("PLANNER_REFRESH_OBSERVER_IMPORT_FAILED")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module, actual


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
    return sorted(set(errors))


def _zone(zone: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(zone, Mapping):
        return None
    keys = (
        "zone_id", "direction", "top", "bottom", "base_price", "timeframe", "method",
        "origin_at", "available_at", "state", "mitigated_at", "role_reversed_from",
        "touch_episodes", "sweep_episodes", "last_touch_at", "strength_score",
        "role_reversal", "accepted_retest", "maturity_pass", "maturity_reason",
    )
    return {key: zone.get(key) for key in keys}


def evaluate(
    *,
    route: Mapping[str, Any],
    signal: Mapping[str, Any],
    persisted_plan: Mapping[str, Any],
    replay_plan: Mapping[str, Any],
    geometry: Mapping[str, Any],
) -> dict[str, Any]:
    errors: list[str] = []
    cutoff = _ts(signal.get("decision_at"))
    entry = float(signal.get("entry_reference") or 0.0)
    identity = {
        "detection_id": str(route.get("detection_id") or ""),
        "signal_id": str(route.get("signal_id") or ""),
        "symbol": str(route.get("symbol") or "").upper(),
        "matrix_cell": str(route.get("primary_cell") or "").upper(),
        "lane": str(route.get("primary_lane") or "").upper(),
        "strategy": str(route.get("primary_strategy") or "").upper(),
        "provenance_sha256": str(route.get("provenance_sha256") or ""),
    }
    plan_identity = {
        "detection_id": str(persisted_plan.get("current_generation_id") or ""),
        "signal_id": str(persisted_plan.get("source_signal_id") or ""),
        "symbol": str(persisted_plan.get("symbol") or "").upper(),
        "matrix_cell": str(persisted_plan.get("matrix_cell") or "").upper(),
        "lane": str(persisted_plan.get("lane") or "").upper(),
        "strategy": str(signal.get("strategy_id") or "").upper(),
        "provenance_sha256": str(persisted_plan.get("source_provenance_sha256") or ""),
    }
    for key, expected in identity.items():
        if plan_identity.get(key) != expected:
            errors.append(f"IDENTITY_MISMATCH:{key}")
    if persisted_plan.get("model") != PLANNER_MODEL:
        errors.append("PLAN_MODEL_MISMATCH")
    if _ts(persisted_plan.get("geometry_cutoff_at")) != cutoff:
        errors.append("PLAN_CUTOFF_MISMATCH")
    if BLOCKER not in [str(x) for x in persisted_plan.get("evidence_missing") or []]:
        errors.append("PERSISTED_BLOCKER_MISSING")
    if BLOCKER not in [str(x) for x in replay_plan.get("evidence_missing") or []]:
        errors.append("REPLAY_BLOCKER_MISSING")
    geometry_hash = _sha(geometry)
    if str(persisted_plan.get("geometry_snapshot_sha256") or "") != geometry_hash:
        errors.append("GEOMETRY_HASH_MISMATCH")
    if str(replay_plan.get("geometry_snapshot_sha256") or "") != geometry_hash:
        errors.append("REPLAY_GEOMETRY_HASH_MISMATCH")

    sr = geometry.get("support_resistance") if isinstance(geometry.get("support_resistance"), Mapping) else {}
    resistance = sr.get("nearest_resistance") if isinstance(sr.get("nearest_resistance"), Mapping) else None
    bottom = float(resistance.get("bottom") or 0.0) if resistance else 0.0
    top = float(resistance.get("top") or 0.0) if resistance else 0.0
    inside = bool(resistance and bottom <= entry <= top)
    if sr.get("inside_active_resistance") is not True:
        errors.append("SR_INSIDE_ACTIVE_RESISTANCE_NOT_TRUE")
    if sr.get("room_gate_policy") != "INSIDE_ACTIVE_RESISTANCE_ONLY":
        errors.append("ROOM_GATE_POLICY_MISMATCH")
    if sr.get("room_distance_hard_gate") is not False:
        errors.append("ROOM_DISTANCE_HARD_GATE_UNSAFE")
    if not inside:
        errors.append("ENTRY_NOT_INSIDE_BLOCKING_ZONE")
    if resistance is None:
        errors.append("BLOCKING_RESISTANCE_MISSING")
    else:
        if resistance.get("direction") != "RESISTANCE":
            errors.append("BLOCKING_ZONE_DIRECTION_INVALID")
        if resistance.get("state") != "ACTIVE":
            errors.append("BLOCKING_ZONE_NOT_ACTIVE")
        for name in ("origin_at", "available_at", "last_touch_at"):
            stamp = _ts(resistance.get(name))
            if stamp is not None and cutoff is not None and stamp > cutoff:
                errors.append(f"BLOCKING_ZONE_{name.upper()}_AFTER_CUTOFF")

    evidence = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "identity": identity,
        "signal_decision_at": _iso(cutoff),
        "geometry_cutoff_at": persisted_plan.get("geometry_cutoff_at"),
        "market_fetch_scope": persisted_plan.get("market_fetch_scope"),
        "entry_reference": entry,
        "planner_plan_sha256": persisted_plan.get("plan_sha256"),
        "geometry_snapshot_sha256": geometry_hash,
        "block_reason": BLOCKER,
        "support_resistance_policy": sr.get("policy"),
        "room_gate_policy": sr.get("room_gate_policy"),
        "room_distance_hard_gate": sr.get("room_distance_hard_gate"),
        "inside_active_resistance": sr.get("inside_active_resistance"),
        "blocking_resistance": _zone(resistance),
        "entry_inside_blocking_zone": inside,
        "distance_to_zone_bottom_pct": round((bottom / entry - 1.0) * 100.0, 8) if entry > 0 and resistance else None,
        "distance_to_zone_top_pct": round((top / entry - 1.0) * 100.0, 8) if entry > 0 and resistance else None,
        "causality": {
            "signal_and_plan_cutoff_equal": _ts(persisted_plan.get("geometry_cutoff_at")) == cutoff,
            "zone_origin_at_or_before_cutoff": None if not resistance or _ts(resistance.get("origin_at")) is None or cutoff is None else _ts(resistance.get("origin_at")) <= cutoff,
            "zone_available_at_or_before_cutoff": None if not resistance or _ts(resistance.get("available_at")) is None or cutoff is None else _ts(resistance.get("available_at")) <= cutoff,
            "zone_last_touch_at_or_before_cutoff": None if not resistance or _ts(resistance.get("last_touch_at")) is None or cutoff is None else _ts(resistance.get("last_touch_at")) <= cutoff,
            "geometry_hash_matches_plan": str(persisted_plan.get("geometry_snapshot_sha256") or "") == geometry_hash,
        },
        "integrity_errors": sorted(set(errors)),
        "verdict": "CAUSAL_BLOCK_CONFIRMED" if not errors else "CAUSAL_BLOCK_CONTRADICTION",
        **SAFETY,
    }
    evidence["audit_sha256"] = _sha({k: v for k, v in evidence.items() if k != "audit_sha256"})
    return evidence


def run_audit(
    *,
    p3_path: Path,
    signal_roots: Sequence[Path],
    early_root: Path,
    macro_root: Path,
    plan_root: Path,
    output_root: Path,
    observed_at: Any | None = None,
    refresh_module: Any = None,
    refresh_sha256: str | None = None,
    geometry_module: Any = None,
    planner_module: Any = None,
    client: Any = None,
) -> dict[str, Any]:
    now = _ts(observed_at) or datetime.now(UTC)
    p3 = _load(p3_path)
    if p3 is None:
        raise RuntimeError("P3_LATEST_MISSING")
    p3_errors = _validate_p3(p3)
    if p3_errors:
        raise RuntimeError("UNSAFE_P3:" + ",".join(p3_errors))
    if refresh_module is None:
        refresh_module, refresh_sha256 = _load_refresh()
    if geometry_module is None or planner_module is None or client is None:
        geometry_module, planner_module, Client, _ = refresh_module._load_dependencies()
        client = Client()

    states: Counter[str] = Counter()
    rows: list[dict[str, Any]] = []
    contradictions = 0
    for raw in p3.get("routes") or []:
        if not isinstance(raw, Mapping):
            continue
        route = dict(raw)
        if route.get("state") != P3_PASS_STATE or route.get("p4_shadow_eligible") is not True:
            states["SKIP_UPSTREAM_NOT_P3_PASS"] += 1
            continue
        det = str(route.get("detection_id") or "")
        sig = str(route.get("signal_id") or "")
        cell = str(route.get("primary_cell") or "").upper()
        plan_path = plan_root / f"{det}__{cell}__{sig}.json"
        plan = _load(plan_path)
        if plan is None:
            states["WAIT_PLAN"] += 1
            rows.append({"state": "WAIT_PLAN", "detection_id": det, "signal_id": sig, "symbol": route.get("symbol")})
            continue
        if BLOCKER not in [str(x) for x in plan.get("evidence_missing") or []]:
            states["SKIP_NOT_INSIDE_RESISTANCE_BLOCK"] += 1
            rows.append({"state": "SKIP_NOT_INSIDE_RESISTANCE_BLOCK", "detection_id": det, "signal_id": sig, "symbol": route.get("symbol")})
            continue
        signal = refresh_module._select_signal(signal_roots, signal_id=sig)
        if signal is None:
            states["WAIT_SIGNAL"] += 1
            rows.append({"state": "WAIT_SIGNAL", "detection_id": det, "signal_id": sig, "symbol": route.get("symbol")})
            continue
        identity_errors = refresh_module._identity_errors(route, signal)
        if identity_errors:
            contradictions += 1
            states["REJECT_SIGNAL_IDENTITY"] += 1
            rows.append({"state": "REJECT_SIGNAL_IDENTITY", "detection_id": det, "signal_id": sig, "symbol": route.get("symbol"), "errors": identity_errors})
            continue
        early = _load(early_root / f"{det}.json")
        if early is None:
            states["WAIT_EARLY_REGISTRATION"] += 1
            rows.append({"state": "WAIT_EARLY_REGISTRATION", "detection_id": det, "signal_id": sig, "symbol": route.get("symbol")})
            continue
        macro = _load(macro_root / f"{det}.json")
        replay_plan, geometry = refresh_module.build_refresh_plan(
            route,
            signal,
            early,
            macro,
            geometry_module=geometry_module,
            planner_module=planner_module,
            client=client,
        )
        evidence = evaluate(route=route, signal=signal, persisted_plan=plan, replay_plan=replay_plan, geometry=geometry)
        name = f"{det}__{sig}__{route.get('provenance_sha256')}__{evidence['geometry_snapshot_sha256']}.json"
        evidence_path = output_root / "evidence" / name
        _atomic_json(evidence_path, evidence, immutable=True)
        state = evidence["verdict"]
        states[state] += 1
        contradictions += int(state == "CAUSAL_BLOCK_CONTRADICTION")
        rows.append({
            "state": state,
            "detection_id": det,
            "signal_id": sig,
            "symbol": route.get("symbol"),
            "evidence_path": str(evidence_path),
            "audit_sha256": evidence.get("audit_sha256"),
            "geometry_snapshot_sha256": evidence.get("geometry_snapshot_sha256"),
            "blocking_zone_id": (evidence.get("blocking_resistance") or {}).get("zone_id"),
            "blocking_timeframe": (evidence.get("blocking_resistance") or {}).get("timeframe"),
            "entry_reference": evidence.get("entry_reference"),
            "errors": evidence.get("integrity_errors"),
        })

    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "observed_at": _iso(now),
        "integrity": "FAIL" if contradictions else "PASS",
        "integrity_errors": sorted({str(e) for row in rows for e in (row.get("errors") or [])}),
        "source_p3_observed_at": p3.get("observed_at"),
        "refresh_observer_sha256": refresh_sha256,
        "route_count": len(rows),
        "confirmed_count": sum(1 for row in rows if row.get("state") == "CAUSAL_BLOCK_CONFIRMED"),
        "contradiction_count": contradictions,
        "state_counts": dict(sorted(states.items())),
        "rows": rows,
        **SAFETY,
    }
    summary["snapshot_sha256"] = _sha({k: v for k, v in summary.items() if k != "snapshot_sha256"})
    _atomic_json(output_root / "latest.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--p3-latest", type=Path, default=DEFAULT_P3)
    parser.add_argument("--signal-root", type=Path, action="append")
    parser.add_argument("--early-root", type=Path, default=DEFAULT_EARLY_ROOT)
    parser.add_argument("--macro-root", type=Path, default=DEFAULT_MACRO_ROOT)
    parser.add_argument("--plan-root", type=Path, default=DEFAULT_PLAN_ROOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    args = parser.parse_args()
    try:
        result = run_audit(
            p3_path=args.p3_latest,
            signal_roots=tuple(args.signal_root or DEFAULT_SIGNAL_ROOTS),
            early_root=args.early_root,
            macro_root=args.macro_root,
            plan_root=args.plan_root,
            output_root=args.output_root,
        )
    except Exception as exc:
        result = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "observed_at": _iso(datetime.now(UTC)),
            "integrity": "FAIL",
            "integrity_errors": [f"{type(exc).__name__}:{exc}"],
            **SAFETY,
        }
        _atomic_json(args.output_root / "latest.json", result)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0 if result.get("integrity") == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
