from __future__ import annotations

"""Research-only nested parent-child-micro structure inference.

Initial implementation scope:
    1H parent -> 15M child -> 5M micro

The output is additive evidence only. Existing causal SMC and BS ATR-zone
S/R remain untouched and authoritative in their current paths.
"""

from typing import Any, Mapping

import pandas as pd

from screener_v33.smc import structure_events
from research.tv_hhll_5x5_reference_v1 import SAFETY as HHLL_SAFETY
from research.tv_hhll_5x5_reference_v1 import tv_hhll_reference

MODEL = "MTF_PARENT_STRUCTURE_V1"
SCHEMA_VERSION = "1.0.0"
MIN_STRUCTURAL_TF = "5m"
MICRO_TELEMETRY_ONLY_TF = "1m"
STRUCTURAL_HIERARCHY = ("1d", "12h", "4h", "1h", "15m", "5m")
STRUCTURAL_TFS = frozenset(STRUCTURAL_HIERARCHY)

SAFETY = {
    **HHLL_SAFETY,
    "model": MODEL,
    "canonical_smc_replacement": False,
    "canonical_snr_replacement": False,
    "min_structural_tf": MIN_STRUCTURAL_TF,
    "one_minute_authority": "TELEMETRY_ONLY",
}


def _ts(value: Any) -> pd.Timestamp | None:
    if value is None:
        return None
    ts = pd.Timestamp(value)
    if pd.isna(ts):
        return None
    return ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")


def _iso(value: Any) -> str | None:
    ts = _ts(value)
    return ts.isoformat() if ts is not None else None


def _prepare(frame: pd.DataFrame, cutoff: Any) -> pd.DataFrame:
    if frame is None or frame.empty:
        return pd.DataFrame()
    data = frame.copy()
    time_col = "close_time" if "close_time" in data.columns else "open_time"
    if time_col not in data.columns:
        return pd.DataFrame()

    data[time_col] = pd.to_datetime(data[time_col], utc=True, errors="coerce")
    for column in ("open", "high", "low", "close"):
        if column not in data.columns:
            return pd.DataFrame()
        data[column] = pd.to_numeric(data[column], errors="coerce")

    data = (
        data.dropna(subset=["open", "high", "low", "close", time_col])
        .sort_values(time_col)
        .reset_index(drop=True)
    )
    cut = _ts(cutoff)
    if cut is None:
        return pd.DataFrame()
    return data[data[time_col] <= cut].reset_index(drop=True)


def _events_after(
    frame: pd.DataFrame,
    cutoff: Any,
    after: Any,
    *,
    left: int,
    right: int,
) -> list[dict[str, Any]]:
    data = _prepare(frame, cutoff)
    if data.empty:
        return []
    result = structure_events(data, left=left, right=right)
    anchor = _ts(after)
    rows: list[dict[str, Any]] = []
    for event in result.get("events", []):
        event_at = _ts(event.get("event_at"))
        if event_at is not None and (anchor is None or event_at >= anchor):
            rows.append(dict(event))
    return rows


def _direction_evidence(
    events: list[dict[str, Any]],
    direction: str,
) -> dict[str, Any]:
    selected = [event for event in events if event.get("direction") == direction]
    choch = next(
        (event for event in selected if event.get("kind") == "CHOCH"),
        None,
    )
    bos = None
    if choch is not None:
        choch_at = _ts(choch.get("event_at"))
        bos = next(
            (
                event
                for event in selected
                if event.get("kind") == "BOS"
                and _ts(event.get("event_at")) is not None
                and choch_at is not None
                and _ts(event.get("event_at")) > choch_at
            ),
            None,
        )

    return {
        "direction": direction,
        "choch": choch,
        "bos": bos,
        "has_reversal": choch is not None,
        "has_structure": choch is not None and bos is not None,
        "event_count": len(selected),
    }


def _labelled(
    points: list[dict[str, Any]],
    kind: str,
) -> list[dict[str, Any]]:
    return [
        point
        for point in points
        if point.get("label") and point.get("kind") == kind
    ]


