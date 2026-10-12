#!/usr/bin/env python3
from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import UTC, datetime
import fcntl
import json
import os
from pathlib import Path
import tempfile
import time

from screener_v33.client import BinancePublicClient
from screener_v33.spot_v4.current_macro_context_v1 import (
    build_current_macro_context_from_state_root,
)

from screener_v33.spot_v4.unified_market_context_v1 import (
    _market_pressure_resilience_v2,
    apply_resilience_memory,
    build_market_context_registry,
    classify_context_changes,
)
from screener_v33.spot_v4.usdt_d_provider_v1 import refresh_usdt_d_history

DEFAULT_UNIFIED_STATE = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_unified_opportunity_v1/latest.json"
)
DEFAULT_USDTD_HISTORY = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_macro_context_v1/usdt_d_history.jsonl"
)
DEFAULT_STATE_ROOT = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_unified_market_context_v1"
)
DEFAULT_MACRO_STATE_ROOT = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_weekly_macro_context_v1"
)

DEFAULT_FRESH_ROTATION = Path(
    "/home/market-intelligence-research/fresh_rotation_top10_latest.json"
)
DEFAULT_MARKET_MOVER_RESILIENCE_ROOT = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_market_mover_resilience_context_v1"
)
MARKET_MOVER_RESILIENCE_MODEL = "SPOT_V4_MARKET_MOVER_RESILIENCE_CONTEXT_V1"
MARKET_MOVER_RESILIENCE_SCHEMA = "1.0.0"


def _read_json(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return value


def _atomic_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w",
        encoding="utf-8",
        dir=path.parent,
        delete=False,
    ) as tmp:
        json.dump(payload, tmp, indent=2, sort_keys=True)
        tmp.write("\n")
        temp = Path(tmp.name)
    os.replace(temp, path)
    path.chmod(0o644)


def _market_mover_rows(snapshot: dict) -> list[dict]:
    market_movers = snapshot.get("market_movers")
    if not isinstance(market_movers, dict):
        return []
    windows = market_movers.get("windows")
    if not isinstance(windows, dict):
        return []
    by_symbol: dict[str, dict] = {}
    for window_name in ("1h", "4h", "24h"):
        payload = windows.get(window_name)
        if not isinstance(payload, dict):
            continue
        for key in ("gainers", "losers"):
            rows = payload.get(key)
            if not isinstance(rows, list):
                continue
            for raw in rows[:10]:
                if not isinstance(raw, dict):
                    continue
                symbol = str(raw.get("symbol") or "").upper().strip()
                if not symbol:
                    continue
                row = by_symbol.setdefault(symbol, dict(raw))
                row.setdefault("market_mover_windows", [])
                if window_name not in row["market_mover_windows"]:
                    row["market_mover_windows"].append(window_name)
    return list(by_symbol.values())



def _s8_mover_fallback_paths() -> dict[str, Path]:
    """Prevent internal Market Mover fallback from reading legacy /home.

    Legacy still uses historical function defaults. S8 binds both optional
    fallback inputs to the strictly isolated BS state directory.
    """
    if not os.environ.get("SPOT_V4_S8_TRUSTED_CODE_ROOT", "").strip():
        return {}
    root = Path(os.environ.get("SPOT_V4_S8_MUTABLE_RUNTIME_ROOT", ""))
    if root != Path("/var/lib/bottrade-spot-s8/bs"):
        raise RuntimeError("S8_MARKET_FALLBACK_ROOT_MISMATCH")
    return {
        "fresh_rotation_path": root / "research" /
            "spot_v4_bs_fresh_rotation_refresh_v1" / "fresh_rotation_top10_latest.json",
        "state_root": root / "research" / "spot_v4_market_mover_resilience_context_v1",
    }


