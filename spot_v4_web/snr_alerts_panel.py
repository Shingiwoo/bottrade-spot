"""Read-only, fail-safe projection for the Smarter SnR alerts panel.

Source root (read-only):
  /mnt/spot/research/snr_mtf_notifier/
    summary.json
    config.json

This module never writes, mutates state, or produces trading signals.
"""
from __future__ import annotations

from datetime import UTC, datetime
import json
import os
from pathlib import Path
from typing import Any, Mapping

from .snr_watchlist import MAX_SYMBOLS as WATCHLIST_MAX_SYMBOLS, MIN_SYMBOLS as WATCHLIST_MIN_SYMBOLS, read_watchlist

MODEL = "SPOT_V4_SNR_ALERTS_PANEL_V1"
SCHEMA_VERSION = "1.0.0"
DEFAULT_ROOT = "/mnt/spot/research/snr_mtf_notifier"
DEFAULT_FIXED_SYMBOLS = [
    "BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT",
    "SUIUSDT", "ZECUSDT", "STRKUSDT", "DOGEUSDT", "PEPEUSDT",
]
DEFAULT_TIMEFRAMES = ["15m", "1h", "4h", "1d"]
DEFAULT_THRESHOLDS = {
    "profit_pct": 3.0,
    "false_pct": 2.0,
    "max_bars": 24,
    "same_bar_tie_rule": "FALSE_SIGNAL_CONSERVATIVE",
}


def _source_root() -> Path:
    return Path(os.environ.get("SPOT_V4_SNR_ALERTS_ROOT", DEFAULT_ROOT))


def _utc_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number and number not in (float("inf"), float("-inf")) else None


def _int(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _read_json(path: Path) -> tuple[dict[str, Any] | None, str | None]:
    try:
        if not path.is_file():
            return None, "MISSING"
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, Mapping):
            return None, "INVALID_OBJECT"
        return dict(raw), None
    except (OSError, ValueError, TypeError):
        return None, "INVALID_JSON"


def _normalize_stats(raw: Any) -> dict[str, Any]:
    src = raw if isinstance(raw, Mapping) else {}

    def num(key: str) -> float:
        return round(_float(src.get(key)) or 0.0, 4)

    def count(key: str) -> int:
        return _int(src.get(key)) or 0

    profit_valid = count("profit_valid")
    false_signal = count("false_signal")
    # Decided = outcomes that reached PROFIT_VALID or FALSE_SIGNAL. EXPIRED_FLAT
    # and TRACKING are not conclusions, so percentages over all signals understate
    # the hit rate (e.g. 15m signals rarely reach the +3% target).
    decided = profit_valid + false_signal
    return {
        "total_signals": count("total_signals"),
        "profit_valid": profit_valid,
        "profit_valid_pct": round(_float(src.get("profit_valid_pct")) or 0.0, 2),
        "false_signal": false_signal,
        "false_signal_pct": round(_float(src.get("false_signal_pct")) or 0.0, 2),
        "expired_flat": count("expired_flat"),
        "tracking": count("tracking"),
        "resolved": count("resolved"),
        "decided": decided,
        "profit_valid_decided_pct": round(profit_valid / decided * 100.0, 2) if decided else 0.0,
        "false_signal_decided_pct": round(false_signal / decided * 100.0, 2) if decided else 0.0,
        "avg_mfe_pct": num("avg_mfe_pct"),
        "avg_mae_pct": num("avg_mae_pct"),
    }


def _normalize_stats_block(raw: Any, timeframes: list[str]) -> dict[str, Any]:
    src = raw if isinstance(raw, Mapping) else {}
    by_tf_src = src.get("by_timeframe") if isinstance(src.get("by_timeframe"), Mapping) else {}
    by_timeframe: dict[str, Any] = {}
    for tf in timeframes:
        tf_src = by_tf_src.get(tf) if isinstance(by_tf_src.get(tf), Mapping) else {}
        by_timeframe[tf] = {
            "all": _normalize_stats(tf_src.get("all")),
            "UP": _normalize_stats(tf_src.get("UP")),
            "DOWN": _normalize_stats(tf_src.get("DOWN")),
        }
    by_dir_src = src.get("by_direction") if isinstance(src.get("by_direction"), Mapping) else {}
    return {
        "overall": _normalize_stats(src.get("overall")),
        "by_direction": {
            "UP": _normalize_stats(by_dir_src.get("UP")),
            "DOWN": _normalize_stats(by_dir_src.get("DOWN")),
        },
        "by_timeframe": by_timeframe,
    }


