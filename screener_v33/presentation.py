from __future__ import annotations

import shutil
from typing import Any, Optional

from tabulate import tabulate

from .config import CONFIG


TABLE_MODES = {"auto", "compact", "full"}

_LANE_SHORT = {
    "REVERSAL_WATCH": "REVERSAL",
    "FAST_RELOAD": "FAST_RELOAD",
    "PUMP_SQUEEZE": "SQUEEZE",
}

_STATUS_SHORT = {
    "WAIT_TRIGGER": "WAIT_TRG",
    "READY_CANDIDATE": "READY_CAND",
    "READY_SIGNAL": "READY",
    "WAIT_RETEST": "WAIT_RETEST",
    "WATCH_SETUP": "WATCH",
    "PRE_PUMP_WATCH": "PRE_PUMP",
    "AVOID_CHASE": "NO_CHASE",
    "INVALIDATED": "INVALID",
    "WAIT_SPREAD": "WAIT_SPRD",
    "REVALIDATION_ERROR": "RV_ERROR",
}

_STRUCT_SHORT = {
    "DOWNTREND": "DOWN",
    "UPTREND": "UP",
    "UPTREND_WEAK": "UP_WEAK",
    "ACCUMULATION": "ACCUM",
    "CHOPPY": "CHOP",
}

_FLOW_SHORT = {
    "NEUTRAL": "NEUTRAL",
    "BUY_PRESSURE": "BUY",
    "BEARISH_DIVERGENCE": "BEAR_DIV",
    "BULLISH_DIVERGENCE": "BULL_DIV",
    "TREND_CONFIRMED": "TREND_OK",
    "ACCUMULATION_PROXY": "ACC_PROXY",
    "DISTRIBUTION_PROXY": "DIST_PROXY",
    "SQUEEZE_EXPANDING": "SQZ_EXP",
    "EXPANDING": "EXPAND",
    "SQUEEZE": "SQUEEZE",
    "NORMAL": "NORMAL",
    "WIDE": "WIDE",
}


def terminal_width(explicit: Optional[int] = None) -> int:
    if explicit is not None:
        return max(40, int(explicit))
    return max(
        40,
        shutil.get_terminal_size(fallback=(120, 24)).columns,
    )


def resolve_pump_table_mode(
    requested: Optional[str],
    width: int,
) -> str:
    mode = str(
        requested or CONFIG["PUMP_TABLE_MODE"]
    ).lower()
    if mode not in TABLE_MODES:
        raise ValueError(
            f"Mode tabel Pump tidak valid: {mode}"
        )
    if mode != "auto":
        return mode
    return (
        "full"
        if width >= int(CONFIG["PUMP_FULL_TABLE_MIN_WIDTH"])
        else "compact"
    )


def _short(mapping: dict[str, str], value: Any) -> str:
    text = str(value or "-")
    return mapping.get(text, text)


def _replay_text(item: dict[str, Any]) -> str:
    outcome = item.get("replay_outcome", {})
    if not outcome:
        return "-"
    return (
        f"{outcome.get('outcome', '-')}@"
        f"{outcome.get('resolution', '-')}"
    )


def _full_table(
    sendable: list[dict[str, Any]],
    include_replay: bool,
) -> str:
    rows = []
    for item in sendable:
        row = [
            item["symbol"],
            item["watch_lane"],
            item.get("status", "-"),
            f"{item['price']:.8g}",
            f"{item['change_24h']:+.2f}%",
            f"{item['low_52w_distance_pct']:+.1f}%",
            "YES" if item.get("new_52w_low") else "NO",
            f"{item['core_score']}/{item['core_score_max']}",
            item["structure_4h"],
            item["supporting_features"]["cvd"],
            item["supporting_features"]["bbw"],
            item["supporting_features"]["obv"],
            f"{item.get('entry_reference', 0):.8g}",
            f"{item.get('target_references', [0])[0]:.8g}",
            len(item.get("warning_flags", [])),
        ]
        if include_replay:
            row.append(_replay_text(item))
        rows.append(row)

    headers = [
        "Symbol",
        "Lane",
        "Status",
        "Price",
        "Chg24",
        "From52wLow",
        "NewLow",
        "Score",
        "Struct4H",
        "CVD",
        "BBW",
        "OBV",
        "Trigger",
        "TP1",
        "Warn",
    ]
    if include_replay:
        headers.append("Replay")

    return tabulate(
        rows,
        headers=headers,
        tablefmt="rounded_outline",
        disable_numparse=True,
    )


