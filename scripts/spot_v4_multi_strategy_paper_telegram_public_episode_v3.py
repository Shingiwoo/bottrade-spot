#!/usr/bin/env python3
from __future__ import annotations

"""Git-owned Public Episode V3 + Telegram Presentation V2 runtime wrapper.

Layers:
- existing Multi-Strategy Paper producer remains owner of strategy/READY/targets;
- existing Telegram Lifecycle V2 supplies route/adoption/retry helpers;
- Public Episode arbitration remains FIRST_PUBLICATION_WINS;
- Telegram Lifecycle V3 edits one SIAP ENTRY message in place;
- SOP Analysis Packet V1.2 supplies causal/read-only presentation data.

No trading-semantic or execution authority is added here.
"""

from datetime import UTC, datetime
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Any, Mapping

GIT_ROOT = Path(__file__).resolve().parents[1]
LEGACY_PATH = (
    GIT_ROOT / "scripts" / "spot_v4_multi_strategy_paper_telegram_lifecycle_v2.py"
)
SOP_PATH = GIT_ROOT / "scripts" / "spot_v4_sop_analysis_packet_v1_2.py"
DEFAULT_STATE_ROOT = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_multi_strategy_paper_v1"
)
ACTIVATION_FILENAME = "telegram_presentation_v2_activation.json"
RUNTIME_PATCH = "SPOT_V4_PUBLIC_EPISODE_V3_SINGLE_MESSAGE_PRESENTATION_V2"

MICRO_SONAR_RUNTIME = Path(
    "/home/sentinelx-bot-worktrees/micro-sonar-runtime-v1"
)
MICRO_SONAR_EXPECTED_SHA = "994abf0419d26959135771616f858107d65877b7"
MICRO_SONAR_RUNNER = (
    MICRO_SONAR_RUNTIME / "scripts" / "spot_v4_micro_sonar_observer_v1.py"
)


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"DEPENDENCY_LOAD_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


LEGACY = _load(
    LEGACY_PATH,
    "spot_v4_multi_strategy_paper_telegram_lifecycle_v2_for_public_episode_v3",
)
SOP = _load(SOP_PATH, "spot_v4_sop_analysis_packet_v1_2_for_public_episode_v3")
BASE = LEGACY.BASE
ORIGINAL_LIFECYCLE_RUN = LEGACY.run_cycle_with_telegram_lifecycle_v2
ORIGINAL_PRINT = LEGACY.print_compact_v2

from screener_v33.spot_v4.telegram_public_episode_v1 import (  # noqa: E402
    bind_alias,
    close_public_episode,
    lifecycle_owner,
    select_entry_owner,
)
from screener_v33.spot_v4.telegram_signal_lifecycle_v3 import (  # noqa: E402
    CONTRACT as V3_CONTRACT,
    MODEL as V3_MODEL,
    PRESENTATION_REVISION as V3_PRESENTATION_REVISION,
    TelegramSignalLifecycleStore,
    dispatch_signal_lifecycle_v3,
)
from screener_v33.spot_v4.telegram_public_signal_id_v1 import (  # noqa: E402
    PublicSignalIdStore,
    is_short_public_id,
)

V3_COMPAT_CONTRACTS = {
    V3_CONTRACT,
    "ONE_PUBLIC_EPISODE_ONE_READY_MESSAGE_EDIT_IN_PLACE_V1",
}

_METRICS: dict[str, int] = {}


def _reset_metrics() -> None:
    _METRICS.clear()
    _METRICS.update(
        {
            "ready_message_created": 0,
            "entry_message_migrated": 0,
            "entry_message_edited": 0,
            "entry_message_presentation_refreshed": 0,
            "tp_update_new_message": 0,
            "closed_new_message": 0,
            "duplicate_ready": 0,
            "first_publication_alias_bound": 0,
            "secondary_update_suppressed": 0,
            "secondary_terminal_suppressed": 0,
            "public_owner_terminal": 0,
            "closed_episode_old_signal_suppressed": 0,
            "legacy_decision_snapshot_unavailable_suppressed": 0,
        }
    )


