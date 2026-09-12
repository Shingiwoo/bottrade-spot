#!/usr/bin/env python3
from __future__ import annotations

"""Render research-only Telegram previews from Final Signal Contract V1.

No Telegram client, token, HTTP call, or send operation exists here. The
renderer is presentation-only and rejects any upstream contract that attempts
to grant READY/execution/Telegram mutation authority.
"""

import argparse
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_TELEGRAM_DRY_RUN_RENDERER_V1"
SCHEMA_VERSION = "1.0.0"
CONTRACT_MODEL = "SPOT_V4_FINAL_SIGNAL_CONTRACT_V1"


def _load(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, Mapping):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return dict(payload)


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def _sha(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def validate_contract(payload: Mapping[str, Any]) -> list[str]:
    errors: list[str] = []
    if payload.get("model") != CONTRACT_MODEL:
        errors.append("CONTRACT_MODEL_MISMATCH")
    if payload.get("integrity") != "PASS":
        errors.append("CONTRACT_INTEGRITY_NOT_PASS")
    if payload.get("status") not in {"WAIT_SAMPLE", "SHADOW_PREVIEW_AVAILABLE"}:
        errors.append("CONTRACT_STATUS_UNSUPPORTED")
    if payload.get("execution_effect") != "NONE" or payload.get("decision_effect") != "NONE":
        errors.append("CONTRACT_DECISION_OR_EXECUTION_EFFECT_UNSAFE")
    if payload.get("ready_allowed") is not False or payload.get("canonical_ready_eligible") is not False:
        errors.append("CONTRACT_READY_AUTHORITY_UNSAFE")
    if payload.get("actual_telegram_send_allowed") is not False:
        errors.append("CONTRACT_TELEGRAM_SEND_AUTHORITY_UNSAFE")
    if payload.get("selection_uses_outcome") is not False or payload.get("historical_backfill") is not False:
        errors.append("CONTRACT_CAUSALITY_UNSAFE")
    for key in (
        "production_mutation", "strategy_mutation", "ready_mutation",
        "paper_execution_mutation", "telegram_mutation", "live_order_change",
        "cohort_reset", "watermark_reset",
    ):
        if payload.get(key) is not False:
            errors.append(f"CONTRACT_{key.upper()}_UNSAFE_OR_MISSING")
    return sorted(set(errors))


def _fmt(value: Any) -> str:
    return "UNAVAILABLE_NOT_CANONICAL" if value in (None, "", []) else str(value)


def render_candidate(candidate: Mapping[str, Any]) -> tuple[str | None, list[str]]:
    errors: list[str] = []
    identity = candidate.get("identity") if isinstance(candidate.get("identity"), Mapping) else {}
    detection_id = str(identity.get("detection_id") or "")
    signal_id = str(identity.get("signal_id") or "")
    symbol = str(identity.get("symbol") or "").upper()
    cell = str(identity.get("primary_cell") or "").upper()
    provenance = str(identity.get("provenance_sha256") or "")
    contract_id = str(candidate.get("contract_id") or "")
    contract_sha = str(candidate.get("contract_sha256") or "")
    for name, value in (
        ("DETECTION_ID", detection_id), ("SIGNAL_ID", signal_id), ("SYMBOL", symbol),
        ("PRIMARY_CELL", cell), ("PROVENANCE_SHA256", provenance),
        ("CONTRACT_ID", contract_id), ("CONTRACT_SHA256", contract_sha),
    ):
        if not value:
            errors.append(f"CANDIDATE_{name}_MISSING")
    if candidate.get("ready_allowed") is not False or candidate.get("canonical_ready") is not False:
        errors.append("CANDIDATE_READY_AUTHORITY_UNSAFE")
    if candidate.get("execution_effect") != "NONE" or candidate.get("mode") != "SHADOW":
        errors.append("CANDIDATE_EXECUTION_OR_MODE_UNSAFE")
    expected = _sha({k: v for k, v in candidate.items() if k != "contract_sha256"})
    if contract_sha and contract_sha != expected:
        errors.append("CANDIDATE_CONTRACT_SHA256_MISMATCH")
    if errors:
        return None, sorted(set(errors))

    entry = candidate.get("entry_preview") if isinstance(candidate.get("entry_preview"), Mapping) else {}
    planner = candidate.get("planner") if isinstance(candidate.get("planner"), Mapping) else {}
    targets = candidate.get("targets") if isinstance(candidate.get("targets"), list) else []
    tp_text = ", ".join(str(x) for x in targets) if targets else "UNAVAILABLE_NOT_CANONICAL"
    lines = [
        "[DRY RUN] [SHADOW] BOTTRADE-SPOT",
        f"{symbol} — research preview only",
        f"Signal: {signal_id}",
        f"Detection: {detection_id}",
        f"Lane/Strategy: {_fmt(candidate.get('lane'))} / {_fmt(candidate.get('strategy'))}",
        f"Matrix cell: {cell}",
        f"Entry preview: {_fmt(entry.get('price'))} @ {_fmt(entry.get('at'))}",
        f"Entry source/type: {_fmt(entry.get('source'))} / {_fmt(planner.get('entry_type'))}",
        f"Rise Profile: {_fmt(candidate.get('rise_profile'))}",
        f"SL: {_fmt(candidate.get('stop_loss'))}",
        f"TP: {tp_text}",
        f"Exit Profile: {_fmt(candidate.get('exit_profile'))}",
        f"Runner: {_fmt(candidate.get('runner_policy'))}",
        "READY: NO — SHADOW ONLY",
        f"Contract: {contract_id}",
        f"Provenance: {provenance[:16]}…",
    ]
    return "\n".join(lines), []


def build(contract: Mapping[str, Any], *, observed_at: str | None = None) -> dict[str, Any]:
    errors = validate_contract(contract)
    messages: list[dict[str, Any]] = []
    candidate_errors: list[str] = []
    if not errors:
        for raw in contract.get("candidates") or []:
            if not isinstance(raw, Mapping):
                candidate_errors.append("CONTRACT_CANDIDATE_INVALID")
                continue
            text, item_errors = render_candidate(raw)
            candidate_errors.extend(item_errors)
            if text is not None:
                messages.append({
                    "contract_id": raw.get("contract_id"),
                    "contract_sha256": raw.get("contract_sha256"),
                    "message": text,
                    "message_sha256": _sha(text),
                })

    if errors or candidate_errors:
        status = "INTEGRITY_FAIL"
    elif not messages:
        status = "WAIT_SAMPLE"
    else:
        status = "DRY_RUN_PREVIEW_AVAILABLE"

    result: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "observed_at": observed_at or datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "status": status,
        "integrity": "PASS" if status != "INTEGRITY_FAIL" else "FAIL",
        "integrity_errors": sorted(set(errors + candidate_errors)),
        "source_contract_observed_at": contract.get("observed_at"),
        "source_contract_snapshot_sha256": contract.get("snapshot_sha256"),
        "source_contract_sha256": _sha(contract),
        "message_count": len(messages),
        "messages": messages,
        "presentation_mode": "TELEGRAM_DRY_RUN_ONLY",
        "actual_send_allowed": False,
        "telegram_client_present": False,
        "network_send": False,
        "decision_effect": "NONE",
        "execution_effect": "NONE",
        "ready_allowed": False,
        "canonical_ready_eligible": False,
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "paper_execution_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "cohort_reset": False,
        "watermark_reset": False,
        "historical_backfill": False,
        "selection_uses_outcome": False,
    }
    result["snapshot_sha256"] = _sha({k: v for k, v in result.items() if k not in {"observed_at", "snapshot_sha256"}})
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--contract", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = build(_load(args.contract))
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 2 if result["status"] == "INTEGRITY_FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
