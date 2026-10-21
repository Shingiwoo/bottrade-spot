"""Read-only UMC RS observation for the existing Capital Rotation Web presentation.

The producer's historical research scores, states and trading authority remain
unchanged. Values here are display-at-response-time only, never event-T0 scores.
"""
from __future__ import annotations

from datetime import UTC, datetime
import math
from typing import Any, Mapping

SOURCE_MAX_AGE_SECONDS = 900
SEMANTICS = "COIN_RETURN_MINUS_BTC_RETURN_1H_PERCENTAGE_POINTS"
MODEL = "SPOT_V4_CR_WEB_RS_OBSERVATION_V1"


def _when(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        t = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return t.astimezone(UTC) if t.tzinfo else None


def _number(value: Any) -> float | None:
    if value in (None, "", True, False):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return result if math.isfinite(result) else None


def _source_row(row: Mapping[str, Any], now: datetime) -> dict[str, Any]:
    result = {
        "status": "UNAVAILABLE",
        "rs_1h_vs_btc_pp": None,
        "market_data_as_of": row.get("market_data_as_of"),
        "observed_at": row.get("observed_at"),
        "coin_closed_bar_cutoff_at": None,
        "btc_closed_bar_cutoff_at": None,
        "age_seconds": None,
        "semantics": SEMANTICS,
        "display_only": True,
        "used_for_scoring": False,
    }
    observed = _when(row.get("observed_at"))
    asof = _when(row.get("market_data_as_of"))
    if observed is None or asof is None:
        result["status"] = "TIMESTAMP_INVALID"
        return result
    if observed > now or asof > now:
        result["status"] = "FUTURE_REJECTED"
        return result
    age = (now - asof).total_seconds()
    result["age_seconds"] = round(age, 1)
    if age > SOURCE_MAX_AGE_SECONDS:
        result["status"] = "STALE_REJECTED"
        return result
    if row.get("causal_boundary_verified") is not True:
        result["status"] = "CAUSAL_BOUNDARY_UNVERIFIED"
        return result
    cutoffs = row.get("source_cutoffs")
    if not isinstance(cutoffs, Mapping):
        result["status"] = "CUTOFF_INVALID"
        return result
    for field, outname in (
        ("coin_closed_bar_cutoff_at", "coin_closed_bar_cutoff_at"),
        ("btc_closed_bar_cutoff_at", "btc_closed_bar_cutoff_at"),
    ):
        item = cutoffs.get(field)
        stamp = _when(item)
        if stamp is None or stamp > asof or stamp > now:
            result["status"] = "CUTOFF_INVALID"
            return result
        result[outname] = item
    strength = row.get("relative_strength")
    value = _number(strength.get("coin_vs_btc_1h_pct_points")) if isinstance(strength, Mapping) else None
    if value is None:
        result["status"] = "RS_VALUE_MISSING"
        return result
    result["status"] = "AVAILABLE"
    result["rs_1h_vs_btc_pp"] = value
    return result


def project_ui_rs(
    candidates: list[dict[str, Any]],
    umc: Mapping[str, Any] | None,
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Mutate ONLY supplied presentation copies; never original source artifacts."""
    current = (now or datetime.now(UTC)).astimezone(UTC)
    valid: dict[str, tuple[datetime, dict[str, Any]]] = {}
    rejection: dict[str, tuple[datetime, dict[str, Any]]] = {}
    if isinstance(umc, Mapping):
        for source in umc.get("contexts", []) or []:
            if not isinstance(source, Mapping):
                continue
            symbol = str(source.get("symbol") or "").upper().strip()
            if not symbol:
                continue
            output = _source_row(source, current)
            stamp = _when(source.get("observed_at")) or datetime.min.replace(tzinfo=UTC)
            store = valid if output["status"] == "AVAILABLE" else rejection
            if symbol not in store or stamp > store[symbol][0]:
                store[symbol] = (stamp, output)
    available = 0
    for candidate in candidates:
        if not isinstance(candidate, dict):
            continue
        sym = str(candidate.get("symbol") or "").strip().upper()
        picked = valid.get(sym) or rejection.get(sym)
        evidence = (picked[1].copy() if picked else {
            "status": "MISSING" if isinstance(umc, Mapping) else "SOURCE_UNAVAILABLE",
            "rs_1h_vs_btc_pp": None,
            "display_only": True,
            "used_for_scoring": False,
            "semantics": SEMANTICS,
            "market_data_as_of": None,
        })
        evidence["source_model"] = umc.get("model") if isinstance(umc, Mapping) else None
        evidence["observed_by_web_at"] = current.isoformat().replace("+00:00", "Z")
        live = candidate.get("live_context")
        if not isinstance(live, dict):
            live = {}
            candidate["live_context"] = live
        live["rs_observation"] = evidence
        available += evidence["status"] == "AVAILABLE"
    return {
        "model": MODEL,
        "mode": "WEB_OBSERVATION_ONLY",
        "sample_count": len(candidates),
        "available_count": available,
        "market_fetch": False,
        "decision_authority": "NONE",
        "score_recalculated": False,
        "historical_T0_modified": False,
    }
