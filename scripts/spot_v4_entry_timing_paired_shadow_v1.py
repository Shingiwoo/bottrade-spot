#!/usr/bin/env python3
from __future__ import annotations

"""Collect immutable causal entry-timing pairs from native Spot V4 paper signals.

Read-only research sidecar. The collector never reconstructs CHoCH/BOS from
historical candles. A signal is eligible only when it already carries native
SPOT_V4_STRUCTURE_PROVENANCE_OBSERVABILITY_V1 evidence and an explicit
FAST/MEDIUM lane (directly or in provenance identity).
"""

import argparse
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
import sys
from typing import Any, Mapping

APP_ROOT = Path(__file__).resolve().parents[1]
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from screener_v33.spot_v4.entry_timing_paired_shadow_v1 import (
    ELIGIBLE_LANES,
    build_entry_timing_pair,
)

MODEL = "SPOT_V4_ENTRY_TIMING_PAIRED_SHADOW_COLLECTOR_V1"
EXECUTION_EFFECT = "NONE"
DEFAULT_SIGNAL_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_multi_strategy_paper_v1")
DEFAULT_OUTPUT_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_entry_timing_paired_shadow_v1")


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    try:
        parsed = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _iso(value: Any) -> str | None:
    stamp = _ts(value)
    return stamp.isoformat().replace("+00:00", "Z") if stamp is not None else None


def _load(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return dict(raw) if isinstance(raw, Mapping) else None


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def _atomic_create(path: Path, payload: Mapping[str, Any]) -> tuple[bool, str]:
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2, default=str) + "\n"
    digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
    if path.exists():
        existing = path.read_text(encoding="utf-8")
        if existing == body:
            return False, digest
        raise RuntimeError(f"IMMUTABLE_PAIR_COLLISION:{path.name}")
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_text(body, encoding="utf-8")
    tmp.replace(path)
    return True, digest


def _explicit_lane(signal: Mapping[str, Any], provenance: Mapping[str, Any]) -> str | None:
    candidates: list[Any] = [signal.get("lane"), signal.get("mode")]
    identity = provenance.get("identity") if isinstance(provenance.get("identity"), Mapping) else {}
    candidates.extend([identity.get("lane"), identity.get("mode")])
    matrix_cell = identity.get("matrix_cell") or identity.get("strategy_cell")
    if matrix_cell:
        prefix = str(matrix_cell).upper().split("_", 1)[0]
        candidates.append(prefix)
    for raw in candidates:
        value = str(raw or "").upper()
        if value in {"FAST", "MEDIUM", "SWING"}:
            return value
    return None


def _identity(signal: Mapping[str, Any], provenance: Mapping[str, Any]) -> dict[str, Any]:
    p_identity = provenance.get("identity") if isinstance(provenance.get("identity"), Mapping) else {}
    return {
        "signal_id": signal.get("signal_id"),
        "symbol": signal.get("symbol"),
        "detection_id": signal.get("detection_id") or p_identity.get("detection_id"),
        "generation_id": signal.get("generation_id") or p_identity.get("generation_id"),
        "strategy_id": signal.get("strategy_id") or p_identity.get("strategy_id"),
        "strategy_version": signal.get("strategy_version"),
        "matrix_cell": p_identity.get("matrix_cell") or p_identity.get("strategy_cell"),
    }


def build_one(signal: Mapping[str, Any]) -> dict[str, Any]:
    provenance = signal.get("structure_provenance")
    if not isinstance(provenance, Mapping):
        raise ValueError("MISSING_NATIVE_STRUCTURE_PROVENANCE")
    if provenance.get("model") != "SPOT_V4_STRUCTURE_PROVENANCE_OBSERVABILITY_V1":
        raise ValueError("UNSUPPORTED_STRUCTURE_PROVENANCE_MODEL")

    lane = _explicit_lane(signal, provenance)
    if lane is None:
        raise ValueError("EXPLICIT_LANE_MISSING")

    decision_at = signal.get("decision_at") or provenance.get("decision_at")
    if _ts(decision_at) is None:
        raise ValueError("DECISION_TIMESTAMP_INVALID")

    # No 1h context is reconstructed here. It remains empty/non-blocking until
    # a native point-in-time 1h context payload is attached upstream.
    pair = build_entry_timing_pair(
        lane=lane,
        decision_at=decision_at,
        structure_provenance=provenance,
        factual_entry_at=signal.get("decision_at"),
        factual_entry_price=signal.get("entry_reference"),
        factual_secondary_at=provenance.get("secondary_confirmation_at"),
        factual_secondary_price=provenance.get("secondary_confirmation_price"),
        factual_ready_at=signal.get("ready_at") or signal.get("decision_at"),
        factual_fill_at=signal.get("fill_at"),
        factual_fill_price=signal.get("fill_price"),
        context_1h=None,
        identity=_identity(signal, provenance),
    )
    pair["collector_model"] = MODEL
    pair["source_signal_state_is_read_only"] = True
    pair["source_signal_sha256"] = hashlib.sha256(_canonical(signal).encode("utf-8")).hexdigest()
    return pair


