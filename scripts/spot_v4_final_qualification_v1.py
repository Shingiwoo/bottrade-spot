from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import UTC, datetime
import fcntl
import json
import os
from pathlib import Path
import time
from typing import Any

from screener_v33.client import BinancePublicClient
from screener_v33.spot_v4.final_qualification_research_v1 import (
    build_qualification_registry,
    classify_qualification_changes,
)

APP_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_ENTRY_STATE = APP_ROOT / "research" / "spot_v4_final_entry_policy_v1" / "latest.json"
DEFAULT_MARKET_STATE = APP_ROOT / "research" / "spot_v4_unified_market_context_v1" / "latest.json"
DEFAULT_EVIDENCE_STATE = APP_ROOT / "research" / "spot_v4_final_qualification_inputs_v1" / "latest.json"
DEFAULT_OWNER_STATE = APP_ROOT / "paper" / "latest_states.json"
DEFAULT_STATE_ROOT = APP_ROOT / "research" / "spot_v4_unified_final_qualification_v1"
DEFAULT_FAST_1M_SHADOW_ROOT = APP_ROOT / "research" / "spot_v4_fast_conditional_1m_v1"
DEFAULT_SWING_1W_SHADOW_ROOT = APP_ROOT / "research" / "spot_v4_swing_conditional_1w_v1"


def _read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return value