_reset_metrics()


def _activation_path(mapping: TelegramSignalLifecycleStore) -> Path:
    return Path(mapping.path).parent / ACTIVATION_FILENAME


def _load_activation(mapping: TelegramSignalLifecycleStore) -> datetime:
    path = _activation_path(mapping)
    if not path.is_file():
        raise RuntimeError("TELEGRAM_PRESENTATION_V2_ACTIVATION_MISSING")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError("TELEGRAM_PRESENTATION_V2_ACTIVATION_INVALID") from exc
    parsed = BASE.parse_timestamp(
        payload.get("cutover_at") if isinstance(payload, Mapping) else None
    )
    if parsed is None:
        raise RuntimeError("TELEGRAM_PRESENTATION_V2_CUTOVER_INVALID")
    return parsed


def _runtime_root(mapping: TelegramSignalLifecycleStore) -> Path:
    return Path(mapping.path).parents[2]


def _public_id_store(
    mapping: TelegramSignalLifecycleStore,
) -> PublicSignalIdStore:
    return PublicSignalIdStore(
        Path(mapping.path).parent / "public_signal_ids_v1.json"
    )


def _mapping_payload(mapping: TelegramSignalLifecycleStore) -> dict[str, Any]:
    return LEGACY._mapping_payload(mapping)


def _write_mapping(
    mapping: TelegramSignalLifecycleStore,
    payload: Mapping[str, Any],
) -> None:
    BASE._atomic_json(Path(mapping.path), dict(payload))


def _signals_by_id(
    mapping: TelegramSignalLifecycleStore,
) -> dict[str, dict[str, Any]]:
    store = BASE.SignalStore(Path(mapping.path).parent)
    result: dict[str, dict[str, Any]] = {}
    for row in store.all():
        if not isinstance(row, Mapping):
            continue
        signal_id = str(row.get("signal_id") or "")
        if signal_id:
            result[signal_id] = dict(row)
    return result


def _ensure_alias_first_publication(
    signal: Mapping[str, Any],
    *,
    mapping: TelegramSignalLifecycleStore,
) -> dict[str, Any] | None:
    signal_id = str(signal.get("signal_id") or "")
    existing = mapping.get(signal_id) if signal_id else None
    if existing and existing.get("entry_message_id") is not None:
        return existing

    payload = _mapping_payload(mapping)
    selected = select_entry_owner(
        incoming=signal,
        signals_by_id=_signals_by_id(mapping),
        mapping_payload=payload,
    )
    if selected is not None:
        owner_signal_id, owner_mapping = selected
        payload = bind_alias(
            incoming=signal,
            owner_signal_id=owner_signal_id,
            owner_mapping=owner_mapping,
            mapping_payload=payload,
        )
        _write_mapping(mapping, payload)
        _METRICS["first_publication_alias_bound"] += 1
        return mapping.get(signal_id)

    # Continuation still adopts the exact canonical READY message if there is
    # no earlier active public episode.
    if str(signal.get("strategy_id") or "").upper() == "CONTINUATION_V4":
        return LEGACY._ensure_continuation_entry_mapping(signal, mapping=mapping)
    return existing


def _closed_old_signal(
    signal: Mapping[str, Any],
    mapping_row: Mapping[str, Any] | None,
) -> bool:
    if not isinstance(mapping_row, Mapping):
        return False
    if not mapping_row.get("public_episode_closed_at"):
        return False
    closed_at = BASE.parse_timestamp(mapping_row.get("public_episode_closed_at"))
    decision_at = BASE.parse_timestamp(signal.get("decision_at"))
    return bool(
        closed_at is not None
        and decision_at is not None
        and decision_at <= closed_at
    )