def _normalize_alert(raw: Mapping[str, Any]) -> dict[str, Any]:
    direction = str(raw.get("direction") or "").upper() or None
    if direction not in ("UP", "DOWN"):
        direction = None
    arrow = raw.get("arrow") or ("▲" if direction == "UP" else "▼" if direction == "DOWN" else "•")
    return {
        "alert_id": raw.get("alert_id"),
        "symbol": str(raw.get("symbol") or ""),
        "timeframe": str(raw.get("timeframe") or ""),
        "direction": direction,
        "arrow": str(arrow),
        "label": raw.get("label") or ("BREAKOUT" if direction == "UP" else "BREAKDOWN" if direction == "DOWN" else ""),
        "bar_open_time": raw.get("bar_open_time"),
        "bar_open_time_ms": _int(raw.get("bar_open_time_ms")),
        "signal_close": _float(raw.get("signal_close")),
        "entry_price": _float(raw.get("entry_price")),
        "cur_upper_tl": _float(raw.get("cur_upper_tl")),
        "cur_lower_tl": _float(raw.get("cur_lower_tl")),
        "status": str(raw.get("status") or "TRACKING"),
        "mfe_pct": round(_float(raw.get("mfe_pct")) or 0.0, 4),
        "mae_pct": round(_float(raw.get("mae_pct")) or 0.0, 4),
        "bars_evaluated": _int(raw.get("bars_evaluated")) or 0,
        "max_bars": _int(raw.get("max_bars")) or 24,
        "profit_pct": _float(raw.get("profit_pct")) or 3.0,
        "false_pct": _float(raw.get("false_pct")) or 2.0,
        "telegram_sent": bool(raw.get("telegram_sent")),
        "created_at": raw.get("created_at"),
        "resolved_at": raw.get("resolved_at"),
        "resolved_bar_open_time": raw.get("resolved_bar_open_time"),
        "resolved_price": _float(raw.get("resolved_price")),
    }


def _data_changed_at(alerts: list[Mapping[str, Any]]) -> str | None:
    """Latest time any alert record was created or resolved (data change time)."""
    latest: datetime | None = None
    for alert in alerts:
        for key in ("created_at", "resolved_at"):
            value = alert.get(key)
            if not isinstance(value, str) or not value:
                continue
            try:
                stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError:
                continue
            if stamp.tzinfo is None:
                stamp = stamp.replace(tzinfo=UTC)
            if latest is None or stamp > latest:
                latest = stamp
    if latest is None:
        return None
    return latest.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _empty_payload(
    root: Path,
    warnings: list[str],
    *,
    fixed_symbols: list[str],
    timeframes: list[str],
    config_symbols: list[str],
) -> dict[str, Any]:
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "generated_at": _utc_now(),
        "source_root": str(root),
        "source_generated_at": None,
        "data_changed_at": None,
        "read_only": True,
        "execution_effect": "NONE",
        "decision_authority": "NONE",
        "status": "EMPTY" if warnings else "OK",
        "warnings": warnings,
        "fixed_symbols": fixed_symbols,
        "config_symbols": config_symbols,
        "watchlist_max_symbols": WATCHLIST_MAX_SYMBOLS,
        "watchlist_min_symbols": WATCHLIST_MIN_SYMBOLS,
        "extra_tracking_symbols": [],
        "symbols": fixed_symbols,
        "timeframes": timeframes,
        "thresholds": dict(DEFAULT_THRESHOLDS),
        "stats": _normalize_stats_block({}, timeframes),
        "alerts": [],
        "last_cycle": {},
    }


