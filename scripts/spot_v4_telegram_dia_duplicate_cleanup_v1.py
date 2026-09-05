#!/usr/bin/env python3
from __future__ import annotations

"""One-shot, exact-allowlist cleanup for the DIA duplicate screenshot only.

KEEP:
- Entry  4316  (#V4R1-78e4c0f6679f91ed1e)
- Update 4321  (#MSP-8fe39bb86400afd85057d732)

DELETE:
- Entry  4319  (duplicate Macro Entry)
- Update 4326  (duplicate Continuation Update)

The script refuses to run if current runtime mapping does not exactly match the
above identity. It never searches/deletes by symbol wildcard and never touches
other Telegram history.
"""

import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
import shutil
from typing import Any, Mapping

import requests

from screener_v33 import high_mover_telegram as hm
from screener_v33.spot_v4.telegram_public_episode_v1 import (
    bind_alias,
    close_public_episode,
    propagate_update_owner,
)

RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
STATE_ROOT = RUNTIME_ROOT / "research/spot_v4_multi_strategy_paper_v1"
MAPPING_PATH = STATE_ROOT / "telegram_messages.json"
ENV_FILE = Path("/etc/spot-v4-major-mover-telegram-v1.env")
EVIDENCE_ROOT = RUNTIME_ROOT / "research/frix_ops/telegram_cleanup"

CHAT_ID = "-1003911707850"
THREAD_ID = 283
SYMBOL = "DIAUSDT"
CONT_SIGNAL_ID = "MSP-78016344539f75970dd92433"
MACRO_SIGNAL_ID = "MSP-8fe39bb86400afd85057d732"
KEEP_ENTRY_ID = 4316
KEEP_UPDATE_ID = 4321
DELETE_ENTRY_ID = 4319
DELETE_UPDATE_ID = 4326
CONT_PUBLIC_ID = "V4R1-78e4c0f6679f91ed1e"
MACRO_PUBLIC_ID = "MSP-8fe39bb86400afd85057d732"
CLOSED_AT = "2026-09-05T10:42:00Z"


def _json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise RuntimeError("MAPPING_NOT_OBJECT")
    return value


def _atomic(path: Path, payload: Mapping[str, Any]) -> None:
    temp = path.with_name(f".{path.name}.cleanup.tmp")
    temp.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    temp.replace(path)


