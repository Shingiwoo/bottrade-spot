from __future__ import annotations

"""USDT.D provider + persistence owned by Unified Market Context.

The collector is intentionally non-authoritative. It refreshes one external
market-cap snapshot per Unified Market Context cycle, appends a causal sample,
and preserves the last-known-good history on provider failure.
"""

from contextlib import contextmanager
from datetime import UTC, datetime
import fcntl
import json
import math
import os
import socket
from pathlib import Path
import urllib.error
import urllib.request
from typing import Any, Mapping

MODEL = "SPOT_V4_USDTD_PROVIDER_V1"
SCHEMA_VERSION = "1.0.0"
REFRESH_OWNER = "UNIFIED_MARKET_CONTEXT"
EXECUTION_EFFECT = "NONE"

COINPAPRIKA_GLOBAL_URL = "https://api.coinpaprika.com/v1/global"
COINPAPRIKA_USDT_URL = "https://api.coinpaprika.com/v1/tickers/usdt-tether"
COINGECKO_GLOBAL_URL = "https://api.coingecko.com/api/v3/global"

HTTP_TIMEOUT_SEC = 12
EMA_ALPHA = 0.25
MIN_APPEND_INTERVAL_SEC = 240


def _iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _positive(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) and number > 0 else None


def _fetch_json(
    url: str,
    *,
    headers: Mapping[str, str] | None = None,
) -> tuple[dict[str, Any] | None, str | None]:
    # S8 original BS has AF_UNIX only. Never bypass the sandbox with TCP:
    # a fixed-action restricted external-data transport is permitted only
    # under the exact S8 trusted code root and known socket path. The
    # Unified Market Context remains the sole history append owner.
    if os.environ.get("SPOT_V4_S8_TRUSTED_CODE_ROOT"):
        if url != COINGECKO_GLOBAL_URL:
            return None, "S8_EXTERNAL_PRIMARY_DISABLED"
        sock_path = os.environ.get("SPOT_V4_S8_USDTD_UNIX_SOCKET", "")
        if sock_path != "/run/bottrade-spot-usdtd/market.sock":
            return None, "S8_USDTD_BROKER_NOT_CONFIGURED"
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
                client.settimeout(10)
                client.connect(sock_path)
                client.sendall(b"USD_TETHER_DOMINANCE_V1\n")
                with client.makefile("rb") as response:
                    raw = response.readline(4097)
            if not raw or len(raw) > 4096:
                return None, "S8_USDTD_BROKER_BAD_FRAME"
            reply = json.loads(raw)
            if not isinstance(reply, dict) or reply.get("ok") is not True:
                return None, "S8_USDTD_BROKER_UNAVAILABLE"
            payload = reply.get("data")
            # Broker returns a CoinGecko subset; validate again at consumer.
            if not isinstance(payload, dict) or not isinstance(payload.get("data"), dict):
                return None, "S8_USDTD_BROKER_BAD_SCHEMA"
            d = payload["data"]
            updated = d.get("updated_at")
            if type(updated) is not int or not 0 <= datetime.now(UTC).timestamp() - updated <= 600:
                return None, "S8_USDTD_BROKER_SOURCE_STALE"
            return payload, None
        except (OSError, ValueError, json.JSONDecodeError, TypeError):
            return None, "S8_USDTD_BROKER_TRANSPORT_UNAVAILABLE"

    request_headers = {
        "User-Agent": "bottrade-spot/4.0 unified-usdtd-context",
        "Accept": "application/json",
    }
    if headers:
        request_headers.update({str(k): str(v) for k, v in headers.items()})
    request = urllib.request.Request(url, headers=request_headers)
    try:
        with urllib.request.urlopen(request, timeout=HTTP_TIMEOUT_SEC) as response:
            payload = json.loads(response.read().decode("utf-8"))
        if not isinstance(payload, dict):
            return None, "NON_OBJECT_RESPONSE"
        return payload, None
    except urllib.error.HTTPError as exc:
        return None, f"HTTP_{exc.code}"
    except urllib.error.URLError as exc:
        return None, f"URL_ERROR:{type(exc.reason).__name__}"
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        return None, f"{type(exc).__name__}:{exc}"


