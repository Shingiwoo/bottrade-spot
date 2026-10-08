"""Manual-only provenance bridge from triggered Custom Plan to Focused Position.

No canonical READY promotion, fill creation, BE command, or exchange order.
"""
from __future__ import annotations

from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
from typing import Any, Mapping

MODEL = "SPOT_V4_CUSTOM_FOCUSED_MANUAL_LINK_V1"
IDENTIFIER = re.compile(r"^[A-Za-z0-9._-]{1,128}$")
POSITION_IDENTIFIER = re.compile(r"^FP-[A-Z0-9._-]{8,96}$")
FILE_NAME = "manual_signal_links_v1.json"


class ManualHandoffError(ValueError):
    pass


def _now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _identifier(value: Any, *, position: bool = False) -> str:
    text = str(value or "").strip()
    if not (POSITION_IDENTIFIER if position else IDENTIFIER).fullmatch(text):
        raise ManualHandoffError("HANDOFF_ID_INVALID")
    return text


def _read_signal(alert_root: Path, alert_id: str) -> dict[str, Any]:
    ident = _identifier(alert_id)
    try:
        record = json.loads((Path(alert_root) / "signals" / (ident + ".json")).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise ManualHandoffError("CUSTOM_ALERT_NOT_FOUND") from None
    if not isinstance(record, dict) or record.get("custom_signal_id") != ident:
        raise ManualHandoffError("CUSTOM_ALERT_IDENTITY_INVALID")
    return record


def _triggered_custom_plan(record: Mapping[str, Any]) -> bool:
    plan = record.get("custom_plan")
    return bool(
        record.get("alert_type") == "CUSTOM_PLAN"
        and record.get("state") in {"TRIGGERED", "OPEN"}
        and record.get("triggered_at")
        and (record.get("trigger_count") or 0) > 0
        and record.get("execution_effect") == "NONE"
        and record.get("be_mutation") is False
        and isinstance(plan, dict)
        and plan.get("schema") == "SPOT_V4_USER_CUSTOM_ENTRY_ALERT_V1"
        and plan.get("symbol") == record.get("symbol")
        and plan.get("execution_effect") == "NONE"
        and plan.get("canonical_ready") is False
    )


def macro_at_trigger(record: Mapping[str, Any]) -> dict[str, Any]:
    """Historical macro snapshot only. NEVER treat it as current market authority."""
    macro = record.get("macro_context_at_trigger") or {}
    path = str(macro.get("btc_path_state") or "UNKNOWN").upper()
    observed = macro.get("macro_context_as_of")
    stamp = record.get("triggered_at")
    stale = True
    try:
        a = datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
        b = datetime.fromisoformat(str(observed).replace("Z", "+00:00"))
        if a.tzinfo and b.tzinfo:
            stale = not (0 <= (a - b).total_seconds() <= 300)
    except (TypeError, ValueError):
        pass
    risk_off = any(k in path for k in ("REBASE_ACCEPTED", "BREAKDOWN_ACCEPTED", "RISK_OFF"))
    near_rebase = any(k in path for k in ("NEAR_REBASE", "PULLBACK", "REBASE_TEST"))
    if stale or macro.get("status") != "AVAILABLE":
        status = "DATA_STALE"
        reason = "MACRO_SNAPSHOT_UNAVAILABLE_OR_STALE_AT_TRIGGER"
    elif risk_off:
        status = "BLOCKED"
        reason = "BTC_RISK_OFF_AT_TRIGGER"
    elif near_rebase or str(macro.get("event_risk") or "").upper() == "HIGH":
        status = "WAIT_BTC"
        reason = "BTC_GATE_RISK_AT_TRIGGER"
    else:
        status = "MANUAL_REVIEW"
        reason = "COIN_RS_FLOW_STRUCTURE_REVALIDATION_REQUIRED"
    return {
        "btc_gate_at_trigger": status,
        "btc_path_state_at_trigger": path,
        "macro_snapshot_as_of": observed,
        "reason_codes": [reason, "CURRENT_BTC_AND_COIN_REVALIDATION_REQUIRED"],
        "entry_authorized": False,
        "market_snapshot_is_current": False,
    }


def _active_holder(position: Mapping[str, Any]) -> None:
    if position.get("position_type") != "ACTIVE_MANUAL_POSITION":
        raise ManualHandoffError("WATCH_ONLY_CANNOT_LINK_AS_HOLDER")
    if position.get("status") != "ACTIVE":
        raise ManualHandoffError("POSITION_NOT_ACTIVE")
    _identifier(position.get("focused_position_id"), position=True)
    if not position.get("actual_entry") or not position.get("entry_at"):
        raise ManualHandoffError("ACTUAL_MANUAL_ENTRY_MISSING")
    if position.get("execution_effect") != "NONE":
        raise ManualHandoffError("POSITION_AUTHORITY_INVALID")


def handoff_candidates(alert_root: Path, position: Mapping[str, Any], *, limit: int = 20) -> list[dict[str, Any]]:
    _active_holder(position)
    directory = Path(alert_root) / "signals"
    if not directory.is_dir():
        return []
    rows: list[dict[str, Any]] = []
    for path in directory.glob("*.json"):
        if not IDENTIFIER.fullmatch(path.stem):
            continue
        try:
            signal = _read_signal(alert_root, path.stem)
        except ManualHandoffError:
            continue
        if not _triggered_custom_plan(signal) or signal.get("symbol") != position.get("symbol"):
            continue
        rows.append({
            "alert_id": signal["custom_signal_id"],
            "symbol": signal["symbol"],
            "triggered_at": signal["triggered_at"],
            "plan_entry_zone": signal["custom_plan"]["entry"],
            "manual_entry_required": True,
            **macro_at_trigger(signal),
        })
    rows.sort(key=lambda r: str(r["triggered_at"]), reverse=True)
    return rows[:max(1, min(int(limit), 50))]


def _read_links(path: Path) -> list[dict[str, Any]]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    except (OSError, ValueError):
        raise ManualHandoffError("HANDOFF_LEDGER_UNREADABLE") from None
    if not isinstance(raw, dict) or raw.get("model") != MODEL or not isinstance(raw.get("links"), list):
        raise ManualHandoffError("HANDOFF_LEDGER_INVALID")
    return raw["links"]


def read_manual_links(focused_root: Path) -> list[dict[str, Any]]:
    return _read_links(Path(focused_root) / FILE_NAME)


def link_manual_position(
    alert_root: Path,
    focused_root: Path,
    position: Mapping[str, Any],
    alert_id: str,
    *,
    confirmed_manual_entry: bool,
) -> tuple[dict[str, Any], bool]:
    if confirmed_manual_entry is not True:
        raise ManualHandoffError("EXPLICIT_MANUAL_ENTRY_CONFIRMATION_REQUIRED")
    _active_holder(position)
    alert = _read_signal(alert_root, alert_id)
    if not _triggered_custom_plan(alert):
        raise ManualHandoffError("ALERT_NOT_TRIGGERED_CUSTOM_PLAN")
    if alert["symbol"] != position["symbol"]:
        raise ManualHandoffError("ALERT_POSITION_SYMBOL_MISMATCH")
    position_id = position["focused_position_id"]
    alert_id = alert["custom_signal_id"]
    root = Path(focused_root)
    root.mkdir(parents=True, exist_ok=True)
    ledger_path = root / FILE_NAME
    lock_path = root / (FILE_NAME + ".lock")
    with lock_path.open("a+") as lock_handle:
        fcntl.flock(lock_handle.fileno(), fcntl.LOCK_EX)
        links = _read_links(ledger_path)
        for link in links:
            if link.get("custom_alert_id") == alert_id or link.get("focused_position_id") == position_id:
                if link.get("custom_alert_id") == alert_id and link.get("focused_position_id") == position_id:
                    return link, True
                raise ManualHandoffError("CUSTOM_ALERT_OR_POSITION_ALREADY_LINKED")
        fingerprint = hashlib.sha256(json.dumps(
            alert["custom_plan"], sort_keys=True, separators=(",", ":")
        ).encode("utf-8")).hexdigest()
        linked = {
            "model": MODEL,
            "custom_alert_id": alert_id,
            "focused_position_id": position_id,
            "symbol": alert["symbol"],
            "plan_sha256": fingerprint,
            "triggered_at": alert["triggered_at"],
            "user_confirmed_at": _now(),
            "actual_entry_from_focused_registry": position["actual_entry"],
            "market_review": macro_at_trigger(alert),
            "broker_fill_verified": False,
            "be_position_reconciled": False,
            "order_submission_allowed": False,
            "decision_authority": "USER_MANUAL_ADVISORY",
            "execution_effect": "NONE",
            "canonical_ready_mutation": False,
            "paper_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        }
        data = {"model": MODEL, "schema_version": "1.0.0", "links": [*links, linked]}
        tmp = None
        try:
            with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=root, prefix=".handoff-", delete=False) as out:
                tmp = out.name
                json.dump(data, out, ensure_ascii=False, separators=(",", ":"))
                out.flush()
                os.fsync(out.fileno())
            os.replace(tmp, ledger_path)
        finally:
            if tmp and os.path.exists(tmp):
                os.unlink(tmp)
        return linked, False


def current_btc_watch_gate(snapshot: Mapping[str, Any] | None) -> dict[str, Any]:
    """Bounded, current WATCH_ONLY BTC sensor; no new collector and no BUY authority."""
    base = {
        "market": "BTCUSDT",
        "status": "DATA_STALE",
        "reason_codes": ["BTC_WATCH_SNAPSHOT_MISSING_OR_STALE"],
        "current_price": None,
        "watch_observed_at": None,
        "entry_authorized": False,
        "execution_effect": "NONE",
    }
    if not isinstance(snapshot, Mapping) or snapshot.get("snapshot_fresh") is not True:
        return base
    for row in snapshot.get("rows") or []:
        if not isinstance(row, Mapping) or row.get("symbol") != "BTCUSDT":
            continue
        if row.get("position_type") != "WATCH_ONLY" or row.get("execution_effect") != "NONE":
            return {**base, "reason_codes": ["BTC_NOT_WATCH_ONLY_FAIL_CLOSED"]}
        if (
            row.get("data_quality") == "DATA_STALE"
            or row.get("price_status") not in {"FRESH", None}
            or row.get("current_price") in (None, 0)
        ):
            return {**base, "reason_codes": ["BTC_WATCH_DATA_STALE_OR_PRICE_MISSING"]}
        watch_state = str(row.get("internal_state") or "").upper()
        stressed = any(token in watch_state for token in ("DEGRADED", "INVALID", "BROKEN", "RISK_OFF"))
        return {
            **base,
            "status": "WAIT_BTC" if stressed else "MANUAL_REVIEW",
            "reason_codes": [
                "BTC_WATCH_DEGRADED" if stressed else "BTC_WATCH_OBSERVING",
                "COIN_RS_FLOW_STRUCTURE_AND_ROOM_RECHECK_REQUIRED",
            ],
            "current_price": row.get("current_price"),
            "watch_observed_at": row.get("observed_at"),
            "watch_state": watch_state,
        }
    return {**base, "reason_codes": ["BTC_WATCH_ONLY_NOT_FOUND"]}