def infer_parent_candidate(
    parent_frame: pd.DataFrame,
    *,
    decision_cutoff: Any,
    parent_tf: str = "1h",
) -> dict[str, Any] | None:
    """Infer the live unconfirmed parent swing after the latest 5x5 point."""
    parent = _prepare(parent_frame, decision_cutoff)
    if parent.empty:
        return None

    reference = tv_hhll_reference(
        parent,
        decision_cutoff=decision_cutoff,
    )
    labeled = list(reference.get("labeled_points", []))
    if len(labeled) < 2:
        return None

    latest = labeled[-1]
    highs = _labelled(labeled, "HIGH")
    lows = _labelled(labeled, "LOW")
    time_col = "close_time" if "close_time" in parent.columns else "open_time"
    start_index = int(latest["pivot_index"]) + 1
    tail = parent.iloc[start_index:].copy()
    if tail.empty:
        return None

    if latest["kind"] == "HIGH":
        if not lows:
            return None
        previous_same = lows[-1]
        idx = int(tail["low"].idxmin())
        price = float(parent.loc[idx, "low"])
        candidate_type = (
            "HL" if price > float(previous_same["price"]) else "LL"
        )
        source_side = "LOW"
    else:
        if not highs:
            return None
        previous_same = highs[-1]
        idx = int(tail["high"].idxmax())
        price = float(parent.loc[idx, "high"])
        candidate_type = (
            "HH" if price > float(previous_same["price"]) else "LH"
        )
        source_side = "HIGH"

    return {
        "parent_tf": parent_tf,
        "candidate_type": candidate_type,
        "candidate_state": f"{parent_tf.upper()}_{candidate_type}_CANDIDATE",
        "candidate_side": source_side,
        "candidate_price": round(price, 10),
        "candidate_time": _iso(parent.loc[idx, time_col]),
        "candidate_confirmed_at": None,
        "parent_previous_swing_price": previous_same.get("price"),
        "parent_previous_swing_time": previous_same.get("pivot_time"),
        "last_confirmed_parent_label": latest.get("label"),
        "last_confirmed_parent_price": latest.get("price"),
        "last_confirmed_parent_time": latest.get("pivot_time"),
        "last_confirmed_parent_available_at": latest.get("available_at"),
    }


def _accepted_extension(
    micro: pd.DataFrame,
    level: float,
    side: str,
    after: Any,
) -> dict[str, Any]:
    """Closed break plus one later closed hold; research comparator only."""
    if micro.empty:
        return {
            "attempted": False,
            "accepted": False,
            "break_at": None,
            "hold_at": None,
        }

    time_col = "close_time" if "close_time" in micro.columns else "open_time"
    anchor = _ts(after)
    data = micro
    if anchor is not None:
        data = data[data[time_col] > anchor]
    if data.empty:
        return {
            "attempted": False,
            "accepted": False,
            "break_at": None,
            "hold_at": None,
        }

    if side == "HIGH":
        attempted_rows = data[data["high"] > level]
        break_rows = data[data["close"] > level]
    else:
        attempted_rows = data[data["low"] < level]
        break_rows = data[data["close"] < level]

    if break_rows.empty:
        return {
            "attempted": not attempted_rows.empty,
            "accepted": False,
            "break_at": None,
            "hold_at": None,
        }

    first = break_rows.iloc[0]
    later = data[data[time_col] > first[time_col]]
    if side == "HIGH":
        held = later[later["close"] >= level]
    else:
        held = later[later["close"] <= level]

    return {
        "attempted": True,
        "accepted": not held.empty,
        "break_at": _iso(first[time_col]),
        "hold_at": _iso(held.iloc[0][time_col]) if not held.empty else None,
    }


def resolve_terminal_candidate(
    previous_candidate: Mapping[str, Any],
    micro_frame: pd.DataFrame,
    *,
    decision_cutoff: Any,
) -> dict[str, Any]:
    """Resolve a prior parent HH/LL terminal hypothesis with closed 5M bars."""
    candidate_type = str(
        previous_candidate.get("candidate_type", "")
    ).upper()
    if candidate_type not in {"HH", "LL"}:
        return {
            "candidate_resolution": "OPEN",
            "reason": "NOT_TERMINAL_EXTENSION_CANDIDATE",
        }

    micro = _prepare(micro_frame, decision_cutoff)
    price = float(previous_candidate["candidate_price"])
    side = "HIGH" if candidate_type == "HH" else "LOW"
    extension = _accepted_extension(
        micro,
        price,
        side,
        previous_candidate.get("candidate_time"),
    )

    replacement_price = None
    replacement_time = None
    if extension["accepted"] and not micro.empty:
        time_col = (
            "close_time" if "close_time" in micro.columns else "open_time"
        )
        anchor = _ts(extension["break_at"])
        post = (
            micro[micro[time_col] >= anchor]
            if anchor is not None
            else micro
        )
        if side == "HIGH":
            idx = int(post["high"].idxmax())
            replacement_price = float(micro.loc[idx, "high"])
        else:
            idx = int(post["low"].idxmin())
            replacement_price = float(micro.loc[idx, "low"])
        replacement_time = _iso(micro.loc[idx, time_col])

    return {
        "candidate_resolution": (
            "INVALIDATED_BY_EXTENSION"
            if extension["accepted"]
            else "OPEN"
        ),
        "ltf_break_attempted": extension["attempted"],
        "ltf_break_accepted": extension["accepted"],
        "candidate_resolution_at": (
            extension["hold_at"] if extension["accepted"] else None
        ),
        "replacement_candidate_price": (
            round(replacement_price, 10)
            if replacement_price is not None
            else None
        ),
        "replacement_candidate_time": replacement_time,
    }