def run(
    *,
    signal_root: Path,
    output_root: Path,
    signal_id: str | None = None,
    forward_not_before: datetime | None = None,
) -> dict[str, Any]:
    files = sorted((signal_root / "signals").glob("MSP-*.json"))
    if signal_id:
        files = [signal_root / "signals" / f"{signal_id}.json"]

    created = reused = skipped_pre_forward = skipped_missing_provenance = 0
    skipped_missing_lane = skipped_out_of_scope = skipped_evidence_missing = 0
    invalid_json = 0
    errors: list[dict[str, Any]] = []
    observations: list[dict[str, Any]] = []
    cutoff = _ts(forward_not_before) if forward_not_before is not None else None

    for path in files:
        signal = _load(path)
        if signal is None:
            invalid_json += 1
            errors.append({"file": str(path), "error": "SIGNAL_JSON_INVALID"})
            continue
        sid = str(signal.get("signal_id") or path.stem)
        decision = _ts(signal.get("decision_at"))
        if cutoff is not None and (decision is None or decision < cutoff):
            skipped_pre_forward += 1
            continue

        provenance = signal.get("structure_provenance")
        if not isinstance(provenance, Mapping):
            skipped_missing_provenance += 1
            continue
        lane = _explicit_lane(signal, provenance)
        if lane is None:
            skipped_missing_lane += 1
            continue
        if lane not in ELIGIBLE_LANES:
            skipped_out_of_scope += 1
            continue

        pair_path = output_root / "pairs" / f"{sid}.json"
        try:
            if pair_path.is_file():
                payload = _load(pair_path)
                if payload is None:
                    raise RuntimeError("EXISTING_PAIR_JSON_INVALID")
                reused += 1
                observations.append({
                    "signal_id": sid,
                    "symbol": signal.get("symbol"),
                    "created": False,
                    "state": (payload.get("alternative") or {}).get("state"),
                    "pair_sha256": hashlib.sha256(pair_path.read_bytes()).hexdigest(),
                })
                continue

            payload = build_one(signal)
            state = str((payload.get("alternative") or {}).get("state") or "")
            if state != "ENTRY_WINDOW_OPEN":
                skipped_evidence_missing += 1
                continue
            made, digest = _atomic_create(pair_path, payload)
            created += int(made)
            reused += int(not made)
            observations.append({
                "signal_id": sid,
                "symbol": signal.get("symbol"),
                "created": made,
                "state": state,
                "pair_sha256": digest,
                "entry_improvement_pct_long": (payload.get("comparison") or {}).get("entry_improvement_pct_long"),
                "timing_lead_seconds": (payload.get("comparison") or {}).get("timing_lead_seconds"),
            })
        except ValueError as exc:
            reason = str(exc)
            if reason == "MISSING_NATIVE_STRUCTURE_PROVENANCE":
                skipped_missing_provenance += 1
            elif reason == "EXPLICIT_LANE_MISSING":
                skipped_missing_lane += 1
            else:
                errors.append({"signal_id": sid, "symbol": signal.get("symbol"), "error": f"ValueError:{reason}"})
        except Exception as exc:
            errors.append({"signal_id": sid, "symbol": signal.get("symbol"), "error": f"{type(exc).__name__}:{exc}"})

    summary = {
        "model": MODEL,
        "execution_effect": EXECUTION_EFFECT,
        "generated_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "forward_not_before": _iso(cutoff) if cutoff is not None else None,
        "created": created,
        "reused": reused,
        "skipped_pre_forward_start": skipped_pre_forward,
        "skipped_missing_native_provenance": skipped_missing_provenance,
        "skipped_missing_explicit_lane": skipped_missing_lane,
        "skipped_lane_out_of_scope": skipped_out_of_scope,
        "skipped_alternative_evidence_missing": skipped_evidence_missing,
        "invalid_json": invalid_json,
        "errors": errors,
        "observations": observations,
        "safety": {
            "production_mutation": False,
            "strategy_mutation": False,
            "ready_mutation": False,
            "paper_execution_mutation": False,
            "telegram_mutation": False,
            "live_order_change": False,
            "historical_structure_reconstruction": False,
        },
    }
    output_root.mkdir(parents=True, exist_ok=True)
    (output_root / "latest_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8"
    )
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--signal-root", type=Path, default=DEFAULT_SIGNAL_ROOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--signal-id")
    parser.add_argument("--forward-not-before", help="UTC/ISO activation watermark; older signals are ignored")
    args = parser.parse_args()
    cutoff = _ts(args.forward_not_before) if args.forward_not_before else None
    summary = run(
        signal_root=args.signal_root,
        output_root=args.output_root,
        signal_id=args.signal_id,
        forward_not_before=cutoff,
    )
    print("MODEL=" + MODEL)
    print("EXECUTION_EFFECT=NONE")
    print(f"CREATED={summary['created']}")
    print(f"REUSED={summary['reused']}")
    print(f"SKIPPED_MISSING_NATIVE_PROVENANCE={summary['skipped_missing_native_provenance']}")
    print(f"SKIPPED_MISSING_EXPLICIT_LANE={summary['skipped_missing_explicit_lane']}")
    print(f"SKIPPED_LANE_OUT_OF_SCOPE={summary['skipped_lane_out_of_scope']}")
    print(f"SKIPPED_ALTERNATIVE_EVIDENCE_MISSING={summary['skipped_alternative_evidence_missing']}")
    print(f"ERROR_COUNT={len(summary['errors'])}")
    print("HISTORICAL_STRUCTURE_RECONSTRUCTION=NO")
    print("READY_MUTATION=NO")
    print("PAPER_EXECUTION_MUTATION=NO")
    print("TELEGRAM_MUTATION=NO")
    print("LIVE_ORDER_CHANGE=NO")
    return 0 if not summary["errors"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
