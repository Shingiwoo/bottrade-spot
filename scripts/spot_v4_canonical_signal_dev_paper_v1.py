#!/usr/bin/env python3
from __future__ import annotations

import argparse
from copy import deepcopy
from datetime import UTC, datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from typing import Any, Mapping

import requests

# S8R-4L opt-in: do not alter the legacy code path unless explicitly
# selected by a reviewed, independently attested immutable release.
_LEGACY_APP_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/app")
_S8_TRUSTED_ROOT = os.environ.get("SPOT_V4_S8_TRUSTED_CODE_ROOT", "").strip()
if _S8_TRUSTED_ROOT:
    from spot_v4_s8_hotpath_opt_in_v1 import (  # noqa: E402
        PathContractError as _S8MicroPathError,
        protected_micro_latest as _s8_protected_micro_latest,
        candidate_child_environment as _s8_candidate_child_environment,
        select as _select_s8_hotpath,
    )

    _s8_candidate = _select_s8_hotpath(__file__)
    APP_ROOT = Path(_s8_candidate["code_root"])
    MUTABLE_RUNTIME_ROOT = Path(_s8_candidate["runtime_root"])
    # Source and interpreter must NOT silently return to mutable legacy code.
    if Path(sys.executable).resolve(strict=False).is_relative_to(
        MUTABLE_RUNTIME_ROOT.resolve(strict=False)
    ):
        raise RuntimeError("S8 candidate Python interpreter remains in legacy runtime")
    os.environ["PYTHONPATH"] = str(APP_ROOT)
else:
    APP_ROOT = _LEGACY_APP_ROOT
    MUTABLE_RUNTIME_ROOT = APP_ROOT.parent
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))


def _spot_s8_child_env(external_code_root: Path | None = None) -> dict[str, str]:
    # Disabled mode is intentionally byte-for-byte equivalent to old env copy.
    if not _S8_TRUSTED_ROOT:
        return dict(os.environ)
    return _s8_candidate_child_environment(
        _s8_candidate, os.environ, external_code_root=external_code_root
    )


from screener_v33.client import BinancePublicClient  # noqa: E402
from screener_v33 import support_resistance as snr  # noqa: E402
from screener_v33.spot_v4.canonical_signal_dev_paper_v1 import (  # noqa: E402
    MODEL,
    SCHEMA_VERSION,
    EXPECTED_READY_OWNER,
    MARKET_BUY_TAKER_FEE_RATE,
    MARKET_SELL_TAKER_FEE_RATE,
    MIN_EXECUTION_NET_TP1_RETURN_PCT,
    PAPER_POSITION_MANAGEMENT_POLICY,
    PAPER_POSITION_MANAGEMENT_POLICY_ID,
    TERMINAL_STATES,
    baseline_activation,
    decision_packet,
    economic_close_event,
    evaluate_execution_geometry,
    lifecycle_signature,
    make_paper_signal,
    post_activation_rows,
    paper_position_accounting,
    position_is_active,
    position_state,
    update_packet,
    validate_ready_feed,
    validate_ready_row,
    apply_bar,
    apply_runner_structure,
)
from screener_v33.spot_v4.multi_strategy_paper import parse_timestamp  # noqa: E402
from screener_v33.spot_v4.fast_strength_first_admission_v1 import (  # noqa: E402
    FastStrengthFirstConfig,
    evaluate_fast_admission,
)
from screener_v33.spot_v4.fast_admission_lifecycle_v1 import (  # noqa: E402
    build_fast_admission_lifecycle,
)
from screener_v33.spot_v4.fast_admission_forward_quality_v1 import (  # noqa: E402
    build_forward_quality_snapshot,
)
from screener_v33.spot_v4.fast_market_mover_false_negative_v1 import (  # noqa: E402
    build_false_negative_snapshot,
)
from screener_v33.spot_v4.fast_consumed_plan_requalification_shadow_v1 import (  # noqa: E402
    build_consumed_plan_requalification_shadow,
)
from screener_v33.spot_v4.fast_consumed_plan_requalification_comparison_v1 import (  # noqa: E402
    build_consumed_plan_comparison,
)
from screener_v33.spot_v4.telegram_presentation_v2 import render_entry_time, render_ready_lifecycle  # noqa: E402

DEFAULT_READY_FEED = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_canonical_bs_plan_ready_v1/ready_feed.json"
)
DEFAULT_STATE_ROOT = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_signal_dev_paper_v1"
)
LEGACY_SIGNAL_DEV_ROOT = Path(
    "/home/market-intelligence-research/fresh_rotation_signal_dev_runtime"
)
TOPIC_NAME = "Signal Dev"
PRESENTATION_MODEL = "CANONICAL_BS_SIGNAL_DEV_LIFECYCLE_SEMANTICS_V3"
PRESENTATION_REVISION = "RUNNER_V2_PARITY_20261031"
TELEGRAM_CUTOVER_MODEL = "SPOT_V4_SIGNAL_DEV_TELEGRAM_CUTOVER_V1"
PUBLIC_ID_PREFIX = "BS#"
PUBLIC_ID_INITIAL_SEQUENCE = 900000001
MAX_1M_CATCHUP_BARS = 1000
TRIGGER_EVALUATION_MODEL = "SPOT_V4_SIGNAL_DEV_TRIGGER_EVALUATION_V1"
TRIGGER_EVALUATION_SCHEMA_VERSION = "1.2.0"
SONAR_ENTRY_DECISION_LATEST = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_sonar_entry_decision_v1/latest.json"
)
SONAR_ENTRY_DECISION_FRESH_REGISTRY = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_sonar_entry_decision_v1/fresh_registry.json"
)
SONAR_FAST_QUALIFICATION_LATEST = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_sonar_fast_qualification_v1/latest.json"
)
FAST_STRENGTH_INGRESS_LATEST = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_fast_strength_ingress_v1/latest.json"
)
FRESH_ROTATION_TOP10_LATEST = Path(
    "/home/market-intelligence-research/fresh_rotation_top10_latest.json"
)

MICRO_SONAR_RUNTIME = Path(
    "/home/sentinelx-bot-worktrees/micro-sonar-runtime-v1"
)
MICRO_SONAR_EXPECTED_SHA = "994abf0419d26959135771616f858107d65877b7"
MICRO_SONAR_RUNNER = (
    MICRO_SONAR_RUNTIME / "scripts" / "spot_v4_micro_sonar_observer_v1.py"
)


def _utc_iso(value: datetime | None = None) -> str:
    dt = value or datetime.now(UTC)
    return dt.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _json(path: Path, default: Any = None) -> Any:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default
    return value


def _atomic_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, delete=False
    ) as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True, default=str)
        handle.write("\n")
        temp = Path(handle.name)
    os.replace(temp, path)
    path.chmod(0o644)


def _append_jsonl(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(dict(payload), ensure_ascii=False, sort_keys=True, default=str))
        handle.write("\n")


def _load_env_file(path: Path) -> None:
    try:
        rows = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for raw in rows:
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and not os.environ.get(key, "").strip():
            os.environ[key] = value


def _bootstrap_env() -> None:
    _load_env_file(Path("/home/coin_screener_v4_0_0_rc1_1/.env"))
    # Legacy app/ is ACL-writable; an opt-in trusted release MUST NOT read
    # executable environment statements from that mutable source directory.
    if not _S8_TRUSTED_ROOT:
        _load_env_file(_LEGACY_APP_ROOT / ".env")
    _load_env_file(Path("/etc/spot-v4-major-mover-telegram-v1.env"))


def _telegram_token() -> str:
    _bootstrap_env()
    return (
        os.environ.get("FRESH_ROTATION_SIGNAL_DEV_BOT_TOKEN")
        or os.environ.get("SPOT_V4_MULTI_STRATEGY_TELEGRAM_BOT_TOKEN")
        or os.environ.get("SPOT_V4_REPORT_TELEGRAM_TOKEN")
        or os.environ.get("SPOT_V4_SHADOW_TELEGRAM_BOT_TOKEN")
        or os.environ.get("TELEGRAM_BOT_TOKEN")
        or os.environ.get("TELEGRAM_SPOT_BOT_TOKEN")
        or os.environ.get("TELEGRAM_TOKEN")
        or ""
    ).strip()


def _route_path(state_root: Path) -> Path:
    return state_root / "telegram" / "route.json"


def _explicit_route(state_root: Path) -> dict[str, Any]:
    """Load only an explicit Signal Dev topic route.

    There is deliberately no generic chat fallback. If the route or thread is
    missing, delivery is blocked rather than falling into Telegram General.
    """
    path = _route_path(state_root)
    route = _json(path, {})
    if not isinstance(route, Mapping) or not route.get("chat_id") or route.get("message_thread_id") is None:
        legacy = _json(LEGACY_SIGNAL_DEV_ROOT / "telegram" / "route.json", {})
        if (
            isinstance(legacy, Mapping)
            and legacy.get("chat_id")
            and legacy.get("message_thread_id") is not None
        ):
            route = {
                "topic_name": TOPIC_NAME,
                "chat_id": str(legacy["chat_id"]),
                "message_thread_id": int(legacy["message_thread_id"]),
                "source": "MIGRATED_EXPLICIT_SIGNAL_DEV_ROUTE",
                "migrated_at": _utc_iso(),
            }
            _atomic_json(path, route)
    if not isinstance(route, Mapping):
        return {}
    return dict(route)


def _public_id_state_path(state_root: Path) -> Path:
    return state_root / "telegram" / "public_signal_ids_v1.json"


def _legacy_next_sequence() -> int:
    legacy = _json(
        LEGACY_SIGNAL_DEV_ROOT / "telegram" / "public_signal_ids_dev_v1.json", {}
    )
    try:
        return max(
            PUBLIC_ID_INITIAL_SEQUENCE,
            int((legacy or {}).get("next_sequence") or PUBLIC_ID_INITIAL_SEQUENCE),
        )
    except (TypeError, ValueError):
        return PUBLIC_ID_INITIAL_SEQUENCE


