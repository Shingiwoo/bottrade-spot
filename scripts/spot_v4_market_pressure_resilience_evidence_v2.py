#!/usr/bin/env python3
from __future__ import annotations

"""Forward evidence for Market Pressure -> Coin Response -> Resilience V2.

This observer is research/ranking telemetry only. It reads immutable Signal Dev
decision-time Market Context already frozen by BS. It never changes selection,
READY, Paper, Telegram, BE, or live orders.
"""

import argparse
from collections import Counter, defaultdict
from datetime import UTC, datetime
import json
import os
from pathlib import Path
import tempfile
from typing import Any

MODEL = "SPOT_V4_MARKET_PRESSURE_RESILIENCE_EVIDENCE_V2"
SCHEMA_VERSION = "2.0.0"


def _parse_dt(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _iso(dt: datetime) -> str:
    return dt.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, dict) else {}


def _atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, delete=False
    ) as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")
        temp = Path(handle.name)
    os.replace(temp, path)
    path.chmod(0o644)


def _append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_APPEND | os.O_CREAT | os.O_WRONLY, 0o644)
    try:
        os.write(
            fd,
            (json.dumps(payload, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8"),
        )
    finally:
        os.close(fd)
    path.chmod(0o644)


def _signals(signal_dir: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for path in sorted(Path(signal_dir).glob("BSP-*.json")):
        row = _read_json(path)
        if row:
            rows.append(row)
    return rows


def _float(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    eligible = [row for row in rows if row.get("causal_eligible")]
    terminal = [row for row in eligible if row.get("terminal")]
    classes = Counter(str(row.get("resilience_class") or "UNKNOWN") for row in eligible)

    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in terminal:
        grouped[str(row.get("resilience_class") or "UNKNOWN")].append(row)

    terminal_by_class: dict[str, dict[str, Any]] = {}
    for label, group in sorted(grouped.items()):
        decisive = len(group)
        tp1 = sum(bool(row.get("tp1_hit")) for row in group)
        invalid = sum(bool(row.get("invalid")) for row in group)
        mfes = [v for row in group if (v := _float(row.get("mfe_pct"))) is not None]
        maes = [v for row in group if (v := _float(row.get("mae_pct"))) is not None]
        terminal_by_class[label] = {
            "terminal": decisive,
            "tp1_plus": tp1,
            "invalid": invalid,
            "tp1_rate_pct": round(tp1 / decisive * 100.0, 4) if decisive else None,
            "invalid_rate_pct": round(invalid / decisive * 100.0, 4) if decisive else None,
            "mean_mfe_pct": round(sum(mfes) / len(mfes), 4) if mfes else None,
            "mean_mae_pct": round(sum(maes) / len(maes), 4) if maes else None,
        }

    response_counts: dict[str, Counter[str]] = {
        "5m": Counter(),
        "15m": Counter(),
        "1h": Counter(),
    }
    pressure_counts: dict[str, Counter[str]] = {
        "5m": Counter(),
        "15m": Counter(),
        "1h": Counter(),
    }
    for row in eligible:
        for tf in ("5m", "15m", "1h"):
            frame = (row.get("timeframes") or {}).get(tf) or {}
            response_counts[tf][str(frame.get("response_state") or "UNKNOWN")] += 1
            pressure_counts[tf][str(frame.get("pressure_state") or "UNKNOWN")] += 1

    return {
        "signals": len(rows),
        "causal_eligible": len(eligible),
        "causal_unavailable": len(rows) - len(eligible),
        "terminal_causal_eligible": len(terminal),
        "resilience_classes": dict(sorted(classes.items())),
        "pressure_states_by_timeframe": {
            tf: dict(sorted(counts.items())) for tf, counts in pressure_counts.items()
        },
        "response_states_by_timeframe": {
            tf: dict(sorted(counts.items())) for tf, counts in response_counts.items()
        },
        "terminal_by_class": terminal_by_class,
    }


def run(
    *,
    signal_dir: Path,
    state_root: Path,
    observed_at: datetime | None = None,
) -> dict[str, Any]:
    now = (observed_at or datetime.now(UTC)).astimezone(UTC)
    state_root.mkdir(parents=True, exist_ok=True)
    activation_path = state_root / "activation.json"
    activation = _read_json(activation_path)

    all_signals = _signals(signal_dir)
    if not activation:
        activation = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "activation_at": _iso(now),
            "baseline_signal_ids": sorted(
                str(row.get("signal_id"))
                for row in all_signals
                if row.get("signal_id")
            ),
            "no_backfill_forward": True,
            "replaces_evidence_model": "SPOT_V4_USDTD_SHADOW_QUALITY_EVIDENCE_V1",
            "replacement_reason": "USDTD_BTC_ARE_PRESSURE_CONTEXT_NOT_HARD_GATE",
        }
        _atomic_json(activation_path, activation)

    activation_at = _parse_dt(activation.get("activation_at")) or now
    evidence: list[dict[str, Any]] = []

    for signal in all_signals:
        decision_at = _parse_dt(signal.get("decision_at"))
        if decision_at is None or decision_at < activation_at:
            continue
        market = signal.get("market_context") if isinstance(signal.get("market_context"), dict) else {}
        resilience = (
            market.get("market_pressure_resilience")
            if isinstance(market.get("market_pressure_resilience"), dict)
            else {}
        )
        model_ok = resilience.get("model") == "SPOT_V4_MARKET_PRESSURE_RESILIENCE_V2"
        timeframes = resilience.get("timeframes") if isinstance(resilience.get("timeframes"), dict) else {}
        state = str(signal.get("state") or "")
        highest = int(signal.get("highest_tp_hit") or 0)

        evidence.append({
            "signal_id": signal.get("signal_id"),
            "opportunity_id": signal.get("opportunity_id"),
            "generation_id": signal.get("generation_id"),
            "symbol": signal.get("symbol"),
            "decision_at": _iso(decision_at),
            "causal_eligible": bool(model_ok),
            "resilience_class": resilience.get("resilience_class") if model_ok else None,
            "resilience_score": resilience.get("resilience_score") if model_ok else None,
            "confirmation_state": resilience.get("confirmation_state") if model_ok else None,
            "risk_off_frames": list(resilience.get("risk_off_frames") or []) if model_ok else [],
            "timeframes": timeframes if model_ok else {},
            "terminal": bool(signal.get("terminal") or state in {"INVALID", "TARGETS_REACHED", "CLOSED", "WINDOW_COMPLETE"}),
            "invalid": state == "INVALID",
            "tp1_hit": highest >= 1,
            "highest_tp_hit": highest,
            "mfe_pct": _float(signal.get("mfe_pct")),
            "mae_pct": _float(signal.get("mae_pct")),
        })

    forward = _summarize(evidence)
    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "observed_at": _iso(now),
        "activation_at": _iso(activation_at),
        "selection_uses_outcome": False,
        "decision_authority": "NONE",
        "ranking_hint_only": True,
        "hard_gate": False,
        "automatic_promotion": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "timeframe_policy": {
            "primary": "5m",
            "confirmation": ["15m", "1h"],
            "five_minute_weight": 0.50,
            "fifteen_minute_weight": 0.30,
            "one_hour_weight": 0.20,
        },
        "forward_evaluation_policy": {
            "minimum_terminal_sample_for_first_review": 30,
            "historical_backfill": False,
            "outcome_feedback_into_classification": "FORBIDDEN",
            "goal": "MEASURE_COIN_RESILIENCE_AND_RELATIVE_STRENGTH_UNDER_MARKET_PRESSURE",
        },
        "forward_evidence": forward,
        "evidence": evidence,
    }
    _atomic_json(state_root / "latest.json", summary)
    _append_jsonl(
        state_root / "summary_history.jsonl",
        {key: value for key, value in summary.items() if key != "evidence"},
    )
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--app-root",
        type=Path,
        default=Path("/home/coin_screener_v4_0_0_rc1_1"),
    )
    parser.add_argument("--signal-dir", type=Path)
    parser.add_argument("--state-root", type=Path)
    args = parser.parse_args()

    research = args.app_root / "research"
    result = run(
        signal_dir=args.signal_dir or research / "spot_v4_signal_dev_paper_v1" / "signals",
        state_root=args.state_root or research / "spot_v4_market_pressure_resilience_evidence_v2",
    )
    print(json.dumps({k: v for k, v in result.items() if k != "evidence"}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
