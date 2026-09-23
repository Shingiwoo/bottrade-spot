#!/usr/bin/env python3
from __future__ import annotations

"""MTF Early-W3 Telegram observer and forward-evidence collector.

This process is deliberately independent from canonical DETEKSI AWAL and READY.
It scans the forward-tracker universe in bounded round-robin batches, reconstructs
closed 15m Binance Spot klines, derives 30m context locally, emits an early
Telegram observability alert when an eligible MTF stage first appears, and keeps
forward outcome evidence. It never creates READY or mutates strategy/risk/room.

The active paper-owner wrapper launches this script asynchronously *after* the
existing DETEKSI AWAL delivery attempt. Therefore this observer cannot delay the
existing initial-detection Telegram path.
"""

from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
import fcntl
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import sys
import tempfile
from typing import Any, Mapping, Optional
from zoneinfo import ZoneInfo

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RUNTIME_ROOT = Path(os.environ.get("SPOT_V4_RUNTIME_ROOT", str(ROOT.parent))).absolute()
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screener_v33 import high_mover_telegram as hm  # noqa: E402
from screener_v33.config import is_excluded_spot_symbol  # noqa: E402

_PROFILE_CANDIDATES = (
    ROOT / "research" / "mtf_early_w3_profile_v1.py",
    RUNTIME_ROOT / "research" / "mtf_early_w3_profile_v1.py",
)
PROFILE_PATH = next((path for path in _PROFILE_CANDIDATES if path.is_file()), _PROFILE_CANDIDATES[-1])
_spec = importlib.util.spec_from_file_location("spot_v4_mtf_early_w3_profile_v1", PROFILE_PATH)
if _spec is None or _spec.loader is None:
    raise RuntimeError(f"PROFILE_LOAD_FAILED:{PROFILE_PATH}")
PROFILE = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(PROFILE)

MODEL = "SPOT_V4_MTF_EARLY_W3_TELEGRAM_V1"\nLEGACY_INITIAL_DETECTION_TOPIC_RETIRED = True
SCHEMA_VERSION = "1.1.0"
TOPIC_NAME = "🔎 DETEKSI AWAL"
TIMEZONE = ZoneInfo("Asia/Jakarta")
KLINE_URL = "https://api.binance.com/api/v3/klines"
DEFAULT_BATCH = 60
DEFAULT_COOLDOWN_HOURS = 6.0
DEFAULT_HORIZON_HOURS = 24.0
ELIGIBLE_STAGES = {
    PROFILE.W1_IMPULSE_CONFIRMED,
    PROFILE.W2_30M_FIB_ZONE,
    PROFILE.W2_30M_FIB_ZONE_PROVISIONAL,
    PROFILE.ENTRY_REFINEMENT_15M,
    PROFILE.W3_ENTRY_CANDIDATE,
}


def _truthy(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return str(raw).strip().lower() in {"1", "true", "yes", "on", "enabled"}


def _fnum(value: Any) -> Optional[float]:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _ts(value: Any) -> Optional[datetime]:
    if value in (None, ""):
        return None
    try:
        stamp = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC)


