#!/usr/bin/env python3
"""S8 evidence-only acceptance: NEVER invoke Signal Dev run_cycle or write PAPER."""
from __future__ import annotations

import argparse
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
import sys
from typing import Any, Callable, Mapping

DEFAULT_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
READY_MODEL = "SPOT_V4_CANONICAL_READY_FEED_V1"
STRENGTH_MODEL = "SPOT_V4_FAST_STRENGTH_INGRESS_V1"
REQUEST_MODEL = "SPOT_V4_SONAR_CANONICAL_GENERATION_BRIDGE_V1"
PAPER_MODEL = "SPOT_V4_CANONICAL_SIGNAL_DEV_PAPER_V1"


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _ts(value: Any) -> datetime | None:
    try:
        result = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return (result.replace(tzinfo=UTC) if result.tzinfo is None
                else result.astimezone(UTC))
    except (ValueError, TypeError):
        return None


def _fresh(payload: Mapping[str, Any], now: datetime, seconds: int = 120) -> bool:
    at = _ts(payload.get("evaluated_at"))
    return at is not None and -5 <= (now - at).total_seconds() <= seconds


def validate_snapshot(
    *,
    ready: Mapping[str, Any],
    paper: Mapping[str, Any],
    decision: Mapping[str, Any],
    strength: Mapping[str, Any],
    request: Mapping[str, Any] | None,
    generation: Mapping[str, Any] | None,
    gate: Callable[..., Mapping[str, Any]],
    config: Any,
    now: datetime,
) -> dict[str, Any]:
    """Pure decision replay. All arguments are snapshots; no mutable stores."""
    now = now.astimezone(UTC)
    errors = []
    if ready.get("model") != READY_MODEL or ready.get("ready_owner") != "SPOT_V4_CANONICAL_BS_PLAN_READY_V1":
        errors.append("READY_FEED_CONTRACT_MISMATCH")
    if ready.get("authority_mode") != "CANONICAL_ACTIVE":
        errors.append("READY_AUTHORITY_NOT_ACTIVE")
    if strength.get("model") != STRENGTH_MODEL:
        errors.append("FAST_STRENGTH_SOURCE_MISMATCH")
    if paper.get("model") != PAPER_MODEL or paper.get("execution_effect") != "PAPER_ONLY":
        errors.append("PAPER_CONSUMER_CONTRACT_MISMATCH")
    if ready.get("live_order_change") is not False or paper.get("live_order_change") is not False:
        errors.append("LIVE_ORDER_HARD_BOUNDARY_MISMATCH")
    if getattr(config, "mode", None) != "PAPER_ENFORCE" or getattr(config, "require_sonar_actionable", None) is not True or getattr(config, "fail_closed_on_decision_missing", None) is not True:
        errors.append("FAST_GATE_NOT_EXPLICIT_FAIL_CLOSED")
    signal_rows = ready.get("signals") or []
    keys = [(r.get("opportunity_id"), r.get("generation_id"), r.get("signal_id")) for r in signal_rows]
    if len(keys) != len(set(keys)):
        errors.append("DUPLICATE_CANONICAL_READY_IDENTITY")
    if request is not None and request.get("model") != REQUEST_MODEL:
        errors.append("GENERATION_REQUEST_MODEL_MISMATCH")
    if generation is not None and generation.get("model") != "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1":
        errors.append("GENERATION_CONSUMER_MODEL_MISMATCH")

    is_fresh = _fresh(strength, now) and _fresh(decision, now)
    current_strength = {
        str(r.get("symbol") or "").upper(): r
        for r in strength.get("rows") or []
        if r.get("active") is True and r.get("episode_id") and r.get("symbol")
    } if is_fresh else {}
    already = {
        str(r.get("signal_id") or "") for scope in ("active_signals", "terminal_signals")
        for r in paper.get(scope) or [] if isinstance(r, Mapping)
    }
    latest = {}
    for row in signal_rows:
        if str(_map(row.get("plan")).get("lane") or "").upper() != "FAST":
            continue
        sym = str(row.get("symbol") or "").upper()
        at = _ts(row.get("ready_at") or row.get("decision_at"))
        if not sym or at is None:
            continue
        old = latest.get(sym)
        if old is None or at > old[0]:
            latest[sym] = (at, row)

    considered = []
    for symbol, (_, row) in sorted(latest.items()):
        if symbol not in current_strength or str(row.get("signal_id") or "") in already:
            continue
        result = gate(row, decision, fast_strength_payload=strength, now=now, config=config)
        considered.append({
            "symbol": symbol,
            "signal_id": row.get("signal_id"),
            "covered": bool(result.get("decision_id")) and not bool(
                set(result.get("reason_codes") or []).intersection({
                    "SONAR_DECISION_MISSING",
                    "SONAR_DECISION_EVALUATION_STALE",
                    "FAST_STRENGTH_EPISODE_IDENTITY_MISMATCH",
                    "FAST_STRENGTH_EPISODE_IDENTITY_MISSING",
                })
            ),
            "gate_admitted": result.get("gate_admitted") is True,
            "reason_codes": result.get("reason_codes") or [],
        })
    denominator = len(considered)
    covered = sum(bool(x["covered"]) for x in considered)
    requests_ready = int(_map(_map(request).get("counts")).get("generation_requests_ready") or 0)
    consumed = int(_map(_map(generation).get("counts")).get("sonar_generation_requests_consumed") or 0)
    request_ids = {
        str(row.get("request_id"))
        for row in _map(request).get("rows") or []
        if row.get("request_ready") is True and row.get("request_id")
    }
    consumed_ids = {
        str(_map(row.get("sonar_generation_request")).get("request_id"))
        for row in _map(generation).get("contexts") or []
        if _map(row.get("sonar_generation_request")).get("consumption_state")
        == "GENERATION_REQUEST_CONSUMED"
        and _map(row.get("sonar_generation_request")).get("request_id")
    }
    exact_consumed = sorted(request_ids.intersection(consumed_ids))
    if errors:
        status = "FAIL_CONTRACT"
    elif request is None:
        status = "WAIT_BRIDGE_NOT_DEPLOYED"
    elif not is_fresh:
        status = "WAIT_FRESH_SONAR_STRENGTH_SNAPSHOT"
    elif denominator and covered != denominator:
        status = "WAIT_CURRENT_DECISION_COVERAGE"
    elif requests_ready and (consumed == 0 or not exact_consumed):
        status = "WAIT_NATURAL_GENERATION_CONSUMPTION"
    elif not denominator and not requests_ready:
        status = "WAIT_NATURAL_ACTIONABLE_EVIDENCE"
    else:
        status = "PASS_READ_ONLY_EVIDENCE"
    return {
        "model": "SPOT_V4_SONAR_S8_READ_ONLY_ACCEPTANCE_V1",
        "status": status, "contract_errors": errors,
        "fast_source_fresh": is_fresh,
        "active_ready_denominator": denominator,
        "active_decision_covered": covered,
        "active_decision_missing": denominator - covered,
        "generation_requests_ready": requests_ready,
        "generation_requests_consumed": consumed,
        "exact_consumed_request_ids": exact_consumed,
        "latest_ready_registry": len(signal_rows),
        "candidates": considered,
        "paper_mutation": False, "telegram_mutation": False,
        "ready_mutation": False, "live_order_change": False,
    }


