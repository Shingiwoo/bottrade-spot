from __future__ import annotations

"""Weekly Macro M3 causal transmission/reaction snapshots.

M3 consumes the existing SOP_ANALYSIS_DATA_PACKET_V2 BTC evidence instead of
creating a second Binance collector. Cross-market evidence (US2Y/US10Y/DXY/oil)
is passed explicitly with provenance. Classification thresholds are supplied by
policy; no universal macro-to-BTC threshold is hard-coded.
"""

from datetime import UTC, datetime, timedelta
import hashlib
import json
import os
from pathlib import Path
from typing import Any, Mapping, Sequence
from zoneinfo import ZoneInfo

MODEL = "SPOT_V4_MACRO_REACTION_SNAPSHOT_V1"
SCHEMA_VERSION = "1.0.0"
WIB = ZoneInfo("Asia/Jakarta")

CHECKPOINT_OFFSETS_SECONDS = {
    "T-24H": -86400,
    "T-4H": -14400,
    "T-1H": -3600,
    "T-30M": -1800,
    "T0": 0,
    "T+5M": 300,
    "T+15M": 900,
    "T+1H": 3600,
    "T+4H": 14400,
}
PRE_EVENT_CHECKPOINTS = ("T-24H", "T-4H", "T-1H", "T-30M")
POST_EVENT_CHECKPOINTS = ("T0", "T+5M", "T+15M", "T+1H", "T+4H")
REACTION_TIMING = {
    "PRE_PRICED", "INSTANT", "DELAYED", "SECOND_ORDER",
    "FADE_REVERSAL", "NO_REACTION", "MIXED",
}
CATALYST_STATES = {
    "POSITIVE_CATALYST_ACCEPTED",
    "POSITIVE_CATALYST_FAILED",
    "NEGATIVE_CATALYST_ACCEPTED",
    "NEGATIVE_CATALYST_ABSORBED",
    "CATALYST_CONFLICT",
    "UNRESOLVED",
}
PRICED_IN_STATES = {
    "NOT_PRICED", "PARTIALLY_PRICED", "MOSTLY_PRICED",
    "OVERPRICED", "PRE_POSITIONED_OPPOSITE", "UNCLEAR",
}


class MacroReactionValidationError(ValueError):
    def __init__(self, errors: Sequence[str]):
        self.errors = tuple(str(x) for x in errors)
        super().__init__("; ".join(self.errors))


class MacroReactionStateError(RuntimeError):
    pass


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def _hash(prefix: str, value: Mapping[str, Any], n: int = 24) -> str:
    return prefix + hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()[:n]


def _parse_ts(value: Any, field: str, errors: list[str]) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{field}:REQUIRED")
        return None
    try:
        stamp = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        errors.append(f"{field}:INVALID_ISO8601")
        return None
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        errors.append(f"{field}:TIMEZONE_REQUIRED")
        return None
    return stamp


