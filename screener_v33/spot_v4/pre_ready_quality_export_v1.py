from __future__ import annotations

"""Research-only pre-READY quality export for Spot V4.

All inputs have already been computed by the existing canonical owner cycle.
This module performs no market request and no indicator calculation.

Only an explicit ex-ante whitelist is persisted. Raw evaluated-generation
payloads and retrospective outcome/replay fields are never written.
"""

import hashlib
import json
import math
import os
from pathlib import Path
from typing import Any, Mapping


MODEL = "SPOT_V4_PRE_READY_QUALITY_EXPORT_V1"
SCHEMA_VERSION = "1.0.0"

RESEARCH_DIRNAME = "spot_v4_pre_ready_quality_export_v1"

PRE_READY_STATES = frozenset(
    {
        "V4_ARMED",
        "V4_BLOCKED_CURRENT_GENERATION",
        "V4_READY_STALE_NOT_FROZEN",
    }
)

MARKET_FETCH = "NO"
INDICATOR_RECOMPUTATION = "NO"

PRODUCTION_MUTATION = False
READY_MUTATION = "NO"
RANKING_MUTATION = "NO"
EXECUTION_EFFECT = "NONE"
TELEGRAM_EFFECT = "NONE"


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def fnum(value: Any) -> float | None:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None

    return result if math.isfinite(result) else None


def first_num(*values: Any) -> float | None:
    for value in values:
        result = fnum(value)
        if result is not None:
            return result
    return None


def canonical(value: Any) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )


def stable_key(value: Mapping[str, Any]) -> str:
    digest = hashlib.sha256(
        canonical(value).encode("utf-8")
    ).hexdigest()

    return "PQR-" + digest[:24]


def quality_features(
    *,
    evaluated: Mapping[str, Any],
    acceptance: Mapping[str, Any],
    rearm_current: Mapping[str, Any],
) -> dict[str, Any]:

    plan = amap(
        evaluated.get("research_plan")
    )

    support = amap(
        amap(
            evaluated.get("execution_support")
        ).get("selected")
    )

    smc = amap(
        evaluated.get("smc")
    )

    smc_gate = amap(
        smc.get("ready_direction_gate")
    )

    acceptance_contract = amap(
        acceptance.get("acceptance")
    )

    hold5 = amap(
        acceptance.get("hold_5m")
    )

    hold15 = amap(
        acceptance.get("hold_15m")
    )

    opposing = amap(
        acceptance.get("opposing_volume")
    )

    room_nested = amap(
        rearm_current.get("room")
    )


    entry = first_num(
        evaluated.get("entry_reference"),
        acceptance.get("entry_reference"),
    )

    invalid = first_num(
        support.get("invalid_below"),
        plan.get("invalid_below"),
        plan.get("invalid"),
        evaluated.get("local_invalid"),
    )

    tp1 = first_num(
        plan.get("tp1"),
        evaluated.get("tp1"),
    )


    risk_pct = None

    if (
        entry is not None
        and entry > 0
        and invalid is not None
        and 0 < invalid < entry
    ):
        risk_pct = (
            entry - invalid
        ) / entry * 100.0


    reward_pct = None

    if (
        entry is not None
        and entry > 0
        and tp1 is not None
        and tp1 > entry
    ):
        reward_pct = (
            tp1 - entry
        ) / entry * 100.0


    rr_tp1 = None

    if (
        risk_pct is not None
        and risk_pct > 0
        and reward_pct is not None
    ):
        rr_tp1 = (
            reward_pct
            / risk_pct
        )


    chase = fnum(
        evaluated.get("local_chase_pct")
    )

    chase_limit = fnum(
        evaluated.get(
            "local_chase_limit_pct"
        )
    )


    chase_headroom = None
    chase_utilization = None

    if (
        chase is not None
        and chase_limit is not None
    ):
        chase_headroom = (
            chase_limit
            - chase
        )

        if chase_limit > 0:
            chase_utilization = (
                chase
                / chase_limit
            )


    volume_accel = fnum(
        evaluated.get("volume_accel")
    )

    volume_accel_min = fnum(
        evaluated.get("volume_accel_min")
    )


    volume_accel_ratio = None

    if (
        volume_accel is not None
        and volume_accel_min is not None
        and volume_accel_min > 0
    ):
        volume_accel_ratio = (
            volume_accel
            / volume_accel_min
        )


    ema5 = int(
        first_num(
            hold5.get("bars"),
            acceptance_contract.get(
                "ema13_hold_5m"
            ),
            0,
        )
        or 0
    )

    ema15 = int(
        first_num(
            hold15.get("bars"),
            acceptance_contract.get(
                "ema13_hold_15m"
            ),
            0,
        )
        or 0
    )


    room_state = (
        rearm_current.get("room_state")
        or room_nested.get("room_state")
    )

    room_pct = first_num(
        rearm_current.get("room_pct"),
        room_nested.get("room_pct"),
    )

    room_minimum_pct = first_num(
        rearm_current.get(
            "room_minimum_pct"
        ),
        room_nested.get(
            "room_minimum_pct"
        ),
    )


    room_headroom_pct = None

    if (
        room_pct is not None
        and room_minimum_pct is not None
    ):
        room_headroom_pct = (
            room_pct
            - room_minimum_pct
        )


    return {
        "generation_number":
            evaluated.get(
                "generation_number"
            ),

        "entry_reference":
            entry,

        "invalid_below":
            invalid,

        "tp1":
            tp1,

        "risk_pct":
            risk_pct,

        "reward_pct":
            reward_pct,

        "rr_tp1":
            rr_tp1,

        "ema13_hold_5m":
            ema5,

        "ema13_hold_15m":
            ema15,

        "ema13_hold_max":
            max(
                ema5,
                ema15,
            ),

        "local_chase_pct":
            chase,

        "local_chase_limit_pct":
            chase_limit,

        "chase_headroom_pct":
            chase_headroom,

        "chase_utilization":
            chase_utilization,

        "volume_accel":
            volume_accel,

        "volume_accel_min":
            volume_accel_min,

        "volume_accel_ratio":
            volume_accel_ratio,

        "opposing_volume_contracting":
            bool(
                opposing.get(
                    "contracting",
                    acceptance_contract.get(
                        "opposing_volume_contracting",
                        False,
                    ),
                )
            ),

        "structure_valid":
            bool(
                evaluated.get(
                    "structure_valid"
                )
            ),

        "trigger_valid":
            bool(
                evaluated.get(
                    "trigger_valid"
                )
            ),

        "higher_low_present":
            bool(
                evaluated.get(
                    "higher_low"
                )
            ),

        "support_mature":
            bool(
                support.get(
                    "maturity_pass",
                    False,
                )
            ),

        "within_mode_risk_cap":
            bool(
                support.get(
                    "within_mode_risk_cap",
                    False,
                )
            ),

        "support_source":
            support.get("source"),

        "support_timeframe":
            support.get("timeframe"),

        "smc_direction_pass":
            bool(
                smc_gate.get(
                    "passed",
                    False,
                )
            ),

        "smc_structure_score":
            fnum(
                smc.get(
                    "structure_score"
                )
            ),

        "smc_execution_readiness_score":
            fnum(
                smc.get(
                    "execution_readiness_score"
                )
            ),

        "room_state":
            room_state,

        "room_pct":
            room_pct,

        "room_minimum_pct":
            room_minimum_pct,

        "room_headroom_pct":
            room_headroom_pct,

        "open_room":
            bool(
                rearm_current.get(
                    "open_room_no_active_resistance",
                    room_nested.get(
                        "open_room_no_active_resistance",
                        False,
                    ),
                )
            ),
    }


