#!/usr/bin/env python3
from __future__ import annotations

"""Network-free Telegram preview for research-only final signal contracts."""

import argparse
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_TELEGRAM_DRY_RUN_RENDERER_V1"
SCHEMA_VERSION = "1.0.0"
CONTRACT_MODEL = "SPOT_V4_FINAL_SIGNAL_CONTRACT_V1"
CONTRACT_SCHEMA = "1.0.0"
WATERMARK = "🧪 RESEARCH PREVIEW — NOT READY / DO NOT TRADE"
SAFETY_FALSE = (
    "production_mutation", "strategy_mutation", "ready_mutation",
    "paper_execution_mutation", "telegram_mutation", "live_order_change",
)


def _load(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, Mapping):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return dict(payload)


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def _sha(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _fmt(value: Any) -> str:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "-"
    if number >= 1000: return f"{number:.8f}".rstrip("0").rstrip(".")
    if number >= 1: return f"{number:.10f}".rstrip("0").rstrip(".")
    return f"{number:.12f}".rstrip("0").rstrip(".")


def _source_errors(payload: Mapping[str, Any]) -> list[str]:
    errors: list[str] = []
    if payload.get("model") != CONTRACT_MODEL: errors.append("CONTRACT_MODEL_MISMATCH")
    if payload.get("schema_version") != CONTRACT_SCHEMA: errors.append("CONTRACT_SCHEMA_MISMATCH")
    if payload.get("integrity") != "PASS": errors.append("CONTRACT_INTEGRITY_NOT_PASS")
    if payload.get("execution_effect") != "NONE": errors.append("CONTRACT_EXECUTION_EFFECT_UNSAFE")
    if payload.get("canonical_ready") is not False: errors.append("CONTRACT_CANONICAL_READY_UNSAFE")
    if payload.get("ready_allowed") is not False: errors.append("CONTRACT_READY_ALLOWED_UNSAFE")
    if payload.get("telegram_send_allowed") is not False: errors.append("CONTRACT_TELEGRAM_SEND_ALLOWED_UNSAFE")
    if payload.get("historical_backfill") is not False: errors.append("CONTRACT_HISTORICAL_BACKFILL_UNSAFE")
    if payload.get("selection_uses_outcome") is not False: errors.append("CONTRACT_OUTCOME_SELECTION_UNSAFE")
    for key in SAFETY_FALSE:
        if payload.get(key) is not False: errors.append(f"CONTRACT_{key.upper()}_UNSAFE_OR_MISSING")
    return errors


def render_contract(contract: Mapping[str, Any]) -> str:
    if contract.get("canonical_ready") is not False or contract.get("ready_allowed") is not False:
        raise ValueError("CONTRACT_AUTHORITY_UNSAFE")
    if contract.get("telegram_send_allowed") is not False or contract.get("execution_effect") != "NONE":
        raise ValueError("CONTRACT_TELEGRAM_OR_EXECUTION_UNSAFE")
    identity = contract.get("identity") if isinstance(contract.get("identity"), Mapping) else {}
    entry = contract.get("entry_plan") if isinstance(contract.get("entry_plan"), Mapping) else {}
    trigger = contract.get("trigger") if isinstance(contract.get("trigger"), Mapping) else {}
    symbol = str(identity.get("symbol") or "")
    signal_id = str(identity.get("signal_id") or "")
    targets = entry.get("targets") if isinstance(entry.get("targets"), list) else []
    if not symbol or not signal_id: raise ValueError("CONTRACT_IDENTITY_INCOMPLETE")
    if not targets: raise ValueError("CONTRACT_TARGETS_REQUIRED")
    lines = [
        WATERMARK, "", f"${symbol}", "LONG — SPOT — RESEARCH ONLY", "",
        f"Signal: {signal_id}", f"Lane: {identity.get('lane') or '-'}",
        f"Strategy: {identity.get('strategy') or identity.get('strategy_family') or '-'}",
        f"Entry: {_fmt(entry.get('entry_reference'))}",
        f"Invalid / SL: {_fmt(entry.get('invalidation_price'))}",
    ]
    for target in targets:
        if isinstance(target, Mapping): lines.append(f"{target.get('label') or 'TP'}: {_fmt(target.get('price'))}")
    lines.extend([
        "", f"Risk: {_fmt(entry.get('risk_pct'))}%", f"R:R TP1: 1:{_fmt(entry.get('rr_tp1'))}",
        f"Trigger TF: {trigger.get('trigger_timeframe') or '-'}", f"Trigger: {trigger.get('trigger_type') or '-'}",
        f"Trigger at: {trigger.get('trigger_at') or '-'}", "", "Status: 🧪 DRY-RUN PREVIEW",
        "Telegram send: BLOCKED", "Canonical READY: FALSE",
    ])
    text = "\n".join(lines)
    if "🔥 SIAP ENTRY" in text: raise ValueError("CANONICAL_READY_TOPIC_FORBIDDEN")
    return text


def build(payload: Mapping[str, Any], *, observed_at: str | None = None) -> dict[str, Any]:
    errors = _source_errors(payload)
    previews: list[dict[str, Any]] = []
    if not errors and payload.get("status") == "CONTRACT_READY_RESEARCH":
        for contract in payload.get("contracts") or []:
            if not isinstance(contract, Mapping):
                errors.append("CONTRACT_ITEM_INVALID"); continue
            try: text = render_contract(contract)
            except ValueError as exc:
                errors.append(str(exc)); continue
            identity = contract.get("identity") if isinstance(contract.get("identity"), Mapping) else {}
            previews.append({
                "signal_id": identity.get("signal_id"), "symbol": identity.get("symbol"),
                "contract_sha256": contract.get("contract_sha256"), "preview_text": text,
                "preview_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
            })
    if errors: status = "INTEGRITY_FAIL"
    elif payload.get("status") in {"WAIT_SAMPLE", "WAIT_ACCEPTANCE"}: status = "WAIT_SAMPLE"
    elif payload.get("status") == "CONTRACT_READY_RESEARCH" and previews: status = "PREVIEW_READY"
    elif payload.get("status") == "CONTRACT_READY_RESEARCH": status = "NO_RENDER"
    else: status = "WAIT_SAMPLE"
    result = {
        "model": MODEL, "schema_version": SCHEMA_VERSION,
        "observed_at": observed_at or datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "status": status, "integrity": "FAIL" if status == "INTEGRITY_FAIL" else "PASS",
        "integrity_errors": sorted(set(errors)), "source_contract_snapshot_sha256": payload.get("snapshot_sha256"),
        "preview_count": len(previews), "previews": previews, "network_client_imported": False,
        "telegram_send_allowed": False, "canonical_ready": False, "ready_allowed": False,
        "execution_effect": "NONE", "historical_backfill": False, "selection_uses_outcome": False,
        "production_mutation": False, "strategy_mutation": False, "ready_mutation": False,
        "paper_execution_mutation": False, "telegram_mutation": False, "live_order_change": False,
    }
    result["snapshot_sha256"] = _sha({k: v for k, v in result.items() if k not in {"observed_at", "snapshot_sha256"}})
    return result


def _atomic_write(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--contract", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = build(_load(args.contract))
    _atomic_write(args.output, result)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 2 if result["status"] == "INTEGRITY_FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