def build_snr_alerts_panel(root: Path | None = None) -> dict[str, Any]:
    base = Path(root) if root is not None else _source_root()
    warnings: list[str] = []

    config, config_err = _read_json(base / "config.json")
    fixed_symbols = list(DEFAULT_FIXED_SYMBOLS)
    timeframes = list(DEFAULT_TIMEFRAMES)
    if config is not None:
        raw_symbols = config.get("symbols")
        if isinstance(raw_symbols, list):
            parsed = [str(s).strip().upper() for s in raw_symbols if str(s).strip()]
            if parsed:
                fixed_symbols = parsed
        raw_tfs = config.get("timeframes")
        if isinstance(raw_tfs, list):
            parsed_tfs = [str(tf).strip().lower() for tf in raw_tfs if str(tf).strip()]
            if parsed_tfs:
                timeframes = parsed_tfs
    elif config_err == "INVALID_JSON":
        warnings.append("config.json tidak dapat dibaca (JSON tidak valid).")
    watchlist = read_watchlist(base)
    config_symbols = [str(s) for s in (watchlist.get("symbols") or [])]

    summary, summary_err = _read_json(base / "summary.json")
    if summary is None:
        if summary_err == "MISSING":
            warnings.append("summary.json belum tersedia; menunggu siklus notifier pertama.")
        else:
            warnings.append("summary.json tidak dapat dibaca (JSON tidak valid).")
        payload = _empty_payload(
            base,
            warnings,
            fixed_symbols=fixed_symbols,
            timeframes=timeframes,
            config_symbols=config_symbols,
        )
        payload["data_quality"] = {
            "summary_exists": False,
            "summary_error": summary_err,
            "config_error": config_err,
        }
        return payload

    raw_fixed = summary.get("fixed_symbols")
    if isinstance(raw_fixed, list):
        parsed_fixed = [str(s).strip().upper() for s in raw_fixed if str(s).strip()]
        if parsed_fixed:
            fixed_symbols = parsed_fixed
    raw_tfs = summary.get("timeframes")
    if isinstance(raw_tfs, list):
        parsed_tfs = [str(tf).strip().lower() for tf in raw_tfs if str(tf).strip()]
        if parsed_tfs:
            timeframes = parsed_tfs
    raw_extra = summary.get("extra_tracking_symbols")
    extra_symbols = []
    known_symbols = set(fixed_symbols) | set(config_symbols)
    if isinstance(raw_extra, list):
        extra_symbols = [str(s).strip().upper() for s in raw_extra if str(s).strip() and str(s).strip().upper() not in known_symbols]

    thresholds = dict(DEFAULT_THRESHOLDS)
    if isinstance(summary.get("thresholds"), Mapping):
        for key in ("profit_pct", "false_pct", "max_bars"):
            _v = _float(summary["thresholds"].get(key))
            if _v is not None:
                thresholds[key] = int(_v) if key == "max_bars" else _v
        if summary["thresholds"].get("same_bar_tie_rule"):
            thresholds["same_bar_tie_rule"] = str(summary["thresholds"]["same_bar_tie_rule"])

    raw_alerts = summary.get("alerts")
    alerts: list[dict[str, Any]] = []
    if isinstance(raw_alerts, list):
        for row in raw_alerts:
            if isinstance(row, Mapping):
                alerts.append(_normalize_alert(row))
    else:
        warnings.append("Daftar alerts pada summary.json tidak valid.")

    alerts.sort(
        key=lambda a: (int(a.get("bar_open_time_ms") or 0), str(a.get("alert_id") or "")),
        reverse=True,
    )

    stats = _normalize_stats_block(summary.get("stats"), timeframes)
    last_cycle = summary.get("last_cycle") if isinstance(summary.get("last_cycle"), Mapping) else {}
    status = str(summary.get("status") or "OK")
    if warnings and status == "OK":
        status = "PARTIAL"

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "generated_at": _utc_now(),
        "source_root": str(base),
        "source_generated_at": summary.get("generated_at"),
        "data_changed_at": _data_changed_at(alerts),
        "read_only": True,
        "execution_effect": "NONE",
        "decision_authority": "NONE",
        "status": status,
        "warnings": warnings,
        "fixed_symbols": fixed_symbols,
        "config_symbols": config_symbols,
        "watchlist_max_symbols": WATCHLIST_MAX_SYMBOLS,
        "watchlist_min_symbols": WATCHLIST_MIN_SYMBOLS,
        "extra_tracking_symbols": extra_symbols,
        "symbols": config_symbols + [s for s in extra_symbols if s not in config_symbols],
        "timeframes": timeframes,
        "thresholds": thresholds,
        "stats": stats,
        "alerts": alerts,
        "last_cycle": dict(last_cycle),
        "data_quality": {
            "summary_exists": True,
            "summary_error": None,
            "config_error": config_err,
            "alerts_count": len(alerts),
        },
    }