def build_record(
    *,
    symbol: str,
    state: str,
    generation_id: str,
    trigger_at: Any,
    accepted_at: Any,
    rearm_state: Any,
    blockers: list[str],
    owner_mode: str,
    fallback_reason: Any,
    evaluated: Mapping[str, Any],
    acceptance: Mapping[str, Any],
    rearm_current: Mapping[str, Any],
) -> dict[str, Any] | None:

    state = str(
        state
        or ""
    )

    if state not in PRE_READY_STATES:
        return None


    symbol = str(
        symbol
        or ""
    ).upper()

    generation_id = str(
        generation_id
        or ""
    )


    if not symbol or not generation_id:
        return None


    identity = {
        "symbol":
            symbol,

        "generation_id":
            generation_id,

        "state":
            state,

        "accepted_at":
            str(
                accepted_at
                or trigger_at
                or ""
            ),
    }


    return {
        "model":
            MODEL,

        "schema_version":
            SCHEMA_VERSION,

        "candidate_key":
            stable_key(
                identity
            ),

        "symbol":
            symbol,

        "generation_id":
            generation_id,

        "state":
            state,

        "trigger_at":
            (
                str(trigger_at)
                if trigger_at
                    is not None
                else None
            ),

        "accepted_at":
            (
                str(accepted_at)
                if accepted_at
                    is not None
                else None
            ),

        "rearm_state":
            (
                str(rearm_state)
                if rearm_state
                    is not None
                else None
            ),

        "blockers":
            [
                str(item)
                for item
                in blockers
            ],

        "owner_mode":
            str(
                owner_mode
                or ""
            ),

        "fallback_reason":
            (
                str(fallback_reason)
                if fallback_reason
                    is not None
                else None
            ),

        "quality_features":
            quality_features(
                evaluated=evaluated,
                acceptance=acceptance,
                rearm_current=rearm_current,
            ),

        "source":
            "EXISTING_OWNER_ALREADY_COMPUTED_EVIDENCE",

        "outcome_used_for_selection":
            False,

        "outcome_payload_persisted":
            False,

        "market_fetch":
            MARKET_FETCH,

        "indicator_recomputation":
            INDICATOR_RECOMPUTATION,

        "production_mutation":
            PRODUCTION_MUTATION,

        "ready_mutation":
            READY_MUTATION,

        "ranking_mutation":
            RANKING_MUTATION,

        "execution_effect":
            EXECUTION_EFFECT,

        "telegram_effect":
            TELEGRAM_EFFECT,
    }


def write_once(
    root: Path,
    payload: Mapping[str, Any],
) -> bool:

    candidate_key = str(
        payload.get(
            "candidate_key"
        )
        or ""
    )

    if not candidate_key:
        raise ValueError(
            "CANDIDATE_KEY_REQUIRED"
        )


    path = (
        Path(root)
        / "records"
        / f"{candidate_key}.json"
    )

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )


    encoded = (
        json.dumps(
            dict(payload),
            ensure_ascii=False,
            sort_keys=True,
            indent=2,
            default=str,
        )
        + "\n"
    )


    try:
        fd = os.open(
            path,
            os.O_WRONLY
            | os.O_CREAT
            | os.O_EXCL,
            0o644,
        )

    except FileExistsError:
        return False


    with os.fdopen(
        fd,
        "w",
        encoding="utf-8",
    ) as handle:

        handle.write(
            encoded
        )

        handle.flush()

        os.fsync(
            handle.fileno()
        )


    return True