def _coinpaprika_snapshot() -> tuple[dict[str, Any] | None, str | None]:
    global_payload, global_error = _fetch_json(COINPAPRIKA_GLOBAL_URL)
    if global_payload is None:
        return None, f"GLOBAL_{global_error or 'FAILED'}"
    usdt_payload, usdt_error = _fetch_json(COINPAPRIKA_USDT_URL)
    if usdt_payload is None:
        return None, f"USDT_{usdt_error or 'FAILED'}"
    total = _positive(global_payload.get("market_cap_usd"))
    try:
        usdt = _positive((usdt_payload.get("quotes") or {}).get("USD", {}).get("market_cap"))
    except AttributeError:
        usdt = None
    if total is None or usdt is None or usdt >= total:
        return None, "INVALID_MARKET_CAPS"
    return {
        "usdt_d_pct": usdt / total * 100.0,
        "usdt_market_cap_usd": usdt,
        "total_market_cap_usd": total,
        "source": "coinpaprika_global+tether_market_cap",
        "provider": "COINPAPRIKA",
        "credential_mode": "PUBLIC_NO_KEY",
    }, None


def _coingecko_snapshot() -> tuple[dict[str, Any] | None, str | None]:
    key = (
        os.environ.get("COINGECKO_DEMO_API_KEY")
        or os.environ.get("COINGECKO_API_KEY")
        or ""
    ).strip()
    headers = {"x-cg-demo-api-key": key} if key else {}
    payload, error = _fetch_json(COINGECKO_GLOBAL_URL, headers=headers)
    if payload is None:
        return None, error or "FETCH_FAILED"
    try:
        data = payload["data"]
        total = _positive((data.get("total_market_cap") or {}).get("usd"))
        percentages = data.get("market_cap_percentage") or {}
        dominance = _positive(percentages.get("usdt") or percentages.get("tether"))
    except (KeyError, TypeError, AttributeError):
        return None, "INVALID_RESPONSE"
    if dominance is None:
        return None, "USDT_PERCENTAGE_MISSING"
    usdt = total * dominance / 100.0 if total is not None else None
    return {
        "usdt_d_pct": dominance,
        "usdt_market_cap_usd": usdt,
        "total_market_cap_usd": total,
        "source": "coingecko_global_market_cap_percentage_usdt",
        "provider": "COINGECKO",
        "credential_mode": "DEMO_KEY" if key else "KEYLESS_COMPAT",
        "coingecko_key_configured": bool(key),
    }, None


def fetch_usdt_d_snapshot() -> dict[str, Any]:
    if os.environ.get("SPOT_V4_S8_TRUSTED_CODE_ROOT"):
        primary, primary_error = None, "S8_EXTERNAL_PRIMARY_DISABLED"
    else:
        primary, primary_error = _coinpaprika_snapshot()
    if primary is not None:
        return {
            "ok": True,
            **primary,
            "source_mode": "PRIMARY",
            "primary_source_error": None,
            "fallback_error": None,
        }

    fallback, fallback_error = _coingecko_snapshot()
    if fallback is not None:
        return {
            "ok": True,
            **fallback,
            "source_mode": "FALLBACK",
            "primary_source_error": primary_error,
            "fallback_error": None,
        }

    return {
        "ok": False,
        "provider": None,
        "source": None,
        "source_mode": "LAST_KNOWN_GOOD",
        "primary_source_error": primary_error,
        "fallback_error": fallback_error,
        "credential_mode": None,
        "coingecko_key_configured": bool(
            (os.environ.get("COINGECKO_DEMO_API_KEY")
             or os.environ.get("COINGECKO_API_KEY")
             or "").strip()
        ),
    }