def _read_optional(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    return _read_json(path)


def _atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    os.replace(tmp, path)


def _append_events(path: Path, events: list[dict[str, Any]]) -> None:
    if not events:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        for event in events:
            handle.write(json.dumps(event, ensure_ascii=False, sort_keys=True) + "\n")


@contextmanager
def _exclusive_state_lock(state_root: Path):
    state_root.mkdir(parents=True, exist_ok=True)
    lock_path = state_root / ".runner.lock"
    with lock_path.open("a+", encoding="utf-8") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield lock_path
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def _liquidity_for_entryable(
    entry_state: dict[str, Any],
    client: BinancePublicClient,
) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    observed_at = datetime.now(UTC).isoformat().replace("+00:00", "Z")
    for row in entry_state.get("contexts") or []:
        if not isinstance(row, dict):
            continue
        if row.get("entry_policy_status") != "ENTRYABLE_RESEARCH_CANDIDATE":
            continue
        symbol = str(row.get("symbol") or "")
        if not symbol:
            continue
        try:
            ticker = client.get_ticker(symbol)
            result[symbol] = {
                "observed_at": observed_at,
                "exchange_status": ticker.get("exchange_status"),
                "is_spot_trading_allowed": ticker.get("is_spot_trading_allowed"),
                "bid_price": ticker.get("bidPrice"),
                "ask_price": ticker.get("askPrice"),
                "bid_qty": ticker.get("bidQty"),
                "ask_qty": ticker.get("askQty"),
                "quote_volume_24h": ticker.get("quoteVolume"),
                "source": "BINANCE_SPOT_PUBLIC_TICKER_24HR_PLUS_EXCHANGE_INFO",
            }
        except Exception as exc:
            result[symbol] = {
                "observed_at": observed_at,
                "error": f"{type(exc).__name__}:{exc}",
                "source": "BINANCE_SPOT_PUBLIC_TICKER_24HR_PLUS_EXCHANGE_INFO",
            }
    return result


def _p2a_qualification_gate_diagnostics(registry: dict[str, Any]) -> dict[str, Any]:
    """Describe existing Phase-6 qualification blockers; never decide or promote.

    Only reads the already-built native BS P6 registry. The fields are
    operational telemetry, not inputs to qualification/READY/target engines.
    """
    if (not isinstance(registry, dict)
        or registry.get("model") != "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1"
        or registry.get("decision_authority") != "RESEARCH_ONLY"
        or registry.get("execution_effect") != "NONE"
        or registry.get("shadow_only") is not True
        or registry.get("ready_mutation") is not False
        or registry.get("paper_mutation") is not False
        or registry.get("live_order_change") is not False
        or not isinstance(registry.get("contexts"), list)):
        return {
            "status": "SOURCE_UNVERIFIED",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }

    from collections import Counter

    entryable = [
        row for row in registry["contexts"]
        if isinstance(row, dict)
        and row.get("entry_policy_status") == "ENTRYABLE_RESEARCH_CANDIDATE"
    ]
    statuses: Counter[str] = Counter()
    blockers: Counter[str] = Counter()
    cases: list[dict[str, Any]] = []
    for row in entryable:
        status = row.get("qualification_status")
        status_label = status if isinstance(status, str) and status else "UNKNOWN"
        statuses[status_label] += 1
        codes = row.get("reason_codes")
        safe_codes = sorted({
            code for code in codes
            if isinstance(code, str) and code
        }) if isinstance(codes, list) else []
        if not safe_codes:
            safe_codes = ["REASON_NOT_RECORDED"]
        if row.get("qualification_pass") is not True:
            blockers.update(safe_codes)
        cases.append({
            "symbol": row.get("symbol") if isinstance(row.get("symbol"), str) else None,
            "opportunity_id": row.get("opportunity_id") if isinstance(row.get("opportunity_id"), str) else None,
            "generation_id": row.get("generation_id") if isinstance(row.get("generation_id"), str) else None,
            "qualification_status": status_label,
            "qualification_pass": row.get("qualification_pass") is True,
            "reason_codes": safe_codes,
            "approved_structural_risk_present": (
                row.get("selected_structural_risk_pct") is not None
                and row.get("candidate_invalidation") is not None
                and row.get("risk_policy") is not None
            ),
        })
    cases.sort(key=lambda row: (
        row["symbol"] or "", row["opportunity_id"] or "",
        row["generation_id"] or ""
    ))
    return {
        "status": "PASS_RESEARCH_GATE_DIAGNOSTICS",
        "source_model": registry["model"],
        "source_evaluated_at": registry.get("evaluated_at"),
        "entryable_research_count": len(entryable),
        "entryable_qualified_count": sum(x["qualification_pass"] for x in cases),
        "entryable_blocked_count": sum(not x["qualification_pass"] for x in cases),
        "entryable_without_approved_structural_risk_count": sum(
            not x["approved_structural_risk_present"] for x in cases
        ),
        "entryable_by_qualification_status": dict(sorted(statuses.items())),
        "blocked_reason_code_counts": dict(sorted(blockers.items())),
        "entryable_source_cases": cases,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "live_order_change": False,
        "trade_ranking": None,
        "promotion_allowed": False,
    }


def _run_once(args) -> int:
    started = time.monotonic()
    latest_path = args.state_root / "latest.json"
    summary_path = args.state_root / "latest_summary.json"
    events_path = args.state_root / "events.jsonl"

    prior = _read_optional(latest_path)
    entry_state = _read_json(args.entry_state)
    market_state = _read_json(args.market_state)
    evidence_state = _read_optional(args.evidence_state)
    owner_state = _read_optional(args.owner_state) or {}

    client = BinancePublicClient()
    liquidity = _liquidity_for_entryable(entry_state, client)

    current = build_qualification_registry(
        entry_policy_state=entry_state,
        market_context_state=market_state,
        qualification_evidence_state=evidence_state,
        liquidity_by_symbol=liquidity,
        owner_state=owner_state,
        prior_state=prior,
        upstream_max_age_minutes=args.upstream_max_age_min,
        evidence_max_age_minutes=args.evidence_max_age_min,
    )
    events = classify_qualification_changes(prior, current)
    _atomic_json(latest_path, current)
    _append_events(events_path, events)

    summary = {
        "model": current["model"],
        "schema_version": current["schema_version"],
        "evaluated_at": current["evaluated_at"],
        "activation_watermark": current["activation_watermark"],
        "counts": current["counts"],
        "events_emitted": len(events),
        "p2a_qualification_gate_diagnostics": _p2a_qualification_gate_diagnostics(current),
        "runtime_seconds": round(time.monotonic() - started, 6),
        "runner_lock": "EXCLUSIVE_FLOCK",
        "identity_strategy_join": "OPTIONAL_RESEARCH_ANNOTATION_EXACT_IDENTITY_ONLY",
        "research_sector_decision_dependency": "FORBIDDEN_UNTIL_EXPLICIT_CANONICAL_PROMOTION",
        "symbol_only_strategy_join": "FORBIDDEN",
        "minimum_room_pct": 4.0,
        "exchange_order_filters": "DEFER_TO_BE",
        "targets_exit": "DEFER_PHASE7",
        "canonical_ready": "DEFER_PHASE8",
        "decision_authority": "RESEARCH_ONLY",
        "execution_effect": "NONE",
        "shadow_only": True,
        "opportunity_mutation": False,
        "market_context_mutation": False,
        "strategy_mutation": False,
        "entry_mutation": False,
        "invalidation_mutation": False,
        "target_mutation": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }
    # Post-M19 observation only. Explicit CLI opt-in; existing deployment keeps
    # identical fetch count, runtime, and M19/M21/Primary-4 behavior.
    if getattr(args, "fast_1m_shadow", False):
        from screener_v33.spot_v4.fast_conditional_1m_structure_v1 import (
            build_conditional_fast_1m_shadow,
        )
        try:
            micro = build_conditional_fast_1m_shadow(
                entry_policy_state=entry_state,
                qualification_state=current,
                client=client,
                evaluated_at=current["evaluated_at"],
            )
        except Exception as exc:
            micro = {
                "model": "SPOT_V4_FAST_CONDITIONAL_CLOSED_1M_STRUCTURE_V1",
                "status": "WAIT_OBSERVER_ERROR",
                "evaluated_at": current.get("evaluated_at"),
                "error_type": type(exc).__name__,
                "contexts": [],
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "ready_mutation": False,
                "paper_mutation": False,
                "telegram_mutation": False,
                "be_mutation": False,
                "live_order_change": False,
            }
        try:
            shadow_root = getattr(args, "fast_1m_state_root", DEFAULT_FAST_1M_SHADOW_ROOT)
            _atomic_json(shadow_root / "latest.json", micro)
            summary["fast_1m_shadow"] = {
                "status": micro.get("status"),
                "fetch_count": micro.get("fetch_count", 0),
                "contexts": len(micro.get("contexts") or []),
                "decision_authority": "NONE",
            }
        except OSError as exc:
            summary["fast_1m_shadow"] = {
                "status": "WAIT_SHADOW_WRITE_ERROR",
                "error_type": type(exc).__name__,
                "decision_authority": "NONE",
            }

    if getattr(args, "swing_1w_shadow", False):
        from screener_v33.spot_v4.swing_conditional_1w_structure_v1 import (
            build_conditional_swing_1w_shadow,
        )
        try:
            weekly = build_conditional_swing_1w_shadow(
                entry_policy_state=entry_state,
                qualification_state=current,
                client=client,
                evaluated_at=current["evaluated_at"],
            )
        except Exception as exc:
            weekly = {
                "model": "SPOT_V4_SWING_CONDITIONAL_CLOSED_1W_STRUCTURE_V1",
                "status": "WAIT_OBSERVER_ERROR",
                "evaluated_at": current.get("evaluated_at"),
                "source_qualification_evaluated_at": current.get("evaluated_at"),
                "error_type": type(exc).__name__,
                "contexts": [],
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "ready_mutation": False,
                "paper_mutation": False,
                "telegram_mutation": False,
                "be_mutation": False,
                "live_order_change": False,
            }
        try:
            weekly_root = getattr(args, "swing_1w_state_root", DEFAULT_SWING_1W_SHADOW_ROOT)
            _atomic_json(weekly_root / "latest.json", weekly)
            summary["swing_1w_shadow"] = {
                "status": weekly.get("status"),
                "fetch_count": weekly.get("fetch_count", 0),
                "contexts": len(weekly.get("contexts") or []),
                "decision_authority": "NONE",
            }
        except OSError as exc:
            summary["swing_1w_shadow"] = {
                "status": "WAIT_SHADOW_WRITE_ERROR",
                "error_type": type(exc).__name__,
                "decision_authority": "NONE",
            }

    _atomic_json(summary_path, summary)
    print(json.dumps(summary, sort_keys=True))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--entry-state", type=Path, default=DEFAULT_ENTRY_STATE)
    parser.add_argument("--market-state", type=Path, default=DEFAULT_MARKET_STATE)
    parser.add_argument("--evidence-state", type=Path, default=DEFAULT_EVIDENCE_STATE)
    parser.add_argument("--owner-state", type=Path, default=DEFAULT_OWNER_STATE)
    parser.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    parser.add_argument("--upstream-max-age-min", type=float, default=15.0)
    parser.add_argument("--evidence-max-age-min", type=float, default=15.0)
    parser.add_argument(
        "--fast-1m-shadow", action="store_true", default=False,
        help="Opt-in read-only closed-1m FAST observation, never a READY gate",
    )
    parser.add_argument(
        "--fast-1m-state-root", type=Path, default=DEFAULT_FAST_1M_SHADOW_ROOT,
    )
    parser.add_argument(
        "--swing-1w-shadow", action="store_true", default=False,
        help="Opt-in observational 1W SWING structure after exact M19",
    )
    parser.add_argument(
        "--swing-1w-state-root", type=Path, default=DEFAULT_SWING_1W_SHADOW_ROOT,
    )
    args = parser.parse_args()
    with _exclusive_state_lock(args.state_root):
        return _run_once(args)


if __name__ == "__main__":
    raise SystemExit(main())
