#!/usr/bin/env python3
from __future__ import annotations

"""Causal USDT.D quality replay + forward shadow evidence.

This observer has no decision authority. Historical rows use the immutable
Signal Dev decision-time BTC/relative-strength context and reconstruct only
USDT.D from samples at-or-before decision_at. Forward evidence is cut over from
first activation and accumulates while PROD PAPER continues normally.
"""

import argparse
from collections import Counter, defaultdict
from datetime import UTC, datetime
import json
import os
from pathlib import Path
import tempfile
from typing import Any

from screener_v33.spot_v4.causal_market_context_v1 import (
    load_usdt_history,
    usdt_context_at,
)
from screener_v33.spot_v4.unified_market_context_v1 import _usdt_shadow_quality

MODEL = "SPOT_V4_USDTD_SHADOW_QUALITY_EVIDENCE_V1"
SCHEMA_VERSION = "1.0.0"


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
    rows = []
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
    classes = Counter(str(row.get("shadow_label") or "UNKNOWN") for row in rows)
    eligible = [row for row in rows if row.get("causal_eligible")]
    terminal = [row for row in eligible if row.get("terminal")]

    by_class: dict[str, dict[str, Any]] = {}
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in terminal:
        grouped[str(row.get("shadow_label") or "UNKNOWN")].append(row)

    for label, group in sorted(grouped.items()):
        tp1 = sum(bool(row.get("tp1_hit")) for row in group)
        invalid = sum(bool(row.get("invalid")) for row in group)
        by_class[label] = {
            "terminal": len(group),
            "tp1_plus": tp1,
            "invalid": invalid,
            "tp1_rate_pct": round(tp1 / len(group) * 100.0, 4) if group else None,
            "invalid_rate_pct": round(invalid / len(group) * 100.0, 4) if group else None,
        }

    strong = [row for row in terminal if row.get("shadow_label") == "STRONG_OPPOSITION"]
    return {
        "signals": len(rows),
        "causal_eligible": len(eligible),
        "causal_unavailable": len(rows) - len(eligible),
        "terminal_causal_eligible": len(terminal),
        "classifications": dict(sorted(classes.items())),
        "terminal_by_class": by_class,
        "strong_opposition_counterfactual": {
            "would_block_terminal": len(strong),
            "invalid_avoided": sum(bool(row.get("invalid")) for row in strong),
            "tp1_winner_false_rejection": sum(bool(row.get("tp1_hit")) for row in strong),
        },
    }


def run(
    *,
    signal_dir: Path,
    usdt_history_path: Path,
    state_root: Path,
    observed_at: datetime | None = None,
) -> dict[str, Any]:
    now = (observed_at or datetime.now(UTC)).astimezone(UTC)
    state_root.mkdir(parents=True, exist_ok=True)
    activation_path = state_root / "activation.json"
    activation = _read_json(activation_path)
    if not activation:
        activation = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "activation_at": _iso(now),
            "baseline_signal_ids": sorted(
                str(row.get("signal_id"))
                for row in _signals(signal_dir)
                if row.get("signal_id")
            ),
            "no_backfill_forward": True,
        }
        _atomic_json(activation_path, activation)

    activation_at = _parse_dt(activation.get("activation_at")) or now
    history = load_usdt_history(usdt_history_path)
    evidence: list[dict[str, Any]] = []

    for signal in _signals(signal_dir):
        decision_at = _parse_dt(signal.get("decision_at"))
        if decision_at is None:
            continue
        market = signal.get("market_context") if isinstance(signal.get("market_context"), dict) else {}
        btc = market.get("btc") if isinstance(market.get("btc"), dict) else {}
        strength = (
            market.get("relative_strength")
            if isinstance(market.get("relative_strength"), dict)
            else {}
        )
        usdt = usdt_context_at(history, decision_at)
        shadow = _usdt_shadow_quality(
            side=signal.get("side") or "LONG",
            btc=btc,
            usdt=usdt,
            strength=strength,
        )
        frames = usdt.get("usdt_d_frames") if isinstance(usdt.get("usdt_d_frames"), dict) else {}
        causal_eligible = bool(
            usdt.get("usdt_d_available")
            and frames.get("15m", {}).get("ready")
            and frames.get("1h", {}).get("ready")
        )
        state = str(signal.get("state") or "")
        highest = int(signal.get("highest_tp_hit") or 0)
        evidence.append({
            "signal_id": signal.get("signal_id"),
            "public_signal_id": signal.get("public_signal_id"),
            "opportunity_id": signal.get("opportunity_id"),
            "symbol": signal.get("symbol"),
            "decision_at": _iso(decision_at),
            "forward_post_activation": decision_at >= activation_at,
            "causal_eligible": causal_eligible,
            "usdt_d_sample_at": usdt.get("usdt_d_sample_at"),
            "usdt_d_sample_age_min": usdt.get("usdt_d_sample_age_at_decision_min"),
            "usdt_d_maturity": usdt.get("usdt_d_maturity"),
            "usdt_d_transition_state": usdt.get("usdt_d_transition_state"),
            "shadow_label": shadow.get("label"),
            "shadow_reason": shadow.get("reason"),
            "would_block_if_promoted": shadow.get("would_block_if_promoted"),
            "terminal": bool(signal.get("terminal") or state in {"INVALID", "TARGETS_REACHED", "CLOSED", "WINDOW_COMPLETE"}),
            "invalid": state == "INVALID",
            "tp1_hit": highest >= 1,
            "highest_tp_hit": highest,
            "mfe_pct": _float(signal.get("mfe_pct")),
            "mae_pct": _float(signal.get("mae_pct")),
        })

    historical_rows = [
        row for row in evidence if not row.get("forward_post_activation")
    ]
    forward_rows = [
        row for row in evidence if row.get("forward_post_activation")
    ]
    historical = _summarize(historical_rows)
    forward = _summarize(forward_rows)
    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "observed_at": _iso(now),
        "activation_at": _iso(activation_at),
        "selection_uses_outcome": False,
        "decision_authority": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "historical_causal_replay": historical,
        "forward_shadow": forward,
        "forward_promotion_policy": {
            "minimum_terminal_sample": 30,
            "historical_and_forward_consistency_required": True,
            "automatic_promotion": False,
        },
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
    parser.add_argument("--usdt-d-history", type=Path)
    parser.add_argument("--state-root", type=Path)
    args = parser.parse_args()

    research = args.app_root / "research"
    result = run(
        signal_dir=args.signal_dir or research / "spot_v4_signal_dev_paper_v1" / "signals",
        usdt_history_path=args.usdt_d_history or research / "spot_v4_macro_context_v1" / "usdt_d_history.jsonl",
        state_root=args.state_root or research / "spot_v4_usdtd_shadow_quality_evidence_v1",
    )
    print(json.dumps({k: v for k, v in result.items() if k != "evidence"}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
