#!/usr/bin/env python3
from __future__ import annotations

import argparse
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from typing import Any, Mapping

from spot_v4_web.focused_position_state import evaluate_shadow_state

MODEL = "SPOT_V4_FOCUSED_POSITION_FIXTURE_REPLAY_V1"
SCHEMA_VERSION = "1.0.0"
ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CATALOG = (
    ROOT
    / "research/spot_v4_focused_position_intelligence_v1/fpi5_fixture_catalog_v1.json"
)
NOW = datetime(2026, 10, 5, 3, 0, 0, tzinfo=timezone.utc)

_MUTATION_KEYS = (
    "ready_mutation",
    "paper_mutation",
    "canonical_telegram_signal_mutation",
    "be_mutation",
    "live_order_change",
)


def _rows(interval: str, closes: list[float], *, volumes=None, lows=None) -> list[dict[str, Any]]:
    step = {"5m": 300, "15m": 900, "1h": 3600}[interval]
    start = NOW - timedelta(seconds=step * len(closes))
    volumes = volumes or [100.0] * len(closes)
    lows = lows or [close * 0.995 for close in closes]
    out = []
    for index, close in enumerate(closes):
        open_at = start + timedelta(seconds=step * index)
        close_at = open_at + timedelta(seconds=step - 1)
        out.append(
            {
                "open_time_ms": int(open_at.timestamp() * 1000),
                "close_time_ms": int(close_at.timestamp() * 1000),
                "open": close * 0.998,
                "high": close * 1.005,
                "low": lows[index],
                "close": close,
                "volume": volumes[index],
            }
        )
    return out


def _env(interval: str, rows: list[dict[str, Any]], *, status: str = "FRESH") -> dict[str, Any]:
    return {
        "source_id": f"BINANCE_SPOT_KLINE_CACHE_{interval.upper()}",
        "status": status,
        "data": {"interval": interval, "candles": rows},
    }


def _trend(count: int = 30, *, start: float = 100.0, step: float = 0.20) -> list[float]:
    return [start + index * step for index in range(count)]


def _candles(*, flow: str = "NEUTRAL", wick: bool = False, one_hour: str = "HEALTHY", fifteen: str = "HEALTHY") -> dict[str, Any]:
    one_h = _trend()
    if one_hour == "NEUTRAL":
        one_h = [100.0 + (0.03 if index % 2 else 0.0) for index in range(30)]
    elif one_hour == "BROKEN":
        one_h[-2] = one_h[-3] * 0.82
        one_h[-1] = one_h[-2] * 0.99

    fifteen_closes = _trend(step=0.10)
    lows = [close * 0.995 for close in fifteen_closes]
    if wick:
        lows[-1] = fifteen_closes[-1] * 0.94
    if fifteen == "FAILED_RECLAIM":
        fifteen_closes[-2] = fifteen_closes[-3] * 0.965
        fifteen_closes[-1] = fifteen_closes[-2] * 0.995

    five = _trend(step=0.02)
    volumes = [100.0] * len(five)
    base = five[-4]
    if flow == "STRONG":
        five[-3:] = [base * 1.003, base * 1.006, base * 1.010]
        volumes[-3:] = [180.0, 190.0, 200.0]
    elif flow == "RECOVERING":
        five[-3:] = [base * 1.001, base * 1.002, base * 1.003]
    elif flow == "WEAK":
        five[-3:] = [base * 0.998, base * 0.996, base * 0.994]
    elif flow == "COLLAPSE":
        five[-3:] = [base * 0.995, base * 0.990, base * 0.980]

    return {
        "1h": _env("1h", _rows("1h", one_h)),
        "15m": _env("15m", _rows("15m", fifteen_closes, lows=lows)),
        "5m": _env("5m", _rows("5m", five, volumes=volumes)),
    }


def _truth(
    *,
    current: float = 105.0,
    entry: float = 100.0,
    invalidation: float = 90.0,
    current_return: float = 5.0,
    mfe: float = 6.0,
    mae: float = -2.0,
    giveback: float = 1.0,
    age_minutes: float = 120.0,
) -> dict[str, Any]:
    return {
        "focused_position_id": "FP-FPI5-FIXTURE",
        "position_type": "ACTIVE_MANUAL_POSITION",
        "symbol": "FIXTUREUSDT",
        "actual_entry": entry,
        "entry_at": "2026-10-05T01:00:00Z",
        "user_invalidation": invalidation,
        "current_price": current,
        "current_return_pct": current_return,
        "mfe_pct": mfe,
        "mae_pct": mae,
        "profit_giveback_pp": giveback,
        "position_age": {
            "minutes": age_minutes,
            "hours": age_minutes / 60.0,
        },
        "entry_basis": "ACTUAL_MANUAL_ENTRY",
        "canonical_entry_used": False,
    }


