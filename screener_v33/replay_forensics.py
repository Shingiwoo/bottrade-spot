from __future__ import annotations

from typing import Any

import pandas as pd

from .config import ensure_utc_timestamp


def initial_replay_forensics(
    *,
    record: dict[str, Any],
    detection_at: pd.Timestamp,
    trigger_interval: str,
    trigger: float,
    entry_zone: list[float],
    invalid_below: float,
    targets: list[dict[str, Any]],
) -> dict[str, Any]:
    immutable_pullback = record.get("pullback_trigger", {})
    first_15m = None
    if (
        str(record.get("best_mode", "")) == "PULLBACK"
        and isinstance(immutable_pullback, dict)
        and immutable_pullback.get("confirmed") is True
    ):
        first_15m = detection_at.isoformat()
    return {
        "detection_at": detection_at.isoformat(),
        "trigger_interval": trigger_interval,
        "entry_reference": trigger,
        "entry_zone": list(entry_zone),
        "detection_checkpoint_high": None,
        "tp1_source": (
            targets[0].get("price")
            if targets and isinstance(targets[0], dict)
            else None
        ),
        "first_valid_trigger_close": None,
        "first_valid_execution_price": None,
        "invalid_below": invalid_below,
        "targets": targets,
        "first_5m_execution_trigger_at": None,
        "first_15m_trigger_at": first_15m,
        "tp1_first_touch_at": None,
        "invalid_first_touch_at": None,
        "EMA13_5M": None,
        "micro_lh_5M": None,
        "trigger_reason": None,
        "trigger_evidence": None,
        "touch_resolution": trigger_interval,
    }


def observe_market_touch(
    forensics: dict[str, Any],
    *,
    row: pd.Series,
    invalid_below: float,
    tp1: float,
) -> None:
    close_time = ensure_utc_timestamp(row["close_time"]).isoformat()
    if (
        forensics.get("invalid_first_touch_at") is None
        and float(row["low"]) <= invalid_below
    ):
        forensics["invalid_first_touch_at"] = close_time
    if (
        forensics.get("tp1_first_touch_at") is None
        and float(row["high"]) >= tp1
    ):
        forensics["tp1_first_touch_at"] = close_time


def observe_trigger_candidate(
    forensics: dict[str, Any],
    *,
    candidate: dict[str, Any],
    validated_at: pd.Timestamp,
    trigger_interval: str,
    trigger_close: float | None = None,
    execution_price: float | None = None,
) -> None:
    revalidation = candidate.get("revalidation", {})
    contract = revalidation.get("strategy_trigger_contract", {})
    if not isinstance(contract, dict) or contract.get("passed") is not True:
        return
    if (
        trigger_interval == "5m"
        and forensics.get("first_5m_execution_trigger_at") is None
    ):
        forensics["first_5m_execution_trigger_at"] = (
            validated_at.isoformat()
        )
        evidence = contract.get("evidence", {})
        if not isinstance(evidence, dict):
            evidence = {}
        forensics["EMA13_5M"] = evidence.get("latest_ema13")
        forensics["micro_lh_5M"] = evidence.get("micro_lh")
        forensics["trigger_reason"] = contract.get("reason")
        forensics["trigger_evidence"] = evidence
        forensics["first_valid_trigger_close"] = trigger_close
        forensics["first_valid_execution_price"] = execution_price


def attach_forensics(
    record: dict[str, Any],
    forensics: dict[str, Any],
) -> dict[str, Any]:
    replay = record.setdefault("historical_replay", {})
    replay["forensics"] = dict(forensics)
    return record


def observe_strategy_contract(
    forensics: dict[str, Any],
    *,
    contract: dict[str, Any],
    validated_at: pd.Timestamp,
    trigger_interval: str,
    trigger_close: float | None = None,
    execution_price: float | None = None,
) -> None:
    observe_trigger_candidate(
        forensics,
        candidate={
            "revalidation": {
                "strategy_trigger_contract": contract,
            }
        },
        validated_at=validated_at,
        trigger_interval=trigger_interval,
        trigger_close=trigger_close,
        execution_price=execution_price,
    )