def _refresh_market_mover_resilience_fallback(
    *,
    unified_market_context: dict,
    fresh_rotation_path: Path = DEFAULT_FRESH_ROTATION,
    state_root: Path = DEFAULT_MARKET_MOVER_RESILIENCE_ROOT,
) -> dict:
    """Fill resilience coverage for Market Movers outside Unified Opportunity.

    The fallback intentionally reuses the already-produced BTC/USDT.D context
    and Market Mover 1H return. It performs no extra Binance/network requests
    and has no admission/READY/execution authority.
    """

    latest_path = state_root / "latest.json"
    prior = _read_json(latest_path) if latest_path.exists() else None
    snapshot = _read_json(fresh_rotation_path)
    metadata = snapshot.get("metadata") if isinstance(snapshot.get("metadata"), dict) else {}
    mover_capture = metadata.get("captured_at_utc")
    observed_raw = unified_market_context.get("observed_at")
    try:
        observed_dt = datetime.fromisoformat(str(observed_raw).replace("Z", "+00:00"))
        mover_dt = datetime.fromisoformat(str(mover_capture).replace("Z", "+00:00"))
        if observed_dt.tzinfo is None:
            observed_dt = observed_dt.replace(tzinfo=UTC)
        if mover_dt.tzinfo is None:
            mover_dt = mover_dt.replace(tzinfo=UTC)
        mover_age_seconds = (observed_dt - mover_dt).total_seconds()
    except Exception as exc:
        raise ValueError(f"MARKET_MOVER_CAPTURE_TIME_INVALID:{exc}") from exc
    if mover_age_seconds < -1.0:
        raise ValueError("MARKET_MOVER_CAPTURE_FROM_FUTURE")
    if mover_age_seconds > 15.0 * 60.0:
        raise ValueError("MARKET_MOVER_CAPTURE_STALE")

    contexts = unified_market_context.get("contexts")
    if not isinstance(contexts, list) or not contexts:
        raise ValueError("UNIFIED_MARKET_CONTEXT_EMPTY")
    sample = next((row for row in contexts if isinstance(row, dict) and row.get("btc")), None)
    if not sample:
        raise ValueError("GLOBAL_MARKET_REFERENCE_UNAVAILABLE")

    btc = sample.get("btc") if isinstance(sample.get("btc"), dict) else {}
    usdt = sample.get("usdt_d") if isinstance(sample.get("usdt_d"), dict) else {}
    btc_1h = btc.get("btc_ret_1h_pct")
    try:
        btc_1h = float(btc_1h)
    except (TypeError, ValueError):
        btc_1h = None

    unified_symbols = {
        str(row.get("symbol") or "").upper()
        for row in contexts
        if isinstance(row, dict) and row.get("symbol")
    }
    rows = []
    source_rows = _market_mover_rows(snapshot)
    for raw in source_rows:
        symbol = str(raw.get("symbol") or "").upper()
        if not symbol or symbol in unified_symbols:
            continue
        try:
            coin_1h = float(raw.get("change_1h_pct"))
        except (TypeError, ValueError):
            continue
        strength = {
            "coin_ret_1h_pct": coin_1h,
            "coin_vs_btc_1h_pct_points": (
                None if btc_1h is None else coin_1h - btc_1h
            ),
        }
        resilience = _market_pressure_resilience_v2(
            btc=btc,
            usdt=usdt,
            strength=strength,
        )
        rows.append({
            "model": MARKET_MOVER_RESILIENCE_MODEL,
            "schema_version": MARKET_MOVER_RESILIENCE_SCHEMA,
            "symbol": symbol,
            "observed_at": unified_market_context.get("observed_at"),
            "source_market_mover_captured_at": mover_capture,
            "source_windows": list(raw.get("market_mover_windows") or []),
            "source_change_1h_pct": coin_1h,
            "market_pressure_resilience": resilience,
            "ranking_hint_only": True,
            "hard_gate": False,
            "decision_authority": "NONE",
            "used_for_decision": False,
            "ready_mutation": False,
            "execution_effect": "NONE",
        })

    state = {
        "model": MARKET_MOVER_RESILIENCE_MODEL,
        "schema_version": MARKET_MOVER_RESILIENCE_SCHEMA,
        "observed_at": unified_market_context.get("observed_at"),
        "source_market_context_model": unified_market_context.get("model"),
        "source_market_context_schema": unified_market_context.get("schema_version"),
        "source_market_mover_captured_at": mover_capture,
        "source_market_mover_rows": len(source_rows),
        "unified_symbols_skipped": len(
            {str(r.get("symbol") or "").upper() for r in source_rows} & unified_symbols
        ),
        "contexts": rows,
        "counts": {"contexts": len(rows)},
        "ranking_hint_only": True,
        "hard_gate": False,
        "decision_authority": "NONE",
        "used_for_decision": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "execution_effect": "NONE",
    }
    state = apply_resilience_memory(prior, state)
    _atomic_json(latest_path, state)
    _atomic_json(
        state_root / "latest_summary.json",
        {
            "model": MARKET_MOVER_RESILIENCE_MODEL,
            "schema_version": MARKET_MOVER_RESILIENCE_SCHEMA,
            "observed_at": state.get("observed_at"),
            "counts": state.get("counts"),
            "source_market_mover_rows": state.get("source_market_mover_rows"),
            "unified_symbols_skipped": state.get("unified_symbols_skipped"),
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "status": "PASS",
        },
    )
    return state