def _market_rs(*, mode: str = "FAVORABLE") -> tuple[dict[str, Any], dict[str, Any]]:
    if mode == "FAVORABLE":
        s15 = s1h = "OUTPERFORMING"
        current = 1.2
        prior = 1.0
    elif mode == "WEAK":
        s15 = s1h = "UNDERPERFORMING"
        current = -1.0
        prior = -0.5
    else:
        s15 = s1h = "NEUTRAL"
        current = 0.0
        prior = 0.0
    market = {
        "status": "FRESH",
        "data": {
            "relative_strength": {
                "state_5m": s15,
                "state_15m": s15,
                "state_1h": s1h,
                "coin_vs_btc_15m_pp": current,
            }
        },
    }
    history = {
        "status": "FRESH",
        "data": [
            {
                "market_reference": {
                    "relative_strength": {
                        "coin_vs_btc_15m_pp": prior,
                    }
                },
                "sonar": {
                    "sonar_state": "BUILDING",
                    "sonar_pulse_count": 1,
                },
            }
        ],
    }
    return market, history


def _sonar(*, state: str = "NORMAL", reaccel: bool = False, major: bool = False, status: str = "FRESH") -> dict[str, Any]:
    return {
        "status": status,
        "data": {
            "sonar_state": state,
            "sonar_pulse_count": 2,
            "new_pulse": reaccel,
            "new_trigger_keys": ["MICRO_RANK_ACCEL_1M"] if reaccel else [],
            "active_pulse_15m": 1 if state in {"BUILDING", "ARMED", "IGNITION"} else 0,
            "motion_lane": "SECOND_LEG" if major else "NORMAL",
            "activity_state": "SECOND_LEG" if major else "ACTIVE",
            "features": {
                "leader_memory": {
                    "ever_top10_leader": major,
                    "prior_top10_leader": major,
                }
            },
        },
    }


def _external(*, supportive: bool = False) -> dict[str, Any]:
    return {
        "status": "FRESH",
        "data": {
            "latest_source": "CoinSonar V2",
            "latest_event_type": "MICRO_ACCELERATION" if supportive else "NONE",
            "latest_direction": "UP" if supportive else "FLAT",
            "latest_dominant_side": "BUYS" if supportive else None,
        },
    }


def _positioning(*, weakening: bool = False, supportive: bool = False) -> dict[str, Any]:
    if weakening:
        oi, taker = -4.0, 0.75
    elif supportive:
        oi, taker = 4.0, 1.25
    else:
        oi, taker = 0.0, 1.0
    return {
        "status": "FRESH",
        "data": {
            "derivatives": {
                "oi_delta_1h_pct": oi,
                "taker_buy_sell_ratio": taker,
                "funding_rate_pct": 0.005,
            }
        },
    }


def _snapshot(
    *,
    candles: dict[str, Any] | None = None,
    truth: dict[str, Any] | None = None,
    rs: str = "FAVORABLE",
    sonar: dict[str, Any] | None = None,
    positioning: dict[str, Any] | None = None,
    external: dict[str, Any] | None = None,
    data_quality: str = "DATA_PARTIAL",
) -> dict[str, Any]:
    market, history = _market_rs(mode=rs)
    return {
        "position_truth": truth or _truth(),
        "data_quality": data_quality,
        "candles": candles or _candles(),
        "sonar": sonar or _sonar(),
        "market_reference": market,
        "historical_fuel": history,
        "positioning": positioning or _positioning(),
        "external_intelligence": external or _external(),
        "now": NOW,
    }