def _last_close_time(frame: pd.DataFrame, cutoff: Any) -> str | None:
    data = _prepare(frame, cutoff)
    if data.empty:
        return None
    time_col = "close_time" if "close_time" in data.columns else "open_time"
    return _iso(data.iloc[-1][time_col])


def infer_parent_structure(
    parent_frame: pd.DataFrame,
    child_frame: pd.DataFrame,
    micro_frame: pd.DataFrame,
    *,
    decision_cutoff: Any,
    parent_tf: str = "1h",
    child_tf: str = "15m",
    micro_tf: str = "5m",
    previous_candidate: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a causal early parent-state snapshot at a fixed cutoff."""
    if micro_tf.lower() not in STRUCTURAL_TFS:
        raise ValueError(
            "decision-bearing structural floor is 5m; 1m is telemetry-only"
        )

    candidate = infer_parent_candidate(
        parent_frame,
        decision_cutoff=decision_cutoff,
        parent_tf=parent_tf,
    )
    result: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "safety": dict(SAFETY),
        "parent_tf": parent_tf,
        "child_tf": child_tf,
        "micro_tf": micro_tf,
        "decision_cutoff": _iso(decision_cutoff),
        "candidate": candidate,
        "state": "NO_PARENT_CANDIDATE",
        "candidate_resolution": "OPEN",
    }
    if candidate is None:
        return result

    expected = (
        "BULLISH"
        if candidate["candidate_type"] in {"HL", "LL"}
        else "BEARISH"
    )
    child_events = _events_after(
        child_frame,
        decision_cutoff,
        candidate["candidate_time"],
        left=3,
        right=2,
    )
    micro_events = _events_after(
        micro_frame,
        decision_cutoff,
        candidate["candidate_time"],
        left=2,
        right=2,
    )
    child = _direction_evidence(child_events, expected)
    micro = _direction_evidence(micro_events, expected)

    typed = f"{parent_tf.upper()}_{candidate['candidate_type']}"
    state = f"{typed}_CANDIDATE"
    if child["has_reversal"]:
        state = f"{typed}_LTF_REVERSAL"
    if child["has_structure"]:
        state = f"{typed}_LTF_STRUCTURE"
    if child["has_structure"] and micro["has_reversal"]:
        state = f"{typed}_EARLY_VALIDATED"

    resolution: dict[str, Any] = {"candidate_resolution": "OPEN"}
    if (
        candidate["candidate_type"] in {"HH", "LL"}
        and state.endswith("_EARLY_VALIDATED")
    ):
        resolution = {
            "candidate_resolution": "EARLY_VALIDATED_BY_LTF_FAILURE",
            "candidate_resolution_at": _iso(decision_cutoff),
        }

    previous_resolution: dict[str, Any] | None = None
    if previous_candidate is not None:
        previous_resolution = resolve_terminal_candidate(
            previous_candidate,
            micro_frame,
            decision_cutoff=decision_cutoff,
        )
        if previous_resolution.get("candidate_resolution") == "OPEN":
            parent_reference = tv_hhll_reference(
                parent_frame,
                decision_cutoff=decision_cutoff,
            )
            previous_resolution = resolve_previous_candidate_against_reference(
                previous_candidate,
                parent_reference,
            )

    result.update(
        {
            "state": state,
            "candidate_resolution": resolution.get(
                "candidate_resolution",
                "OPEN",
            ),
            "child_structure_event_ids": [
                f"{event.get('kind')}:{event.get('event_at')}:{event.get('level')}"
                for event in child_events
            ],
            "micro_structure_event_ids": [
                f"{event.get('kind')}:{event.get('event_at')}:{event.get('level')}"
                for event in micro_events
            ],
            "child_evidence": child,
            "micro_evidence": micro,
            "resolution": resolution,
            "previous_candidate_resolution": previous_resolution,
            "source_bar_close_times": {
                "parent": _last_close_time(parent_frame, decision_cutoff),
                "child": _last_close_time(child_frame, decision_cutoff),
                "micro": _last_close_time(micro_frame, decision_cutoff),
            },
        }
    )
    return result


def infer_recursive_hierarchy(
    frames: Mapping[str, pd.DataFrame],
    *,
    decision_cutoff: Any,
    hierarchy: tuple[str, ...] = STRUCTURAL_HIERARCHY,
) -> dict[str, Any]:
    """Evaluate the staged D1 -> 12H -> 4H -> 1H -> 15M -> 5M hierarchy.

    Each parent is evaluated using its immediate child plus the next lower
    structural timeframe as internal evidence. This prevents a D1 parent from
    jumping directly to 5M while retaining the 5M structural floor.
    """
    if tuple(tf.lower() for tf in hierarchy) != tuple(hierarchy):
        hierarchy = tuple(tf.lower() for tf in hierarchy)
    if hierarchy[-1] != MIN_STRUCTURAL_TF:
        raise ValueError("hierarchy must terminate at the 5m structural floor")
    if any(tf not in STRUCTURAL_TFS for tf in hierarchy):
        raise ValueError("hierarchy contains a non-authoritative timeframe")

    snapshots: list[dict[str, Any]] = []
    missing: list[str] = []
    for index in range(len(hierarchy) - 2):
        parent_tf = hierarchy[index]
        child_tf = hierarchy[index + 1]
        micro_tf = hierarchy[index + 2]
        absent = [
            tf
            for tf in (parent_tf, child_tf, micro_tf)
            if tf not in frames or frames[tf] is None or frames[tf].empty
        ]
        if absent:
            missing.extend(absent)
            snapshots.append(
                {
                    "parent_tf": parent_tf,
                    "child_tf": child_tf,
                    "micro_tf": micro_tf,
                    "state": "DATA_INCOMPLETE",
                    "missing_timeframes": sorted(set(absent)),
                }
            )
            continue
        snapshots.append(
            infer_parent_structure(
                frames[parent_tf],
                frames[child_tf],
                frames[micro_tf],
                decision_cutoff=decision_cutoff,
                parent_tf=parent_tf,
                child_tf=child_tf,
                micro_tf=micro_tf,
            )
        )

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "safety": dict(SAFETY),
        "hierarchy": list(hierarchy),
        "decision_cutoff": _iso(decision_cutoff),
        "snapshots": snapshots,
        "missing_timeframes": sorted(set(missing)),
        "complete": not missing,
    }


def resolve_previous_candidate_against_reference(
    previous_candidate: Mapping[str, Any],
    reference: Mapping[str, Any],
) -> dict[str, Any]:
    """Resolve a saved candidate when the later TV 5x5 pivot becomes available."""
    candidate_type = str(previous_candidate.get("candidate_type", "")).upper()
    candidate_time = _ts(previous_candidate.get("candidate_time"))
    candidate_price = previous_candidate.get("candidate_price")
    if candidate_type not in {"HH", "HL", "LH", "LL"}:
        return {"candidate_resolution": "OPEN"}

    for point in reference.get("labeled_points", []):
        if str(point.get("label", "")).upper() != candidate_type:
            continue
        point_time = _ts(point.get("pivot_time"))
        same_time = (
            candidate_time is not None
            and point_time is not None
            and point_time == candidate_time
        )
        same_price = False
        if candidate_price is not None and point.get("price") is not None:
            lhs = float(candidate_price)
            rhs = float(point["price"])
            tolerance = max(abs(lhs), abs(rhs), 1.0) * 1e-10
            same_price = abs(lhs - rhs) <= tolerance
        if same_time or (candidate_time is None and same_price):
            return {
                "candidate_resolution": "FINAL_CONFIRMED_5X5",
                "candidate_resolution_at": point.get("available_at"),
                "confirmed_point": point,
            }

    return {"candidate_resolution": "OPEN"}
