#!/usr/bin/env python3
from __future__ import annotations

"""Causal SWING timing adapter between P3 and P4 shadow intake.

V1 deliberately does not invent 1H/4H structure. Current native provenance
carries 5m/15m structural channels, while point-in-time 1H/4H evidence exists
as macro/relative-strength context. Therefore V1 requires causal HTF context,
then requires a closed 15m CHOCH->BOS sequence and a native entry trigger at or
after that 15m BOS. It never fetches market data and never creates READY.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_SWING_TIMING_ADAPTER_V1"
SCHEMA_VERSION = "1.0.0"
P3_MODEL = "SPOT_V4_CAUSAL_PROVENANCE_GATE_V1"
P3_PASS_STATE = "PROVENANCE_GATE_PASS_SHADOW"
PROVENANCE_MODEL = "SPOT_V4_STRUCTURE_PROVENANCE_OBSERVABILITY_V1"
MACRO_MODEL = "SPOT_V4_MACRO_CONTEXT_SHADOW_V1"
EXECUTION_EFFECT = "NONE"

SAFETY_FLAGS = (
    "production_mutation",
    "strategy_mutation",
    "ready_mutation",
    "paper_execution_mutation",
    "telegram_mutation",
    "live_order_change",
)


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        result = value
    else:
        try:
            result = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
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
    return hashlib.sha256(_canonical(value).encode()).hexdigest()


def _load(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return dict(raw) if isinstance(raw, Mapping) else None


def _explicit_false(payload: Mapping[str, Any], key: str) -> bool:
    return key not in payload or payload.get(key) is False


def validate_p3(payload: Mapping[str, Any]) -> list[str]:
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
    for key in SAFETY_FLAGS:
        if not _explicit_false(payload, key):
            errors.append(f"P3_{key.upper()}_UNSAFE")
    if not isinstance(payload.get("routes"), list):
        errors.append("P3_ROUTES_INVALID")
    return sorted(set(errors))


def _channel(provenance: Mapping[str, Any], tf: str) -> Mapping[str, Any] | None:
    for raw in provenance.get("channels") or []:
        if isinstance(raw, Mapping) and str(raw.get("timeframe") or "").lower() == tf.lower():
            return raw
    return None


def _event(raw: Any, *, cutoff: datetime) -> dict[str, Any] | None:
    if not isinstance(raw, Mapping):
        return None
    at = _ts(raw.get("event_at"))
    if at is None or at > cutoff:
        return None
    return dict(raw)


def _route_base(route: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "symbol": str(route.get("symbol") or "").upper(),
        "detection_id": str(route.get("detection_id") or ""),
        "signal_id": str(route.get("signal_id") or ""),
        "primary_cell": str(route.get("primary_cell") or "").upper(),
        "primary_lane": str(route.get("primary_lane") or "").upper(),
        "primary_strategy": str(route.get("primary_strategy") or "").upper(),
        "p3_provenance_sha256": str(route.get("provenance_sha256") or ""),
        "p3_p4_shadow_eligible": route.get("p4_shadow_eligible") is True,
        "execution_effect": "NONE",
        "ready_allowed": False,
        "canonical_ready_eligible": False,
        "swing_timing_reviewable": False,
        "errors": [],
    }


def _validate_provenance(prov: Mapping[str, Any], *, base: Mapping[str, Any]) -> list[str]:
    errors: list[str] = []
    if prov.get("model") != PROVENANCE_MODEL:
        errors.append("PROVENANCE_MODEL_MISMATCH")
    if str(prov.get("schema_version") or "") != "1.1.0":
        errors.append("PROVENANCE_SCHEMA_1_1_REQUIRED")
    if prov.get("native_forward_observability") is not True:
        errors.append("NATIVE_FORWARD_OBSERVABILITY_REQUIRED")
    if prov.get("historical_reconstruction") is not False:
        errors.append("HISTORICAL_RECONSTRUCTION_FORBIDDEN")
    if prov.get("selection_uses_outcome") is not False:
        errors.append("PROVENANCE_OUTCOME_SELECTION_UNSAFE")
    if prov.get("execution_effect") != "NONE":
        errors.append("PROVENANCE_EXECUTION_EFFECT_UNSAFE")
    identity = prov.get("identity") if isinstance(prov.get("identity"), Mapping) else {}
    if str(identity.get("detection_id") or "") != base["detection_id"]:
        errors.append("PROVENANCE_DETECTION_IDENTITY_MISMATCH")
    if str(identity.get("symbol") or "").upper() != base["symbol"]:
        errors.append("PROVENANCE_SYMBOL_IDENTITY_MISMATCH")
    expected = base["p3_provenance_sha256"]
    actual = str(prov.get("provenance_sha256") or _sha(prov))
    if not expected:
        errors.append("P3_PROVENANCE_SHA256_MISSING")
    elif actual != expected:
        errors.append("PROVENANCE_SHA256_MISMATCH")
    return sorted(set(errors))


def _validate_macro(macro: Mapping[str, Any], *, base: Mapping[str, Any], decision: datetime) -> tuple[list[str], dict[str, Any]]:
    errors: list[str] = []
    if macro.get("model") != MACRO_MODEL:
        errors.append("MACRO_MODEL_MISMATCH")
    if str(macro.get("detection_id") or "") != base["detection_id"]:
        errors.append("MACRO_DETECTION_IDENTITY_MISMATCH")
    if str(macro.get("symbol") or "").upper() != base["symbol"]:
        errors.append("MACRO_SYMBOL_IDENTITY_MISMATCH")
    if macro.get("context_complete") is not True:
        errors.append("MACRO_CONTEXT_INCOMPLETE")
    if macro.get("execution_effect") != "NONE":
        errors.append("MACRO_EXECUTION_EFFECT_UNSAFE")
    for key in ("production_mutation", "strategy_mutation", "ready_mutation", "telegram_mutation"):
        if macro.get(key) is not False:
            errors.append(f"MACRO_{key.upper()}_UNSAFE")

    rs = macro.get("relative_strength") if isinstance(macro.get("relative_strength"), Mapping) else {}
    if rs.get("relative_strength_complete") is not True:
        errors.append("HTF_RELATIVE_STRENGTH_INCOMPLETE")
    cutoff = _ts(rs.get("coin_closed_bar_cutoff_at"))
    detection = _ts(macro.get("detection_executable_fill_at") or macro.get("first_discovered_at"))
    if cutoff is None:
        errors.append("HTF_CLOSED_BAR_CUTOFF_MISSING")
    elif cutoff > decision:
        errors.append("HTF_CONTEXT_AFTER_SWING_DECISION")
    if detection is not None and cutoff is not None and cutoff > detection:
        errors.append("HTF_CONTEXT_AFTER_DETECTION")

    fields = {
        "coin_ret_1h_pct": rs.get("coin_ret_1h_pct"),
        "coin_ret_4h_pct": rs.get("coin_ret_4h_pct"),
        "rs_1h_vs_btc_pp": rs.get("coin_vs_btc_1h_pct_points"),
        "rs_4h_vs_btc_pp": rs.get("coin_vs_btc_4h_pct_points"),
    }
    for key, value in fields.items():
        if not isinstance(value, (int, float)):
            errors.append(f"HTF_CONTEXT_{key.upper()}_MISSING")
    snapshot = {
        "mode": "POINT_IN_TIME_CONTEXT_ONLY_NO_NATIVE_1H4H_STRUCTURE",
        "coin_closed_bar_cutoff_at": _iso(cutoff),
        **fields,
        "macro_regime": macro.get("macro_regime"),
        "btc_stress_state": (macro.get("btc") or {}).get("btc_stress_state") if isinstance(macro.get("btc"), Mapping) else None,
    }
    return sorted(set(errors)), snapshot


def evaluate_route(
    route: Mapping[str, Any], *, signal_dir: Path, macro_root: Path, observed_at: datetime
) -> dict[str, Any]:
    result = _route_base(route)
    if route.get("p4_shadow_eligible") is not True:
        result["state"] = "UPSTREAM_BLOCKED"
        result["upstream_reason"] = route.get("state")
        return result
    if result["primary_lane"] != "SWING":
        result["state"] = "OUT_OF_SCOPE_NON_SWING"
        return result

    route_errors: list[str] = []
    if route.get("state") != P3_PASS_STATE:
        route_errors.append("P3_ROUTE_STATE_NOT_PASS")
    if route.get("p2_promotable") is not True:
        route_errors.append("P3_ROUTE_P2_PROMOTABLE_REQUIRED")
    if route.get("ready_allowed") is not False:
        route_errors.append("P3_ROUTE_READY_ALLOWED_UNSAFE")
    if route.get("execution_effect") != "NONE":
        route_errors.append("P3_ROUTE_EXECUTION_EFFECT_UNSAFE")
    if not result["primary_cell"].startswith("SWING_"):
        route_errors.append("P3_SWING_CELL_REQUIRED")
    for name in ("symbol", "detection_id", "signal_id", "primary_cell", "primary_strategy"):
        if not result[name]:
            route_errors.append(f"P3_ROUTE_{name.upper()}_MISSING")
    if route_errors:
        result["state"] = "SWING_TIMING_REJECTED_UPSTREAM_CONTRACT"
        result["errors"] = sorted(set(route_errors))
        return result

    signal = _load(signal_dir / f"{result['signal_id']}.json")
    if signal is None:
        result["state"] = "SWING_TIMING_WAIT_SIGNAL_ARTIFACT"
        return result
    if str(signal.get("signal_id") or "") != result["signal_id"] or str(signal.get("symbol") or "").upper() != result["symbol"]:
        result["state"] = "SWING_TIMING_REJECTED_SIGNAL_IDENTITY"
        result["errors"] = ["SIGNAL_IDENTITY_MISMATCH"]
        return result
    prov = signal.get("structure_provenance")
    if not isinstance(prov, Mapping):
        result["state"] = "SWING_TIMING_WAIT_NATIVE_PROVENANCE"
        return result
    prov_errors = _validate_provenance(prov, base=result)
    if prov_errors:
        result["state"] = "SWING_TIMING_REJECTED_PROVENANCE_CONTRACT"
        result["errors"] = prov_errors
        return result

    decision = _ts(prov.get("decision_at"))
    if decision is None or decision > observed_at:
        result["state"] = "SWING_TIMING_REJECTED_DECISION_TIMESTAMP"
        result["errors"] = ["PROVENANCE_DECISION_TIMESTAMP_INVALID"]
        return result

    macro = _load(macro_root / "registrations" / f"{result['detection_id']}.json")
    if macro is None:
        result["state"] = "SWING_TIMING_WAIT_HTF_CONTEXT"
        return result
    macro_errors, htf = _validate_macro(macro, base=result, decision=decision)
    result["htf_context"] = htf
    if macro_errors:
        result["state"] = "SWING_TIMING_REJECTED_HTF_CONTEXT_CONTRACT"
        result["errors"] = macro_errors
        return result

    ch15 = _channel(prov, "15m")
    if ch15 is None:
        result["state"] = "SWING_TIMING_WAIT_15M_STRUCTURE"
        result["wait_reasons"] = ["MISSING_15M_STRUCTURE_CHANNEL"]
        return result
    choch = _event(ch15.get("bullish_choch"), cutoff=decision)
    bos = _event(ch15.get("bullish_bos_after_choch"), cutoff=decision)
    reasons: list[str] = []
    if choch is None:
        reasons.append("MISSING_CAUSAL_15M_CHOCH")
    if bos is None:
        reasons.append("MISSING_CAUSAL_15M_BOS")
    if reasons:
        result["state"] = "SWING_TIMING_WAIT_15M_STRUCTURE"
        result["wait_reasons"] = reasons
        return result
    choch_at = _ts(choch.get("event_at")); bos_at = _ts(bos.get("event_at"))
    if choch_at is None or bos_at is None or not choch_at < bos_at:
        result["state"] = "SWING_TIMING_REJECTED_15M_STRUCTURE_ORDER"
        result["errors"] = ["INVALID_15M_CHOCH_BOS_ORDER"]
        return result
    result["structure_15m"] = {
        "owner_tf": "15m", "structure_type": "BULLISH_CHOCH_THEN_BOS",
        "choch_at": _iso(choch_at), "choch_price": choch.get("price"), "choch_event_id": choch.get("event_id"),
        "bos_at": _iso(bos_at), "bos_price": bos.get("price"), "bos_event_id": bos.get("event_id"),
    }

    trigger_at = _ts(prov.get("entry_trigger_at"))
    trigger_tf = str(prov.get("entry_trigger_tf") or "").lower()
    if trigger_at is None:
        result["state"] = "SWING_TIMING_WAIT_NATIVE_TRIGGER"
        result["wait_reasons"] = ["ENTRY_TRIGGER_AT_MISSING"]
        return result
    if trigger_at < bos_at:
        result["state"] = "SWING_TIMING_WAIT_TRIGGER_AFTER_15M_STRUCTURE"
        result["wait_reasons"] = ["NATIVE_TRIGGER_PRECEDES_15M_BOS"]
        return result
    if trigger_tf not in {"5m", "15m"}:
        result["state"] = "SWING_TIMING_WAIT_SUPPORTED_TRIGGER_TF"
        result["wait_reasons"] = ["SWING_TRIGGER_TF_MUST_BE_5M_OR_15M"]
        return result

    result["candidate_entry"] = {
        "candidate_entry_at": _iso(trigger_at),
        "candidate_entry_price": prov.get("entry_trigger_price"),
        "candidate_entry_source": "NATIVE_PROVENANCE_TRIGGER_AFTER_15M_BOS",
        "entry_trigger_tf": trigger_tf,
        "entry_trigger_type": prov.get("entry_trigger_type"),
        "entry_trigger_event_id": prov.get("entry_trigger_event_id"),
    }
    result["state"] = "SWING_TIMING_ENTRY_WINDOW_OPEN"
    result["swing_timing_reviewable"] = True
    return result


def run_adapter(
    p3_payload: Mapping[str, Any], *, signal_dir: Path, macro_root: Path, observed_at: Any | None = None
) -> dict[str, Any]:
    now = _ts(observed_at) or datetime.now(UTC)
    p3_errors = validate_p3(p3_payload)
    routes: list[dict[str, Any]] = []
    if not p3_errors:
        for raw in p3_payload.get("routes", []):
            if not isinstance(raw, Mapping):
                routes.append({"state":"SWING_TIMING_REJECTED_UPSTREAM_CONTRACT","errors":["P3_ROUTE_INVALID"],"swing_timing_reviewable":False,"execution_effect":"NONE","ready_allowed":False})
                continue
            routes.append(evaluate_route(raw, signal_dir=signal_dir, macro_root=macro_root, observed_at=now))
    states = Counter(str(r.get("state") or "UNKNOWN") for r in routes)
    rejects = sum(1 for r in routes if "REJECTED" in str(r.get("state") or ""))
    output = {
        "model": MODEL, "schema_version": SCHEMA_VERSION, "observed_at": _iso(now),
        "integrity": "PASS" if not p3_errors and rejects == 0 else "FAIL",
        "integrity_errors": p3_errors,
        "execution_effect": "NONE", "production_mutation": False, "strategy_mutation": False,
        "ready_mutation": False, "paper_execution_mutation": False, "telegram_mutation": False,
        "live_order_change": False, "selection_uses_outcome": False,
        "historical_structure_reconstruction": False, "market_fetch": False,
        "ready_allowed": False, "canonical_ready_eligible": False,
        "source_p3_observed_at": p3_payload.get("observed_at"),
        "source_p3_gate_sha256": p3_payload.get("gate_sha256"),
        "source_p3_p4_shadow_eligible_count": p3_payload.get("p4_shadow_eligible_count"),
        "route_count": len(routes), "route_state_counts": dict(sorted(states.items())),
        "swing_timing_reviewable_count": sum(1 for r in routes if r.get("swing_timing_reviewable") is True),
        "routes": routes,
        "contract": {
            "scope": "SWING_ONLY",
            "htf_context": "POINT_IN_TIME_1H_4H_CONTEXT_ONLY__NO_NATIVE_1H4H_STRUCTURE_IN_V1",
            "timing_structure_owner": "15M_NATIVE_CLOSED_STRUCTURE",
            "entry_trigger": "NATIVE_5M_OR_15M_TRIGGER_AT_OR_AFTER_15M_BOS",
            "outcome_selection": False, "historical_reconstruction": False, "market_fetch": False,
        },
    }
    output["adapter_sha256"] = _sha(output)
    return output


def _atomic_write(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--p3-latest", required=True, type=Path)
    ap.add_argument("--signal-dir", required=True, type=Path)
    ap.add_argument("--macro-root", required=True, type=Path)
    ap.add_argument("--output", required=True, type=Path)
    args = ap.parse_args()
    p3 = _load(args.p3_latest)
    if p3 is None:
        raise SystemExit("P3_LATEST_JSON_INVALID")
    result = run_adapter(p3, signal_dir=args.signal_dir, macro_root=args.macro_root)
    _atomic_write(args.output, result)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0 if result.get("integrity") == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())