def _scenario(name: str) -> list[dict[str, Any]]:
    if name == "healthy_pullback_continuation":
        return [
            _snapshot(candles=_candles(flow="NEUTRAL"), sonar=_sonar(state="NORMAL"), rs="FAVORABLE"),
            _snapshot(candles=_candles(flow="STRONG"), sonar=_sonar(state="BUILDING"), rs="NEUTRAL"),
        ]
    if name == "second_ignition":
        return [
            _snapshot(candles=_candles(flow="RECOVERING"), sonar=_sonar(state="BUILDING"), rs="FAVORABLE"),
            _snapshot(candles=_candles(flow="STRONG"), sonar=_sonar(state="ARMED", reaccel=True), rs="FAVORABLE"),
        ]
    if name == "vertical_profit_protection":
        return [
            _snapshot(
                truth=_truth(current=108.0, current_return=8.0, mfe=12.0, giveback=4.0),
                candles=_candles(flow="NEUTRAL"),
                sonar=_sonar(state="NORMAL"),
            )
        ]
    if name == "failed_reclaim_warn_then_invalid":
        return [
            _snapshot(
                candles=_candles(flow="COLLAPSE", fifteen="FAILED_RECLAIM"),
                rs="WEAK",
                sonar=_sonar(state="NORMAL"),
            ),
            _snapshot(
                candles=_candles(flow="COLLAPSE", fifteen="FAILED_RECLAIM", one_hour="BROKEN"),
                rs="WEAK",
                sonar=_sonar(state="NORMAL"),
            ),
        ]
    if name == "lsk_style_delayed_major_mover":
        return [
            _snapshot(
                candles=_candles(flow="WEAK"),
                rs="FAVORABLE",
                sonar=_sonar(state="ARMED", major=True),
            ),
            _snapshot(
                candles=_candles(flow="WEAK", fifteen="FAILED_RECLAIM"),
                rs="FAVORABLE",
                sonar=_sonar(state="ARMED", major=True),
            ),
            _snapshot(
                candles=_candles(flow="WEAK", fifteen="FAILED_RECLAIM", one_hour="BROKEN"),
                rs="FAVORABLE",
                sonar=_sonar(state="ARMED", major=True),
            ),
        ]
    if name == "false_acceleration":
        return [
            _snapshot(
                candles=_candles(
                    flow="STRONG",
                    fifteen="FAILED_RECLAIM",
                ),
                rs="FAVORABLE",
                sonar=_sonar(state="ARMED", reaccel=True),
            )
        ]
    if name == "single_wick_reclaimed":
        return [
            _snapshot(
                candles=_candles(flow="NEUTRAL", wick=True),
                sonar=_sonar(state="NORMAL"),
            )
        ]
    if name == "one_weak_taker_print":
        return [
            _snapshot(
                candles=_candles(flow="NEUTRAL"),
                sonar=_sonar(state="NORMAL"),
                positioning=_positioning(weakening=True),
            )
        ]
    if name == "stale_sonar":
        return [
            _snapshot(
                candles=_candles(flow="STRONG"),
                rs="FAVORABLE",
                sonar=_sonar(state="ARMED", reaccel=True, status="STALE"),
            )
        ]
    if name == "external_only_alert":
        return [
            _snapshot(
                candles=_candles(flow="NEUTRAL"),
                rs="FAVORABLE",
                sonar=_sonar(state="NORMAL"),
                external=_external(supportive=True),
            )
        ]
    raise ValueError(f"UNKNOWN_SCENARIO:{name}")