def _compact_tables(
    sendable: list[dict[str, Any]],
    include_replay: bool,
) -> str:
    action_rows = []
    context_rows = []

    for item in sendable:
        action_row = [
            item["symbol"],
            _short(_LANE_SHORT, item["watch_lane"]),
            _short(_STATUS_SHORT, item.get("status", "-")),
            f"{item['price']:.8g}",
            f"{item['change_24h']:+.2f}%",
            f"{item['core_score']}/{item['core_score_max']}",
            f"{item.get('entry_reference', 0):.8g}",
            f"{item.get('target_references', [0])[0]:.8g}",
            len(item.get("warning_flags", [])),
        ]
        if include_replay:
            action_row.append(_replay_text(item))
        action_rows.append(action_row)

        support = item["supporting_features"]
        context_rows.append([
            item["symbol"],
            _short(_STRUCT_SHORT, item["structure_4h"]),
            _short(_FLOW_SHORT, support["cvd"]),
            _short(_FLOW_SHORT, support["bbw"]),
            _short(_FLOW_SHORT, support["obv"]),
            f"{item['low_52w_distance_pct']:+.1f}%",
            "YES" if item.get("new_52w_low") else "NO",
        ])

    action_headers = [
        "Symbol",
        "Lane",
        "Status",
        "Price",
        "Chg24",
        "Score",
        "Trigger",
        "TP1",
        "Warn",
    ]
    if include_replay:
        action_headers.append("Replay")

    action = tabulate(
        action_rows,
        headers=action_headers,
        tablefmt="rounded_outline",
        disable_numparse=True,
    )
    context = tabulate(
        context_rows,
        headers=[
            "Symbol",
            "Struct4H",
            "CVD",
            "BBW",
            "OBV",
            "From52w",
            "NewLow",
        ],
        tablefmt="rounded_outline",
        disable_numparse=True,
    )
    return (
        "PUMP WATCH — TRADE PLAN\n"
        f"{action}\n\n"
        "PUMP WATCH — MARKET CONTEXT\n"
        f"{context}"
    )


def _stacked_cards(
    sendable: list[dict[str, Any]],
    include_replay: bool,
) -> str:
    lines = ["PUMP WATCH — NARROW TERMINAL"]
    for index, item in enumerate(sendable, 1):
        support = item["supporting_features"]
        lines.append(
            f"{index:02d}. {item['symbol']} | "
            f"{_short(_LANE_SHORT, item['watch_lane'])} | "
            f"{_short(_STATUS_SHORT, item.get('status', '-'))}"
        )
        lines.append(
            "    "
            f"P={item['price']:.8g} "
            f"Chg={item['change_24h']:+.2f}% "
            f"Score={item['core_score']}/"
            f"{item['core_score_max']} "
            f"Trg={item.get('entry_reference', 0):.8g} "
            f"TP1={item.get('target_references', [0])[0]:.8g} "
            f"Warn={len(item.get('warning_flags', []))}"
        )
        lines.append(
            "    "
            f"4H={_short(_STRUCT_SHORT, item['structure_4h'])} "
            f"CVD={_short(_FLOW_SHORT, support['cvd'])} "
            f"BBW={_short(_FLOW_SHORT, support['bbw'])} "
            f"OBV={_short(_FLOW_SHORT, support['obv'])} "
            f"52W={item['low_52w_distance_pct']:+.1f}% "
            f"Low={'Y' if item.get('new_52w_low') else 'N'}"
        )
        if include_replay:
            lines.append(
                f"    Replay={_replay_text(item)}"
            )
    return "\n".join(lines)


def render_pump_results(
    sendable: list[dict[str, Any]],
    *,
    requested_mode: Optional[str] = None,
    explicit_width: Optional[int] = None,
) -> tuple[str, str, int]:
    width = terminal_width(explicit_width)
    mode = resolve_pump_table_mode(
        requested_mode,
        width,
    )
    include_replay = any(
        "replay_outcome" in item
        for item in sendable
    )

    if mode == "full":
        rendered = _full_table(
            sendable,
            include_replay,
        )
        return rendered, "full", width

    if width <= int(CONFIG["PUMP_STACKED_TABLE_MAX_WIDTH"]):
        rendered = _stacked_cards(
            sendable,
            include_replay,
        )
        return rendered, "stacked", width

    rendered = _compact_tables(
        sendable,
        include_replay,
    )
    return rendered, "compact", width