def _public_signal_id(state_root: Path, signal: Mapping[str, Any]) -> str:
    signal_id = str(signal.get("signal_id") or "")
    if not signal_id:
        raise ValueError("SIGNAL_ID_MISSING")
    path = _public_id_state_path(state_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = path.with_suffix(path.suffix + ".lock")
    with lock_path.open("a+", encoding="utf-8") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        state = _json(path, {})
        state = dict(state) if isinstance(state, Mapping) else {}
        assignments = state.get("assignments")
        assignments = dict(assignments) if isinstance(assignments, Mapping) else {}
        old = assignments.get(signal_id)
        if isinstance(old, Mapping) and old.get("public_signal_id"):
            return str(old["public_signal_id"])

        try:
            sequence = int(state.get("next_sequence") or _legacy_next_sequence())
        except (TypeError, ValueError):
            sequence = _legacy_next_sequence()
        used = {
            str(row.get("public_signal_id") or "")
            for row in assignments.values()
            if isinstance(row, Mapping)
        }
        while True:
            public_id = f"{PUBLIC_ID_PREFIX}{sequence:09d}"
            if public_id not in used:
                break
            sequence += 1
        assignments[signal_id] = {
            "public_signal_id": public_id,
            "canonical_signal_id": signal_id,
            "plan_hash": signal.get("plan_hash"),
            "symbol": signal.get("symbol"),
            "assigned_at": _utc_iso(),
        }
        state.update({
            "model": "CANONICAL_BS_SIGNAL_DEV_PUBLIC_ID_V1",
            "schema_version": "1.0.0",
            "prefix": PUBLIC_ID_PREFIX,
            "next_sequence": sequence + 1,
            "updated_at": _utc_iso(),
            "assignments": assignments,
        })
        _atomic_json(path, state)
        return public_id


def _messages_path(state_root: Path) -> Path:
    return state_root / "telegram" / "messages.json"


def _messages(state_root: Path) -> dict[str, Any]:
    state = _json(_messages_path(state_root), {})
    state = dict(state) if isinstance(state, Mapping) else {}
    state["schema_version"] = "1.0.0"
    state["presentation_model"] = PRESENTATION_MODEL
    state.setdefault("messages", {})
    return state


def _fmt_exec_price(value: Any) -> str:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "-"
    if number >= 1:
        return f"{number:.8f}".rstrip("0").rstrip(".")
    return f"{number:.12f}".rstrip("0").rstrip(".")


def _execution_price_from_ticker(ticker: Mapping[str, Any]) -> tuple[float, str]:
    ask_raw = ticker.get("askPrice")
    last_raw = ticker.get("lastPrice")
    try:
        ask_price = float(ask_raw) if ask_raw not in (None, "") else 0.0
    except (TypeError, ValueError):
        ask_price = 0.0
    try:
        last_price = float(last_raw) if last_raw not in (None, "") else 0.0
    except (TypeError, ValueError):
        last_price = 0.0
    if ask_price > 0:
        return ask_price, "BINANCE_SPOT_TICKER_ASK_PRICE"
    if last_price > 0:
        return last_price, "BINANCE_SPOT_TICKER_LAST_PRICE_FALLBACK"
    raise ValueError("EXECUTION_GEOMETRY_MARKET_PRICE_INVALID")


def _ready_row_execution_geometry(
    row: Mapping[str, Any],
    *,
    execution_price: Any,
) -> dict[str, Any]:
    plan = _map(row.get("plan"))
    entry = _map(plan.get("entry_plan")).get("entry_reference")
    invalid = _map(plan.get("invalidation")).get("structural_price")
    targets = plan.get("targets") if isinstance(plan.get("targets"), list) else []
    return evaluate_execution_geometry(
        execution_price=execution_price,
        entry_reference=entry,
        invalid_below=invalid,
        targets=targets,
    )


def _dev_lifecycle_labels(signal: Mapping[str, Any], public_id: str) -> tuple[str, str, str]:
    pos = position_state(signal)
    state = str(signal.get("state") or "").upper()
    highest = int(signal.get("highest_tp_hit") or 0)

    if pos == "READY":
        return (f"🔥 <b>SIGNAL BARU · DEV/PAPER {public_id}</b>", "📘 <b>PAPER TRADE · SIAP ENTRY</b>", "✅ SIAP ENTRY")
    if pos == "OPEN":
        return (f"📘 <b>SIGNAL AKTIF · MENUNGGU TP1 {public_id}</b>", "📘 <b>PAPER TRADE AKTIF · PRE-TP1</b>", "⏳ MENUNGGU TP1")
    if pos == "PARTIAL_TP1_60":
        return (
            f"✅ <b>TP1 TERCAPAI · 60% REALIZED {public_id}</b>",
            "🟢 <b>PAPER TRADE · SISA 40%</b>",
            "✅ TP1 TERCAPAI · 60% JUAL · SISA 40%",
        )
    if pos == "RUNNER_ACTIVE_20":
        return (
            f"✅ <b>TP2 TERCAPAI · RUNNER 20% {public_id}</b>",
            "🟢 <b>PAPER TRADE · RUNNER 20% AKTIF</b>",
            f"🟢 TP{max(highest, 2)} OBSERVED · RUNNER 20% AKTIF",
        )
    if pos == "CLOSED_PRE_TP1_FAILURE":
        suffix = f" · OBSERVASI TP{highest}" if highest > 0 else ""
        return (f"🟠 <b>PRE-TP1 FAILURE · DITUTUP {public_id}</b>", "⛔ <b>PAPER POSITION DITUTUP — PRE-TP1 FAILURE</b>", f"🟠 DITUTUP / PRE-TP1 FAILURE{suffix}")
    if pos == "CLOSED_TP1":
        if state == "INVALID":
            return (f"📊 <b>OBSERVASI PASCA-EXIT · INVALID {public_id}</b>", "✅ <b>PAPER TRADE DITUTUP — TP1 TERCAPAI</b>", "✅ POSISI DITUTUP DI TP1 · OBSERVASI AKHIR INVALID")
        if highest > 1:
            return (f"📊 <b>OBSERVASI PASCA-EXIT · TP{highest} {public_id}</b>", "✅ <b>PAPER TRADE DITUTUP — TP1 TERCAPAI</b>", f"📊 POSISI SUDAH DITUTUP DI TP1 · OBSERVASI TP{highest}")
        return (f"✅ <b>UPDATE TP1 · POSISI DITUTUP {public_id}</b>", "✅ <b>PAPER TRADE DITUTUP — TP1 TERCAPAI</b>", "✅ TP1 TERCAPAI · POSISI DITUTUP")
    if pos == "CLOSED_RUNNER":
        reason = str(signal.get("runner_exit_reason") or "")
        if reason == "RUNNER_MAX_HOLD_EXPIRED":
            short = "MAX HOLD"
        elif reason == "RUNNER_HTF_GUARD_INVALIDATION":
            short = "HTF GUARD"
        else:
            short = "INVALIDASI STRUKTUR"
        return (
            f"🏁 <b>RUNNER 20% DITUTUP · {short} {public_id}</b>",
            "✅ <b>PAPER TRADE · RUNNER SELESAI</b>",
            f"✅ RUNNER 20% DITUTUP · {short}",
        )
    if pos == "CLOSED_INVALID":
        return (f"🛑 <b>SIGNAL DITUTUP · INVALID {public_id}</b>", "🛑 <b>PAPER TRADE DITUTUP — INVALID</b>", "❌ INVALID / DITUTUP")
    if pos == "CLOSED_DUPLICATE_OWNER_RECONCILIATION":
        return (f"🛑 <b>SIGNAL DITUTUP · OWNER RECONCILIATION {public_id}</b>", "⛔ <b>PAPER POSITION DITUTUP — OWNER RECONCILIATION</b>", "🛑 DITUTUP / OWNER RECONCILIATION")
    if pos == "CLOSED_EXECUTION_REJECTED":
        return (f"🛑 <b>SIGNAL DIBATALKAN · EXECUTION REJECTED {public_id}</b>", "⛔ <b>NO PAPER FILL</b>", "🛑 EXECUTION REJECTED / DITUTUP")
    if state in {"TARGETS_REACHED", "CLOSED", "WINDOW_COMPLETE"}:
        return (f"🏁 <b>TARGET SELESAI {public_id}</b>", "✅ <b>PAPER TRADE DITUTUP — TARGET SELESAI</b>", "✅ DITUTUP / TARGET TERCAPAI")
    return (f"🛑 <b>SIGNAL DITUTUP {public_id}</b>", "⛔ <b>PAPER POSITION DITUTUP</b>", f"🛑 DITUTUP / {pos or state or 'TERMINAL'}")


def _apply_dev_lifecycle_labels(text: str, signal: Mapping[str, Any], public_id: str) -> str:
    header, paper_title, status_label = _dev_lifecycle_labels(signal, public_id)
    rows = str(text or "").splitlines()
    if rows:
        rows[0] = header
    for idx, row in enumerate(rows):
        if "PAPER TRADE" in row and "<b>" in row and row[:1] in {"📘", "🛑", "✅", "🟢", "⛔"}:
            rows[idx] = paper_title
            break
    for idx in range(len(rows) - 1, -1, -1):
        if rows[idx].startswith("Status: <b>"):
            rows[idx] = f"Status: <b>{status_label}</b>"
            break
    return "\n".join(rows)


def _runner_source_label(signal: Mapping[str, Any]) -> str:
    source = str(signal.get("runner_invalidation_source") or "")
    tf = str(signal.get("runner_structure_timeframe") or "").upper()
    if source == "TP2_LOCK":
        return "TP2 LOCK"
    if source == "FRESH_CONFIRMED_STRUCTURE":
        return f"STRUKTUR {tf} TERKONFIRMASI" if tf else "STRUKTUR TERKONFIRMASI"
    return source.replace("_", " ") if source else "-"


def _runner_exit_label(signal: Mapping[str, Any]) -> str:
    reason = str(signal.get("runner_exit_reason") or "")
    if reason == "RUNNER_MAX_HOLD_EXPIRED":
        return "BATAS WAKTU TERCAPAI"
    if reason == "RUNNER_HTF_GUARD_INVALIDATION":
        tf = str(signal.get("runner_exit_source_timeframe") or signal.get("runner_higher_timeframe_guard") or "").upper()
        return f"INVALIDASI GUARD {tf}" if tf else "INVALIDASI HTF GUARD"
    if reason == "RUNNER_STRUCTURAL_INVALIDATION":
        tf = str(signal.get("runner_exit_source_timeframe") or signal.get("runner_structure_timeframe") or "").upper()
        return f"INVALIDASI STRUKTUR {tf}" if tf else "INVALIDASI STRUKTUR"
    return reason.replace("_", " ") if reason else "-"


def _runner_hold_label(signal: Mapping[str, Any]) -> str:
    exit_plan = _map(signal.get("exit_plan"))
    mode = str(signal.get("runner_max_hold_mode") or exit_plan.get("runner_max_hold_mode") or "")
    seconds = signal.get("runner_max_hold_seconds")
    if seconds is None:
        seconds = exit_plan.get("runner_max_hold_seconds")
    if mode == "SAME_WIB_DAY":
        return "HARI YANG SAMA · NO OVERNIGHT"
    try:
        seconds_i = int(seconds) if seconds is not None else 0
    except (TypeError, ValueError):
        seconds_i = 0
    if seconds_i == 4 * 60 * 60:
        return "4 JAM SEJAK TP2"
    if seconds_i == 30 * 24 * 60 * 60:
        return "30 HARI SEJAK TP2"
    if seconds_i > 0:
        return f"{seconds_i // 3600} JAM SEJAK TP2"
    return "-"


def _runner_presentation_note(signal: Mapping[str, Any]) -> str:
    exit_plan = _map(signal.get("exit_plan"))
    if str(exit_plan.get("exit_policy_id") or "") != "STANDARD_60_20_20_REFERENCE_V1":
        return ""

    pos = position_state(signal)
    runner_tf = str(
        signal.get("runner_structure_timeframe")
        or exit_plan.get("runner_structure_timeframe")
        or ""
    ).upper()
    guard_tf = str(
        signal.get("runner_higher_timeframe_guard")
        or exit_plan.get("runner_higher_timeframe_guard")
        or ""
    ).upper()
    hold_label = _runner_hold_label(signal)

    if pos == "READY":
        rows = [
            "\n\nManajemen posisi",
            "TP1: <b>60%</b> | TP2: <b>20%</b> | Runner: <b>20%</b>",
            "Runner: <b>AKTIF SETELAH TP2</b>",
        ]
        if runner_tf:
            rows.append(f"TF Runner: <b>{runner_tf}</b>")
        if guard_tf:
            rows[-1] += f" | Guard: <b>{guard_tf}</b>"
        if hold_label != "-":
            rows.append(f"Max hold: <b>{hold_label}</b>")
        return "\n".join(rows)

    if pos == "PARTIAL_TP1_60":
        rows = [
            "\n\nManajemen posisi",
            "TP1: <b>60% SUDAH JUAL</b> | Sisa: <b>40%</b>",
            "TP2: <b>20% MENUNGGU</b> | Runner: <b>20% MENUNGGU TP2</b>",
        ]
        if runner_tf:
            rows.append(f"TF Runner setelah TP2: <b>{runner_tf}</b>")
        if hold_label != "-":
            rows.append(f"Max hold Runner: <b>{hold_label}</b>")
        return "\n".join(rows)

    if pos == "RUNNER_ACTIVE_20":
        current = _fmt_exec_price(signal.get("runner_invalidation_price"))
        previous_raw = signal.get("runner_invalidation_previous_price")
        rows = [
            "\n\n🏃 <b>RUNNER 20% AKTIF</b>",
            f"Proteksi: <code>{current}</code>",
            f"Sumber: <b>{_runner_source_label(signal)}</b>",
        ]
        if previous_raw is not None:
            rows.append(f"Proteksi sebelumnya: <code>{_fmt_exec_price(previous_raw)}</code>")
        if runner_tf:
            tf_line = f"TF proteksi: <b>{runner_tf}</b>"
            if guard_tf:
                tf_line += f" | Guard: <b>{guard_tf}</b>"
            rows.append(tf_line)
        if signal.get("runner_activated_at"):
            rows.append(
                "Aktif sejak: <code>"
                + render_entry_time(signal.get("runner_activated_at"))
                + "</code>"
            )
        if hold_label != "-":
            rows.append(f"Max hold: <b>{hold_label}</b>")
        if signal.get("runner_max_hold_until"):
            rows.append(
                "Batas waktu: <code>"
                + render_entry_time(signal.get("runner_max_hold_until"))
                + "</code>"
            )
        return "\n".join(rows)

    if pos == "CLOSED_RUNNER":
        accounting = _map(signal.get("paper_position_accounting"))
        realized = float(accounting.get("realized_fraction") or 0.0) * 100
        remaining = float(accounting.get("remaining_fraction") or 0.0) * 100
        rows = [
            "\n\n🏁 <b>RUNNER 20% DITUTUP</b>",
            f"Alasan: <b>{_runner_exit_label(signal)}</b>",
            f"Harga exit: <code>{_fmt_exec_price(signal.get('runner_exit_price'))}</code>",
        ]
        if signal.get("runner_closed_at"):
            rows.append(
                "Waktu exit: <code>"
                + render_entry_time(signal.get("runner_closed_at"))
                + "</code>"
            )
        rows.append(f"Final: <b>{realized:.0f}% REALIZED</b> | Sisa: <b>{remaining:.0f}%</b>")
        return "\n".join(rows)

    return ""


def _dev_text(signal: Mapping[str, Any], public_id: str) -> str:
    admitted_at = signal.get("admitted_at") or signal.get("execution_eligible_at")
    plan_at = signal.get("decision_at")
    if str(signal.get("state") or "") == "EXECUTION_REJECTED":
        reasons = ", ".join(
            str(value) for value in (signal.get("execution_rejection_reasons") or [])
        ) or "EXECUTION_GEOMETRY_INVALID"
        display_symbol = str(signal.get("symbol") or "").upper()
        if display_symbol.endswith("USDT"):
            display_symbol = display_symbol[:-4]
        return (
            f"🛑 <b>SINYAL DEV DIBATALKAN {public_id}</b>"
            + "\nSimbol: <b>$" + display_symbol + "/USDT</b>"
            + f"\nWaktu sinyal: <code>{render_entry_time(admitted_at)}</code>"
            + f"\nPlan dibuat: <code>{render_entry_time(plan_at)}</code>"
            + f"\nEntry plan: <code>{_fmt_exec_price(signal.get('entry_reference'))}</code>"
            + f"\nHarga reject: <code>{_fmt_exec_price(signal.get('execution_rejected_price'))}</code>"
            + f"\nAlasan: <b>{reasons}</b>"
            + "\n\nStatus: <b>EXECUTION REJECTED / NO PAPER FILL</b>"
            + "\nSumber: Unified BS Canonical Plan"
            + "\nLingkungan: <b>DEV / PAPER ONLY</b>"
        )[:4096]

    text = render_ready_lifecycle(
        decision_packet(signal),
        update_packet(signal),
        public_signal_id=public_id,
    )
    text = _apply_dev_lifecycle_labels(text, signal, public_id)
    text = text.replace("Entry: <code>", "Entry plan: <code>", 1)

    old_time = f"Waktu: <code>{render_entry_time(plan_at)}</code>"
    signal_time = f"Waktu sinyal: <code>{render_entry_time(admitted_at)}</code>"
    if plan_at:
        signal_time += f"\nPlan dibuat: <code>{render_entry_time(plan_at)}</code>"
    text = text.replace(old_time, signal_time, 1)

    admission_geometry = (
        signal.get("execution_geometry_at_admission")
        if isinstance(signal.get("execution_geometry_at_admission"), Mapping)
        else {}
    )
    fill_geometry = (
        signal.get("execution_geometry_at_fill")
        if isinstance(signal.get("execution_geometry_at_fill"), Mapping)
        else {}
    )
    geometry = fill_geometry or admission_geometry
    execution_note = ""
    if geometry:
        gross_edge = geometry.get("gross_tp1_return_pct")
        net_edge = geometry.get("net_tp1_return_pct")
        effective_rr = geometry.get("effective_tp1_rr")
        price_label = (
            "Paper fill" if signal.get("fill_price") is not None else "Harga saat sinyal"
        )
        price_value = (
            signal.get("fill_price")
            if signal.get("fill_price") is not None
            else geometry.get("execution_price")
        )
        execution_note = (
            "\n\nEksekusi"
            + f"\n{price_label}: <code>{_fmt_exec_price(price_value)}</code>"
            + (
                f"\nGross ke TP1: <b>{float(gross_edge):+.2f}%</b>"
                if gross_edge is not None
                else ""
            )
            + (
                f" | Net setelah fee: <b>{float(net_edge):+.2f}%</b>"
                if net_edge is not None
                else ""
            )
            + (
                f" | RR observasi: <b>{float(effective_rr):.2f}R</b>"
                if effective_rr is not None
                else ""
            )
        )

    trigger_total = 1 + int(signal.get("trigger_count") or 0)
    if trigger_total >= 2:
        text = text.replace(
            "Entry plan: <code>",
            f"Trigger: <b>x{trigger_total}</b>\nEntry plan: <code>",
            1,
        )
    paper_position_note = ""
    accounting = (
        signal.get("paper_position_accounting")
        if isinstance(signal.get("paper_position_accounting"), Mapping)
        else paper_position_accounting(signal)
    )
    if signal.get("fill_at"):
        realized_fraction = float(accounting.get("realized_fraction") or 0.0)
        remaining_fraction = float(accounting.get("remaining_fraction") or 0.0)
        realized_net = accounting.get("realized_net_return_pct_on_initial_notional")
        economic_net = accounting.get("economic_net_return_pct_on_initial_notional")
        paper_position_note += (
            "\n\nAlokasi PAPER"
            + f"\nRealized: <b>{realized_fraction * 100:.0f}%</b>"
            + f" | Sisa: <b>{remaining_fraction * 100:.0f}%</b>"
            + (
                f"\nRealized net contribution: <b>{float(realized_net):+.2f}%</b>"
                if realized_net is not None
                else ""
            )
            + (
                f" | Economic net: <b>{float(economic_net):+.2f}%</b>"
                if economic_net is not None
                else ""
            )
        )
        if accounting.get("runner_active") is True:
            runner_net = accounting.get("runner_unrealized_net_return_pct")
            paper_position_note += (
                "\nRunner: <b>20% AKTIF</b>"
                + (
                    f" | Net runner: <b>{float(runner_net):+.2f}%</b>"
                    if runner_net is not None
                    else ""
                )
            )
    if position_state(signal) == "CLOSED_PRE_TP1_FAILURE":
        checkpoint = signal.get("pre_tp1_failure_exit_checkpoint_minutes")
        mfe = signal.get("pre_tp1_failure_exit_mfe_pct")
        same_symbol = bool(signal.get("pre_tp1_failure_exit_same_symbol_trigger"))
        paper_position_note = (
            "\n\nPenutupan: <b>PRE-TP1 FAILURE</b>"
            + f"\nCheckpoint: <b>{checkpoint}m</b>"
            + (f" | MFE: <b>{float(mfe):.2f}%</b>" if mfe is not None else "")
            + ("\nFresh same-symbol trigger: <b>YA</b>" if same_symbol else "")
        )
    runner_note = _runner_presentation_note(signal)
    return (
        text
        + execution_note
        + paper_position_note
        + runner_note
        + "\n\nSumber: Unified BS Canonical Plan"
        + "\nLingkungan: <b>DEV / PAPER ONLY</b>"
        + "\nPlan Authority: <b>CANONICAL BS READY</b>"
    )[:4096]


def _telegram_presentation_needs_refresh(
    state_root: Path,
    signal: Mapping[str, Any],
) -> bool:
    signal_id = str(signal.get("signal_id") or "")
    if not signal_id:
        return False
    state = _messages(state_root)
    prior = (state.get("messages") or {}).get(signal_id)
    return bool(
        isinstance(prior, Mapping)
        and position_is_active(signal)
        and (
            prior.get("presentation_model") != PRESENTATION_MODEL
            or prior.get("presentation_revision") != PRESENTATION_REVISION
        )
    )


def _s8_telegram_post(operation: str, payload: dict[str, Any], token: str,
                      *, delivery_key: str | None = None) -> Any:
    """Live legacy Telegram unchanged; S8 candidate has NO direct HTTPS/secret.

    The candidate notifier socket and dedicated notifier principal are still
    a mandatory separate deployment gate. Missing broker fails closed.
    """
    if _S8_TRUSTED_ROOT:
        from types import SimpleNamespace
        from screener_v33.spot_v4.s8_telegram_uds_client_v1 import candidate_notify
        body = candidate_notify(operation, payload, delivery_key=delivery_key)
        return SimpleNamespace(ok=True, status_code=200, json=lambda: body)
    return requests.post(
        f"https://api.telegram.org/bot{token}/{operation}",
        json=payload, timeout=10,
    )


def _telegram_cutover_path(state_root: Path) -> Path:
    return state_root / "telegram" / "cutover_v1.json"


def _load_telegram_cutover(state_root: Path) -> dict[str, Any] | None:
    row = _json(_telegram_cutover_path(state_root), None)
    if not isinstance(row, Mapping):
        return None
    if (
        str(row.get("model") or "") != TELEGRAM_CUTOVER_MODEL
        or str(row.get("presentation_model") or "") != PRESENTATION_MODEL
        or parse_timestamp(row.get("activated_at")) is None
        or row.get("historical_backfill") is not False
    ):
        raise RuntimeError("S8_TELEGRAM_CUTOVER_STATE_INVALID")
    return dict(row)


def _ensure_telegram_cutover(
    state_root: Path,
    *,
    activated_at: datetime,
    baseline_signal_count: int,
) -> dict[str, Any]:
    prior = _load_telegram_cutover(state_root)
    if prior is not None:
        return prior
    row = {
        "model": TELEGRAM_CUTOVER_MODEL,
        "schema_version": "1.0.0",
        "presentation_model": PRESENTATION_MODEL,
        "activated_at": _utc_iso(activated_at),
        "baseline_signal_count": int(baseline_signal_count),
        "historical_backfill": False,
        "legacy_message_adoption": False,
        "decision_authority": "NONE",
        "execution_effect": "PRESENTATION_ONLY",
        "ready_owner": EXPECTED_READY_OWNER,
    }
    _atomic_json(_telegram_cutover_path(state_root), row)
    return row


def _signal_is_post_telegram_cutover(
    signal: Mapping[str, Any],
    cutover: Mapping[str, Any],
) -> bool:
    ready_at = parse_timestamp(signal.get("ready_at") or signal.get("decision_at"))
    admitted_at = parse_timestamp(
        signal.get("admitted_at") or signal.get("execution_eligible_at")
    )
    activated = parse_timestamp(cutover.get("activated_at"))
    return bool(
        ready_at is not None
        and admitted_at is not None
        and activated is not None
        and ready_at > activated
        and admitted_at > activated
    )


def _telegram_delivery(
    state_root: Path,
    signal: Mapping[str, Any],
    *,
    telegram_mode: str,
    force: bool = False,
) -> dict[str, Any]:
    signal_id = str(signal.get("signal_id") or "")
    if _S8_TRUSTED_ROOT and not signal_id:
        raise RuntimeError("S8_TELEGRAM_CANONICAL_SIGNAL_ID_REQUIRED")
    public_id = _public_signal_id(state_root, signal)
    if telegram_mode != "live":
        return {
            "action": "TELEGRAM_DISABLED",
            "signal_id": signal_id,
            "public_signal_id": public_id,
        }

    route = _explicit_route(state_root)
    chat = str(route.get("chat_id") or "")
    thread = route.get("message_thread_id")
    token = "" if _S8_TRUSTED_ROOT else _telegram_token()
    if not token and not _S8_TRUSTED_ROOT:
        return {"action": "TELEGRAM_ROUTE_BLOCKED", "reason": "TOKEN_MISSING"}
    if not chat:
        return {"action": "TELEGRAM_ROUTE_BLOCKED", "reason": "EXPLICIT_CHAT_ID_MISSING"}
    if thread is None:
        return {"action": "TELEGRAM_ROUTE_BLOCKED", "reason": "EXPLICIT_THREAD_ID_MISSING"}
    try:
        thread_id = int(thread)
    except (TypeError, ValueError):
        return {"action": "TELEGRAM_ROUTE_BLOCKED", "reason": "EXPLICIT_THREAD_ID_INVALID"}

    state = _messages(state_root)
    messages = state["messages"]
    prior = messages.get(signal_id)
    prior = dict(prior) if isinstance(prior, Mapping) else None
    if _S8_TRUSTED_ROOT:
        cutover = _load_telegram_cutover(state_root)
        if cutover is None:
            raise RuntimeError("S8_TELEGRAM_CUTOVER_STATE_MISSING")
        if prior is None and not _signal_is_post_telegram_cutover(signal, cutover):
            return {
                "action": "NOOP_PRE_CUTOVER_NOT_BROKER_OWNED",
                "signal_id": signal_id,
                "public_signal_id": public_id,
                "cutover_at": cutover.get("activated_at"),
            }
        if prior is not None and prior.get("broker_owned") is not True:
            return {
                "action": "NOOP_PRE_CUTOVER_NOT_BROKER_OWNED",
                "signal_id": signal_id,
                "public_signal_id": public_id,
                "message_id": prior.get("message_id"),
                "cutover_at": cutover.get("activated_at"),
            }
    text = _dev_text(signal, public_id)
    signature = list(lifecycle_signature(signal))

    if prior is None:
        response = _s8_telegram_post(
            "sendMessage",
            {
                "chat_id": chat,
                "message_thread_id": thread_id,
                "text": text,
                "parse_mode": "HTML",
                "disable_web_page_preview": True,
            },
            token,
            delivery_key=(
                hashlib.sha256(("S8:signal-send:" + signal_id).encode()).hexdigest()
                if _S8_TRUSTED_ROOT else None
            ),
        )
        body = response.json()
        if not response.ok or not body.get("ok"):
            raise RuntimeError(
                "SIGNAL_DEV_TELEGRAM_SEND_FAILED:"
                + str(body.get("description") or response.status_code)
            )
        message_id = int(body["result"]["message_id"])
        messages[signal_id] = {
            "message_id": message_id,
            "chat_id": chat,
            "message_thread_id": thread_id,
            "canonical_signal_id": signal_id,
            "public_signal_id": public_id,
            "plan_hash": signal.get("plan_hash"),
            "presentation_model": PRESENTATION_MODEL,
            "presentation_revision": PRESENTATION_REVISION,
            "lifecycle_signature": signature,
            "broker_owned": bool(_S8_TRUSTED_ROOT),
            "broker_cutover_at": (
                cutover.get("activated_at") if _S8_TRUSTED_ROOT else None
            ),
            "created_at": _utc_iso(),
        }
        _atomic_json(_messages_path(state_root), state)
        return {
            "action": "SEND_SIGNAL_DEV",
            "message_id": message_id,
            "public_signal_id": public_id,
        }

    if (
        not force
        and prior.get("lifecycle_signature") == signature
        and prior.get("presentation_model") == PRESENTATION_MODEL
        and prior.get("plan_hash") == signal.get("plan_hash")
    ):
        return {
            "action": "NOOP_NON_MATERIAL",
            "message_id": prior.get("message_id"),
            "public_signal_id": public_id,
        }

    response = _s8_telegram_post(
        "editMessageText",
        {
            "chat_id": str(prior.get("chat_id") or chat),
            "message_id": int(prior["message_id"]),
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
            "reply_markup": {"inline_keyboard": []},
        },
        token,
        delivery_key=(
            hashlib.sha256(json.dumps(
                ["S8:signal-edit", signal_id, prior["message_id"], signature,
                 signal.get("plan_hash"), text],
                separators=(",", ":"), sort_keys=True,
            ).encode()).hexdigest()
            if _S8_TRUSTED_ROOT else None
        ),
    )
    body = response.json()
    description = str(body.get("description") or "")
    if not response.ok or not body.get("ok"):
        if "message is not modified" not in description.lower():
            raise RuntimeError(
                "SIGNAL_DEV_TELEGRAM_EDIT_FAILED:"
                + (description or str(response.status_code))
            )
    prior.update({
        "canonical_signal_id": signal_id,
        "public_signal_id": public_id,
        "plan_hash": signal.get("plan_hash"),
        "presentation_model": PRESENTATION_MODEL,
        "presentation_revision": PRESENTATION_REVISION,
        "lifecycle_signature": signature,
        "updated_at": _utc_iso(),
    })
    messages[signal_id] = prior
    _atomic_json(_messages_path(state_root), state)
    return {
        "action": "EDIT_SIGNAL_DEV",
        "message_id": prior.get("message_id"),
        "public_signal_id": public_id,
    }


def _signal_path(state_root: Path, signal_id: str) -> Path:
    return state_root / "signals" / f"{signal_id}.json"


def _save_signal(state_root: Path, signal: Mapping[str, Any]) -> None:
    path = _signal_path(state_root, str(signal["signal_id"]))
    existing = _json(path, None)
    if isinstance(existing, Mapping):
        for key in (
            "plan_hash",
            "canonical_signal_id",
            "opportunity_id",
            "generation_id",
            "entry_reference",
            "invalid_below",
            "targets_sha256",
            "exit_profile",
        ):
            if existing.get(key) != signal.get(key):
                raise RuntimeError(f"FROZEN_SIGNAL_MUTATION_FORBIDDEN:{key}")
    _atomic_json(path, dict(signal))


def _all_signals(state_root: Path) -> list[dict[str, Any]]:
    root = state_root / "signals"
    if not root.is_dir():
        return []
    rows = []
    for path in sorted(root.glob("BSP-*.json")):
        row = _json(path, None)
        if isinstance(row, Mapping):
            rows.append(dict(row))
    return rows


def _trigger_path(state_root: Path, signal_id: str) -> Path:
    return state_root / "triggers" / f"{signal_id}.json"


def _all_triggers(state_root: Path) -> list[dict[str, Any]]:
    root = state_root / "triggers"
    if not root.is_dir():
        return []
    rows = []
    for path in sorted(root.glob("BSP-*.json")):
        row = _json(path, None)
        if isinstance(row, Mapping):
            rows.append(dict(row))
    return rows


def _save_trigger(state_root: Path, trigger: Mapping[str, Any]) -> None:
    signal_id = str(trigger.get("trigger_signal_id") or "")
    if not signal_id:
        raise ValueError("TRIGGER_SIGNAL_ID_MISSING")
    path = _trigger_path(state_root, signal_id)
    existing = _json(path, None)
    if isinstance(existing, Mapping):
        if existing.get("owner_signal_id") != trigger.get("owner_signal_id"):
            raise RuntimeError("TRIGGER_OWNER_MUTATION_FORBIDDEN")
        if existing.get("plan_hash") != trigger.get("plan_hash"):
            raise RuntimeError("TRIGGER_PLAN_HASH_MUTATION_FORBIDDEN")
        return
    _atomic_json(path, dict(trigger))



def _economic_close_at(signal: Mapping[str, Any]) -> datetime | None:
    event = economic_close_event(signal)
    if event is None:
        return None
    return parse_timestamp(event.get("position_closed_at"))


def _reconcile_historical_economic_close_state(
    state_root: Path,
    signals: list[dict[str, Any]],
    *,
    now: datetime,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Repair derived PAPER position state without rewriting observation history."""
    reconciled: list[dict[str, Any]] = []
    replacements: dict[str, dict[str, Any]] = {}
    for row in signals:
        event = economic_close_event(row)
        if event is None:
            continue
        expected_state = str(event["position_state"])
        expected_closed_at = str(event["position_closed_at"])
        current_state = str(row.get("position_state") or "")
        current_closed_at = str(row.get("position_closed_at") or "")
        # Legacy rows emitted before position_state existed remain untouched.
        # This emergency repair only corrects producer rows whose derived
        # economic state was already persisted and later overwritten.
        if not current_state:
            continue
        if (
            current_state == expected_state
            and current_closed_at == expected_closed_at
        ):
            continue

        mutable = dict(row)
        mutable["position_state"] = expected_state
        mutable["position_closed_at"] = expected_closed_at
        mutable["schema_version"] = SCHEMA_VERSION
        mutable["economic_close_reconciled_at"] = _utc_iso(now)
        mutable["economic_close_reconciliation_reason"] = (
            "FIRST_CAUSAL_ECONOMIC_CLOSE_EVENT_V1"
        )
        mutable["paper_position_accounting"] = paper_position_accounting(mutable)
        _save_signal(state_root, mutable)
        event_row = {
            "event": "PAPER_ECONOMIC_CLOSE_STATE_RECONCILED",
            "at": _utc_iso(now),
            "signal_id": mutable.get("signal_id"),
            "symbol": mutable.get("symbol"),
            "old_position_state": current_state or None,
            "new_position_state": expected_state,
            "old_position_closed_at": current_closed_at or None,
            "new_position_closed_at": expected_closed_at,
            "economic_close_reason": event.get("reason"),
            "observation_state": mutable.get("state"),
            "canonical_plan_mutation": False,
            "ready_mutation": False,
            "live_order_change": False,
        }
        _append_jsonl(
            state_root / "events" / "position_management.jsonl",
            event_row,
        )
        reconciled.append(event_row)
        replacements[str(mutable.get("signal_id") or "")] = mutable

    updated = [
        replacements.get(str(row.get("signal_id") or ""), row)
        for row in signals
    ]
    return updated, reconciled


def _position_has_capital(signal: Mapping[str, Any]) -> bool:
    return bool(signal.get("fill_at")) and position_is_active(signal)


def _reconcile_historical_duplicate_owners(
    state_root: Path,
    signals: list[dict[str, Any]],
    *,
    now: datetime,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Close still-open PAPER records that violated symbol ownership at admission."""
    ordered = sorted(
        signals,
        key=lambda row: (
            str(row.get("admitted_at") or row.get("decision_at") or ""),
            str(row.get("signal_id") or ""),
        ),
    )
    intervals: dict[str, list[dict[str, Any]]] = {}
    reconciled: list[dict[str, Any]] = []
    replacements: dict[str, dict[str, Any]] = {}

    for row in ordered:
        symbol = str(row.get("symbol") or "").upper()
        admitted_at = parse_timestamp(row.get("admitted_at") or row.get("decision_at"))
        fill_at = parse_timestamp(row.get("fill_at"))
        if not symbol or admitted_at is None:
            continue

        owners = []
        for prior in intervals.get(symbol, []):
            prior_fill = prior["fill_at"]
            prior_close = prior["close_at"]
            if prior_fill <= admitted_at and (
                prior_close is None or admitted_at < prior_close
            ):
                owners.append(prior)

        if owners and _position_has_capital(row):
            mutable = dict(row)
            owner_ids = [str(item["signal_id"]) for item in owners]
            closed_at = _utc_iso(now)
            mutable["duplicate_owner_reconciliation_at"] = closed_at
            mutable["duplicate_owner_reconciliation_reason"] = (
                "HISTORICAL_ADMISSION_WHILE_SYMBOL_OWNER_ACTIVE"
            )
            mutable["duplicate_owner_signal_ids"] = owner_ids
            mutable["position_closed_at"] = closed_at
            mutable["position_state"] = "CLOSED_DUPLICATE_OWNER_RECONCILIATION"
            mutable["paper_position_accounting"] = paper_position_accounting(mutable)
            _save_signal(state_root, mutable)
            event = {
                "event": "PAPER_DUPLICATE_OWNER_RECONCILED",
                "at": closed_at,
                "signal_id": mutable.get("signal_id"),
                "symbol": symbol,
                "owner_signal_ids": owner_ids,
                "admitted_at": mutable.get("admitted_at"),
                "fill_at": mutable.get("fill_at"),
                "position_state": mutable["position_state"],
                "decision_authority": "PAPER_EXECUTION",
                "canonical_plan_mutation": False,
                "live_order_change": False,
            }
            _append_jsonl(state_root / "events" / "position_management.jsonl", event)
            reconciled.append(event)
            replacements[str(mutable.get("signal_id") or "")] = mutable
            row = mutable

        if fill_at is not None:
            intervals.setdefault(symbol, []).append(
                {
                    "signal_id": str(row.get("signal_id") or ""),
                    "fill_at": fill_at,
                    "close_at": _economic_close_at(row),
                }
            )

    updated = [
        replacements.get(str(row.get("signal_id") or ""), row)
        for row in signals
    ]
    return updated, reconciled


def _migrate_open_position_management_policy(
    state_root: Path,
    signals: list[dict[str, Any]],
    *,
    now: datetime,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Apply V2 PAPER management metadata to currently open exposure only."""
    migrated: list[dict[str, Any]] = []
    replacements: dict[str, dict[str, Any]] = {}
    for row in signals:
        if position_state(row) != "OPEN":
            continue
        if int(row.get("highest_tp_hit") or 0) > 0 or row.get("invalid_at"):
            continue
        current_policy = (
            row.get("paper_position_management_policy")
            if isinstance(row.get("paper_position_management_policy"), Mapping)
            else {}
        )
        old_policy_id = str(current_policy.get("policy_id") or "") or None
        if old_policy_id == PAPER_POSITION_MANAGEMENT_POLICY_ID:
            continue
        mutable = dict(row)
        mutable["paper_position_management_policy"] = deepcopy(
            PAPER_POSITION_MANAGEMENT_POLICY
        )
        mutable.setdefault("pre_tp1_failure_exit_giveback_pct", None)
        mutable.setdefault("pre_tp1_failure_exit_mode", None)
        mutable.setdefault("duplicate_owner_reconciliation_at", None)
        mutable.setdefault("duplicate_owner_reconciliation_reason", None)
        mutable.setdefault("duplicate_owner_signal_ids", [])
        _save_signal(state_root, mutable)
        event = {
            "event": "PAPER_POSITION_POLICY_MIGRATED",
            "at": _utc_iso(now),
            "signal_id": mutable.get("signal_id"),
            "symbol": mutable.get("symbol"),
            "old_policy_id": old_policy_id,
            "new_policy_id": PAPER_POSITION_MANAGEMENT_POLICY_ID,
            "scope": "ECONOMIC_OPEN_PRE_TP1_ONLY",
            "canonical_plan_mutation": False,
            "live_order_change": False,
        }
        _append_jsonl(state_root / "events" / "position_management.jsonl", event)
        migrated.append(event)
        replacements[str(mutable.get("signal_id") or "")] = mutable

    updated = [
        replacements.get(str(row.get("signal_id") or ""), row)
        for row in signals
    ]
    return updated, migrated


def _duplicate_open_symbols(signals: list[dict[str, Any]]) -> dict[str, list[str]]:
    by_symbol: dict[str, list[str]] = {}
    for row in signals:
        if not _position_has_capital(row):
            continue
        symbol = str(row.get("symbol") or "").upper()
        if not symbol:
            continue
        by_symbol.setdefault(symbol, []).append(str(row.get("signal_id") or ""))
    return {
        symbol: ids
        for symbol, ids in by_symbol.items()
        if len(ids) > 1
    }


def _active_position_owner(signals: list[dict[str, Any]], symbol: str) -> dict[str, Any] | None:
    candidates = [
        row for row in signals
        if str(row.get("symbol") or "").upper() == str(symbol or "").upper()
        and position_is_active(row)
    ]
    if not candidates:
        return None
    candidates.sort(key=lambda row: (
        str(row.get("admitted_at") or row.get("decision_at") or ""),
        str(row.get("signal_id") or ""),
    ))
    return candidates[0]


def _build_trigger_only(
    ready_row: Mapping[str, Any],
    owner: Mapping[str, Any],
    *,
    triggered_at: datetime,
) -> dict[str, Any]:
    plan = ready_row.get("plan") if isinstance(ready_row.get("plan"), Mapping) else {}
    entry_plan = plan.get("entry_plan") if isinstance(plan.get("entry_plan"), Mapping) else {}
    owner_entry = owner.get("entry_reference")
    trigger_entry = entry_plan.get("entry_reference")
    delta_pct = None
    try:
        if float(owner_entry) > 0:
            delta_pct = (float(trigger_entry) / float(owner_entry) - 1.0) * 100.0
    except (TypeError, ValueError, ZeroDivisionError):
        delta_pct = None
    trigger_multiplier = 2 + int(owner.get("trigger_count") or 0)
    owner_admitted_at = parse_timestamp(owner.get("admitted_at") or owner.get("decision_at"))
    owner_fill_at = parse_timestamp(owner.get("fill_at"))
    trigger_at = triggered_at.astimezone(UTC)
    minutes_since_owner_admission = None
    minutes_since_owner_fill = None
    if owner_admitted_at is not None and trigger_at >= owner_admitted_at:
        minutes_since_owner_admission = round(
            (trigger_at - owner_admitted_at).total_seconds() / 60.0, 6
        )
    if owner_fill_at is not None and trigger_at >= owner_fill_at:
        minutes_since_owner_fill = round(
            (trigger_at - owner_fill_at).total_seconds() / 60.0, 6
        )
    return {
        "event": "SIGNAL_DEV_TRIGGER_ONLY",
        "schema_version": SCHEMA_VERSION,
        "trigger_event_version": "1.1.0",
        "triggered_at": _utc_iso(triggered_at),
        "trigger_multiplier": trigger_multiplier,
        "trigger_label": f"x{trigger_multiplier}",
        "owner_trigger_count_before": int(owner.get("trigger_count") or 0),
        "symbol": str(ready_row.get("symbol") or "").upper(),
        "side": str(ready_row.get("side") or "").upper(),
        "trigger_signal_id": ready_row.get("signal_id"),
        "trigger_opportunity_id": ready_row.get("opportunity_id"),
        "trigger_generation_id": ready_row.get("generation_id"),
        "plan_hash": ready_row.get("plan_hash"),
        "trigger_entry_reference": trigger_entry,
        "owner_signal_id": owner.get("signal_id"),
        "owner_opportunity_id": owner.get("opportunity_id"),
        "owner_generation_id": owner.get("generation_id"),
        "owner_position_state": position_state(owner),
        "owner_entry_reference": owner_entry,
        "owner_admitted_at": owner.get("admitted_at"),
        "owner_fill_at": owner.get("fill_at"),
        "owner_lane": owner.get("lane"),
        "owner_strategy_id": owner.get("strategy_id"),
        "owner_profile_id": owner.get("profile_id"),
        "owner_current_price_at_trigger": owner.get("current_price"),
        "owner_current_move_pct_at_trigger": owner.get("current_move_pct"),
        "owner_mfe_pct_at_trigger": owner.get("mfe_pct"),
        "owner_mae_pct_at_trigger": owner.get("mae_pct"),
        "owner_highest_tp_hit_at_trigger": int(owner.get("highest_tp_hit") or 0),
        "minutes_since_owner_admission": minutes_since_owner_admission,
        "minutes_since_owner_fill": minutes_since_owner_fill,
        "trigger_lane": plan.get("lane"),
        "trigger_strategy_id": plan.get("strategy"),
        "trigger_profile_id": plan.get("profile"),
        "trigger_vs_owner_entry_pct": delta_pct,
        "action": "TRIGGER_ONLY_NO_NEW_POSITION",
        "additional_capital": 0,
        "execution_effect": "PAPER_TRIGGER_ONLY",
        "live_order_change": False,
    }


def _trigger_evaluation(
    state_root: Path,
    signals: list[dict[str, Any]],
    *,
    evaluated_at: datetime,
) -> dict[str, Any]:
    evaluation_root = state_root / "trigger_evaluation"
    activation_path = evaluation_root / "activation.json"
    all_triggers = _all_triggers(state_root)
    activation = _json(activation_path, None)
    if not isinstance(activation, Mapping):
        baseline_ids = sorted(
            str(row.get("trigger_signal_id") or "")
            for row in all_triggers
            if str(row.get("trigger_signal_id") or "")
        )
        activation = {
            "model": TRIGGER_EVALUATION_MODEL,
            "schema_version": TRIGGER_EVALUATION_SCHEMA_VERSION,
            "activated_at": _utc_iso(evaluated_at),
            "baseline_trigger_count": len(baseline_ids),
            "baseline_trigger_ids": baseline_ids,
            "retroactive_evaluation": False,
        }
        _atomic_json(activation_path, activation)
    baseline_ids = {
        str(value)
        for value in (activation.get("baseline_trigger_ids") or [])
        if str(value)
    }
    activated_at = parse_timestamp(activation.get("activated_at"))

    owners = {
        str(row.get("signal_id") or ""): row
        for row in signals
        if str(row.get("signal_id") or "")
    }
    rows = []
    by_multiplier: dict[str, dict[str, Any]] = {
        label: {
            "trigger_multiplier": multiplier,
            "sample_count": 0,
            "decisive_count": 0,
            "tp1_count": 0,
            "invalid_count": 0,
            "pre_tp1_failure_count": 0,
            "excluded_duplicate_owner_count": 0,
            "economic_decisive_count": 0,
            "economic_failure_count": 0,
            "wait_count": 0,
            "owner_missing_count": 0,
            "tp1_rate_decisive_pct": None,
            "economic_tp1_rate_pct": None,
            "mean_trigger_vs_owner_entry_pct": None,
            "mean_trigger_to_close_minutes_decisive": None,
            "mean_trigger_to_close_minutes_economic_decisive": None,
            "evidence_status": "EMPTY",
        }
        for label, multiplier in (("x2", 2), ("x3", 3), ("x4", 4))
    }
    trigger_delta_values: dict[str, list[float]] = {label: [] for label in by_multiplier}
    decisive_lag_values: dict[str, list[float]] = {label: [] for label in by_multiplier}
    economic_decisive_lag_values: dict[str, list[float]] = {
        label: [] for label in by_multiplier
    }
    for trigger in all_triggers:
        trigger_id = str(trigger.get("trigger_signal_id") or "")
        triggered_at = parse_timestamp(trigger.get("triggered_at"))
        if trigger_id in baseline_ids:
            continue
        if activated_at is not None and (triggered_at is None or triggered_at <= activated_at):
            continue
        owner_id = str(trigger.get("owner_signal_id") or "")
        owner = owners.get(owner_id)
        multiplier = int(trigger.get("trigger_multiplier") or 0)
        label = str(trigger.get("trigger_label") or (f"x{multiplier}" if multiplier else "UNKNOWN"))
        owner_state = position_state(owner) if isinstance(owner, Mapping) else "OWNER_MISSING"
        if owner_state == "CLOSED_TP1":
            outcome = "TP1"
        elif owner_state == "CLOSED_INVALID":
            outcome = "INVALID"
        elif owner_state == "CLOSED_PRE_TP1_FAILURE":
            outcome = "PRE_TP1_FAILURE"
        elif owner_state == "CLOSED_DUPLICATE_OWNER_RECONCILIATION":
            outcome = "EXCLUDED_DUPLICATE_OWNER"
        elif owner_state == "OWNER_MISSING":
            outcome = "OWNER_MISSING"
        else:
            outcome = "WAIT"

        lag_min = None
        triggered = triggered_at
        closed = parse_timestamp(owner.get("position_closed_at")) if isinstance(owner, Mapping) else None
        if triggered is not None and closed is not None and closed >= triggered:
            lag_min = round((closed - triggered).total_seconds() / 60.0, 6)

        row = {
            "trigger_signal_id": trigger.get("trigger_signal_id"),
            "owner_signal_id": owner_id or None,
            "symbol": trigger.get("symbol"),
            "triggered_at": trigger.get("triggered_at"),
            "trigger_multiplier": multiplier or None,
            "trigger_label": label,
            "owner_position_state": owner_state,
            "outcome": outcome,
            "trigger_to_close_minutes": lag_min,
            "trigger_entry_reference": trigger.get("trigger_entry_reference"),
            "owner_entry_reference": trigger.get("owner_entry_reference"),
            "trigger_vs_owner_entry_pct": trigger.get("trigger_vs_owner_entry_pct"),
            "minutes_since_owner_admission": trigger.get("minutes_since_owner_admission"),
            "minutes_since_owner_fill": trigger.get("minutes_since_owner_fill"),
            "owner_lane": trigger.get("owner_lane"),
            "owner_strategy_id": trigger.get("owner_strategy_id"),
            "owner_profile_id": trigger.get("owner_profile_id"),
            "trigger_lane": trigger.get("trigger_lane"),
            "trigger_strategy_id": trigger.get("trigger_strategy_id"),
            "trigger_profile_id": trigger.get("trigger_profile_id"),
            "owner_current_move_pct_at_trigger": trigger.get("owner_current_move_pct_at_trigger"),
            "owner_mfe_pct_at_trigger": trigger.get("owner_mfe_pct_at_trigger"),
            "owner_mae_pct_at_trigger": trigger.get("owner_mae_pct_at_trigger"),
            "owner_highest_tp_hit_at_trigger": trigger.get("owner_highest_tp_hit_at_trigger"),
            "telegram_action": (
                trigger.get("telegram", {}).get("action")
                if isinstance(trigger.get("telegram"), Mapping)
                else None
            ),
            "post_activation_natural": True,
        }
        rows.append(row)

        bucket = by_multiplier.setdefault(label, {
            "trigger_multiplier": multiplier or None,
            "sample_count": 0,
            "decisive_count": 0,
            "tp1_count": 0,
            "invalid_count": 0,
            "pre_tp1_failure_count": 0,
            "excluded_duplicate_owner_count": 0,
            "economic_decisive_count": 0,
            "economic_failure_count": 0,
            "wait_count": 0,
            "owner_missing_count": 0,
            "tp1_rate_decisive_pct": None,
            "economic_tp1_rate_pct": None,
            "mean_trigger_vs_owner_entry_pct": None,
            "mean_trigger_to_close_minutes_decisive": None,
            "mean_trigger_to_close_minutes_economic_decisive": None,
            "evidence_status": "EMPTY",
        })
        trigger_delta_values.setdefault(label, [])
        decisive_lag_values.setdefault(label, [])
        economic_decisive_lag_values.setdefault(label, [])
        bucket["sample_count"] += 1
        try:
            trigger_delta_values[label].append(float(trigger.get("trigger_vs_owner_entry_pct")))
        except (TypeError, ValueError):
            pass
        if outcome == "TP1":
            bucket["tp1_count"] += 1
            bucket["decisive_count"] += 1
            bucket["economic_decisive_count"] += 1
        elif outcome == "INVALID":
            bucket["invalid_count"] += 1
            bucket["decisive_count"] += 1
            bucket["economic_decisive_count"] += 1
            bucket["economic_failure_count"] += 1
        elif outcome == "PRE_TP1_FAILURE":
            bucket["pre_tp1_failure_count"] += 1
            bucket["economic_decisive_count"] += 1
            bucket["economic_failure_count"] += 1
        elif outcome == "EXCLUDED_DUPLICATE_OWNER":
            bucket["excluded_duplicate_owner_count"] += 1
        elif outcome == "OWNER_MISSING":
            bucket["owner_missing_count"] += 1
        else:
            bucket["wait_count"] += 1
        if outcome in {"TP1", "INVALID"} and lag_min is not None:
            decisive_lag_values[label].append(float(lag_min))
        if outcome in {"TP1", "INVALID", "PRE_TP1_FAILURE"} and lag_min is not None:
            economic_decisive_lag_values[label].append(float(lag_min))

    for label, bucket in by_multiplier.items():
        decisive = int(bucket["decisive_count"])
        economic_decisive = int(bucket["economic_decisive_count"])
        sample = int(bucket["sample_count"])
        if decisive > 0:
            bucket["tp1_rate_decisive_pct"] = round(
                int(bucket["tp1_count"]) / decisive * 100.0, 6
            )
        if economic_decisive > 0:
            bucket["economic_tp1_rate_pct"] = round(
                int(bucket["tp1_count"]) / economic_decisive * 100.0, 6
            )
            bucket["evidence_status"] = "OBSERVATIONAL"
        elif sample > 0:
            bucket["evidence_status"] = "WAIT_OUTCOME"
        deltas = trigger_delta_values.get(label) or []
        if deltas:
            bucket["mean_trigger_vs_owner_entry_pct"] = round(sum(deltas) / len(deltas), 6)
        lags = decisive_lag_values.get(label) or []
        if lags:
            bucket["mean_trigger_to_close_minutes_decisive"] = round(sum(lags) / len(lags), 6)
        economic_lags = economic_decisive_lag_values.get(label) or []
        if economic_lags:
            bucket["mean_trigger_to_close_minutes_economic_decisive"] = round(
                sum(economic_lags) / len(economic_lags), 6
            )

    outcome_registry_path = evaluation_root / "outcome_registry.json"
    prior_registry = _json(outcome_registry_path, {})
    prior_registry = dict(prior_registry) if isinstance(prior_registry, Mapping) else {}
    next_registry = dict(prior_registry)
    outcome_events = []
    for row in rows:
        trigger_id = str(row.get("trigger_signal_id") or "")
        if not trigger_id:
            continue
        old_outcome = (
            prior_registry.get(trigger_id, {}).get("outcome")
            if isinstance(prior_registry.get(trigger_id), Mapping)
            else None
        )
        new_outcome = row.get("outcome")
        if old_outcome != new_outcome:
            event = {
                "event": "TRIGGER_EVALUATION_OUTCOME_CHANGED",
                "at": _utc_iso(evaluated_at),
                "trigger_signal_id": trigger_id,
                "owner_signal_id": row.get("owner_signal_id"),
                "symbol": row.get("symbol"),
                "trigger_label": row.get("trigger_label"),
                "trigger_multiplier": row.get("trigger_multiplier"),
                "old_outcome": old_outcome,
                "new_outcome": new_outcome,
                "trigger_to_close_minutes": row.get("trigger_to_close_minutes"),
                "decision_authority": "NONE",
                "execution_effect": "NONE",
            }
            outcome_events.append(event)
            _append_jsonl(evaluation_root / "events.jsonl", event)
        next_registry[trigger_id] = {
            "outcome": new_outcome,
            "updated_at": _utc_iso(evaluated_at),
        }
    _atomic_json(outcome_registry_path, next_registry)

    result = {
        "model": TRIGGER_EVALUATION_MODEL,
        "schema_version": TRIGGER_EVALUATION_SCHEMA_VERSION,
        "evaluated_at": _utc_iso(evaluated_at),
        "activation_watermark": activation.get("activated_at"),
        "baseline_trigger_count": int(activation.get("baseline_trigger_count") or 0),
        "cohort": "FORWARD_TRIGGER_ONLY_EVENTS_POST_ACTIVATION",
        "trigger_semantics": "INITIAL_READY_IS_X1_EACH_TRIGGER_ONLY_READY_INCREMENTS_MULTIPLIER",
        "sample_count": len(rows),
        "decisive_count": sum(1 for row in rows if row["outcome"] in {"TP1", "INVALID"}),
        "legacy_decisive_semantics": "TP1_OR_INVALID_ONLY_COMPATIBILITY",
        "tp1_count": sum(1 for row in rows if row["outcome"] == "TP1"),
        "invalid_count": sum(1 for row in rows if row["outcome"] == "INVALID"),
        "pre_tp1_failure_count": sum(
            1 for row in rows if row["outcome"] == "PRE_TP1_FAILURE"
        ),
        "excluded_duplicate_owner_count": sum(
            1 for row in rows if row["outcome"] == "EXCLUDED_DUPLICATE_OWNER"
        ),
        "economic_decisive_count": sum(
            1
            for row in rows
            if row["outcome"] in {"TP1", "INVALID", "PRE_TP1_FAILURE"}
        ),
        "economic_failure_count": sum(
            1 for row in rows if row["outcome"] in {"INVALID", "PRE_TP1_FAILURE"}
        ),
        "economic_tp1_rate_pct": (
            round(
                sum(1 for row in rows if row["outcome"] == "TP1")
                / sum(
                    1
                    for row in rows
                    if row["outcome"] in {"TP1", "INVALID", "PRE_TP1_FAILURE"}
                )
                * 100.0,
                6,
            )
            if any(
                row["outcome"] in {"TP1", "INVALID", "PRE_TP1_FAILURE"}
                for row in rows
            )
            else None
        ),
        "wait_count": sum(1 for row in rows if row["outcome"] == "WAIT"),
        "by_multiplier": dict(sorted(by_multiplier.items())),
        "outcome_transition_count": len(outcome_events),
        "rows": rows,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "automatic_promotion": False,
        "be_mutation": False,
        "live_order_change": False,
    }
    _atomic_json(evaluation_root / "latest.json", result)
    return result


def _bar_timestamp(row: Mapping[str, Any]) -> datetime | None:
    return parse_timestamp(
        row.get("open_time")
        or row.get("timestamp")
        or row.get("time")
        or row.get("close_time")
    )


def _settlement_anchor(signal: Mapping[str, Any]) -> datetime | None:
    if signal.get("fill_at"):
        return parse_timestamp(
            signal.get("observed_at")
            or signal.get("fill_at")
            or signal.get("decision_at")
        )
    return parse_timestamp(
        signal.get("execution_eligible_at")
        or signal.get("admitted_at")
        or signal.get("observed_at")
        or signal.get("decision_at")
    )


def _runner_structure_evidence(
    *,
    client: BinancePublicClient,
    signal: Mapping[str, Any],
    now: datetime,
) -> dict[str, Any] | None:
    timeframe = str(signal.get("runner_structure_timeframe") or "")
    if timeframe not in {"5m", "1h", "4h"}:
        return None

    import pandas as pd

    limits = {"5m": 160, "1h": 160, "4h": 220}
    frame = client.get_klines(
        str(signal["symbol"]),
        timeframe,
        limits[timeframe],
        as_of=pd.Timestamp(now),
    )
    if frame is None or frame.empty:
        return None

    latest = frame.iloc[-1]
    latest_close = float(latest["close"])
    close_time = latest.get("close_time")
    if close_time is None:
        return None

    zones = snr.build_zones_for_frame(
        frame,
        timeframe=timeframe,
        include_pivots=True,
        include_donchian=False,
    )
    merged = snr.recompute_support_resistance(
        {timeframe: zones},
        entry_reference=latest_close,
    )
    support = (
        merged.get("nearest_support")
        if isinstance(merged.get("nearest_support"), Mapping)
        else {}
    )
    evidence: dict[str, Any] = {
        "timeframe": timeframe,
        "closed_bar_at": pd.Timestamp(close_time).isoformat(),
        "close": latest_close,
        "structural_invalid_long": merged.get("structural_invalid"),
        "support_available_at": support.get("available_at"),
        "support_origin_at": support.get("origin_at"),
        "support_method": support.get("method"),
        "source": "EXISTING_SNR_CONFIRMED_STRUCTURE",
    }

    guard_tf = str(signal.get("runner_higher_timeframe_guard") or "")
    if guard_tf == "1d":
        guard = client.get_klines(
            str(signal["symbol"]),
            "1d",
            40,
            as_of=pd.Timestamp(now),
        )
        if guard is not None and not guard.empty:
            row = guard.iloc[-1]
            guard_close_time = row.get("close_time")
            if guard_close_time is not None:
                evidence["higher_timeframe_guard"] = {
                    "timeframe": "1d",
                    "closed_bar_at": pd.Timestamp(guard_close_time).isoformat(),
                    "close": float(row["close"]),
                }
    return evidence


def _settle_one(
    state_root: Path,
    signal: Mapping[str, Any],
    *,
    now: datetime,
    client: BinancePublicClient,
    telegram_mode: str,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    if (
        str(signal.get("state") or "") in TERMINAL_STATES
        and not position_is_active(signal)
    ):
        return dict(signal), None
    anchor = _settlement_anchor(signal)
    if anchor is None:
        raise ValueError("PAPER_SIGNAL_ANCHOR_INVALID")
    gap = max(2, int((now - anchor).total_seconds() // 60) + 3)
    if gap > MAX_1M_CATCHUP_BARS:
        raise RuntimeError("LIFECYCLE_GAP_EXCEEDS_SAFE_CATCHUP")

    import pandas as pd

    frame = client.get_klines(
        str(signal["symbol"]),
        "1m",
        gap,
        as_of=pd.Timestamp(now),
    )
    current = dict(signal)
    before_signature = lifecycle_signature(current)
    for row in frame.to_dict(orient="records"):
        stamp = _bar_timestamp(row)
        if stamp is None or stamp <= anchor:
            continue
        current = apply_bar(current, row)

    if position_state(current) == "RUNNER_ACTIVE_20":
        evidence = _runner_structure_evidence(
            client=client,
            signal=current,
            now=now,
        )
        if evidence is not None:
            current = apply_runner_structure(current, evidence)
            current["paper_position_accounting"] = paper_position_accounting(current)
    _save_signal(state_root, current)

    telegram = None
    if (
        lifecycle_signature(current) != before_signature
        or _telegram_presentation_needs_refresh(state_root, current)
    ):
        telegram = _telegram_delivery(
            state_root, current, telegram_mode=telegram_mode
        )
        _append_jsonl(
            state_root / "events" / "lifecycle.jsonl",
            {
                "event": "SIGNAL_DEV_LIFECYCLE",
                "at": _utc_iso(now),
                "signal_id": current.get("signal_id"),
                "symbol": current.get("symbol"),
                "state": current.get("state"),
                "highest_tp_hit": current.get("highest_tp_hit"),
                "invalid_at": current.get("invalid_at"),
                "position_state": position_state(current),
                "position_closed_at": current.get("position_closed_at"),
                "pre_tp1_failure_exit_at": current.get("pre_tp1_failure_exit_at"),
                "pre_tp1_failure_exit_reason": current.get("pre_tp1_failure_exit_reason"),
                "pre_tp1_failure_exit_checkpoint_minutes": current.get(
                    "pre_tp1_failure_exit_checkpoint_minutes"
                ),
                "pre_tp1_failure_exit_mfe_pct": current.get(
                    "pre_tp1_failure_exit_mfe_pct"
                ),
                "pre_tp1_failure_exit_current_move_pct": current.get(
                    "pre_tp1_failure_exit_current_move_pct"
                ),
                "pre_tp1_failure_exit_giveback_pct": current.get(
                    "pre_tp1_failure_exit_giveback_pct"
                ),
                "pre_tp1_failure_exit_mode": current.get(
                    "pre_tp1_failure_exit_mode"
                ),
                "duplicate_owner_reconciliation_at": current.get(
                    "duplicate_owner_reconciliation_at"
                ),
                "duplicate_owner_reconciliation_reason": current.get(
                    "duplicate_owner_reconciliation_reason"
                ),
                "pre_tp1_failure_exit_trigger_count": current.get(
                    "pre_tp1_failure_exit_trigger_count"
                ),
                "plan_hash": current.get("plan_hash"),
                "telegram": telegram,
            },
        )
    return current, telegram


def run_cycle(
    *,
    ready_feed_path: Path,
    state_root: Path,
    now: datetime,
    telegram_mode: str,
    activate_only: bool,
) -> dict[str, Any]:
    state_root.mkdir(parents=True, exist_ok=True)
    activation_path = state_root / "activation.json"
    feed = _json(ready_feed_path, {})
    if not isinstance(feed, Mapping):
        raise RuntimeError("CANONICAL_READY_FEED_MISSING")

    ok, failures = validate_ready_feed(feed)
    if not ok:
        raise RuntimeError("CANONICAL_READY_FEED_INVALID:" + ",".join(failures))

    if not activation_path.exists():
        activation = baseline_activation(feed, activated_at=now)
        _atomic_json(activation_path, activation)
        _append_jsonl(
            state_root / "events" / "admission.jsonl",
            {
                "event": "SIGNAL_DEV_ACTIVATED",
                "at": _utc_iso(now),
                "baseline_signal_count": activation["baseline_signal_count"],
                "retroactive_admission": False,
            },
        )
        result = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "status": "ACTIVATED_BASELINE_ONLY",
            "evaluated_at": _utc_iso(now),
            "activation_watermark": activation["activated_at"],
            "baseline_signal_count": activation["baseline_signal_count"],
            "admitted_count": 0,
            "active_signal_count": 0,
            "terminal_signal_count": 0,
            "telegram_mode": telegram_mode,
            "retroactive_admission": False,
            "execution_effect": "PAPER_ONLY",
            "live_order_change": False,
        }
        _atomic_json(state_root / "latest_summary.json", result)
        return result

    activation = _json(activation_path, {})
    signals = _all_signals(state_root)
    telegram_cutover = None
    if telegram_mode == "live" and _S8_TRUSTED_ROOT:
        telegram_cutover = _ensure_telegram_cutover(
            state_root,
            activated_at=now,
            baseline_signal_count=len(signals),
        )
    signals, economic_close_reconciled = _reconcile_historical_economic_close_state(
        state_root,
        signals,
        now=now,
    )
    signals, duplicate_owner_reconciled = _reconcile_historical_duplicate_owners(
        state_root,
        signals,
        now=now,
    )
    signals, position_policy_migrated = _migrate_open_position_management_policy(
        state_root,
        signals,
        now=now,
    )
    duplicate_open_before_admission = _duplicate_open_symbols(signals)
    if duplicate_open_before_admission:
        raise RuntimeError(
            "DUPLICATE_OPEN_POSITION_INVARIANT:"
            + json.dumps(duplicate_open_before_admission, sort_keys=True)
        )
    triggers = _all_triggers(state_root)
    already = {str(row.get("signal_id") or "") for row in signals}
    already.update(str(row.get("trigger_signal_id") or "") for row in triggers)
    candidates = [] if activate_only else post_activation_rows(
        feed, activation, already_admitted=already
    )

    fast_strength_cfg = FastStrengthFirstConfig.from_env()
    sonar_entry_decisions = _json(SONAR_ENTRY_DECISION_FRESH_REGISTRY, {})
    sonar_decision_source = "FRESH_REGISTRY"
    if not isinstance(sonar_entry_decisions, Mapping) or not (sonar_entry_decisions.get("rows") or []):
        sonar_entry_decisions = _json(SONAR_ENTRY_DECISION_LATEST, {})
        sonar_decision_source = "LATEST_FALLBACK"
    sonar_entry_decisions = (
        dict(sonar_entry_decisions)
        if isinstance(sonar_entry_decisions, Mapping)
        else {}
    )
    fast_strength_ingress = _json(FAST_STRENGTH_INGRESS_LATEST, {})
    fast_strength_ingress = (
        dict(fast_strength_ingress)
        if isinstance(fast_strength_ingress, Mapping)
        else {}
    )
    fast_strength_ingress_at = parse_timestamp(
        fast_strength_ingress.get("evaluated_at")
    )
    fast_strength_ingress_age_seconds = (
        (now - fast_strength_ingress_at).total_seconds()
        if fast_strength_ingress_at is not None
        else None
    )
    fast_strength_ingress_fresh = bool(
        fast_strength_ingress_age_seconds is not None
        and -5.0 <= fast_strength_ingress_age_seconds
        <= float(fast_strength_cfg.decision_max_age_seconds)
    )
    fast_ready_pending_by_symbol: dict[str, dict[str, Any]] = {}
    pending_decision_reason_codes = {
        "SONAR_DECISION_MISSING",
        "SONAR_DECISION_EVALUATION_STALE",
        "FAST_STRENGTH_EPISODE_IDENTITY_MISSING",
        "FAST_STRENGTH_EPISODE_IDENTITY_MISMATCH",
    }
    admitted = []
    trigger_only = []
    rejected = []
    fast_strength_gate_events = []
    execution_geometry_gate_events = []
    current_signals = list(signals)
    client = BinancePublicClient()
    for row in candidates:
        valid, reasons = validate_ready_row(row)
        if not valid:
            rejected.append({
                "signal_id": row.get("signal_id"),
                "symbol": row.get("symbol"),
                "reasons": reasons,
            })
            continue
        fast_gate = evaluate_fast_admission(
            row,
            sonar_entry_decisions,
            fast_strength_payload=fast_strength_ingress,
            now=now,
            config=fast_strength_cfg,
        )
        if fast_gate.get("is_fast"):
            gate_event = {
                "event": "FAST_STRENGTH_FIRST_GATE",
                "at": _utc_iso(now),
                "signal_id": row.get("signal_id"),
                **fast_gate,
            }
            fast_strength_gate_events.append(gate_event)
            _append_jsonl(state_root / "events" / "fast_strength_first.jsonl", gate_event)
            if fast_gate.get("gate_admitted") is not True:
                gate_reasons = list(
                    fast_gate.get("reason_codes")
                    or ["FAST_STRENGTH_FIRST_SUPPRESSED"]
                )
                current_episode_id = str(
                    fast_gate.get("fast_strength_episode_id") or ""
                )
                if (
                    current_episode_id
                    and fast_strength_ingress_fresh
                    and pending_decision_reason_codes.intersection(gate_reasons)
                ):
                    symbol = str(row.get("symbol") or "").upper()
                    ready_decision_at = str(
                        row.get("decision_at")
                        or _map(row.get("plan")).get("decision_at")
                        or _utc_iso(now)
                    )
                    pending_row = {
                        "state": "FAST_READY_PENDING_DECISION",
                        "symbol": symbol,
                        "signal_id": row.get("signal_id"),
                        "opportunity_id": row.get("opportunity_id"),
                        "generation_id": (
                            row.get("generation_id")
                            or _map(row.get("plan")).get("generation_id")
                        ),
                        "ready_decision_at": ready_decision_at,
                        "fast_strength_episode_id": current_episode_id,
                        "reason_codes": sorted(
                            pending_decision_reason_codes.intersection(gate_reasons)
                        ),
                        "observed_at": _utc_iso(now),
                        "decision_authority": "NONE",
                        "execution_effect": "NONE",
                    }
                    prior_pending = fast_ready_pending_by_symbol.get(symbol)
                    if (
                        prior_pending is None
                        or ready_decision_at
                        >= str(prior_pending.get("ready_decision_at") or "")
                    ):
                        fast_ready_pending_by_symbol[symbol] = pending_row
                rejected.append({
                    "signal_id": row.get("signal_id"),
                    "symbol": row.get("symbol"),
                    "reasons": gate_reasons,
                    "fast_strength_first": fast_gate,
                })
                continue

        owner = _active_position_owner(current_signals, str(row.get("symbol") or ""))
        if owner is not None:
            trigger = _build_trigger_only(row, owner, triggered_at=now)
            owner_mutable = dict(owner)
            trigger_ids = list(owner_mutable.get("trigger_signal_ids") or [])
            if str(row.get("signal_id") or "") not in trigger_ids:
                trigger_ids.append(str(row.get("signal_id") or ""))
            owner_mutable["trigger_signal_ids"] = trigger_ids
            owner_mutable["trigger_count"] = len(trigger_ids)
            owner_mutable["last_trigger_at"] = _utc_iso(now)
            _save_signal(state_root, owner_mutable)
            current_signals = [
                owner_mutable if str(item.get("signal_id") or "") == str(owner_mutable.get("signal_id") or "") else item
                for item in current_signals
            ]
            try:
                trigger["telegram"] = _telegram_delivery(
                    state_root,
                    owner_mutable,
                    telegram_mode=telegram_mode,
                    force=True,
                )
            except Exception as exc:
                trigger["telegram"] = {
                    "action": "TRIGGER_TELEGRAM_EDIT_ERROR",
                    "error": f"{type(exc).__name__}:{exc}",
                }
            _save_trigger(state_root, trigger)
            trigger_only.append(trigger)
            _append_jsonl(state_root / "events" / "admission.jsonl", trigger)
            continue

        symbol = str(row.get("symbol") or "").upper()
        try:
            ticker = client.get_ticker(symbol)
            admission_price, execution_price_source = _execution_price_from_ticker(ticker)
            execution_geometry = _ready_row_execution_geometry(
                row,
                execution_price=admission_price,
            )
            execution_geometry["execution_price_source"] = execution_price_source
        except Exception as exc:
            execution_geometry = {
                "passed": False,
                "reasons": ["EXECUTION_GEOMETRY_MARKET_PRICE_UNAVAILABLE"],
                "execution_price": None,
                "execution_price_source": None,
                "error": f"{type(exc).__name__}:{exc}",
                "authority": "PAPER_EXECUTION",
                "canonical_plan_mutation": False,
                "live_order_change": False,
            }

        geometry_event = {
            "event": "SIGNAL_DEV_EXECUTION_GEOMETRY_GATE",
            "at": _utc_iso(now),
            "signal_id": row.get("signal_id"),
            "symbol": symbol,
            **execution_geometry,
        }
        execution_geometry_gate_events.append(geometry_event)
        _append_jsonl(
            state_root / "events" / "execution_geometry_gate.jsonl",
            geometry_event,
        )
        if execution_geometry.get("passed") is not True:
            rejected.append({
                "signal_id": row.get("signal_id"),
                "symbol": symbol,
                "reasons": list(
                    execution_geometry.get("reasons")
                    or ["EXECUTION_GEOMETRY_REJECTED"]
                ),
                "execution_geometry_gate": execution_geometry,
            })
            continue

        signal = make_paper_signal(row, admitted_at=now)
        signal["execution_geometry_at_admission"] = deepcopy(execution_geometry)
        if fast_gate.get("is_fast"):
            signal["fast_strength_first"] = deepcopy(fast_gate)
            major_mover_fast = fast_gate.get("major_mover_fast")
            if isinstance(major_mover_fast, Mapping) and major_mover_fast.get("eligible"):
                signal["major_mover_fast"] = deepcopy(dict(major_mover_fast))
        _save_signal(state_root, signal)
        current_signals.append(signal)
        telegram = _telegram_delivery(
            state_root, signal, telegram_mode=telegram_mode
        )
        admitted.append({
            "signal_id": signal["signal_id"],
            "symbol": signal["symbol"],
            "plan_hash": signal["plan_hash"],
            "telegram": telegram,
        })
        _append_jsonl(
            state_root / "events" / "admission.jsonl",
            {
                "event": "SIGNAL_DEV_ADMITTED",
                "at": _utc_iso(now),
                "signal_id": signal["signal_id"],
                "symbol": signal["symbol"],
                "opportunity_id": signal.get("opportunity_id"),
                "generation_id": signal.get("generation_id"),
                "plan_hash": signal["plan_hash"],
                "retroactive_admission": False,
                "telegram": telegram,
            },
        )

    fast_ready_pending_rows = sorted(
        fast_ready_pending_by_symbol.values(),
        key=lambda item: (
            str(item.get("ready_decision_at") or ""),
            str(item.get("symbol") or ""),
        ),
    )
    fast_ready_pending_payload = {
        "model": "SPOT_V4_FAST_READY_PENDING_DECISION_V1",
        "schema_version": "1.0.0",
        "evaluated_at": _utc_iso(now),
        "source_owner": "SPOT_V4_CANONICAL_SIGNAL_DEV_PAPER_V1",
        "state": "FAST_READY_PENDING_DECISION",
        "counts": {
            "pending_symbols": len(fast_ready_pending_rows),
        },
        "rows": fast_ready_pending_rows,
        "fast_strength_snapshot": {
            "evaluated_at": fast_strength_ingress.get("evaluated_at"),
            "age_seconds": fast_strength_ingress_age_seconds,
            "fresh": fast_strength_ingress_fresh,
            "max_age_seconds": fast_strength_cfg.decision_max_age_seconds,
        },
        "allocation_contract": {
            "pending_slots": 2,
            "strength_hot_slots": 3,
            "fairness_slots": 1,
            "max_symbols_per_cycle": 6,
            "unused_pending_capacity_returns_to_hot": True,
        },
        "quality_threshold_change": False,
        "ready_mutation": False,
        "paper_admission_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }
    _atomic_json(
        state_root / "fast_ready_pending_decision.json",
        fast_ready_pending_payload,
    )

    fast_admission_lifecycle = build_fast_admission_lifecycle(
        candidates,
        fast_strength_gate_events,
        fast_strength_ingress,
        evaluated_at=now,
        max_strength_age_seconds=fast_strength_cfg.decision_max_age_seconds,
    )
    _atomic_json(
        state_root / "fast_admission_lifecycle.json",
        fast_admission_lifecycle,
    )
    lifecycle_by_signal = {
        str(item.get("signal_id") or ""): item
        for item in (fast_admission_lifecycle.get("rows") or [])
        if item.get("signal_id")
    }
    for item in rejected:
        lifecycle_row = lifecycle_by_signal.get(str(item.get("signal_id") or ""))
        if lifecycle_row:
            item["fast_admission_lifecycle_state"] = lifecycle_row.get(
                "lifecycle_state"
            )
            item["fast_admission_active_coverage_denominator"] = lifecycle_row.get(
                "active_coverage_denominator"
            )
            item["fast_admission_evaluated"] = lifecycle_row.get(
                "admission_evaluated"
            )

    lifecycle_updates = 0
    lifecycle_errors = []
    current_signals = _all_signals(state_root)
    for signal in current_signals:
        try:
            before = lifecycle_signature(signal)
            current, _ = _settle_one(
                state_root,
                signal,
                now=now,
                client=client,
                telegram_mode=telegram_mode,
            )
            if lifecycle_signature(current) != before:
                lifecycle_updates += 1
        except Exception as exc:
            lifecycle_errors.append({
                "signal_id": signal.get("signal_id"),
                "error": f"{type(exc).__name__}:{exc}",
            })

    current_signals = _all_signals(state_root)
    duplicate_open_after_cycle = _duplicate_open_symbols(current_signals)
    if duplicate_open_after_cycle:
        raise RuntimeError(
            "DUPLICATE_OPEN_POSITION_INVARIANT:"
            + json.dumps(duplicate_open_after_cycle, sort_keys=True)
        )
    trigger_evaluation = _trigger_evaluation(
        state_root,
        current_signals,
        evaluated_at=now,
    )
    active = [
        row for row in current_signals
        if str(row.get("state") or "") not in TERMINAL_STATES
    ]
    active_positions = [row for row in current_signals if position_is_active(row)]
    closed_positions = [row for row in current_signals if not position_is_active(row)]
    pre_tp1_failure_closed = [
        row for row in current_signals
        if position_state(row) == "CLOSED_PRE_TP1_FAILURE"
    ]
    terminal = [
        row for row in current_signals
        if str(row.get("state") or "") in TERMINAL_STATES
    ]
    result = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": "PASS" if not rejected and not lifecycle_errors else "PASS_WITH_BLOCKED_ROWS",
        "evaluated_at": _utc_iso(now),
        "activation_watermark": activation.get("activated_at"),
        "baseline_signal_count": activation.get("baseline_signal_count"),
        "canonical_ready_feed_count": len(feed.get("signals") or []),
        "admitted_count": len(admitted),
        "admitted": admitted,
        "trigger_only_count": len(trigger_only),
        "trigger_only": trigger_only,
        "rejected_count": len(rejected),
        "rejected": rejected,
        "execution_geometry_gate": {
            "evaluated": len(execution_geometry_gate_events),
            "passed": sum(
                1 for event in execution_geometry_gate_events
                if event.get("passed") is True
            ),
            "rejected": sum(
                1 for event in execution_geometry_gate_events
                if event.get("passed") is not True
            ),
            "minimum_tp1_edge_pct": 0.0,
            "minimum_tp1_rr": 0.0,
            "minimum_net_tp1_return_pct": MIN_EXECUTION_NET_TP1_RETURN_PCT,
            "market_buy_fee_rate": MARKET_BUY_TAKER_FEE_RATE,
            "market_sell_fee_rate": MARKET_SELL_TAKER_FEE_RATE,
            "gross_edge_hard_gate": False,
            "effective_rr_hard_gate": False,
            "price_source": "BINANCE_SPOT_TICKER_ASK_PRICE_WITH_LAST_PRICE_FALLBACK",
            "fail_closed_on_market_price_unavailable": True,
            "canonical_plan_mutation": False,
            "live_order_change": False,
        },
        "fast_strength_first": {
            "mode": fast_strength_cfg.mode,
            "require_sonar_actionable": fast_strength_cfg.require_sonar_actionable,
            "decision_max_age_seconds": fast_strength_cfg.decision_max_age_seconds,
            "fail_closed_on_decision_missing": fast_strength_cfg.fail_closed_on_decision_missing,
            "decision_source": sonar_decision_source,
            "fresh_registry_path": str(SONAR_ENTRY_DECISION_FRESH_REGISTRY),
            "pending_decision_queue_path": str(
                state_root / "fast_ready_pending_decision.json"
            ),
            "pending_decision_count": len(fast_ready_pending_rows),
            "pending_decision_symbols": [
                row.get("symbol") for row in fast_ready_pending_rows
            ],
            "pending_decision_state": "FAST_READY_PENDING_DECISION",
            "fast_candidates_evaluated": len(fast_strength_gate_events),
            "gate_admitted": sum(
                1 for event in fast_strength_gate_events
                if event.get("gate_admitted") is True
            ),
            "gate_suppressed": sum(
                1 for event in fast_strength_gate_events
                if event.get("gate_admitted") is not True
            ),
            "shadow_would_admit": sum(
                1 for event in fast_strength_gate_events
                if event.get("shadow_would_admit") is True
            ),
            "legacy_would_admit": len(fast_strength_gate_events),
            "active_coverage": {
                "model": fast_admission_lifecycle.get("model"),
                "schema_version": fast_admission_lifecycle.get("schema_version"),
                "lifecycle_path": str(
                    state_root / "fast_admission_lifecycle.json"
                ),
                "counts": fast_admission_lifecycle.get("counts"),
                "active_decision_coverage_pct": fast_admission_lifecycle.get(
                    "active_decision_coverage_pct"
                ),
                "coverage_contract": fast_admission_lifecycle.get(
                    "coverage_contract"
                ),
            },
            "live_order_change": False,
        },
        "lifecycle_update_count": lifecycle_updates,
        "lifecycle_error_count": len(lifecycle_errors),
        "lifecycle_errors": lifecycle_errors,
        "active_signal_count": len(active),
        "observation_active_signal_count": len(active),
        "active_position_count": len(active_positions),
        "closed_position_count": len(closed_positions),
        "pre_tp1_failure_closed_count": len(pre_tp1_failure_closed),
        "stall_after_progress_closed_count": sum(
            1 for row in current_signals
            if str(row.get("pre_tp1_failure_exit_mode") or "") == "STALL_AFTER_PROGRESS"
        ),
        "economic_close_reconciled_count": len(economic_close_reconciled),
        "economic_close_reconciled": economic_close_reconciled,
        "duplicate_owner_reconciled_count": len(duplicate_owner_reconciled),
        "duplicate_owner_reconciled": duplicate_owner_reconciled,
        "position_policy_migrated_count": len(position_policy_migrated),
        "position_policy_migrated": position_policy_migrated,
        "duplicate_open_symbol_count": 0,
        "paper_position_management_policy_id": PAPER_POSITION_MANAGEMENT_POLICY_ID,
        "paper_position_management_scope": "OPEN_POSITION_MIGRATION_PLUS_NEW_SIGNAL",
        "one_symbol_one_active_position": True,
        "same_symbol_trigger_action": "TRIGGER_ONLY_NO_NEW_POSITION",
        "terminal_signal_count": len(terminal),
        "signal_count": len(current_signals),
        "trigger_count": len(_all_triggers(state_root)),
        "trigger_evaluation": {
            "model": trigger_evaluation["model"],
            "sample_count": trigger_evaluation["sample_count"],
            "decisive_count": trigger_evaluation["decisive_count"],
            "tp1_count": trigger_evaluation["tp1_count"],
            "invalid_count": trigger_evaluation["invalid_count"],
            "wait_count": trigger_evaluation["wait_count"],
            "by_multiplier": trigger_evaluation["by_multiplier"],
            "outcome_transition_count": trigger_evaluation["outcome_transition_count"],
            "activation_watermark": trigger_evaluation["activation_watermark"],
            "baseline_trigger_count": trigger_evaluation["baseline_trigger_count"],
        },
        "telegram_mode": telegram_mode,
        "telegram_cutover": (
            {
                "model": telegram_cutover.get("model"),
                "activated_at": telegram_cutover.get("activated_at"),
                "baseline_signal_count": telegram_cutover.get("baseline_signal_count"),
                "historical_backfill": telegram_cutover.get("historical_backfill"),
                "legacy_message_adoption": telegram_cutover.get("legacy_message_adoption"),
            }
            if isinstance(telegram_cutover, Mapping)
            else None
        ),
        "telegram_route_policy": "EXPLICIT_SIGNAL_DEV_TOPIC_FAIL_CLOSED_NO_GENERAL_FALLBACK",
        "retroactive_admission": False,
        "decision_owner": "SPOT_V4_CANONICAL_BS_PLAN_READY_V1",
        "execution_effect": "PAPER_ONLY",
        "be_mutation": False,
        "live_order_change": False,
    }
    try:
        forward_quality = build_forward_quality_snapshot(
            evaluated_at=now,
            fast_admission_lifecycle=fast_admission_lifecycle,
            pending_queue=fast_ready_pending_payload,
            qualification_payload=_json(SONAR_FAST_QUALIFICATION_LATEST, {}),
            signals=current_signals,
        )
        _atomic_json(
            state_root / "fast_admission_forward_quality.json",
            forward_quality,
        )
        forward_quality_event = {
            key: value
            for key, value in forward_quality.items()
            if key != "rows"
        }
        forward_quality_event["row_count"] = len(
            forward_quality.get("rows") or []
        )
        _append_jsonl(
            state_root / "events" / "fast_admission_forward_quality.jsonl",
            forward_quality_event,
        )
        result["fast_admission_forward_quality"] = {
            "status": "PASS",
            "model": forward_quality.get("model"),
            "schema_version": forward_quality.get("schema_version"),
            "cohort_cutoff": forward_quality.get("cohort_cutoff"),
            "active_coverage": forward_quality.get("active_coverage"),
            "scheduler": forward_quality.get("scheduler"),
            "actual_fill_capture": forward_quality.get("actual_fill_capture"),
            "forward_outcomes": forward_quality.get("forward_outcomes"),
            "latest_path": str(
                state_root / "fast_admission_forward_quality.json"
            ),
            "journal_path": str(
                state_root / "events" / "fast_admission_forward_quality.jsonl"
            ),
            "outcome_feedback_to_selection": False,
        }
    except Exception as exc:
        result["fast_admission_forward_quality"] = {
            "status": "FAIL_OPEN",
            "error_type": type(exc).__name__,
            "error": str(exc)[:240],
            "outcome_feedback_to_selection": False,
            "admission_authority_change": False,
            "live_order_change": False,
        }

    false_negative_snapshot: dict[str, Any] = {}
    try:
        false_negative_root = (
            state_root.parent / "spot_v4_fast_market_mover_false_negative_v1"
        )
        false_negative_state_path = false_negative_root / "state.json"
        false_negative_snapshot, false_negative_state, false_negative_events = (
            build_false_negative_snapshot(
                fast_admission_lifecycle,
                fast_strength_ingress,
                _json(FRESH_ROTATION_TOP10_LATEST, {}),
                prior_state=_json(false_negative_state_path, {}),
                evaluated_at=now,
            )
        )
        _atomic_json(false_negative_state_path, false_negative_state)
        _atomic_json(false_negative_root / "latest.json", false_negative_snapshot)
        for event in false_negative_events:
            _append_jsonl(false_negative_root / "events.jsonl", event)
        result["fast_market_mover_false_negative"] = {
            "status": "PASS",
            "model": false_negative_snapshot.get("model"),
            "schema_version": false_negative_snapshot.get("schema_version"),
            "summary": false_negative_snapshot.get("summary"),
            "latest_path": str(false_negative_root / "latest.json"),
            "historical_backfill": False,
            "outcome_feedback_to_selection": False,
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }
    except Exception as exc:
        result["fast_market_mover_false_negative"] = {
            "status": "FAIL_OPEN",
            "error_type": type(exc).__name__,
            "error": str(exc)[:240],
            "historical_backfill": False,
            "outcome_feedback_to_selection": False,
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "live_order_change": False,
        }

    consumed_shadow_snapshot: dict[str, Any] = {}
    try:
        consumed_shadow_root = (
            state_root.parent / "spot_v4_fast_consumed_plan_requalification_shadow_v1"
        )
        consumed_shadow_state_path = consumed_shadow_root / "state.json"
        consumed_shadow_snapshot, consumed_shadow_state, consumed_shadow_events = (
            build_consumed_plan_requalification_shadow(
                candidates,
                fast_admission_lifecycle,
                _json(SONAR_FAST_QUALIFICATION_LATEST, {}),
                sonar_entry_decisions,
                false_negative_snapshot,
                prior_state=_json(consumed_shadow_state_path, {}),
                evaluated_at=now,
            )
        )
        _atomic_json(consumed_shadow_state_path, consumed_shadow_state)
        _atomic_json(
            consumed_shadow_root / "latest.json",
            consumed_shadow_snapshot,
        )
        for event in consumed_shadow_events:
            _append_jsonl(consumed_shadow_root / "events.jsonl", event)
        result["fast_consumed_plan_requalification_shadow"] = {
            "status": "PASS",
            "model": consumed_shadow_snapshot.get("model"),
            "schema_version": consumed_shadow_snapshot.get("schema_version"),
            "summary": consumed_shadow_snapshot.get("summary"),
            "latest_path": str(consumed_shadow_root / "latest.json"),
            "historical_backfill": False,
            "outcome_feedback_to_selection": False,
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        }
    except Exception as exc:
        result["fast_consumed_plan_requalification_shadow"] = {
            "status": "FAIL_OPEN",
            "error_type": type(exc).__name__,
            "error": str(exc)[:240],
            "historical_backfill": False,
            "outcome_feedback_to_selection": False,
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        }

    try:
        if not consumed_shadow_snapshot:
            raise RuntimeError("CONSUMED_SHADOW_SNAPSHOT_UNAVAILABLE")
        consumed_comparison_root = (
            state_root.parent / "spot_v4_fast_consumed_plan_requalification_comparison_v1"
        )
        consumed_comparison = build_consumed_plan_comparison(
            consumed_shadow_snapshot,
            evaluated_at=now,
        )
        _atomic_json(
            consumed_comparison_root / "latest.json",
            consumed_comparison,
        )
        result["fast_consumed_plan_requalification_comparison"] = {
            "status": "PASS",
            "model": consumed_comparison.get("model"),
            "schema_version": consumed_comparison.get("schema_version"),
            "summary": consumed_comparison.get("summary"),
            "latest_path": str(consumed_comparison_root / "latest.json"),
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "automatic_promotion": False,
            "outcome_feedback_to_selection": False,
            "admission_change": False,
            "quality_threshold_change": False,
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
            "new_scheduler": False,
            "new_market_request": False,
        }
    except Exception as exc:
        result["fast_consumed_plan_requalification_comparison"] = {
            "status": "FAIL_OPEN",
            "error_type": type(exc).__name__,
            "error": str(exc)[:240],
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "automatic_promotion": False,
            "outcome_feedback_to_selection": False,
            "admission_change": False,
            "quality_threshold_change": False,
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
            "new_scheduler": False,
            "new_market_request": False,
        }

    _atomic_json(state_root / "latest_summary.json", result)
    _atomic_json(
        state_root / "latest_status.json",
        {
            **result,
            "active_signals": active,
            "active_positions": active_positions,
            "terminal_signals": terminal[-100:],
            "recent_triggers": _all_triggers(state_root)[-100:],
        },
    )
    return result


def _detached_worktree_head(path: Path) -> str | None:
    """Read a detached worktree HEAD without invoking git/safe.directory."""
    try:
        raw = (path / ".git").read_text(encoding="utf-8").strip()
        prefix = "gitdir: "
        if not raw.startswith(prefix):
            return None
        gitdir = Path(raw[len(prefix):].strip())
        if not gitdir.is_absolute():
            gitdir = (path / gitdir).resolve()
        head = (gitdir / "HEAD").read_text(encoding="utf-8").strip()
    except OSError:
        return None
    if len(head) == 40 and all(ch in "0123456789abcdef" for ch in head.lower()):
        return head.lower()
    return None


def _run_micro_sonar_sidecar() -> dict[str, Any]:
    """Run research-only Micro Sonar after a successful primary paper cycle."""
    # S8 candidate only: keep the existing Micro observer, but execute its
    # *release-local* source as a dedicated nonroot Unix principal. Never launch
    # the UID994-writable external worktree as root. Without opt-in, preserve
    # the legacy subprocess and its existing cadence verbatim.
    if _S8_TRUSTED_ROOT:
        import pwd

        script = APP_ROOT / "scripts" / "spot_v4_micro_sonar_observer_v1.py"
        if not script.is_file() or script.is_symlink():
            return {
                "status": "SKIP_S8_MICRO_TRUSTED_RUNNER_MISSING",
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "ready_mutation": False,
                "paper_mutation": False,
            }
        if os.geteuid() != 0:
            return {
                "status": "SKIP_S8_MICRO_PARENT_NOT_ROOT",
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "ready_mutation": False,
                "paper_mutation": False,
            }
        try:
            principal = pwd.getpwnam("spotv4micro")
        except KeyError:
            # A root-reviewed isolated account + state ACL must be explicitly
            # provisioned before any S8 opt-in; never fall back to UID994/root.
            return {
                "status": "SKIP_S8_MICRO_NONROOT_PRINCIPAL_UNAVAILABLE",
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "ready_mutation": False,
                "paper_mutation": False,
            }
        if principal.pw_uid <= 0 or principal.pw_gid <= 0:
            return {
                "status": "SKIP_S8_MICRO_PRINCIPAL_NOT_NONROOT",
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "ready_mutation": False,
                "paper_mutation": False,
            }
        try:
            micro_latest = _s8_protected_micro_latest()
        except _S8MicroPathError:
            return {
                "status": "SKIP_S8_MICRO_PROTECTED_STATE_UNTRUSTED",
                "decision_authority": "NONE", "execution_effect": "NONE",
                "ready_mutation": False, "paper_mutation": False,
            }
        # Use an explicit public-data-only child environment: never inherit
        # Telegram keys, API credentials, proxies, site hooks, or linker flags.
        micro_env = {
            "PATH": "/usr/bin:/bin",
            "HOME": "/nonexistent",
            "LANG": "C.UTF-8",
            "USER": "spotv4micro",
            "LOGNAME": "spotv4micro",
            "PYTHONPATH": str(APP_ROOT),
            "PYTHONNOUSERSITE": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        try:
            proc = subprocess.run(
                [sys.executable, str(script), "--state-root", str(micro_latest.parent)],
                cwd=str(APP_ROOT),
                env=micro_env,
                # Python's supported Popen credential drop occurs before exec.
                # Empty supplementary groups prevent inheriting root groups.
                user=principal.pw_uid,
                group=principal.pw_gid,
                extra_groups=[],
                check=False,
                capture_output=True,
                text=True,
                timeout=15,
            )
            return {
                "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
                "returncode": int(proc.returncode),
                "stdout_tail": (proc.stdout or "")[-1200:],
                "stderr_tail": (proc.stderr or "")[-1200:],
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "ready_mutation": False,
                "paper_mutation": False,
            }
        except Exception as exc:
            return {
                "status": "FAIL_OPEN",
                "error_type": type(exc).__name__,
                "decision_authority": "NONE",
                "execution_effect": "NONE",
                "ready_mutation": False,
                "paper_mutation": False,
            }
    if not MICRO_SONAR_RUNNER.is_file():
        return {
            "status": "SKIP_RUNNER_MISSING",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }
    try:
        head = _detached_worktree_head(MICRO_SONAR_RUNTIME)
        if head != MICRO_SONAR_EXPECTED_SHA:
            return {
                "status": "FAIL_OPEN_SHA_MISMATCH",
                "runtime_sha": head,
                "expected_sha": MICRO_SONAR_EXPECTED_SHA,
                "decision_authority": "NONE",
                "execution_effect": "NONE",
            }

        env = _spot_s8_child_env(
            MICRO_SONAR_RUNTIME if _S8_TRUSTED_ROOT else None
        )
        env["PYTHONPATH"] = str(MICRO_SONAR_RUNTIME)
        proc = subprocess.run(
            [sys.executable, str(MICRO_SONAR_RUNNER)],
            cwd=str(MICRO_SONAR_RUNTIME),
            env=env,
            check=False,
            capture_output=True,
            text=True,
            timeout=15,
        )
        return {
            "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
            "returncode": int(proc.returncode),
            "runtime_sha": head,
            "stdout_tail": (proc.stdout or "")[-1200:],
            "stderr_tail": (proc.stderr or "")[-1200:],
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "error_type": type(exc).__name__,
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }


def _run_fast_strength_ingress_minute_sidecar() -> dict[str, Any]:
    """Refresh observational FAST-strength ingress on the minute sidecar cadence.

    The primary PAPER cycle consumes the snapshot produced by the prior minute.
    This keeps the existing causal one-cycle boundary while preventing the
    5-minute Unified-BS cadence from violating the 120-second freshness contract.
    """
    runtime_root = MUTABLE_RUNTIME_ROOT
    script = APP_ROOT / "scripts" / "spot_v4_fast_strength_ingress_v1.py"
    state_root = runtime_root / "research" / "spot_v4_fast_strength_ingress_v1"
    if not script.is_file():
        return {
            "status": "SKIP_RUNNER_MISSING",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }
    command = [sys.executable, str(script), "--state-root", str(state_root)]
    if _S8_TRUSTED_ROOT:
        try:
            micro_latest = _s8_protected_micro_latest()
        except _S8MicroPathError:
            return {
                "status": "SKIP_S8_MICRO_PROTECTED_STATE_UNTRUSTED",
                "decision_authority": "NONE", "execution_effect": "NONE",
                "ready_mutation": False, "paper_mutation": False,
            }
        command.extend(["--micro-latest", str(micro_latest)])
    try:
        proc = subprocess.run(
            command,
            cwd=str(APP_ROOT),
            env=_spot_s8_child_env(),
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
        return {
            "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
            "returncode": int(proc.returncode),
            "stdout_tail": (proc.stdout or "")[-1600:],
            "stderr_tail": (proc.stderr or "")[-1200:],
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "ready_mutation": False,
            "paper_mutation": False,
            "live_order_change": False,
            "cadence_role": "REFRESH_FOR_NEXT_PAPER_CYCLE",
        }
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "error_type": type(exc).__name__,
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "ready_mutation": False,
            "paper_mutation": False,
            "live_order_change": False,
            "cadence_role": "REFRESH_FOR_NEXT_PAPER_CYCLE",
        }


def _run_major_mover_context_sidecar() -> dict[str, Any]:
    """Refresh bounded OI/funding/positioning context; fail-open and cached."""
    runtime_root = MUTABLE_RUNTIME_ROOT
    script = APP_ROOT / "scripts" / "spot_v4_major_mover_context_v1.py"
    if not script.is_file():
        return {
            "status": "SKIP_RUNNER_MISSING",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "non_blocking": True,
        }
    try:
        proc = subprocess.run(
            [
                sys.executable,
                str(script),
                "--runtime-root",
                str(runtime_root),
            ],
            cwd=str(APP_ROOT),
            env=_spot_s8_child_env(),
            check=False,
            capture_output=True,
            text=True,
            timeout=15,
        )
        return {
            "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
            "returncode": int(proc.returncode),
            "stdout_tail": (proc.stdout or "")[-1800:],
            "stderr_tail": (proc.stderr or "")[-1400:],
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "non_blocking": True,
        }
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "error_type": type(exc).__name__,
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "non_blocking": True,
        }


def _run_major_mover_precursor_sidecar() -> dict[str, Any]:
    """Classify non-blocking Pre-Hyper/Major-Mover precursor context."""
    runtime_root = MUTABLE_RUNTIME_ROOT
    script = APP_ROOT / "scripts" / "spot_v4_major_mover_precursor_v1.py"
    if not script.is_file():
        return {
            "status": "SKIP_RUNNER_MISSING",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "non_blocking": True,
        }
    try:
        proc = subprocess.run(
            [
                sys.executable,
                str(script),
                "--runtime-root",
                str(runtime_root),
            ],
            cwd=str(APP_ROOT),
            env=_spot_s8_child_env(),
            check=False,
            capture_output=True,
            text=True,
            timeout=5,
        )
        return {
            "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
            "returncode": int(proc.returncode),
            "stdout_tail": (proc.stdout or "")[-1600:],
            "stderr_tail": (proc.stderr or "")[-1600:],
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "non_blocking": True,
        }
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "error_type": type(exc).__name__,
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "non_blocking": True,
        }


def _run_sonar_fast_qualification_sidecar() -> dict[str, Any]:
    """Run bounded research-only fast qualification after fresh Micro Sonar."""
    runtime_root = MUTABLE_RUNTIME_ROOT
    script = APP_ROOT / "scripts" / "spot_v4_sonar_fast_qualification_v1.py"
    if not script.is_file():
        return {
            "status": "SKIP_RUNNER_MISSING",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }
    try:
        proc = subprocess.run(
            [
                sys.executable,
                str(script),
                "--runtime-root",
                str(runtime_root),
                "--max-symbols",
                "6",
            ],
            cwd=str(APP_ROOT),
            env=_spot_s8_child_env(),
            check=False,
            capture_output=True,
            text=True,
            timeout=25,
        )
        return {
            "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
            "returncode": int(proc.returncode),
            "stdout_tail": (proc.stdout or "")[-1800:],
            "stderr_tail": (proc.stderr or "")[-1800:],
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "error_type": type(exc).__name__,
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }


def _run_sonar_entry_decision_sidecar() -> dict[str, Any]:
    """Map fast qualification into a stable research-only entry decision episode."""
    script = APP_ROOT / "scripts" / "spot_v4_sonar_entry_decision_v1.py"
    if not script.is_file():
        return {
            "status": "SKIP_RUNNER_MISSING",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }
    try:
        proc = subprocess.run(
            [sys.executable, str(script)],
            cwd=str(APP_ROOT),
            env=_spot_s8_child_env(),
            check=False,
            capture_output=True,
            text=True,
            timeout=5,
        )
        return {
            "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
            "returncode": int(proc.returncode),
            "stdout_tail": (proc.stdout or "")[-1600:],
            "stderr_tail": (proc.stderr or "")[-1600:],
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "error_type": type(exc).__name__,
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }


def _run_sonar_generation_request_sidecar() -> dict[str, Any]:
    """Build request-only exact-lineage Sonar -> canonical Generation intent."""
    script = APP_ROOT / "scripts" / "spot_v4_sonar_generation_request_v1.py"
    if not script.is_file():
        return {
            "status": "SKIP_RUNNER_MISSING",
            "decision_authority": "REQUEST_ONLY",
            "execution_effect": "NONE",
            "creates_generation": False,
            "creates_ready": False,
            "creates_paper_signal": False,
            "live_order_change": False,
        }
    try:
        proc = subprocess.run(
            [sys.executable, str(script)],
            cwd=str(APP_ROOT),
            env=_spot_s8_child_env(),
            check=False,
            capture_output=True,
            text=True,
            timeout=5,
        )
        return {
            "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
            "returncode": int(proc.returncode),
            "stdout_tail": (proc.stdout or "")[-1600:],
            "stderr_tail": (proc.stderr or "")[-1600:],
            "decision_authority": "REQUEST_ONLY",
            "execution_effect": "NONE",
            "creates_generation": False,
            "creates_ready": False,
            "creates_paper_signal": False,
            "live_order_change": False,
        }
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "error_type": type(exc).__name__,
            "decision_authority": "REQUEST_ONLY",
            "execution_effect": "NONE",
            "creates_generation": False,
            "creates_ready": False,
            "creates_paper_signal": False,
            "live_order_change": False,
        }


def _run_capital_rotation_shadow_sidecar() -> dict[str, Any]:
    """Refresh Capital Rotation research/UI state and append transition telemetry.

    This sidecar is strictly non-authoritative. It consumes existing Micro
    Sonar / Unified Attention / Major-Mover evidence plus frozen historical
    memory and may only write research artifacts.
    """
    runtime_root = MUTABLE_RUNTIME_ROOT
    script = APP_ROOT / "scripts" / "spot_v4_capital_rotation_shadow_v1.py"
    memory = (
        Path("/mnt/bottrade-data")
        / "market"
        / "binance"
        / "spot"
        / "capital_rotation_v1"
        / "memory"
        / "latest.json"
    )
    if not script.is_file() or not memory.is_file():
        return {
            "status": "SKIP_SOURCE_MISSING",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        }
    try:
        proc = subprocess.run(
            [
                sys.executable,
                str(script),
                "--runtime-root",
                str(runtime_root),
                "--data-root",
                "/mnt/bottrade-data",
                "--taxonomy",
                str(
                    runtime_root
                    / "research"
                    / "spot_v4_global_taxonomy_v2"
                    / "t10"
                    / "primary_breadth_taxonomy.json"
                ),
                "--state-root",
                str(runtime_root / "research" / "spot_v4_capital_rotation_v1"),
            ],
            cwd=str(APP_ROOT),
            env=_spot_s8_child_env(),
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
        return {
            "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
            "returncode": int(proc.returncode),
            "stdout_tail": (proc.stdout or "")[-2200:],
            "stderr_tail": (proc.stderr or "")[-1800:],
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        }
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "error_type": type(exc).__name__,
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        }


SONAR_LARGE_STATE_SIDECAR_TIMEOUT_SECONDS = 8


def _run_sonar_forward_validation_sidecar() -> dict[str, Any]:
    """Update episode-level +3/+5/+8/+10 and 15/30/60/180m forward evidence."""
    script = APP_ROOT / "scripts" / "spot_v4_sonar_forward_validation_v1.py"
    if not script.is_file():
        return {
            "status": "SKIP_RUNNER_MISSING",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }
    try:
        proc = subprocess.run(
            [sys.executable, str(script)],
            cwd=str(APP_ROOT),
            env=_spot_s8_child_env(),
            check=False,
            capture_output=True,
            text=True,
            timeout=SONAR_LARGE_STATE_SIDECAR_TIMEOUT_SECONDS,
        )
        return {
            "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
            "returncode": int(proc.returncode),
            "stdout_tail": (proc.stdout or "")[-1600:],
            "stderr_tail": (proc.stderr or "")[-1600:],
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "error_type": type(exc).__name__,
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }


def _run_sonar_clean_forward_cohort_v2_sidecar() -> dict[str, Any]:
    """Update the clean forward-only detector/decision cohort; fail-open."""
    script = APP_ROOT / "scripts" / "spot_v4_sonar_clean_forward_cohort_v2.py"
    if not script.is_file():
        return {
            "status": "SKIP_RUNNER_MISSING",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "historical_backfill": False,
        }
    try:
        env = _spot_s8_child_env()
        proc = subprocess.run(
            [sys.executable, str(script)],
            cwd=str(APP_ROOT),
            env=env,
            check=False,
            capture_output=True,
            text=True,
            timeout=SONAR_LARGE_STATE_SIDECAR_TIMEOUT_SECONDS,
        )
        return {
            "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
            "returncode": int(proc.returncode),
            "stdout_tail": (proc.stdout or "")[-1800:],
            "stderr_tail": (proc.stderr or "")[-1600:],
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "historical_backfill": False,
            "outcome_feedback_to_selection": False,
        }
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "error_type": type(exc).__name__,
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "historical_backfill": False,
            "outcome_feedback_to_selection": False,
        }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ready-feed", type=Path, default=DEFAULT_READY_FEED)
    parser.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    parser.add_argument(
        "--telegram-mode",
        choices=("disabled", "live"),
        default="disabled",
    )
    parser.add_argument("--activate-only", action="store_true")
    args = parser.parse_args()

    args.state_root.mkdir(parents=True, exist_ok=True)
    lock_path = args.state_root / ".runner.lock"
    with lock_path.open("a+", encoding="utf-8") as lock:
        try:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print(json.dumps({
                "model": MODEL,
                "status": "NOOP_LOCK_HELD",
                "execution_effect": "PAPER_ONLY",
                "live_order_change": False,
            }, sort_keys=True))
            return 0
        try:
            result = run_cycle(
                ready_feed_path=args.ready_feed,
                state_root=args.state_root,
                now=datetime.now(UTC),
                telegram_mode=args.telegram_mode,
                activate_only=args.activate_only,
            )
        finally:
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)

    print(json.dumps(result, sort_keys=True, default=str))
    primary_rc = (
        0
        if str(result.get("status") or "").startswith(("PASS", "ACTIVATED"))
        else 2
    )
    if primary_rc == 0 and not args.activate_only:
        sidecar = _run_micro_sonar_sidecar()
    else:
        sidecar = {
            "status": "SKIP_PRIMARY_NOT_RUNNABLE",
            "primary_returncode": primary_rc,
            "activate_only": bool(args.activate_only),
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }
    print(
        "MICRO_SONAR_MINUTE_SIDECAR="
        + json.dumps(sidecar, ensure_ascii=False, sort_keys=True)
    )

    if sidecar.get("status") == "PASS":
        fast_strength_minute = _run_fast_strength_ingress_minute_sidecar()
    else:
        fast_strength_minute = {
            "status": "SKIP_MICRO_NOT_PASS",
            "micro_status": sidecar.get("status"),
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "ready_mutation": False,
            "paper_mutation": False,
            "live_order_change": False,
            "cadence_role": "REFRESH_FOR_NEXT_PAPER_CYCLE",
        }
    print(
        "FAST_STRENGTH_MINUTE_SIDECAR="
        + json.dumps(fast_strength_minute, ensure_ascii=False, sort_keys=True)
    )

    if sidecar.get("status") == "PASS":
        major_mover_context = _run_major_mover_context_sidecar()
    else:
        major_mover_context = {
            "status": "SKIP_MICRO_NOT_PASS",
            "micro_status": sidecar.get("status"),
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "non_blocking": True,
        }
    print(
        "MAJOR_MOVER_CONTEXT_SIDECAR="
        + json.dumps(major_mover_context, ensure_ascii=False, sort_keys=True)
    )

    # Context collection is optional enrichment. A failure here is deliberately
    # ignored by the precursor and normal qualification paths.
    if sidecar.get("status") == "PASS":
        major_mover_precursor = _run_major_mover_precursor_sidecar()
    else:
        major_mover_precursor = {
            "status": "SKIP_MICRO_NOT_PASS",
            "micro_status": sidecar.get("status"),
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "non_blocking": True,
        }
    print(
        "MAJOR_MOVER_PRECURSOR_SIDECAR="
        + json.dumps(major_mover_precursor, ensure_ascii=False, sort_keys=True)
    )

    # Major-Mover is additive observability only. Failure here MUST NOT block
    # normal +10/+20/+30% candidates from the existing Fast Qualification path.
    if sidecar.get("status") == "PASS":
        fast_qualification = _run_sonar_fast_qualification_sidecar()
    else:
        fast_qualification = {
            "status": "SKIP_MICRO_NOT_PASS",
            "micro_status": sidecar.get("status"),
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }
    print(
        "SONAR_FAST_QUALIFICATION_SIDECAR="
        + json.dumps(fast_qualification, ensure_ascii=False, sort_keys=True)
    )

    if fast_qualification.get("status") == "PASS":
        entry_decision = _run_sonar_entry_decision_sidecar()
    else:
        entry_decision = {
            "status": "SKIP_FAST_QUALIFICATION_NOT_PASS",
            "fast_qualification_status": fast_qualification.get("status"),
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }
    print(
        "SONAR_ENTRY_DECISION_SIDECAR="
        + json.dumps(entry_decision, ensure_ascii=False, sort_keys=True)
    )

    if entry_decision.get("status") == "PASS":
        generation_request = _run_sonar_generation_request_sidecar()
    else:
        generation_request = {
            "status": "SKIP_SONAR_ENTRY_DECISION_NOT_PASS",
            "sonar_entry_decision_status": entry_decision.get("status"),
            "decision_authority": "REQUEST_ONLY",
            "execution_effect": "NONE",
            "creates_generation": False,
            "creates_ready": False,
            "creates_paper_signal": False,
            "live_order_change": False,
        }
    print(
        "SONAR_GENERATION_REQUEST_SIDECAR="
        + json.dumps(generation_request, ensure_ascii=False, sort_keys=True)
    )

    if sidecar.get("status") == "PASS" and major_mover_precursor.get("status") == "PASS":
        capital_rotation_shadow = _run_capital_rotation_shadow_sidecar()
    else:
        capital_rotation_shadow = {
            "status": "SKIP_UPSTREAM_NOT_PASS",
            "micro_status": sidecar.get("status"),
            "major_mover_precursor_status": major_mover_precursor.get("status"),
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        }
    print(
        "CAPITAL_ROTATION_SHADOW_SIDECAR="
        + json.dumps(capital_rotation_shadow, ensure_ascii=False, sort_keys=True)
    )

    if entry_decision.get("status") == "PASS":
        forward_validation = _run_sonar_forward_validation_sidecar()
    else:
        forward_validation = {
            "status": "SKIP_ENTRY_DECISION_NOT_PASS",
            "entry_decision_status": entry_decision.get("status"),
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }
    print(
        "SONAR_FORWARD_VALIDATION_SIDECAR="
        + json.dumps(forward_validation, ensure_ascii=False, sort_keys=True)
    )

    # R6 is evidence collection only: no new scheduler/timer, no READY/PAPER/LIVE
    # authority. It starts empty at deploy activation and never imports V1 state.
    if entry_decision.get("status") == "PASS":
        clean_forward = _run_sonar_clean_forward_cohort_v2_sidecar()
    else:
        clean_forward = {
            "status": "SKIP_ENTRY_DECISION_NOT_PASS",
            "entry_decision_status": entry_decision.get("status"),
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "historical_backfill": False,
            "outcome_feedback_to_selection": False,
        }
    print(
        "SONAR_CLEAN_FORWARD_COHORT_V2_SIDECAR="
        + json.dumps(clean_forward, ensure_ascii=False, sort_keys=True)
    )
    return primary_rc


if __name__ == "__main__":
    raise SystemExit(main())
