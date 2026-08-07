from __future__ import annotations

from typing import Any, Optional

import pandas as pd

from .admission import (
    MainAdmissionPolicy,
    core_admission_metadata,
    evaluate_pump_to_main_promotion,
)
from .client import BinancePublicClient, ticker_from_history
from .config import EvaluationContext
from .engine import analyze_coin, analyze_pump_watch
from .historical import replay_record_to_historical_ready
from .snapshot import augment_snapshot_for_main, load_symbol_snapshot
from .trade_plan import blocked_trade_plan_invariant


def _replay(
    client: BinancePublicClient,
    record: Optional[dict[str, Any]],
    source_lane: str,
    context: EvaluationContext,
    replay_hours: int,
) -> Optional[dict[str, Any]]:
    if record is None or not context.historical or replay_hours <= 0:
        return record
    expiry = context.as_of + pd.to_timedelta(replay_hours, unit="h")
    replayed = replay_record_to_historical_ready(
        client=client,
        record=record,
        source_lane=source_lane,
        detection_at=context.as_of,
        plan_valid_until=expiry,
    )
    replayed["replay_hours"] = replay_hours
    return replayed


def scan_one_symbol_production_path(
    *,
    client: BinancePublicClient,
    symbol: str,
    context: EvaluationContext,
    admission_policy: MainAdmissionPolicy,
    core_admitted: bool,
    replay_hours: int = 0,
    ticker_override: Optional[dict[str, Any]] = None,
    admission_evidence_exact: bool = False,
    diagnostic_main_on_rejection: bool = False,
) -> dict[str, Any]:
    """Run the same Pump -> promotion -> Main path as full production scan.

    Historical callers must provide an admission policy derived from an
    auditable market snapshot. When the policy or historical spread evidence
    is incomplete, the route remains fail-closed and records exact blockers.
    """
    if ticker_override is not None:
        ticker = dict(ticker_override)
    elif context.historical:
        ticker = ticker_from_history(client, symbol, context.as_of)
    else:
        ticker = client.get_ticker(symbol)

    snapshot = load_symbol_snapshot(
        client=client,
        symbol=symbol,
        ticker=ticker,
        context=context,
        need_main=core_admitted,
        need_pump=True,
    )

    pump_record = analyze_pump_watch(
        client,
        symbol,
        ticker,
        context,
        snapshot=snapshot,
    )
    promotion: dict[str, Any] = {
        "considered": False,
        "eligible": False,
        "primary_rejection": "CORE_ADMITTED",
        "reasons": [],
    }
    main_record: Optional[dict[str, Any]] = None
    diagnostic_main_record: Optional[dict[str, Any]] = None
    main_promoted_match = False

    if core_admitted:
        main_record = analyze_coin(
            client,
            symbol,
            ticker,
            context,
            snapshot=snapshot,
            admission=core_admission_metadata(ticker, admission_policy),
            diagnostic=True,
        )
    else:
        promotion = evaluate_pump_to_main_promotion(
            ticker,
            pump_record,
            admission_policy,
        )
        if promotion.get("eligible"):
            promoted_snapshot, fetched = augment_snapshot_for_main(
                client,
                snapshot,
                context,
            )
            promotion["admission"]["incremental_fetch_intervals"] = fetched
            main_record = analyze_coin(
                client,
                symbol,
                ticker,
                context,
                snapshot=promoted_snapshot,
                admission=promotion["admission"],
                diagnostic=True,
            )
            main_promoted_match = main_record is not None
        elif diagnostic_main_on_rejection:
            diagnostic_snapshot, fetched = augment_snapshot_for_main(
                client,
                snapshot,
                context,
            )
            diagnostic_main_record = analyze_coin(
                client,
                symbol,
                ticker,
                context,
                snapshot=diagnostic_snapshot,
                admission={
                    "source": "DIAGNOSTIC_MAIN_AFTER_PROMOTION_REJECT",
                    "volume_threshold_usdt": 0.0,
                    "incremental_fetch_intervals": fetched,
                    "production_eligible": False,
                },
                diagnostic=True,
            )
            diagnostic_main_record = _replay(
                client,
                diagnostic_main_record,
                "MAIN",
                context,
                replay_hours,
            )
            if diagnostic_main_record is not None:
                diagnostic_main_record["diagnostic_only"] = True
                diagnostic_main_record["diagnostic_reason"] = (
                    "MAIN_DIRECT_DIAGNOSTIC_AFTER_PROMOTION_REJECT"
                )

    main_record = _replay(
        client,
        main_record,
        "MAIN",
        context,
        replay_hours,
    )
    pump_record = _replay(
        client,
        pump_record,
        "PUMP",
        context,
        replay_hours,
    )

    invariant = (
        blocked_trade_plan_invariant(main_record)
        if main_record is not None
        else {"ok": True, "failure": None, "plan_blockers": []}
    )
    return {
        "symbol": symbol,
        "ticker": ticker,
        "main_record": main_record,
        "diagnostic_main_record": diagnostic_main_record,
        "pump_record": pump_record,
        "production_path": {
            "pump_detected": pump_record is not None,
            "promotion_considered": bool(promotion.get("considered")),
            "promotion_passed": bool(promotion.get("eligible")),
            "promotion_reasons": list(promotion.get("reasons", [])),
            "promotion_primary_rejection": promotion.get(
                "primary_rejection"
            ),
            "main_core_admitted": bool(core_admitted),
            "main_promoted_match": bool(main_promoted_match),
            "diagnostic_main_evaluated": bool(
                diagnostic_main_record is not None
            ),
            "admission_evidence_exact": bool(admission_evidence_exact),
            "blocked_trade_plan_invariant": invariant,
        },
    }