def _parse_dt(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        dt = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None or dt.utcoffset() is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _read_last_valid_sample(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    last = None
    try:
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(row, dict):
                    continue
                if _parse_dt(row.get("observed_at")) is None:
                    continue
                if _positive(row.get("usdt_d_pct")) is None:
                    continue
                last = row
    except OSError:
        return None
    return last


@contextmanager
def _history_lock(path: Path):
    lock_path = path.with_suffix(path.suffix + ".lock")
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("a+", encoding="utf-8") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def refresh_usdt_d_history(
    history_path: Path,
    *,
    observed_at: datetime | None = None,
    min_append_interval_sec: int = MIN_APPEND_INTERVAL_SEC,
) -> dict[str, Any]:
    """Fetch and append at most one fresh sample per bounded cadence.

    Provider failure is fail-open because USDT.D remains telemetry-only. The
    existing history is never truncated, rewritten, or backfilled.
    """

    path = Path(history_path)
    now = (observed_at or datetime.now(UTC)).astimezone(UTC)
    path.parent.mkdir(parents=True, exist_ok=True)

    with _history_lock(path):
        previous = _read_last_valid_sample(path)
        previous_at = _parse_dt((previous or {}).get("observed_at"))
        if previous_at is not None:
            age_sec = max(0.0, (now - previous_at).total_seconds())
            if age_sec < float(min_append_interval_sec):
                return {
                    "model": MODEL,
                    "schema_version": SCHEMA_VERSION,
                    "refresh_owner": REFRESH_OWNER,
                    "execution_effect": EXECUTION_EFFECT,
                    "status": "REUSE_FRESH_LOCAL_SAMPLE",
                    "appended": False,
                    "observed_at": _iso(now),
                    "last_sample_at": _iso(previous_at),
                    "sample_age_sec": age_sec,
                    "provider": previous.get("provider") or previous.get("source"),
                    "source": previous.get("source"),
                    "source_mode": previous.get("source_mode"),
                    "credential_mode": previous.get("credential_mode"),
                    "coingecko_key_configured": bool(
                        (os.environ.get("COINGECKO_DEMO_API_KEY")
                         or os.environ.get("COINGECKO_API_KEY")
                         or "").strip()
                    ),
                }

        fetched = fetch_usdt_d_snapshot()
        if not fetched.get("ok"):
            return {
                "model": MODEL,
                "schema_version": SCHEMA_VERSION,
                "refresh_owner": REFRESH_OWNER,
                "execution_effect": EXECUTION_EFFECT,
                "status": "FETCH_FAILED_USING_LAST_KNOWN_GOOD",
                "appended": False,
                "observed_at": _iso(now),
                "last_sample_at": _iso(previous_at) if previous_at else None,
                "provider": None,
                "source": None,
                "source_mode": "LAST_KNOWN_GOOD",
                "primary_source_error": fetched.get("primary_source_error"),
                "fallback_error": fetched.get("fallback_error"),
                "coingecko_key_configured": fetched.get("coingecko_key_configured"),
            }

        current = float(fetched["usdt_d_pct"])
        prior_ema = _positive((previous or {}).get("usdt_d_pct_ema"))
        ema = current if prior_ema is None else EMA_ALPHA * current + (1.0 - EMA_ALPHA) * prior_ema
        sample = {
            "available": True,
            "observed_at": _iso(now),
            "usdt_d_pct": current,
            "usdt_d_pct_ema": ema,
            "ema_alpha": EMA_ALPHA,
            "usdt_market_cap_usd": fetched.get("usdt_market_cap_usd"),
            "total_market_cap_usd": fetched.get("total_market_cap_usd"),
            "source": fetched.get("source"),
            "provider": fetched.get("provider"),
            "source_mode": fetched.get("source_mode"),
            "credential_mode": fetched.get("credential_mode"),
            "coingecko_key_configured": fetched.get("coingecko_key_configured"),
            "primary_source_error": fetched.get("primary_source_error"),
            "refresh_owner": REFRESH_OWNER,
        }
        encoded = (json.dumps(sample, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
        fd = os.open(path, os.O_APPEND | os.O_CREAT | os.O_WRONLY, 0o644)
        try:
            os.write(fd, encoded)
            os.fsync(fd)
        finally:
            os.close(fd)
        path.chmod(0o644)

        return {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "refresh_owner": REFRESH_OWNER,
            "execution_effect": EXECUTION_EFFECT,
            "status": "APPENDED",
            "appended": True,
            "observed_at": _iso(now),
            "last_sample_at": sample["observed_at"],
            "sample_age_sec": 0.0,
            "provider": sample["provider"],
            "source": sample["source"],
            "source_mode": sample["source_mode"],
            "credential_mode": sample["credential_mode"],
            "coingecko_key_configured": sample.get("coingecko_key_configured"),
            "primary_source_error": sample.get("primary_source_error"),
            "usdt_d_pct": sample["usdt_d_pct"],
            "usdt_d_pct_ema": sample["usdt_d_pct_ema"],
        }


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "REFRESH_OWNER",
    "fetch_usdt_d_snapshot",
    "refresh_usdt_d_history",
]