def _evaluate(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    # Only this fixed evidence contract is passed to the state engine.
    # Fixture metadata/outcomes are intentionally excluded.
    result = evaluate_shadow_state(
        position_truth=snapshot["position_truth"],
        data_quality=snapshot["data_quality"],
        candles=snapshot["candles"],
        sonar=snapshot["sonar"],
        market_reference=snapshot["market_reference"],
        historical_fuel=snapshot["historical_fuel"],
        positioning=snapshot["positioning"],
        external_intelligence=snapshot["external_intelligence"],
        now=snapshot["now"],
    )
    return result


def run_fixture(fixture: Mapping[str, Any]) -> dict[str, Any]:
    snapshots = _scenario(str(fixture["scenario"]))
    states = [_evaluate(snapshot) for snapshot in snapshots]
    observed = [state.get("state") for state in states]

    expected = fixture.get("expected_sequence")
    forbidden = set(fixture.get("forbidden_states") or [])
    checks = []
    if isinstance(expected, list):
        for index, allowed in enumerate(expected):
            allowed_set = set(allowed)
            actual = observed[index] if index < len(observed) else None
            checks.append(
                {
                    "type": "EXPECTED_STATE",
                    "phase": index,
                    "actual": actual,
                    "allowed": sorted(allowed_set),
                    "pass": actual in allowed_set,
                }
            )
    if forbidden:
        for index, actual in enumerate(observed):
            checks.append(
                {
                    "type": "FORBIDDEN_STATE",
                    "phase": index,
                    "actual": actual,
                    "forbidden": sorted(forbidden),
                    "pass": actual not in forbidden,
                }
            )

    safety = []
    for index, state in enumerate(states):
        mutation_ok = all(state.get(key) is False for key in _MUTATION_KEYS)
        shadow_ok = (
            state.get("shadow_only") is True
            and state.get("automatic_promotion") is False
            and state.get("recommendation") is None
            and state.get("user_visible_action") is None
        )
        safety.append(
            {
                "phase": index,
                "shadow_contract_pass": shadow_ok,
                "mutation_contract_pass": mutation_ok,
            }
        )

    return {
        "fixture_id": fixture["id"],
        "fixture_class": fixture["class"],
        "scenario": fixture["scenario"],
        "purpose": fixture["purpose"],
        "observed_states": observed,
        "checks": checks,
        "safety": safety,
        "pass": all(item["pass"] for item in checks)
        and all(
            item["shadow_contract_pass"] and item["mutation_contract_pass"]
            for item in safety
        ),
        "outcome_metadata_passed_to_engine": False,
        "state_details": [
            {
                "state": state.get("state"),
                "confidence": state.get("confidence"),
                "reason_codes": deepcopy(state.get("reason_codes") or []),
                "major_mover_candidate": (
                    (state.get("features") or {}).get("major_mover_candidate")
                ),
            }
            for state in states
        ],
    }


def run_replay(catalog_path: Path = DEFAULT_CATALOG) -> dict[str, Any]:
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    fixtures = catalog.get("fixtures") or []
    results = [run_fixture(fixture) for fixture in fixtures]

    positive = [row for row in results if row["fixture_class"] == "POSITIVE"]
    negative = [row for row in results if row["fixture_class"] == "NEGATIVE_CONTROL"]

    premature_exit_failures = 0
    for row in results:
        if row["fixture_id"] in {
            "POS_HEALTHY_PULLBACK_CONTINUATION",
            "POS_VERTICAL_PROTECT_NOT_EXIT",
            "NEG_SINGLE_WICK",
            "NEG_ONE_WEAK_TAKER_PRINT",
            "NEG_STALE_INTERNAL_SONAR",
            "NEG_EXTERNAL_ONLY_ALERT",
        }:
            if any(
                state in {"EXIT_WARNING", "INVALID"}
                for state in row["observed_states"]
            ):
                premature_exit_failures += 1

    lsk = next(
        row for row in results
        if row["fixture_id"] == "POS_LSK_STYLE_DELAYED_MAJOR_MOVER_PROTECTION"
    )
    lsk_micro_protection_pass = all(
        state not in {"EXIT_WARNING", "INVALID"}
        for state in lsk["observed_states"][:2]
    )
    lsk_htf_exit_pass = lsk["observed_states"][-1] == "INVALID"

    failed = next(
        row for row in results
        if row["fixture_id"] == "POS_FAILED_RECLAIM_WARN_THEN_INVALID"
    )
    clear_failure_progression_pass = failed["observed_states"] == [
        "EXIT_WARNING",
        "INVALID",
    ]

    all_pass = all(row["pass"] for row in results)
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "catalog_model": catalog.get("model"),
        "catalog_schema_version": catalog.get("schema_version"),
        "evaluated_at": NOW.isoformat().replace("+00:00", "Z"),
        "fixture_count": len(results),
        "positive_fixture_count": len(positive),
        "negative_control_count": len(negative),
        "pass_count": sum(1 for row in results if row["pass"]),
        "fail_count": sum(1 for row in results if not row["pass"]),
        "all_fixtures_pass": all_pass,
        "premature_exit_failures": premature_exit_failures,
        "clear_failure_progression_pass": clear_failure_progression_pass,
        "lsk_style_micro_15m_protection_pass": lsk_micro_protection_pass,
        "lsk_style_htf_failure_exit_pass": lsk_htf_exit_pass,
        "outcome_labels_used_as_engine_inputs": False,
        "automatic_promotion": False,
        "promotion_verdict": "HOLD_SHADOW_FOR_FORWARD_EVIDENCE",
        "decision_authority": "NONE_CANONICAL",
        "execution_effect": "NONE",
        "runtime_change": False,
        "results": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalog", type=Path, default=DEFAULT_CATALOG)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    summary = run_replay(args.catalog)
    text = json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
    print(text, end="")
    return 0 if summary["all_fixtures_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