def _load(path: Path, required: bool = True) -> Mapping[str, Any] | None:
    if not path.exists() and not required:
        return None
    result = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(result, dict):
        raise ValueError("JSON_OBJECT_REQUIRED:" + str(path))
    return result


def _digest(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--now", type=str)
    args = parser.parse_args()
    research = args.root / "research"
    paper_root = research / "spot_v4_signal_dev_paper_v1"
    monitored = [
        paper_root / "events" / "admission.jsonl",
        paper_root / "events" / "fast_strength_first.jsonl",
        paper_root / "telegram" / "messages.json",
    ]
    before = {str(p): _digest(p) for p in monitored}
    # Core evaluator is pure: never invoke the mutable PAPER runner.
    from screener_v33.spot_v4.fast_strength_first_admission_v1 import (
        FastStrengthFirstConfig, MODE_PAPER_ENFORCE, evaluate_fast_admission
    )
    config = FastStrengthFirstConfig(
        mode=MODE_PAPER_ENFORCE, require_sonar_actionable=True,
        fail_closed_on_decision_missing=True, decision_max_age_seconds=120,
    )
    result = validate_snapshot(
        ready=_load(research / "spot_v4_canonical_bs_plan_ready_v1" / "ready_feed.json"),
        paper=_load(paper_root / "latest_status.json"),
        decision=_load(research / "spot_v4_sonar_entry_decision_v1" / "fresh_registry.json"),
        strength=_load(research / "spot_v4_fast_strength_ingress_v1" / "latest.json"),
        request=_load(research / "spot_v4_sonar_canonical_generation_bridge_v1" / "latest.json", False),
        generation=_load(research / "spot_v4_unified_generation_requalification_v1" / "latest.json", False),
        gate=evaluate_fast_admission, config=config,
        now=_ts(args.now) if args.now else datetime.now(UTC),
    )
    result["monitored_ledger_parity"] = all(before[str(p)] == _digest(p) for p in monitored)
    if not result["monitored_ledger_parity"]:
        result["status"] = "FAIL_CONCURRENT_LEDGER_CHANGE"
    print(json.dumps(result, sort_keys=True))
    return 0 if result["status"] == "PASS_READ_ONLY_EVIDENCE" else (1 if result["status"].startswith("FAIL") else 2)


if __name__ == "__main__":
    sys.exit(main())
