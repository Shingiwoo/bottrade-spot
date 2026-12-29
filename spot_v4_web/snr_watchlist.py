"""Watchlist editor for the Smarter SnR research notifier.

Only edits the ``symbols`` list in ``/mnt/spot/research/snr_mtf_notifier/config.json``.
The notifier reads this file on every cycle. No trading, READY, or PAPER state is
touched; ``decision_authority=NONE`` and ``execution_effect=NONE``.
"""
from __future__ import annotations

from datetime import UTC, datetime
import json
import os
from pathlib import Path
import re
import tempfile
import threading
from typing import Any, Mapping

MODEL = "SPOT_V4_SNR_ALERTS_WATCHLIST_V1"
MAX_SYMBOLS = 20
MIN_SYMBOLS = 1
DEFAULT_SYMBOLS = [
    "BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT",
    "SUIUSDT", "ZECUSDT", "STRKUSDT", "DOGEUSDT", "PEPEUSDT",
]
SYMBOL_RE = re.compile(r"^[A-Z0-9]{2,20}USDT$")
_LOCK = threading.Lock()


class WatchlistError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


def _source_root() -> Path:
    return Path(os.environ.get("SPOT_V4_SNR_ALERTS_ROOT", "/mnt/spot/research/snr_mtf_notifier"))


def _now_iso() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _normalize_symbol(value: Any) -> str:
    return str(value or "").strip().upper()


def validate_symbol(value: Any) -> str:
    symbol = _normalize_symbol(value)
    if not SYMBOL_RE.match(symbol):
        raise WatchlistError(
            "FORMAT_TIDAK_VALID",
            "Simbol harus huruf/angka dan berakhiran USDT, mis. ADAUSDT.",
            400,
        )
    return symbol


def _read_config(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise WatchlistError("CONFIG_UNAVAILABLE", "config.json tidak tersedia.", 503)
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        raise WatchlistError("CONFIG_INVALID", "config.json tidak dapat dibaca.", 503)
    if not isinstance(raw, Mapping):
        raise WatchlistError("CONFIG_INVALID", "config.json tidak dapat dibaca.", 503)
    return dict(raw)


def _symbols_from_config(raw: Mapping[str, Any]) -> list[str]:
    raw_symbols = raw.get("symbols")
    if isinstance(raw_symbols, list):
        parsed: list[str] = []
        for item in raw_symbols:
            symbol = _normalize_symbol(item)
            if symbol and symbol not in parsed:
                parsed.append(symbol)
        if parsed:
            return parsed
    return list(DEFAULT_SYMBOLS)


def read_watchlist(root: Path | None = None) -> dict[str, Any]:
    base = Path(root) if root is not None else _source_root()
    config_path = base / "config.json"
    try:
        raw = _read_config(config_path)
        symbols = _symbols_from_config(raw)
        error = None
    except WatchlistError as exc:
        symbols = list(DEFAULT_SYMBOLS)
        error = {"code": exc.code, "message": exc.message}
    return {
        "model": MODEL,
        "generated_at": _now_iso(),
        "status": "OK" if error is None else "PARTIAL",
        "symbols": symbols,
        "count": len(symbols),
        "max_symbols": MAX_SYMBOLS,
        "min_symbols": MIN_SYMBOLS,
        "source_path": str(config_path),
        "error": error,
        "read_only": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "trading_mutation": False,
    }


def _write_config_atomic(path: Path, data: Mapping[str, Any]) -> None:
    st = path.stat() if path.exists() else None
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=".config.json.", suffix=".tmp")
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        if st is not None:
            try:
                os.chown(tmp, st.st_uid, st.st_gid)
            except OSError:
                pass
            try:
                os.chmod(tmp, st.st_mode & 0o777)
            except OSError:
                pass
        os.replace(tmp, path)
    except Exception:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise


def update_watchlist(action: Any, symbol: Any = None, root: Path | None = None) -> dict[str, Any]:
    act = str(action or "").strip().lower()
    if act not in ("add", "remove"):
        raise WatchlistError("ACTION_INVALID", "Aksi harus add atau remove.", 400)
    base = Path(root) if root is not None else _source_root()
    config_path = base / "config.json"
    with _LOCK:
        raw = _read_config(config_path)
        symbols = _symbols_from_config(raw)
        if act == "add":
            symbol = validate_symbol(symbol)
            if symbol in symbols:
                raise WatchlistError("ALREADY_EXISTS", "Koin sudah ada di daftar.", 409)
            if len(symbols) >= MAX_SYMBOLS:
                raise WatchlistError(
                    "LIMIT_REACHED",
                    f"Maksimal {MAX_SYMBOLS} koin. Kurangi dulu sebelum menambah.",
                    409,
                )
            symbols = symbols + [symbol]
        else:
            symbol = validate_symbol(symbol)
            if symbol not in symbols:
                raise WatchlistError("NOT_FOUND", "Koin tidak ada di daftar.", 404)
            if len(symbols) <= MIN_SYMBOLS:
                raise WatchlistError(
                    "MIN_REQUIRED",
                    f"Minimal {MIN_SYMBOLS} koin harus dipantau.",
                    409,
                )
            symbols = [s for s in symbols if s != symbol]
        updated = dict(raw)
        updated["symbols"] = symbols
        _write_config_atomic(config_path, updated)
    return {
        "model": MODEL,
        "generated_at": _now_iso(),
        "status": "OK",
        "action": act,
        "symbol": symbol,
        "symbols": symbols,
        "count": len(symbols),
        "max_symbols": MAX_SYMBOLS,
        "min_symbols": MIN_SYMBOLS,
        "source_path": str(config_path),
        "error": None,
        "read_only": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "trading_mutation": False,
    }