def _float(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _pct(start: Any, end: Any) -> float | None:
    a, b = _float(start), _float(end)
    if a in (None, 0.0) or b is None:
        return None
    return (b / a - 1.0) * 100.0


def _latest_ratio(block: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "long_short_ratio": _float(block.get("long_short_ratio")),
        "long_pct": _float(block.get("long_pct")),
        "short_pct": _float(block.get("short_pct")),
        "timestamp": block.get("timestamp"),
    }


def extract_btc_evidence_from_sop_packet(packet: Mapping[str, Any]) -> dict[str, Any]:
    """Project existing BTC packet evidence into M3 without re-fetching Binance."""
    errors: list[str] = []
    if packet.get("packet_version") != "SOP_ANALYSIS_DATA_PACKET_V2":
        errors.append("packet_version:SOP_ANALYSIS_DATA_PACKET_V2_REQUIRED")
    if str(packet.get("symbol") or "").upper() != "BTCUSDT":
        errors.append("symbol:BTCUSDT_REQUIRED")
    authority = _mapping(packet.get("authority"))
    if authority.get("decision_authority") != "NONE":
        errors.append("packet.authority.decision_authority:NONE_REQUIRED")
    if authority.get("execution_effect") != "NONE":
        errors.append("packet.authority.execution_effect:NONE_REQUIRED")
    generated = _parse_ts(packet.get("generated_at"), "packet.generated_at", errors)
    if errors:
        raise MacroReactionValidationError(errors)

    flow = _mapping(packet.get("flow_positioning"))
    spot = _mapping(flow.get("spot"))
    futures = _mapping(flow.get("futures"))
    oi = _mapping(futures.get("open_interest"))
    funding = _mapping(futures.get("funding"))
    taker = _mapping(futures.get("taker_long_short"))
    stage = _mapping(packet.get("candidate_stage_inputs"))
    tech = _mapping(packet.get("technical_smc"))
    target = _mapping(packet.get("target_inputs"))
    invalidation = _mapping(packet.get("invalidation_inputs"))

    current_price = _float(stage.get("current_price"))
    if current_price is None:
        current_price = _float(target.get("current_price"))

    return {
        "observed_at": generated.astimezone(UTC).isoformat() if generated else packet.get("generated_at"),
        "source": "SOP_ANALYSIS_DATA_PACKET_V2",
        "source_packet_sha256": _mapping(packet.get("provenance")).get("packet_sha256"),
        "btc": {
            "price": current_price,
            "return_1h_pct": _float(stage.get("return_1h_pct")),
            "return_4h_pct": _float(stage.get("return_4h_pct")),
            "return_24h_pct": _float(stage.get("return_24h_pct")),
        },
        "spot": {
            "volume_1h_quote": _float(spot.get("volume_1h_quote")),
            "rvol_1h_vs_prior3h": _float(spot.get("rvol_1h_vs_prior3h")),
            "taker_buy_ratio_1h": _float(spot.get("taker_buy_ratio_1h")),
        },
        "futures": {
            "open_interest": {
                "current": _float(oi.get("current_open_interest")),
                "current_value": _float(oi.get("current_open_interest_value")),
                "change_1h_pct": _float(oi.get("change_1h_pct")),
                "change_8h_pct": _float(oi.get("change_8h_pct")),
                "change_24h_pct": _float(oi.get("change_24h_pct")),
            },
            "funding_rate_pct": _float(funding.get("last_funding_rate_pct")),
            "global_long_short": _latest_ratio(_mapping(futures.get("global_long_short"))),
            "top_trader_accounts": _latest_ratio(_mapping(futures.get("top_trader_accounts"))),
            "top_trader_positions": _latest_ratio(_mapping(futures.get("top_trader_positions"))),
            "taker_buy_sell_ratio": _float(taker.get("buy_sell_ratio")),
            "taker_buy_vol": _float(taker.get("buy_vol")),
            "taker_sell_vol": _float(taker.get("sell_vol")),
            "volume_1h_quote": _float(futures.get("volume_1h_quote")),
            "taker_buy_ratio_1h": _float(futures.get("taker_buy_ratio_1h")),
        },
        "technical": {
            "timeframes": dict(_mapping(tech.get("timeframes"))),
            "required_order": list(tech.get("required_order") or []),
            "target_inputs": dict(target),
            "invalidation_inputs": dict(invalidation),
        },
        "source_manifest": [{
            "source_id": "SOP_ANALYSIS_DATA_PACKET_V2",
            "source_type": "EXISTING_BS_ANALYSIS_PACKET",
            "reference": "scripts/spot_v4_sop_analysis_data_packet_v2.py",
            "observed_at": packet.get("generated_at"),
            "packet_sha256": _mapping(packet.get("provenance")).get("packet_sha256"),
        }],
    }


def _validate_cross_market(
    evidence: Mapping[str, Any],
    *,
    snapshot_at: datetime,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    errors: list[str] = []
    out: dict[str, Any] = {}
    freshness: list[dict[str, Any]] = []
    for key in ("us2y", "us10y", "dxy", "oil"):
        raw = _mapping(evidence.get(key))
        if not raw:
            out[key] = {"status": "UNAVAILABLE"}
            continue
        value = _float(raw.get("value"))
        observed = _parse_ts(raw.get("observed_at"), f"cross_market.{key}.observed_at", errors)
        source = raw.get("source")
        if value is None:
            errors.append(f"cross_market.{key}.value:NUMERIC_REQUIRED")
        if not source:
            errors.append(f"cross_market.{key}.source:REQUIRED")
        if observed:
            observed = observed.astimezone(UTC)
            if observed > snapshot_at:
                errors.append(f"cross_market.{key}:LOOKAHEAD_SOURCE_AFTER_SNAPSHOT")
            freshness_seconds = max(0.0, (snapshot_at - observed).total_seconds())
        else:
            freshness_seconds = None
        out[key] = {
            "status": "AVAILABLE",
            "value": value,
            "change_from_reference": _float(raw.get("change_from_reference")),
            "change_unit": raw.get("change_unit"),
            "observed_at": observed.isoformat() if observed else raw.get("observed_at"),
            "source": source,
            "reference": raw.get("reference"),
        }
        freshness.append({
            "source": str(source or key),
            "series": key,
            "observed_at": out[key]["observed_at"],
            "age_seconds_at_snapshot": freshness_seconds,
        })
    if errors:
        raise MacroReactionValidationError(errors)
    return out, freshness


def build_reaction_snapshot(
    event_state: Mapping[str, Any],
    *,
    checkpoint: str,
    observed_at: str,
    btc_evidence: Mapping[str, Any],
    cross_market_evidence: Mapping[str, Any] | None = None,
    technical_acceptance: str = "UNRESOLVED",
    t0_btc_price: float | None = None,
    reference_btc_price: float | None = None,
) -> dict[str, Any]:
    errors: list[str] = []
    if event_state.get("schema") != "SPOT_V4_MACRO_EVENT_STATE_V1":
        errors.append("event_state.schema:SPOT_V4_MACRO_EVENT_STATE_V1_REQUIRED")
    if checkpoint not in CHECKPOINT_OFFSETS_SECONDS:
        errors.append("checkpoint:INVALID")
    snapshot_at = _parse_ts(observed_at, "observed_at", errors)
    scheduled = _parse_ts(event_state.get("scheduled_at_utc"), "event_state.scheduled_at_utc", errors)
    btc_observed = _parse_ts(btc_evidence.get("observed_at"), "btc_evidence.observed_at", errors)
    if errors or snapshot_at is None or scheduled is None or btc_observed is None:
        raise MacroReactionValidationError(errors)
    snapshot_at = snapshot_at.astimezone(UTC)
    scheduled = scheduled.astimezone(UTC)
    btc_observed = btc_observed.astimezone(UTC)
    if btc_observed > snapshot_at:
        errors.append("btc_evidence:LOOKAHEAD_SOURCE_AFTER_SNAPSHOT")

    offset = CHECKPOINT_OFFSETS_SECONDS[checkpoint]
    if offset < 0 and snapshot_at >= scheduled:
        errors.append("checkpoint:PRE_EVENT_REQUIRES_OBSERVED_BEFORE_RELEASE")
    if offset > 0 and snapshot_at <= scheduled:
        errors.append("checkpoint:POST_EVENT_REQUIRES_OBSERVED_AFTER_RELEASE")
    if checkpoint == "T0" and abs((snapshot_at - scheduled).total_seconds()) > 300:
        errors.append("checkpoint:T0_MUST_BE_WITHIN_5_MINUTES_OF_RELEASE")

    if technical_acceptance not in {
        "BULLISH_ACCEPTED", "BEARISH_ACCEPTED", "RECLAIMED",
        "BREAKDOWN_ACCEPTED", "REJECTED", "NEUTRAL", "UNRESOLVED",
    }:
        errors.append("technical_acceptance:INVALID")
    if errors:
        raise MacroReactionValidationError(errors)

    cross, cross_freshness = _validate_cross_market(
        _mapping(cross_market_evidence), snapshot_at=snapshot_at
    )
    btc = _mapping(btc_evidence.get("btc"))
    price = _float(btc.get("price"))
    event_return = _pct(t0_btc_price, price) if t0_btc_price is not None else None
    reference_return = _pct(reference_btc_price, price) if reference_btc_price is not None else None
    checkpoint_target = scheduled + timedelta(seconds=offset)

    source_manifest = list(btc_evidence.get("source_manifest") or [])
    source_manifest.extend({
        "source_id": row["source"],
        "source_type": "CROSS_MARKET_EVIDENCE",
        "reference": cross.get(row["series"], {}).get("reference"),
        "observed_at": row["observed_at"],
        "series": row["series"],
    } for row in cross_freshness)

    identity = {
        "event_state_id": event_state.get("event_state_id"),
        "checkpoint": checkpoint,
        "observed_at": snapshot_at.isoformat(),
        "btc_price": price,
    }
    return {
        "schema": MODEL,
        "schema_version": SCHEMA_VERSION,
        "reaction_snapshot_id": _hash("MRS-", identity),
        "event_state_id": event_state.get("event_state_id"),
        "event_id": event_state.get("event_id"),
        "event_cluster_id": event_state.get("event_cluster_id"),
        "baseline_id": event_state.get("baseline_id"),
        "checkpoint": checkpoint,
        "checkpoint_target_utc": checkpoint_target.isoformat(),
        "checkpoint_offset_error_seconds": (snapshot_at - checkpoint_target).total_seconds(),
        "observed_at": snapshot_at.isoformat(),
        "observed_at_wib": snapshot_at.astimezone(WIB).isoformat(),
        "btc": {
            "price": price,
            "return_from_t0_pct": event_return,
            "return_from_reference_pct": reference_return,
            "return_1h_pct": _float(btc.get("return_1h_pct")),
            "return_4h_pct": _float(btc.get("return_4h_pct")),
            "return_24h_pct": _float(btc.get("return_24h_pct")),
        },
        "cross_market": cross,
        "flow": {
            "spot": dict(_mapping(btc_evidence.get("spot"))),
            "futures": dict(_mapping(btc_evidence.get("futures"))),
        },
        "technical": {
            "acceptance": technical_acceptance,
            "context": dict(_mapping(btc_evidence.get("technical"))),
        },
        "source_cutoff_utc": snapshot_at.isoformat(),
        "source_freshness": [
            {
                "source": btc_evidence.get("source"),
                "observed_at": btc_observed.isoformat(),
                "age_seconds_at_snapshot": max(0.0, (snapshot_at - btc_observed).total_seconds()),
            },
            *cross_freshness,
        ],
        "source_manifest": source_manifest,
        "decision_authority": "NONE",
        "ready_effect": "NONE",
        "execution_effect": "NONE",
    }


def _by_checkpoint(snapshots: Sequence[Mapping[str, Any]]) -> dict[str, Mapping[str, Any]]:
    out: dict[str, Mapping[str, Any]] = {}
    for row in snapshots:
        cp = str(row.get("checkpoint") or "")
        if cp in CHECKPOINT_OFFSETS_SECONDS:
            out[cp] = row
    return out


def _policy_number(policy: Mapping[str, Any], key: str) -> float | None:
    value = _float(policy.get(key))
    return value if value is not None and value >= 0 else None


def classify_priced_in(
    snapshots: Sequence[Mapping[str, Any]],
    *,
    expected_btc_direction: str,
    policy: Mapping[str, Any],
) -> dict[str, Any]:
    if expected_btc_direction not in {"POSITIVE", "NEGATIVE"}:
        return {"state": "UNCLEAR", "reason": "EXPECTED_DIRECTION_REQUIRED"}
    btc_threshold = _policy_number(policy, "btc_material_move_pct")
    dxy_threshold = _policy_number(policy, "dxy_material_change")
    yield_threshold = _policy_number(policy, "yield_material_change_bps")
    if btc_threshold is None or dxy_threshold is None or yield_threshold is None:
        return {"state": "UNCLEAR", "reason": "POLICY_THRESHOLDS_REQUIRED"}

    rows = _by_checkpoint(snapshots)
    latest = rows.get("T-30M") or rows.get("T-1H") or rows.get("T-4H")
    if not latest:
        return {"state": "UNCLEAR", "reason": "PRE_EVENT_SNAPSHOT_REQUIRED"}

    btc_move = _float(_mapping(latest.get("btc")).get("return_from_reference_pct"))
    cross = _mapping(latest.get("cross_market"))
    dxy = _float(_mapping(cross.get("dxy")).get("change_from_reference"))
    us2y = _float(_mapping(cross.get("us2y")).get("change_from_reference"))
    if btc_move is None:
        return {"state": "UNCLEAR", "reason": "BTC_REFERENCE_RETURN_REQUIRED"}

    sign = 1.0 if expected_btc_direction == "POSITIVE" else -1.0
    aligned_btc = btc_move * sign >= btc_threshold
    opposite_btc = btc_move * sign <= -btc_threshold
    confirmations = 0
    if dxy is not None and ((dxy <= -dxy_threshold) if sign > 0 else (dxy >= dxy_threshold)):
        confirmations += 1
    if us2y is not None and ((us2y <= -yield_threshold) if sign > 0 else (us2y >= yield_threshold)):
        confirmations += 1

    futures = _mapping(_mapping(latest.get("flow")).get("futures"))
    crowded_ratio = _float(_mapping(futures.get("top_trader_positions")).get("long_short_ratio"))
    crowded = crowded_ratio is not None and (crowded_ratio >= 1.8 or crowded_ratio <= 0.55)

    if opposite_btc:
        state = "PRE_POSITIONED_OPPOSITE"
    elif aligned_btc and confirmations >= 2 and crowded and abs(btc_move) >= 2 * btc_threshold:
        state = "OVERPRICED"
    elif aligned_btc and confirmations >= 2:
        state = "MOSTLY_PRICED"
    elif aligned_btc or confirmations >= 1:
        state = "PARTIALLY_PRICED"
    else:
        state = "NOT_PRICED"
    return {
        "state": state,
        "checkpoint": latest.get("checkpoint"),
        "btc_move_pct": btc_move,
        "confirmations": confirmations,
        "crowded_positioning": crowded,
    }


def _event_expected_direction(event_state: Mapping[str, Any]) -> str | None:
    label = str(event_state.get("btc_surprise_class") or "")
    if label == "DOVISH_OR_BTC_FRIENDLY_SURPRISE":
        return "POSITIVE"
    if label == "HAWKISH_OR_BTC_UNFRIENDLY_SURPRISE":
        return "NEGATIVE"
    return None


def classify_reaction(
    event_state: Mapping[str, Any],
    snapshots: Sequence[Mapping[str, Any]],
    *,
    policy: Mapping[str, Any],
) -> dict[str, Any]:
    threshold = _policy_number(policy, "btc_material_move_pct")
    if threshold is None:
        return {"reaction_timing": "MIXED", "catalyst_state": "UNRESOLVED", "reason": "POLICY_THRESHOLD_REQUIRED"}
    rows = _by_checkpoint(snapshots)
    expected = _event_expected_direction(event_state)

    post_order = ("T0", "T+5M", "T+15M", "T+1H", "T+4H")
    material: list[tuple[str, float]] = []
    for cp in post_order:
        row = rows.get(cp)
        if not row:
            continue
        move = _float(_mapping(row.get("btc")).get("return_from_t0_pct"))
        if move is not None and abs(move) >= threshold:
            material.append((cp, move))

    pre = rows.get("T-30M")
    pre_move = _float(_mapping(pre.get("btc")).get("return_from_reference_pct")) if pre else None
    if pre_move is not None and abs(pre_move) >= threshold and not material:
        timing = "PRE_PRICED"
    elif not material:
        timing = "NO_REACTION"
    else:
        first_cp, first_move = material[0]
        latest_cp, latest_move = material[-1]
        if first_move * latest_move < 0:
            timing = "FADE_REVERSAL"
        elif first_cp in {"T0", "T+5M"}:
            timing = "INSTANT"
        elif first_cp in {"T+15M", "T+1H"}:
            timing = "DELAYED"
        elif first_cp == "T+4H":
            timing = "SECOND_ORDER"
        else:
            timing = "MIXED"

    authority_row = rows.get("T+1H") or rows.get("T+4H") or rows.get("T+15M")
    if not authority_row or expected is None:
        catalyst = "UNRESOLVED"
    else:
        move = _float(_mapping(authority_row.get("btc")).get("return_from_t0_pct"))
        tech = str(_mapping(authority_row.get("technical")).get("acceptance") or "UNRESOLVED")
        cross = _mapping(authority_row.get("cross_market"))
        dxy = _float(_mapping(cross.get("dxy")).get("change_from_reference"))
        us2y = _float(_mapping(cross.get("us2y")).get("change_from_reference"))
        dxy_threshold = _policy_number(policy, "dxy_material_change") or 0.0
        yield_threshold = _policy_number(policy, "yield_material_change_bps") or 0.0
        transmission_support = None
        if dxy is not None and us2y is not None:
            if expected == "POSITIVE":
                transmission_support = dxy <= -dxy_threshold and us2y <= -yield_threshold
            else:
                transmission_support = dxy >= dxy_threshold and us2y >= yield_threshold

        positive_accept = move is not None and move >= threshold and tech in {"BULLISH_ACCEPTED", "RECLAIMED"}
        negative_accept = move is not None and move <= -threshold and tech in {"BEARISH_ACCEPTED", "BREAKDOWN_ACCEPTED"}

        if expected == "POSITIVE":
            if positive_accept and transmission_support is not False:
                catalyst = "POSITIVE_CATALYST_ACCEPTED"
            elif negative_accept or tech in {"REJECTED", "BEARISH_ACCEPTED", "BREAKDOWN_ACCEPTED"}:
                catalyst = "POSITIVE_CATALYST_FAILED"
            elif transmission_support is False:
                catalyst = "CATALYST_CONFLICT"
            else:
                catalyst = "UNRESOLVED"
        else:
            if negative_accept and transmission_support is not False:
                catalyst = "NEGATIVE_CATALYST_ACCEPTED"
            elif positive_accept or tech in {"RECLAIMED", "BULLISH_ACCEPTED"}:
                catalyst = "NEGATIVE_CATALYST_ABSORBED"
            elif transmission_support is False:
                catalyst = "CATALYST_CONFLICT"
            else:
                catalyst = "UNRESOLVED"

    return {
        "reaction_timing": timing,
        "catalyst_state": catalyst,
        "authority_checkpoint": authority_row.get("checkpoint") if authority_row else None,
        "expected_btc_direction": expected,
    }


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(dict(payload), indent=2, sort_keys=True, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _immutable_json(path: Path, payload: Mapping[str, Any]) -> bool:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = _canonical(payload) + "\n"
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    except FileExistsError:
        existing = json.loads(path.read_text(encoding="utf-8"))
        if _canonical(existing) != _canonical(dict(payload)):
            raise MacroReactionStateError(f"IMMUTABLE_COLLISION:{path}")
        return False
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(raw)
        fh.flush()
        os.fsync(fh.fileno())
    return True


def publish_reaction_snapshot(snapshot: Mapping[str, Any], *, state_root: Path | str) -> dict[str, Any]:
    root = Path(state_root)
    if "spot_v4_macro_context_v1" in root.resolve().parts:
        raise MacroReactionStateError("LEGACY_MACRO_NAMESPACE_FORBIDDEN")
    if snapshot.get("schema") != MODEL:
        raise MacroReactionStateError("REACTION_SNAPSHOT_SCHEMA_INVALID")
    event_id = str(snapshot.get("event_id") or "")
    checkpoint = str(snapshot.get("checkpoint") or "")
    snap_id = str(snapshot.get("reaction_snapshot_id") or "")
    if not event_id or checkpoint not in CHECKPOINT_OFFSETS_SECONDS or not snap_id:
        raise MacroReactionStateError("REACTION_SNAPSHOT_IDENTITY_REQUIRED")
    path = root / "reaction_snapshots" / event_id / checkpoint / f"{snap_id}.json"
    created = _immutable_json(path, snapshot)
    _atomic_json(root / "reaction_snapshots" / event_id / checkpoint / "latest.json", snapshot)
    _atomic_json(root / "latest_reaction_snapshot.json", snapshot)
    return {"status": "REACTION_SNAPSHOT_PUBLISHED", "created": created, "path": str(path), "reaction_snapshot_id": snap_id}


__all__ = [
    "MODEL", "SCHEMA_VERSION", "CHECKPOINT_OFFSETS_SECONDS",
    "extract_btc_evidence_from_sop_packet", "build_reaction_snapshot",
    "classify_priced_in", "classify_reaction", "publish_reaction_snapshot",
    "MacroReactionValidationError", "MacroReactionStateError",
]