def _exact_guard(payload: Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    cont = payload.get(CONT_SIGNAL_ID)
    macro = payload.get(MACRO_SIGNAL_ID)
    if not isinstance(cont, Mapping) or not isinstance(macro, Mapping):
        raise RuntimeError("DIA_EXACT_SIGNAL_MAPPING_MISSING")
    cont = dict(cont)
    macro = dict(macro)

    expected = {
        "cont_entry": (cont.get("entry_message_id"), KEEP_ENTRY_ID),
        "cont_update": (cont.get("update_message_id"), DELETE_UPDATE_ID),
        "macro_entry": (macro.get("entry_message_id"), DELETE_ENTRY_ID),
        "macro_update": (macro.get("update_message_id"), KEEP_UPDATE_ID),
        "cont_public": (cont.get("public_signal_id"), CONT_PUBLIC_ID),
        "macro_public": (macro.get("public_signal_id"), MACRO_PUBLIC_ID),
        "cont_chat": (str(cont.get("chat_id") or ""), CHAT_ID),
        "macro_chat": (str(macro.get("chat_id") or ""), CHAT_ID),
        "cont_thread": (cont.get("thread_id"), THREAD_ID),
        "macro_thread": (macro.get("thread_id"), THREAD_ID),
    }
    mismatches = {name: {"actual": actual, "expected": wanted} for name, (actual, wanted) in expected.items() if actual != wanted}
    if mismatches:
        raise RuntimeError("DIA_EXACT_MAPPING_GUARD_FAILED:" + json.dumps(mismatches, sort_keys=True))
    return cont, macro


def _delete_message(*, token: str, message_id: int) -> dict[str, Any]:
    response = requests.post(
        f"https://api.telegram.org/bot{token}/deleteMessage",
        json={"chat_id": CHAT_ID, "message_id": int(message_id)},
        timeout=10,
    )
    body = response.json() if response.content else {}
    description = str(body.get("description") or "") if isinstance(body, Mapping) else ""
    already_absent = "message to delete not found" in description.lower()
    if not (response.ok and isinstance(body, Mapping) and body.get("ok")) and not already_absent:
        raise RuntimeError(f"TELEGRAM_DELETE_FAILED:{message_id}:{description or response.status_code}")
    return {
        "message_id": int(message_id),
        "deleted": bool(response.ok and isinstance(body, Mapping) and body.get("ok")),
        "already_absent": already_absent,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    payload = _json(MAPPING_PATH)
    cont, macro = _exact_guard(payload)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    run_dir = EVIDENCE_ROOT / f"DIA_SCREENSHOT_DUPLICATE_ONLY-{stamp}"
    run_dir.mkdir(parents=True, exist_ok=False)
    shutil.copy2(MAPPING_PATH, run_dir / "telegram_messages.before.json")

    plan = {
        "scope": "DIA_SCREENSHOT_DUPLICATE_ONLY",
        "symbol": SYMBOL,
        "keep_message_ids": [KEEP_ENTRY_ID, KEEP_UPDATE_ID],
        "delete_message_ids": [DELETE_ENTRY_ID, DELETE_UPDATE_ID],
        "other_history_mutation": False,
        "mapping_guard": "PASS",
        "apply": bool(args.apply),
    }
    (run_dir / "plan.json").write_text(json.dumps(plan, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    if not args.apply:
        print(json.dumps(plan, indent=2, sort_keys=True))
        print(f"EVIDENCE_DIR={run_dir}")
        print("FINAL_VERDICT=PASS_DRY_RUN_EXACT_ALLOWLIST")
        return 0

    hm.load_env_file(ENV_FILE)
    token, route_chat, route_thread = hm.route_for_family("HM_SMC_CONFIRMED")
    if not token:
        raise RuntimeError("TELEGRAM_TOKEN_MISSING")
    if str(route_chat or "") != CHAT_ID:
        raise RuntimeError(f"TELEGRAM_CHAT_GUARD_FAILED:{route_chat!r}")
    if route_thread is not None and int(route_thread) != THREAD_ID:
        raise RuntimeError(f"TELEGRAM_THREAD_GUARD_FAILED:{route_thread!r}")

    deletions = [
        _delete_message(token=token, message_id=DELETE_ENTRY_ID),
        _delete_message(token=token, message_id=DELETE_UPDATE_ID),
    ]

    # Repair local mapping to exactly the two messages retained from screenshot.
    repaired = bind_alias(
        incoming={
            "signal_id": MACRO_SIGNAL_ID,
            "strategy_id": "MACRO_SCALP_V1",
            "symbol": SYMBOL,
        },
        owner_signal_id=CONT_SIGNAL_ID,
        owner_mapping=cont,
        mapping_payload=payload,
    )
    key = repaired[CONT_SIGNAL_ID]["public_episode_key"]
    repaired = propagate_update_owner(
        mapping_payload=repaired,
        public_episode_key=key,
        owner_signal_id=MACRO_SIGNAL_ID,
        update_message_id=KEEP_UPDATE_ID,
    )
    repaired = close_public_episode(
        mapping_payload=repaired,
        public_episode_key=key,
        closed_at=CLOSED_AT,
        reason="HISTORICAL_DIA_SCREENSHOT_DUPLICATE_CLEANUP",
    )
    _atomic(MAPPING_PATH, repaired)
    shutil.copy2(MAPPING_PATH, run_dir / "telegram_messages.after.json")

    after = _json(MAPPING_PATH)
    if int(after[CONT_SIGNAL_ID]["entry_message_id"]) != KEEP_ENTRY_ID:
        raise RuntimeError("POSTCHECK_KEEP_ENTRY_DRIFT")
    if int(after[MACRO_SIGNAL_ID]["entry_message_id"]) != KEEP_ENTRY_ID:
        raise RuntimeError("POSTCHECK_ALIAS_ENTRY_DRIFT")
    if int(after[CONT_SIGNAL_ID]["update_message_id"]) != KEEP_UPDATE_ID:
        raise RuntimeError("POSTCHECK_KEEP_UPDATE_DRIFT_CONT")
    if int(after[MACRO_SIGNAL_ID]["update_message_id"]) != KEEP_UPDATE_ID:
        raise RuntimeError("POSTCHECK_KEEP_UPDATE_DRIFT_MACRO")

    result = {
        **plan,
        "apply": True,
        "deletions": deletions,
        "mapping_repaired": True,
        "public_episode_closed_at": CLOSED_AT,
        "final_verdict": "PASS_DIA_SCREENSHOT_DUPLICATES_ONLY",
    }
    (run_dir / "result.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))
    print(f"EVIDENCE_DIR={run_dir}")
    print("FINAL_VERDICT=PASS_DIA_SCREENSHOT_DUPLICATES_ONLY")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