def _ack(
    *,
    signal: Mapping[str, Any],
    mapping: TelegramSignalLifecycleStore,
    now: datetime,
    result: Mapping[str, Any],
) -> dict[str, Any]:
    full = {
        "status": "PASS",
        "telegram_contract": V3_CONTRACT,
        "telegram_model": V3_MODEL,
        "runtime_patch": RUNTIME_PATCH,
        "route_source": "PUBLIC_EPISODE_FIRST_PUBLICATION_V3",
        "telegram_timezone": "Asia/Jakarta",
        **dict(result),
    }
    LEGACY._mark_delivery_ack(
        mapping,
        signal,
        result=full,
        now=now,
        route_source="PUBLIC_EPISODE_FIRST_PUBLICATION_V3",
    )

    signal_id = str(signal.get("signal_id") or "")
    if signal_id:
        payload = _mapping_payload(mapping)
        row = payload.get(signal_id)
        if isinstance(row, Mapping):
            updated = dict(row)
            updated["presentation_contract"] = V3_CONTRACT
            updated["presentation_model"] = V3_MODEL
            if (
                str(full.get("action") or "")
                in {
                    "SEND_ENTRY_ONCE",
                    "MIGRATE_EDIT_ENTRY",
                    "EDIT_ENTRY_LIFECYCLE",
                    "EDIT_ENTRY_PRESENTATION_REFRESH",
                }
                and full.get("presentation_revision")
            ):
                updated["presentation_revision"] = str(
                    full.get("presentation_revision")
                )
            updated["last_same_message_action"] = full.get("action")
            updated["update_message_creation_allowed"] = False
            payload[signal_id] = updated
            _write_mapping(mapping, payload)
    return full


def _suppressed(
    *,
    signal: Mapping[str, Any],
    mapping: TelegramSignalLifecycleStore,
    now: datetime,
    action: str,
) -> dict[str, Any]:
    return _ack(
        signal=signal,
        mapping=mapping,
        now=now,
        result={
            "action": action,
            "entry_message_id": (
                (mapping.get(str(signal.get("signal_id") or "")) or {}).get(
                    "entry_message_id"
                )
            ),
            "update_message_id": None,
        },
    )


