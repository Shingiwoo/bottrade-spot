#!/usr/bin/env python3
from __future__ import annotations

"""Low-risk R1 entrypoint for SPOT_CONTINUATION_EXECUTION_REARM_REPLAY_V6.

R1 keeps the V6 methodology unchanged and hardens only the kline target-depth
replay so it never constructs an out-of-range pandas timestamp.  The base V6
module remains the methodology implementation; this wrapper replaces the
single replay helper before build_report/main execute.
"""

import importlib.util
import math
import sys
from pathlib import Path
from typing import Any, Mapping


def _load_v6():
    path = Path(__file__).resolve().parent / "spot_continuation_rearm_research_v6.py"
    spec = importlib.util.spec_from_file_location(
        "spot_continuation_rearm_research_v6_dep_r1",
        path,
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("DEPENDENCY_LOAD_FAILED:spot_continuation_rearm_research_v6.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


v6 = _load_v6()

# Re-export the deterministic helpers used by the targeted tests.
detect_generation_triggers = v6.detect_generation_triggers
select_execution_support = v6.select_execution_support
build_execution_support_candidates = v6.build_execution_support_candidates
_ema_acceptance = v6._ema_acceptance
SUPPORT_PRIORITY = v6.SUPPORT_PRIORITY


def kline_multi_target_replay(
    frame5: Any,
    *,
    signal_at: Any,
    plan: Mapping[str, Any],
    targets: list[Mapping[str, Any]],
) -> dict[str, Any]:
    """Replay target depth from an already bounded 5M frame.

    Unlike the V6 baseline helper, R1 does not call ``_closed`` with
    ``datetime.max``.  The frame passed by build_report is already bounded by
    the requested historical replay horizon, so a direct sorted copy is the
    exact intended input and avoids pandas OutOfBoundsDatetime behavior.
    """
    import pandas as pd

    entry = v6.fnum(plan.get("entry_reference"))
    stop = v6.fnum(plan.get("invalid_below"))
    zone = v6.alist(plan.get("entry_zone"))
    if entry is None or stop is None or len(zone) != 2:
        return {"state": "REPLAY_UNAVAILABLE", "reason": "PLAN_INCOMPLETE"}
    if frame5 is None or getattr(frame5, "empty", True):
        return {"state": "REPLAY_UNAVAILABLE", "reason": "NO_5M_HISTORY"}

    lower, upper = float(zone[0]), float(zone[1])
    data = frame5.copy()
    if "open_time" not in data.columns:
        return {"state": "REPLAY_UNAVAILABLE", "reason": "OPEN_TIME_MISSING"}
    data["open_time"] = pd.to_datetime(data["open_time"], utc=True)
    data = data.sort_values("open_time").reset_index(drop=True)
    signal_stamp = pd.Timestamp(signal_at)
    signal_stamp = (
        signal_stamp.tz_localize("UTC")
        if signal_stamp.tzinfo is None
        else signal_stamp.tz_convert("UTC")
    )
    data = data[data["open_time"] > signal_stamp].reset_index(drop=True)
    if data.empty:
        return {"state": "REPLAY_UNAVAILABLE", "reason": "NO_FORWARD_5M_HISTORY"}

    filled = False
    fill_price = None
    highest = 0
    observed_high = -math.inf
    observed_low = math.inf
    ambiguity = False
    stop_seen = False

    for _, row in data.iterrows():
        bar = row.to_dict()
        if not filled:
            fill_price_proxy, _fill_reason = v6.v5.v4.v3.fill_proxy_from_bar(
                bar,
                entry,
                lower,
                upper,
            )
            if fill_price_proxy is None:
                continue
            filled = True
            fill_price = float(fill_price_proxy)

        high = float(row["high"])
        low = float(row["low"])
        observed_high = max(observed_high, high)
        observed_low = min(observed_low, low)
        stop_touch = low <= stop
        hit_levels = [
            int(target.get("level") or index + 1)
            for index, target in enumerate(targets)
            if v6.fnum(target.get("price")) is not None
            and high >= float(target["price"])
        ]
        if hit_levels:
            highest = max(highest, max(hit_levels))
        if stop_touch:
            stop_seen = True
            if hit_levels:
                ambiguity = True
            break

    if not filled:
        return {"state": "NO_FILL", "highest_tp_hit": 0}
    return {
        "state": "TERMINAL_STOP" if stop_seen else "WINDOW_END",
        "highest_tp_hit": highest,
        "same_candle_target_stop_ambiguity": ambiguity,
        "mfe_pct": (
            round((observed_high / float(fill_price) - 1.0) * 100.0, 6)
            if observed_high > -math.inf and fill_price
            else None
        ),
        "mae_pct": (
            round((observed_low / float(fill_price) - 1.0) * 100.0, 6)
            if observed_low < math.inf and fill_price
            else None
        ),
        "resolution": "5M_RANGE_TARGET_DEPTH_R1",
    }


# Patch the method reference used inside v6.build_report at runtime.
v6.kline_multi_target_replay = kline_multi_target_replay


def main() -> int:
    return v6.main()


if __name__ == "__main__":
    raise SystemExit(main())