def _append_events(path: Path, events: list[dict]) -> None:
    if not events:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_APPEND | os.O_CREAT | os.O_WRONLY, 0o644)
    try:
        for event in events:
            payload = (
                json.dumps(event, sort_keys=True, separators=(",", ":")) + "\n"
            ).encode("utf-8")
            os.write(fd, payload)
    finally:
        os.close(fd)
    path.chmod(0o644)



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


def _run_once(args) -> int:
    started = time.monotonic()
    latest_path = args.state_root / "latest.json"
    events_path = args.state_root / "events.jsonl"
    summary_path = args.state_root / "latest_summary.json"

    prior = _read_json(latest_path) if latest_path.exists() else None
    unified = _read_json(args.unified_opportunity_state)

    # Unified Market Context owns USDT.D freshness. Provider failure is
    # fail-open because USDT.D remains telemetry-only; the causal builder will
    # reuse last-known-good history and expose explicit stale/unavailable state.
    try:
        usdt_refresh = refresh_usdt_d_history(args.usdt_d_history)
    except Exception as exc:
        usdt_refresh = {
            "model": "SPOT_V4_USDTD_PROVIDER_V1",
            "refresh_owner": "UNIFIED_MARKET_CONTEXT",
            "execution_effect": "NONE",
            "status": "REFRESH_EXCEPTION_USING_LAST_KNOWN_GOOD",
            "appended": False,
            "error": f"{type(exc).__name__}:{exc}",
        }

    macro_context = build_current_macro_context_from_state_root(
        args.macro_state_root,
        as_of=datetime.now(UTC),
    )
    current = build_market_context_registry(
        unified_state=unified,
        client=BinancePublicClient(),
        usdt_history_path=args.usdt_d_history,
        upstream_max_age_minutes=args.upstream_max_age_minutes,
        current_macro_context=macro_context,
    )
    current = apply_resilience_memory(prior, current)
    events = classify_context_changes(prior, current)
    runtime_seconds = time.monotonic() - started

    _atomic_json(latest_path, current)
    _append_events(events_path, events)

    try:
        mover_fallback = _refresh_market_mover_resilience_fallback(
            unified_market_context=current,
            **_s8_mover_fallback_paths(),
        )
        mover_fallback_status = {
            "status": "PASS",
            "model": mover_fallback.get("model"),
            "contexts": len(mover_fallback.get("contexts") or []),
            "counts": mover_fallback.get("counts"),
        }
    except Exception as exc:
        mover_fallback_status = {
            "status": "FAIL_OPEN",
            "error": f"{type(exc).__name__}:{exc}",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }

    _atomic_json(
        summary_path,
        {
            "model": current["model"],
            "schema_version": current["schema_version"],
            "execution_effect": "NONE",
            "decision_authority": "NONE",
            "observed_at": current["observed_at"],
            "upstream": current["upstream"],
            "counts": current["counts"],
            "global_errors": current["global_errors"],
            "macro_context": {
                "status": macro_context.get("status"),
                "macro_context_id": macro_context.get("macro_context_id"),
                "baseline_id": macro_context.get("baseline_id"),
                "source_complete": macro_context.get("source_complete"),
                "degraded_sources": macro_context.get("degraded_sources"),
                "decision_authority": "NONE",
                "execution_effect": "NONE",
            },
            "usdt_d_refresh": usdt_refresh,
            "market_mover_resilience_fallback": mover_fallback_status,
            "events_emitted": len(events),
            "runtime_seconds": round(runtime_seconds, 6),
            "runner_lock": "EXCLUSIVE_FLOCK",
            "source_identity_preserved": True,
            "opportunity_mutation": False,
            "provenance_mutation": False,
            "strategy_mutation": False,
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        },
    )
    print(json.dumps(_read_json(summary_path), sort_keys=True))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--unified-opportunity-state",
        type=Path,
        default=DEFAULT_UNIFIED_STATE,
    )
    parser.add_argument(
        "--usdt-d-history",
        type=Path,
        default=DEFAULT_USDTD_HISTORY,
    )
    parser.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    parser.add_argument("--macro-state-root", type=Path, default=DEFAULT_MACRO_STATE_ROOT)
    parser.add_argument("--upstream-max-age-minutes", type=float, default=15.0)
    args = parser.parse_args()

    with _exclusive_state_lock(args.state_root):
        return _run_once(args)


if __name__ == "__main__":
    raise SystemExit(main())