def _packet_pair(
    *,
    mapping: TelegramSignalLifecycleStore,
    signal_id: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    root = _runtime_root(mapping)
    decision = SOP.build_decision_packet(runtime_root=root, signal_id=signal_id)
    update = SOP.build_update_packet(
        runtime_root=root,
        signal_id=signal_id,
        decision_packet=decision,
    )
    return decision, update


def _post_cutover_material_event(
    update: Mapping[str, Any],
    *,
    cutover: datetime,
) -> bool:
    monitoring = (
        update.get("monitoring")
        if isinstance(update.get("monitoring"), Mapping)
        else {}
    )
    invalid_at = BASE.parse_timestamp(monitoring.get("invalid_at"))
    if invalid_at is not None and invalid_at >= cutover:
        return True
    rows = (
        monitoring.get("target_hits")
        if isinstance(monitoring.get("target_hits"), list)
        else []
    )
    for row in rows:
        if not isinstance(row, Mapping) or row.get("hit") is not True:
            continue
        hit_at = BASE.parse_timestamp(row.get("hit_at"))
        if hit_at is not None and hit_at >= cutover:
            return True
    return False


def _previous_delivery(
    signal: Mapping[str, Any],
    mapping_row: Mapping[str, Any] | None,
) -> dict[str, Any] | None:
    if not isinstance(mapping_row, Mapping):
        return None
    if str(mapping_row.get("presentation_contract") or "") not in V3_COMPAT_CONTRACTS:
        # Existing V2/canonical entry is migrated in place on first V3.1 touch.
        return None
    return {
        "highest_tp_hit": int(
            mapping_row.get("last_delivered_highest_tp_hit") or 0
        ),
        "invalid_at": mapping_row.get("last_delivered_invalid_at"),
    }


def _close_episode(
    *,
    signal: Mapping[str, Any],
    mapping: TelegramSignalLifecycleStore,
    key: str,
) -> None:
    payload = _mapping_payload(mapping)
    payload = close_public_episode(
        mapping_payload=payload,
        public_episode_key=key,
        closed_at=signal.get("invalid_at") or BASE.utc_iso(datetime.now(UTC)),
        reason="FIRST_PUBLICATION_OWNER_TERMINAL_V3",
    )
    _write_mapping(mapping, payload)


def _notify(
    signal: Mapping[str, Any],
    *,
    mapping: TelegramSignalLifecycleStore,
    now: datetime,
) -> dict[str, Any]:
    symbol = str(signal.get("symbol") or "").upper()
    if BASE.is_excluded_spot_symbol(symbol):
        return {
            "status": "PASS",
            "action": "NOOP_EXCLUDED_ASSET",
            "symbol": symbol,
            "telegram_contract": V3_CONTRACT,
        }

    enabled, token, chat, thread, route_source = LEGACY._telegram_route()
    if not enabled:
        return {
            "status": "DISABLED",
            "telegram_contract": V3_CONTRACT,
            "route_source": route_source,
        }

    cutover = _load_activation(mapping)
    signal_id = str(signal.get("signal_id") or "")
    canonical_public_signal_id = _public_id_store(mapping).ensure(
        signal_id,
        assigned_at=signal.get("decision_at"),
        symbol=signal.get("symbol"),
        strategy_id=signal.get("strategy_id"),
    )
    state = str(signal.get("state") or "").upper()
    highest = int(signal.get("highest_tp_hit") or 0)
    decision_at = BASE.parse_timestamp(signal.get("decision_at"))

    existing = _ensure_alias_first_publication(signal, mapping=mapping)
    existing = mapping.get(signal_id) if signal_id else existing

    if existing is None and (decision_at is None or decision_at < cutover):
        return {
            "status": "PASS",
            "action": "NOOP_PRE_CUTOVER_UNMAPPED_SIGNAL",
            "telegram_contract": V3_CONTRACT,
            "route_source": route_source,
        }

    if _closed_old_signal(signal, existing):
        _METRICS["closed_episode_old_signal_suppressed"] += 1
        return _suppressed(
            signal=signal,
            mapping=mapping,
            now=now,
            action="NOOP_CLOSED_PUBLIC_EPISODE_OLD_SIGNAL",
        )

    key = (
        str(existing.get("public_episode_key") or "")
        if isinstance(existing, Mapping)
        else ""
    )
    if key:
        payload = _mapping_payload(mapping)
        public_owner = lifecycle_owner(payload, key)
        if public_owner and public_owner != signal_id:
            if state == "INVALID":
                _METRICS["secondary_terminal_suppressed"] += 1
                action = "NOOP_SECONDARY_TERMINAL_PUBLIC_OWNER_ACTIVE"
            elif highest > int(
                (existing or {}).get("last_delivered_highest_tp_hit") or 0
            ):
                _METRICS["secondary_update_suppressed"] += 1
                action = "NOOP_SECONDARY_UPDATE_PUBLIC_OWNER_ACTIVE"
            else:
                _METRICS["duplicate_ready"] += 1
                action = "NOOP_SECONDARY_PUBLIC_OWNER_ACTIVE"
            return _suppressed(
                signal=signal,
                mapping=mapping,
                now=now,
                action=action,
            )

    try:
        decision, update = _packet_pair(mapping=mapping, signal_id=signal_id)
    except RuntimeError as exc:
        if (
            str(exc) == "MSP_DECISION_SNAPSHOT_NOT_FOUND"
            and isinstance(existing, Mapping)
            and existing.get("entry_message_id") is not None
            and (
                str(existing.get("presentation_contract") or "") != V3_CONTRACT
                or (
                    decision_at is not None
                    and decision_at < cutover
                )
            )
        ):
            _METRICS["legacy_decision_snapshot_unavailable_suppressed"] += 1
            return _suppressed(
                signal=signal,
                mapping=mapping,
                now=now,
                action="NOOP_LEGACY_DECISION_SNAPSHOT_UNAVAILABLE",
            )
        raise

    # Do not rewrite every legacy public card at activation. A pre-cutover
    # episode migrates only when its lifecycle itself produces a post-cutover
    # target/terminal event. New post-cutover READY signals use V3 immediately.
    if (
        isinstance(existing, Mapping)
        and decision_at is not None
        and decision_at < cutover
        and str(existing.get("presentation_contract") or "") != V3_CONTRACT
        and not _post_cutover_material_event(update, cutover=cutover)
    ):
        return _suppressed(
            signal=signal,
            mapping=mapping,
            now=now,
            action="NOOP_PRE_CUTOVER_EXISTING_EPISODE_NO_NEW_EVENT",
        )

    previous = _previous_delivery(signal, existing)
    result = dispatch_signal_lifecycle_v3(
        signal=signal,
        previous_signal=previous,
        decision_packet=decision,
        update_packet=update,
        mapping_store=mapping,
        token=token,
        chat_id=chat,
        thread_id=thread,
        post=BASE.requests.post,
        canonical_public_signal_id=canonical_public_signal_id,
    )

    action = str(result.get("action") or "")
    if action == "SEND_ENTRY_ONCE":
        _METRICS["ready_message_created"] += 1
    elif action == "MIGRATE_EDIT_ENTRY":
        _METRICS["entry_message_migrated"] += 1
    elif action == "EDIT_ENTRY_LIFECYCLE":
        _METRICS["entry_message_edited"] += 1
    elif action == "EDIT_ENTRY_PRESENTATION_REFRESH":
        _METRICS["entry_message_presentation_refreshed"] += 1
    elif action == "DEDUPLICATED_ENTRY":
        _METRICS["duplicate_ready"] += 1

    if result.get("update_message_id") is not None:
        # Hard fail: V3 is not allowed to create/update a second lifecycle card.
        _METRICS["tp_update_new_message"] += 1
        raise RuntimeError("TELEGRAM_V3_UPDATE_MESSAGE_CREATION_FORBIDDEN")

    full = _ack(
        signal=signal,
        mapping=mapping,
        now=now,
        result={**result, "route_source": route_source},
    )

    refreshed = mapping.get(signal_id) if signal_id else None
    if (
        isinstance(refreshed, Mapping)
        and refreshed.get("entry_message_id") is not None
        and not refreshed.get("public_episode_key")
    ):
        payload = _mapping_payload(mapping)
        row = dict(payload.get(signal_id) or refreshed)
        entry_id = int(row["entry_message_id"])
        row.update(
            {
                "public_episode_model": "SPOT_V4_TELEGRAM_PUBLIC_EPISODE_V1",
                "public_episode_key": f"{symbol}|LONG|{entry_id}",
                "public_entry_owner_signal_id": signal_id,
                "symbol": symbol,
            }
        )
        payload[signal_id] = row
        _write_mapping(mapping, payload)
        refreshed = mapping.get(signal_id)

    final_key = (
        str(refreshed.get("public_episode_key") or "")
        if isinstance(refreshed, Mapping)
        else ""
    )
    if state == "INVALID" and final_key:
        payload = _mapping_payload(mapping)
        if lifecycle_owner(payload, final_key) == signal_id:
            _close_episode(signal=signal, mapping=mapping, key=final_key)
            _METRICS["public_owner_terminal"] += 1
    return full


# Replace only presentation/delivery. Base producer and settlement ownership stay
# unchanged.
BASE._notify = _notify
LEGACY._notify = _notify


def _refresh_active_presentations(
    *,
    state_root: Path,
    now: datetime,
) -> dict[str, Any]:
    mapping = TelegramSignalLifecycleStore(state_root / "telegram_messages.json")
    store = BASE.SignalStore(state_root)
    result = {
        "attempted": 0,
        "refreshed": 0,
        "skipped_current": 0,
        "skipped_legacy_id": 0,
        "skipped_terminal": 0,
        "suppressed": 0,
        "errors": [],
    }
    terminal_states = {
        "INVALID",
        "CLOSED",
        "TARGETS_REACHED",
        "EXPIRED",
        "CANCELLED",
    }

    for signal in store.all():
        signal_id = str(signal.get("signal_id") or "")
        if not signal_id:
            continue
        row = mapping.get(signal_id)
        if not isinstance(row, Mapping) or row.get("entry_message_id") is None:
            continue

        state = str(signal.get("state") or "").upper()
        if state in terminal_states:
            result["skipped_terminal"] += 1
            continue

        public_id = str(row.get("public_signal_id") or "")
        if not is_short_public_id(public_id):
            result["skipped_legacy_id"] += 1
            continue

        if str(row.get("presentation_revision") or "") == V3_PRESENTATION_REVISION:
            result["skipped_current"] += 1
            continue

        result["attempted"] += 1
        try:
            delivery = _notify(signal, mapping=mapping, now=now)
            action = str(delivery.get("action") or "")
            if action == "EDIT_ENTRY_PRESENTATION_REFRESH":
                result["refreshed"] += 1
            else:
                result["suppressed"] += 1
        except Exception as exc:
            result["errors"].append(
                {
                    "signal_id": signal_id,
                    "symbol": signal.get("symbol"),
                    "error": f"{type(exc).__name__}:{exc}",
                }
            )

    result["error_count"] = len(result["errors"])
    return result


def run_cycle_with_public_episode_v3(**kwargs: Any) -> dict[str, Any]:
    _reset_metrics()
    summary = dict(ORIGINAL_LIFECYCLE_RUN(**kwargs))
    state_root = Path(kwargs.get("state_root") or DEFAULT_STATE_ROOT)
    now = kwargs.get("observed_at") or datetime.now(UTC)
    presentation_refresh = _refresh_active_presentations(
        state_root=state_root,
        now=now,
    )
    if presentation_refresh["error_count"]:
        summary.setdefault("errors", [])
        summary["errors"].extend(presentation_refresh["errors"])
        summary["errors"] = summary["errors"][:100]
        summary["error_count"] = int(summary.get("error_count") or 0) + int(
            presentation_refresh["error_count"]
        )

    lifecycle = summary.get("telegram_signal_lifecycle_v2")
    lifecycle = dict(lifecycle) if isinstance(lifecycle, Mapping) else {}
    lifecycle.update(
        {
            "superseded_by": V3_MODEL,
            "entry_message_normal_tp_edit": True,
            "tp1_creates_update_message": False,
            "tp2_tp10_edit_update_only": False,
            "invalid_edits_entry": True,
            "one_public_episode_one_message": True,
        }
    )
    summary["telegram_signal_lifecycle_v2"] = lifecycle
    summary["telegram_signal_lifecycle_v3"] = {
        "model": V3_MODEL,
        "contract": V3_CONTRACT,
        "runtime_patch": RUNTIME_PATCH,
        "telegram_timezone": "Asia/Jakarta",
        "internal_packet_timezone": "UTC",
        "presentation_revision": V3_PRESENTATION_REVISION,
        "ready_send_once": True,
        "tp_edits_entry_message": True,
        "invalid_edits_entry_message": True,
        "update_message_creation": False,
        "paper_signal_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "target_mutation": False,
        "execution_effect": "NONE",
    }
    summary["telegram_presentation_refresh_v3_3"] = {
        "presentation_revision": V3_PRESENTATION_REVISION,
        **presentation_refresh,
    }
    summary["telegram_public_episode_v3"] = {
        "ownership": "FIRST_PUBLICATION_WINS",
        "strategy_priority": False,
        "one_public_message_per_episode": True,
        "release_on_public_owner_terminal": True,
        "retroactive_old_sibling_reopen": False,
        "metrics": dict(_METRICS),
    }
    summary["telegram_same_message_edit"] = True
    summary["telegram_two_message_lifecycle"] = False
    summary["telegram_public_signal_id_v1"] = {
        "prefix": "BS#",
        "registry": "public_signal_ids_v1.json",
        "canonical_internal_id_unchanged": True,
    }
    summary["telegram_copy_buttons_v1"] = {
        "copy_text": False,
        "values": [],
        "superseded_by": "BF_HTML_CODE_V1",
    }
    summary["telegram_bf_style_v1"] = {
        "enabled": True,
        "parse_mode": "HTML",
        "inline_keyboard": False,
        "code_values": ["ENTRY", "SL", "TP1..TP10"],
        "public_signal_id": "BS#NNNNNN",
    }
    BASE._atomic_json(state_root / "latest_summary.json", summary)
    return summary


def print_compact_v3(summary: Mapping[str, Any]) -> None:
    ORIGINAL_PRINT(summary)
    public = summary.get("telegram_public_episode_v3")
    public = public if isinstance(public, Mapping) else {}
    metrics = public.get("metrics")
    metrics = metrics if isinstance(metrics, Mapping) else {}
    print("TELEGRAM_PRESENTATION_V2=YES")
    print("TELEGRAM_SIGNAL_LIFECYCLE_V3=YES")
    print("PUBLIC_OWNER=FIRST_PUBLICATION")
    print("ONE_PUBLIC_EPISODE_ONE_MESSAGE=YES")
    print("TP_UPDATE_NEW_MESSAGE=0")
    print("PUBLIC_SIGNAL_ID_V1=YES")
    print("TELEGRAM_COPY_BUTTONS_V1=NO")
    print("TELEGRAM_BF_HTML_CODE_V1=YES")
    print(
        "READY_MESSAGE_CREATED="
        + str(metrics.get("ready_message_created", 0))
    )
    print(
        "ENTRY_MESSAGE_EDITED="
        + str(metrics.get("entry_message_edited", 0))
    )
    print(
        "DUPLICATE_READY="
        + str(metrics.get("duplicate_ready", 0))
    )


BASE.run_cycle = run_cycle_with_public_episode_v3
BASE.print_compact = print_compact_v3


def _run_micro_sonar_sidecar() -> dict[str, Any]:
    """Run research-only Micro Sonar after the primary paper cycle succeeds."""
    if not MICRO_SONAR_RUNNER.is_file():
        return {
            "status": "SKIP_RUNNER_MISSING",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }

    try:
        head_proc = subprocess.run(
            ["git", "-C", str(MICRO_SONAR_RUNTIME), "rev-parse", "HEAD"],
            check=False,
            capture_output=True,
            text=True,
            timeout=3,
        )
        head = (head_proc.stdout or "").strip()
        if head_proc.returncode != 0 or head != MICRO_SONAR_EXPECTED_SHA:
            return {
                "status": "FAIL_OPEN_SHA_MISMATCH",
                "runtime_sha": head or None,
                "expected_sha": MICRO_SONAR_EXPECTED_SHA,
                "decision_authority": "NONE",
                "execution_effect": "NONE",
            }

        env = dict(os.environ)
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


def main() -> int:
    primary_rc = int(BASE.main())
    if primary_rc == 0:
        sidecar = _run_micro_sonar_sidecar()
    else:
        sidecar = {
            "status": "SKIP_PRIMARY_NONZERO",
            "primary_returncode": primary_rc,
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }
    print(
        "MICRO_SONAR_MINUTE_SIDECAR="
        + json.dumps(sidecar, ensure_ascii=False, sort_keys=True)
    )
    return primary_rc


if __name__ == "__main__":
    raise SystemExit(main())