def _iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _number(value: Any) -> str:
    if value in (None, ""):
        return "-"
    try:
        number = Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        return "-"
    if not number.is_finite():
        return "-"
    text = format(number, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in {"", "-0"} else text


def _display_time(value: Any) -> str:
    stamp = _ts(value)
    if stamp is None:
        return "-"
    return stamp.astimezone(TIMEZONE).strftime("%d-%m-%Y %H:%M:%S WIB")


def _display_symbol(symbol: str) -> str:
    text = str(symbol or "-").upper()
    base = text[:-4] if text.endswith("USDT") else text
    return f"${base}/USDT"


def _runtime_root() -> Path:
    return Path(os.environ.get("SPOT_V4_RUNTIME_ROOT", str(RUNTIME_ROOT))).absolute()


def _tracker_path(runtime_root: Path) -> Path:
    return runtime_root / "state" / "forward_high_mover_v4.json"


def _state_path(runtime_root: Path) -> Path:
    configured = os.environ.get("SPOT_V4_MTF_EARLY_W3_STATE")
    return Path(configured) if configured else runtime_root / "research" / "mtf_early_w3_telegram_v1.json"


def _journal_path(runtime_root: Path) -> Path:
    configured = os.environ.get("SPOT_V4_MTF_EARLY_W3_JOURNAL")
    return Path(configured) if configured else runtime_root / "research" / "mtf_early_w3_telegram_v1.jsonl"


def _lock_path(runtime_root: Path) -> Path:
    return runtime_root / "research" / "mtf_early_w3_telegram_v1.lock"


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return dict(value) if isinstance(value, Mapping) else {}


def _write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = dict(payload)
    data.setdefault("model", MODEL)
    data.setdefault("schema_version", SCHEMA_VERSION)
    data["updated_at"] = _iso(datetime.now(UTC))
    fd, temporary = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, sort_keys=True, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass


def _journal(path: Path, event: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(dict(event), ensure_ascii=False, sort_keys=True) + "\n")


def latest_tracker_rows(payload: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """Return the newest active checkpoint row per symbol."""
    active = payload.get("active") if isinstance(payload.get("active"), Mapping) else {}
    latest: dict[str, dict[str, Any]] = {}
    for row in active.values():
        if not isinstance(row, Mapping):
            continue
        symbol = str(row.get("symbol") or "").upper()
        if not symbol or is_excluded_spot_symbol(symbol):
            continue
        prior = latest.get(symbol)
        row_time = _ts(row.get("last_observed_at") or row.get("checkpoint_at"))
        prior_time = _ts((prior or {}).get("last_observed_at") or (prior or {}).get("checkpoint_at"))
        if prior is None or (row_time is not None and (prior_time is None or row_time > prior_time)):
            latest[symbol] = dict(row)
    return latest


def _frame_from_rows(rows: Any, cutoff: datetime) -> pd.DataFrame:
    parsed: list[dict[str, Any]] = []
    cutoff_ms = int(cutoff.timestamp() * 1000)
    if not isinstance(rows, list):
        return pd.DataFrame()
    for row in rows:
        if not isinstance(row, (list, tuple)) or len(row) < 7:
            continue
        try:
            close_ms = int(row[6])
            if close_ms >= cutoff_ms:
                continue
            parsed.append({
                "open_time": pd.to_datetime(int(row[0]), unit="ms", utc=True),
                "open": float(row[1]),
                "high": float(row[2]),
                "low": float(row[3]),
                "close": float(row[4]),
                "volume": float(row[5]),
                "close_time": pd.to_datetime(close_ms, unit="ms", utc=True),
            })
        except (TypeError, ValueError, OverflowError):
            continue
    return pd.DataFrame(parsed)


def _fetch_frame(symbol: str, now: datetime, *, timeout: float = 5.0) -> pd.DataFrame:
    response = requests.get(
        KLINE_URL,
        params={
            "symbol": symbol,
            "interval": "15m",
            "endTime": int(now.timestamp() * 1000) - 1,
            "limit": 96,
        },
        timeout=timeout,
    )
    response.raise_for_status()
    return _frame_from_rows(response.json(), now)


def _setup_id(symbol: str, profile: Mapping[str, Any]) -> str:
    ew15 = profile.get("elliott_15m") if isinstance(profile.get("elliott_15m"), Mapping) else {}
    identity = "|".join([
        str(symbol).upper(),
        str(ew15.get("origin_ll") or "-"),
        str(ew15.get("target_lh") or "-"),
    ])
    return hashlib.sha256(identity.encode("utf-8")).hexdigest()[:16]


def _route(runtime_root: Path) -> tuple[str, str, Optional[int]]:
    # Phase 9E.0: DETEKSI AWAL is retired. Keep research classification
    # importable but make accidental/manual Telegram delivery impossible.
    if LEGACY_INITIAL_DETECTION_TOPIC_RETIRED:
        return "", "", None

    hm.load_env_file()
    token = (
        os.environ.get("TELEGRAM_BOT_TOKEN")
        or os.environ.get("TELEGRAM_SPOT_BOT_TOKEN")
        or os.environ.get("TELEGRAM_TOKEN")
        or ""
    ).strip()
    chat = (
        os.environ.get("TELEGRAM_CHAT_HM_INITIAL_DETECTION")
        or os.environ.get("TELEGRAM_HM_INITIAL_DETECTION_CHAT_ID")
        or os.environ.get("TELEGRAM_CHAT_ID")
        or os.environ.get("TELEGRAM_SPOT_CHAT_ID")
        or ""
    ).strip()
    thread_raw = (
        os.environ.get("TELEGRAM_THREAD_HM_INITIAL_DETECTION")
        or os.environ.get("TELEGRAM_HM_INITIAL_DETECTION_THREAD_ID")
        or ""
    ).strip()
    try:
        thread = int(thread_raw) if thread_raw else None
    except ValueError:
        thread = None
    if thread is None:
        initial_state = _read_json(runtime_root / "paper" / "telegram_initial_detection_v1.json")
        try:
            thread = int(initial_state.get("message_thread_id"))
        except (TypeError, ValueError):
            thread = None
    return token, chat, thread


def format_alert(symbol: str, profile: Mapping[str, Any], frame: pd.DataFrame) -> str:
    """Price and time deliberately come from the same last closed 15m candle."""
    last = frame.iloc[-1]
    price = float(last["close"])
    closed_at = last["close_time"].to_pydatetime()
    fib = profile.get("fib_30m_zone") if isinstance(profile.get("fib_30m_zone"), Mapping) else {}
    stage = str(profile.get("stage") or "-")
    score = profile.get("confluence_score_research")
    lines = [
        "🔎 DETEKSI AWAL — POLA MTF",
        "",
        _display_symbol(symbol),
        "",
        f"Harga Candle : {_number(price)}",
        f"Waktu Candle : {_display_time(closed_at)}",
        "",
        "Profile : MTF EARLY W3",
        "TF      : 15M primary / 30M secondary",
        f"State   : {stage}",
    ]
    lower = _fnum(fib.get("lower_0500"))
    upper = _fnum(fib.get("upper_0383"))
    if lower is not None or upper is not None:
        lines.extend([
            "",
            f"Fib 0.383 : {_number(upper)}",
            f"Fib 0.500 : {_number(lower)}",
        ])
    if score is not None:
        lines.append(f"Score Riset : {score}/100")
    lines.extend([
        "",
        "Status : PEMANTAUAN POLA",
        "⚠️ Belum signal entry.",
    ])
    return "\n".join(lines)


def _update_forward_outcomes(
    state: dict[str, Any],
    latest_rows: Mapping[str, Mapping[str, Any]],
    now: datetime,
    journal_path: Path,
) -> None:
    alerts = state.setdefault("alerts", {})
    horizon = max(1.0, float(os.environ.get("SPOT_V4_MTF_EARLY_W3_OUTCOME_HOURS", DEFAULT_HORIZON_HOURS)))
    for item in list(alerts.values()):
        if not isinstance(item, dict):
            continue
        first_at = _ts(item.get("first_alerted_at"))
        entry = _fnum(item.get("first_price"))
        symbol = str(item.get("symbol") or "").upper()
        if first_at is None or entry is None or entry <= 0 or not symbol:
            continue
        row = latest_rows.get(symbol) or {}
        price = _fnum(row.get("last_price") or row.get("checkpoint_price"))
        if price is not None and price > 0:
            move = (price / entry - 1.0) * 100.0
            item["last_price"] = round(price, 12)
            item["last_return_pct"] = round(move, 6)
            item["mfe_pct"] = round(max(_fnum(item.get("mfe_pct")) or 0.0, move), 6)
            item["mae_pct"] = round(min(_fnum(item.get("mae_pct")) or 0.0, move), 6)
            for threshold in (4, 8, 12, 20):
                field = f"first_{threshold}pct_at"
                if move >= threshold and not item.get(field):
                    item[field] = _iso(now)
                    _journal(journal_path, {
                        "event": f"HIT_{threshold}PCT",
                        "at": _iso(now),
                        "symbol": symbol,
                        "setup_id": item.get("setup_id"),
                        "price": round(price, 12),
                        "return_pct": round(move, 6),
                    })
        age_hours = (now - first_at).total_seconds() / 3600.0
        item["age_hours"] = round(max(0.0, age_hours), 6)
        if age_hours >= horizon and item.get("outcome_status") != "MATURE_24H":
            item["outcome_status"] = "MATURE_24H"
            item["matured_at"] = _iso(now)
            _journal(journal_path, {
                "event": "MATURE_24H",
                "at": _iso(now),
                "symbol": symbol,
                "setup_id": item.get("setup_id"),
                "mfe_pct": item.get("mfe_pct"),
                "mae_pct": item.get("mae_pct"),
            })


def _undiscovered_universe(latest_rows: Mapping[str, Mapping[str, Any]]) -> list[str]:
    return sorted(
        symbol for symbol, row in latest_rows.items()
        if not row.get("first_discovered_at")
    )


def _select_symbols(
    latest_rows: Mapping[str, Mapping[str, Any]],
    state: dict[str, Any],
    batch: int,
) -> list[str]:
    """Round-robin undiscovered universe, with active alerted setups first."""
    alerts = state.get("alerts") if isinstance(state.get("alerts"), Mapping) else {}
    priority: list[str] = []
    for item in alerts.values():
        if not isinstance(item, Mapping) or item.get("outcome_status") == "MATURE_24H":
            continue
        symbol = str(item.get("symbol") or "").upper()
        if symbol in latest_rows and symbol not in priority:
            priority.append(symbol)
    priority = priority[: min(15, batch)]

    universe = _undiscovered_universe(latest_rows)
    if not universe:
        return priority
    cursor = int(state.get("cursor") or 0) % len(universe)
    remaining = max(0, batch - len(priority))
    chosen: list[str] = []
    for offset in range(min(remaining, len(universe))):
        symbol = universe[(cursor + offset) % len(universe)]
        if symbol not in priority:
            chosen.append(symbol)
    state["cursor"] = (cursor + max(1, remaining)) % len(universe)
    return priority + chosen


def _bootstrap_status(state: dict[str, Any], universe: list[str], clock: datetime) -> bool:
    if state.get("bootstrap_complete_at"):
        return False
    state.setdefault("bootstrap_started_at", _iso(clock))
    state.setdefault("bootstrap_seen_symbols", [])
    state.setdefault("baseline_setup_keys", [])
    if not universe:
        state["bootstrap_complete_at"] = _iso(clock)
        return False
    return True


def run_cycle(runtime_root: Optional[Path] = None, now: Optional[datetime] = None) -> dict[str, Any]:
    root = (runtime_root or _runtime_root()).absolute()
    clock = now or datetime.now(UTC)
    clock = clock.replace(tzinfo=UTC) if clock.tzinfo is None else clock.astimezone(UTC)
    result: dict[str, Any] = {
        "model": MODEL,
        "enabled": _truthy("SPOT_V4_MTF_EARLY_W3_TELEGRAM_ENABLED", True),
        "authority": "OBSERVABILITY_ONLY",
        "entry_authority": "NO",
        "ready_mutation": False,
        "live_order_change": False,
        "bootstrap": False,
        "scanned": 0,
        "classified": 0,
        "eligible": 0,
        "sent": 0,
        "deduplicated": 0,
        "suppressed_bootstrap": 0,
        "failed": 0,
        "errors": [],
    }
    if not result["enabled"]:
        result["reason"] = "DISABLED"
        return result

    tracker = _read_json(_tracker_path(root))
    latest = latest_tracker_rows(tracker)
    state_path = _state_path(root)
    journal_path = _journal_path(root)
    state = _read_json(state_path)
    state.setdefault("alerts", {})
    state.setdefault("last_symbol_alert_at", {})
    _update_forward_outcomes(state, latest, clock, journal_path)

    universe = _undiscovered_universe(latest)
    bootstrap = _bootstrap_status(state, universe, clock)
    result["bootstrap"] = bootstrap
    batch = max(1, min(100, int(os.environ.get("SPOT_V4_MTF_EARLY_W3_SCAN_BATCH", DEFAULT_BATCH))))
    symbols = _select_symbols(latest, state, batch)
    token, chat, thread = _route(root)
    cooldown_hours = max(0.0, float(os.environ.get("SPOT_V4_MTF_EARLY_W3_COOLDOWN_HOURS", DEFAULT_COOLDOWN_HOURS)))
    baseline_keys = set(str(item) for item in state.get("baseline_setup_keys", []) if item)
    bootstrap_seen = set(str(item) for item in state.get("bootstrap_seen_symbols", []) if item)

    for symbol in symbols:
        result["scanned"] += 1
        try:
            frame = _fetch_frame(symbol, clock)
            if len(frame) < 8:
                if bootstrap and symbol in universe:
                    bootstrap_seen.add(symbol)
                continue
            profile = PROFILE.classify_mtf(frame)
            result["classified"] += 1
        except Exception as exc:
            result["failed"] += 1
            result["errors"].append({"symbol": symbol, "error": f"{type(exc).__name__}:{exc}"})
            continue

        if bootstrap and symbol in universe:
            bootstrap_seen.add(symbol)
        setup_id = _setup_id(symbol, profile)
        key = f"{symbol}|{setup_id}"
        stage = str(profile.get("stage") or "")

        if bootstrap:
            if stage in ELIGIBLE_STAGES:
                baseline_keys.add(key)
                result["suppressed_bootstrap"] += 1
            continue

        if key in baseline_keys:
            result["deduplicated"] += 1
            continue

        prior = state["alerts"].get(key)
        if isinstance(prior, dict):
            if prior.get("latest_stage") != stage:
                prior["latest_stage"] = stage
                prior["latest_stage_at"] = _iso(clock)
                prior.setdefault("progression", []).append({"at": _iso(clock), "stage": stage})
                if stage == PROFILE.INVALID and not prior.get("invalidated_at"):
                    prior["invalidated_at"] = _iso(clock)
                    _journal(journal_path, {
                        "event": "STRUCTURE_INVALIDATED",
                        "at": _iso(clock),
                        "symbol": symbol,
                        "setup_id": setup_id,
                    })
            result["deduplicated"] += 1
            continue

        if stage not in ELIGIBLE_STAGES:
            continue
        result["eligible"] += 1

        last_symbol_at = _ts(state["last_symbol_alert_at"].get(symbol))
        if last_symbol_at is not None and (clock - last_symbol_at).total_seconds() < cooldown_hours * 3600.0:
            result["deduplicated"] += 1
            continue
        if not token or not chat or thread is None:
            result["failed"] += 1
            result["errors"].append({"symbol": symbol, "error": "TELEGRAM_ROUTE_NOT_CONFIGURED"})
            continue

        candle = frame.iloc[-1]
        price = float(candle["close"])
        candle_at = candle["close_time"].to_pydatetime()
        message = format_alert(symbol, profile, frame)
        ok, detail, message_id = hm.send_message(token, chat, message, thread)
        if not ok or message_id is None:
            result["failed"] += 1
            state["alerts"][key] = {
                "symbol": symbol,
                "setup_id": setup_id,
                "first_stage": stage,
                "first_price": round(price, 12),
                "first_candle_at": _iso(candle_at),
                "first_alerted_at": _iso(clock),
                "delivery_status": "FAILED_NO_AUTO_RETRY",
                "detail": detail,
                "latest_stage": stage,
                "progression": [{"at": _iso(clock), "stage": stage}],
                "mfe_pct": 0.0,
                "mae_pct": 0.0,
            }
            state["last_symbol_alert_at"][symbol] = _iso(clock)
            continue

        evidence = {
            "symbol": symbol,
            "setup_id": setup_id,
            "first_stage": stage,
            "first_price": round(price, 12),
            "first_candle_at": _iso(candle_at),
            "first_alerted_at": _iso(clock),
            "message_id": message_id,
            "message_thread_id": thread,
            "delivery_status": "SENT",
            "latest_stage": stage,
            "progression": [{"at": _iso(clock), "stage": stage}],
            "fib_30m_zone": profile.get("fib_30m_zone"),
            "confluence_score_research": profile.get("confluence_score_research"),
            "fvg_overlaps_30m_fib": profile.get("fvg_overlaps_30m_fib"),
            "demand_overlaps_30m_fib": profile.get("demand_overlaps_30m_fib"),
            "volume_15m": profile.get("volume_15m"),
            "mfe_pct": 0.0,
            "mae_pct": 0.0,
            "outcome_status": "FORWARD_COLLECTING",
            "entry_authority": "NO",
        }
        state["alerts"][key] = evidence
        state["last_symbol_alert_at"][symbol] = _iso(clock)
        _journal(journal_path, {"event": "TELEGRAM_ALERT_SENT", "at": _iso(clock), **evidence})
        result["sent"] += 1

    if bootstrap:
        state["bootstrap_seen_symbols"] = sorted(bootstrap_seen)
        state["baseline_setup_keys"] = sorted(baseline_keys)
        universe_set = set(universe)
        if universe_set.issubset(bootstrap_seen):
            state["bootstrap_complete_at"] = _iso(clock)
            state["bootstrap_symbol_count"] = len(universe_set)
            state["bootstrap_baseline_setup_count"] = len(baseline_keys)
            result["bootstrap_complete"] = True
        else:
            result["bootstrap_complete"] = False
            result["bootstrap_seen"] = len(bootstrap_seen)
            result["bootstrap_total"] = len(universe_set)

    state["last_cycle_at"] = _iso(clock)
    state["last_cycle_summary"] = result
    _write_json(state_path, state)
    return result


def main() -> int:
    root = _runtime_root()
    lock_path = _lock_path(root)
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("a+") as handle:
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print(json.dumps({"model": MODEL, "status": "SKIP_LOCKED"}, sort_keys=True))
            return 0
        result = run_cycle(root)
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
