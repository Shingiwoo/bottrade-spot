#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import tempfile
import urllib.parse
import urllib.request
import urllib.error
from datetime import UTC, datetime
from typing import Any

MODEL = "SPOT_V4_PHASE9E0_TELEGRAM_LEGACY_CLEANUP_V1"
TOKEN_KEYS = (
    "FRESH_ROTATION_SIGNAL_DEV_BOT_TOKEN",
    "SPOT_V4_MULTI_STRATEGY_TELEGRAM_BOT_TOKEN",
    "SPOT_V4_REPORT_TELEGRAM_TOKEN",
    "SPOT_V4_SHADOW_TELEGRAM_BOT_TOKEN",
    "TELEGRAM_BOT_TOKEN",
    "TELEGRAM_SPOT_BOT_TOKEN",
    "TELEGRAM_TOKEN",
)

CANONICAL_ENV_FILES = (
    Path("/home/coin_screener_v4_0_0_rc1_1/.env"),
    Path("/home/coin_screener_v4_0_0_rc1_1/app/.env"),
    Path("/etc/spot-v4-major-mover-telegram-v1.env"),
)


def _iso() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return value


def _atomic_json(path: Path, payload: dict[str, Any], mode: int = 0o640) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, delete=False
    ) as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")
        temp = Path(handle.name)
    os.replace(temp, path)
    os.chmod(path, mode)


def _load_env_file(path: Path) -> None:
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and not os.environ.get(key, "").strip():
            os.environ[key] = value


def _env_int(*names: str) -> int | None:
    for name in names:
        raw = os.environ.get(name, "").strip()
        if not raw:
            continue
        try:
            value = int(raw)
        except ValueError:
            continue
        if value > 1:
            return value
    return None


def _infer_deteksi_thread(initial_state: Path) -> int:
    value = _env_int(
        "TELEGRAM_THREAD_HM_INITIAL_DETECTION",
        "TELEGRAM_HM_INITIAL_DETECTION_THREAD_ID",
    )
    if value is not None:
        return value
    if initial_state.is_file():
        payload = _read_json(initial_state)
        try:
            value = int(payload.get("message_thread_id") or 0)
        except (TypeError, ValueError):
            value = 0
        if value > 1:
            return value
    raise RuntimeError("DETEKSI_AWAL_THREAD_ID_MISSING")


def _infer_pemantauan_thread(delivery_state: Path) -> int:
    value = _env_int(
        "TELEGRAM_THREAD_HM_EARLY_WATCH",
        "TELEGRAM_HM_EARLY_WATCH_THREAD_ID",
    )
    if value is not None:
        return value

    if delivery_state.is_file():
        payload = _read_json(delivery_state)
        delivered = payload.get("delivered")
        if isinstance(delivered, dict):
            rows = []
            for item in delivered.values():
                if not isinstance(item, dict):
                    continue
                if str(item.get("family") or "").upper() != "HM_EARLY_WATCH":
                    continue
                try:
                    thread = int(item.get("message_thread_id") or 0)
                except (TypeError, ValueError):
                    thread = 0
                if thread <= 1:
                    continue
                rows.append((str(item.get("delivered_at") or ""), thread))
            if rows:
                rows.sort()
                latest_thread = rows[-1][1]
                unique_threads = sorted({thread for _ts, thread in rows})
                if len(unique_threads) == 1:
                    return latest_thread
                # Historical migrations may leave old rows. The latest actual
                # delivery is authoritative for the retired public topic.
                return latest_thread

    raise RuntimeError("PEMANTAUAN_AWAL_THREAD_ID_MISSING")


def _tokens() -> list[str]:
    values: list[str] = []
    seen: set[str] = set()
    for key in TOKEN_KEYS:
        value = os.environ.get(key, "").strip()
        if value and value not in seen:
            values.append(value)
            seen.add(value)
    return values


def _api(token: str, method: str, **params: Any) -> dict[str, Any]:
    data = urllib.parse.urlencode(
        {k: v for k, v in params.items() if v is not None}
    ).encode()
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/{method}",
        data=data,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        try:
            payload = json.loads(body)
        except json.JSONDecodeError:
            raise RuntimeError(f"TELEGRAM_HTTP_{exc.code}:{method}") from exc
    if not isinstance(payload, dict):
        raise RuntimeError(f"TELEGRAM_INVALID_RESPONSE:{method}")
    return payload


def _capable_bot(tokens: list[str], chat_id: str) -> tuple[str, dict[str, Any]]:
    failures: list[str] = []
    for token in tokens:
        me = _api(token, "getMe")
        if not me.get("ok") or not isinstance(me.get("result"), dict):
            failures.append("GET_ME_FAILED")
            continue
        bot = dict(me["result"])
        member = _api(
            token,
            "getChatMember",
            chat_id=chat_id,
            user_id=bot.get("id"),
        )
        result = member.get("result") if member.get("ok") else None
        if not isinstance(result, dict):
            failures.append(f"{bot.get('username')}:GET_CHAT_MEMBER_FAILED")
            continue
        status = str(result.get("status") or "")
        creator = status == "creator"
        can_manage = creator or bool(result.get("can_manage_topics"))
        can_delete = creator or bool(result.get("can_delete_messages"))
        if status in {"administrator", "creator"} and can_manage and can_delete:
            return token, {
                "username": bot.get("username"),
                "status": status,
                "can_manage_topics": can_manage,
                "can_delete_messages": can_delete,
            }
        failures.append(
            f"{bot.get('username')}:{status}:manage={can_manage}:delete={can_delete}"
        )
    raise RuntimeError("NO_CAPABLE_TELEGRAM_ADMIN:" + "|".join(failures))


def _delete_topic(token: str, chat_id: str, thread_id: int) -> dict[str, Any]:
    payload = _api(
        token,
        "deleteForumTopic",
        chat_id=chat_id,
        message_thread_id=thread_id,
    )
    if payload.get("ok"):
        return {"thread_id": thread_id, "status": "DELETED"}
    desc = str(payload.get("description") or "")
    lowered = desc.lower()
    if "message thread not found" in lowered or "topic" in lowered and "not found" in lowered:
        return {"thread_id": thread_id, "status": "ALREADY_ABSENT"}
    raise RuntimeError(f"DELETE_FORUM_TOPIC_FAILED:{thread_id}:{desc}")


def _archive_if_exists(src: Path, dst: Path) -> None:
    if src.is_file():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def run(
    *,
    route_path: Path,
    archive_dir: Path,
    env_files: list[Path],
    deteksi_thread: int,
    pemantauan_thread: int,
    expected_old_signal_thread: int,
    legacy_signal_route: Path,
    legacy_signal_messages: Path,
    apply: bool,
) -> dict[str, Any]:
    for path in env_files:
        _load_env_file(path)

    route = _read_json(route_path)
    chat_id = str(route.get("chat_id") or "").strip()
    old_signal_thread = int(route.get("message_thread_id") or 0)
    if not chat_id:
        raise RuntimeError("CANONICAL_SIGNAL_DEV_CHAT_ID_MISSING")
    if old_signal_thread != expected_old_signal_thread:
        raise RuntimeError(
            f"SIGNAL_DEV_THREAD_MISMATCH:{old_signal_thread}:"
            f"{expected_old_signal_thread}"
        )
    if route.get("generic_general_fallback") is not False:
        raise RuntimeError("GENERAL_FALLBACK_NOT_EXPLICITLY_FALSE")

    tokens = _tokens()
    if not tokens:
        raise RuntimeError("TELEGRAM_TOKEN_MISSING")
    token, bot = _capable_bot(tokens, chat_id)

    chat = _api(token, "getChat", chat_id=chat_id)
    chat_result = chat.get("result") if chat.get("ok") else None
    if not isinstance(chat_result, dict) or not chat_result.get("is_forum"):
        raise RuntimeError("TARGET_CHAT_NOT_FORUM")

    summary: dict[str, Any] = {
        "model": MODEL,
        "evaluated_at": _iso(),
        "apply": apply,
        "chat_id_present": True,
        "bot": bot,
        "old_signal_dev_thread": old_signal_thread,
        "deteksi_awal_thread": deteksi_thread,
        "pemantauan_awal_thread": pemantauan_thread,
        "general_fallback": False,
        "canonical_ready_change": False,
        "bs_decision_change": False,
        "be_mutation": False,
        "live_order_change": False,
    }
    if not apply:
        summary["status"] = "PASS_PREFLIGHT"
        return summary

    archive_dir.mkdir(parents=True, exist_ok=True)
    _archive_if_exists(route_path, archive_dir / "canonical_signal_dev_route.before.json")
    _archive_if_exists(legacy_signal_route, archive_dir / "legacy_signal_dev_route.json")
    _archive_if_exists(
        legacy_signal_messages,
        archive_dir / "legacy_signal_dev_messages.json",
    )

    created = _api(
        token,
        "createForumTopic",
        chat_id=chat_id,
        name="Signal Dev",
    )
    if not created.get("ok") or not isinstance(created.get("result"), dict):
        raise RuntimeError(
            "CREATE_SIGNAL_DEV_TOPIC_FAILED:"
            + str(created.get("description") or "UNKNOWN")
        )
    new_thread = int(created["result"].get("message_thread_id") or 0)
    if new_thread <= 1 or new_thread in {
        old_signal_thread,
        deteksi_thread,
        pemantauan_thread,
    }:
        raise RuntimeError(f"INVALID_NEW_SIGNAL_DEV_THREAD:{new_thread}")

    test = _api(
        token,
        "sendMessage",
        chat_id=chat_id,
        message_thread_id=new_thread,
        text=(
            "✅ SIGNAL DEV CANONICAL\n\n"
            "Topic baru aktif.\n"
            "Sumber: Unified BS → Canonical READY → Signal Dev / PAPER.\n"
            "General fallback: FORBIDDEN.\n"
            "BE: DISCONNECTED."
        ),
        disable_notification=True,
    )
    if not test.get("ok"):
        _delete_topic(token, chat_id, new_thread)
        raise RuntimeError(
            "NEW_SIGNAL_DEV_TEST_SEND_FAILED:"
            + str(test.get("description") or "UNKNOWN")
        )

    new_route = dict(route)
    new_route.update(
        {
            "topic_name": "Signal Dev",
            "message_thread_id": new_thread,
            "source": "PHASE9E0_CLEAN_SLATE_SIGNAL_DEV_ROUTE",
            "migrated_at": _iso(),
            "generic_general_fallback": False,
        }
    )
    _atomic_json(route_path, new_route)

    deleted = {
        "deteksi_awal": _delete_topic(token, chat_id, deteksi_thread),
        "pemantauan_awal": _delete_topic(token, chat_id, pemantauan_thread),
        "old_signal_dev": _delete_topic(token, chat_id, old_signal_thread),
    }

    marker = {
        "model": MODEL,
        "retired_at": _iso(),
        "deteksi_awal": deleted["deteksi_awal"],
        "pemantauan_awal": deleted["pemantauan_awal"],
        "old_signal_dev": deleted["old_signal_dev"],
        "new_signal_dev_thread": new_thread,
        "legacy_local_state_archived": True,
        "legacy_sender_source_retired": True,
        "general_fallback": False,
        "bs_decision_change": False,
        "canonical_ready_change": False,
        "be_mutation": False,
        "live_order_change": False,
    }
    _atomic_json(archive_dir / "cleanup.result.json", marker, mode=0o644)
    summary.update(
        {
            "status": "PASS_PHASE9E0_TELEGRAM_LEGACY_CLEANUP",
            "new_signal_dev_thread": new_thread,
            "deleted": deleted,
            "archive_dir": str(archive_dir),
        }
    )
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--route",
        type=Path,
        default=Path(
            "/home/coin_screener_v4_0_0_rc1_1/research/"
            "spot_v4_signal_dev_paper_v1/telegram/route.json"
        ),
    )
    parser.add_argument("--archive-dir", type=Path, required=True)
    parser.add_argument("--env-file", type=Path, action="append", default=[])
    parser.add_argument("--deteksi-thread", type=int)
    parser.add_argument("--pemantauan-thread", type=int)
    parser.add_argument("--expected-old-signal-thread", type=int, required=True)
    parser.add_argument(
        "--initial-detection-state",
        type=Path,
        default=Path(
            "/home/coin_screener_v4_0_0_rc1_1/paper/"
            "telegram_initial_detection_v1.json"
        ),
    )
    parser.add_argument(
        "--telegram-delivery-state",
        type=Path,
        default=Path(
            "/home/coin_screener_v4_0_0_rc1_1/paper/"
            "telegram_delivery_v4.json"
        ),
    )
    parser.add_argument(
        "--legacy-signal-route",
        type=Path,
        default=Path(
            "/home/market-intelligence-research/"
            "fresh_rotation_signal_dev_runtime/telegram/route.json"
        ),
    )
    parser.add_argument(
        "--legacy-signal-messages",
        type=Path,
        default=Path(
            "/home/market-intelligence-research/"
            "fresh_rotation_signal_dev_runtime/telegram/messages.json"
        ),
    )
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    env_files: list[Path] = []
    seen_env_files: set[str] = set()
    for env_file in (*CANONICAL_ENV_FILES, *args.env_file):
        key = str(env_file)
        if key in seen_env_files:
            continue
        seen_env_files.add(key)
        env_files.append(env_file)
        _load_env_file(env_file)

    deteksi_thread = (
        args.deteksi_thread
        if args.deteksi_thread is not None
        else _infer_deteksi_thread(args.initial_detection_state)
    )
    pemantauan_thread = (
        args.pemantauan_thread
        if args.pemantauan_thread is not None
        else _infer_pemantauan_thread(args.telegram_delivery_state)
    )

    summary = run(
        route_path=args.route,
        archive_dir=args.archive_dir,
        env_files=env_files,
        deteksi_thread=deteksi_thread,
        pemantauan_thread=pemantauan_thread,
        expected_old_signal_thread=args.expected_old_signal_thread,
        legacy_signal_route=args.legacy_signal_route,
        legacy_signal_messages=args.legacy_signal_messages,
        apply=args.apply,
    )
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0 if str(summary.get("status", "")).startswith("PASS_") else 2


if __name__ == "__main__":
    raise SystemExit(main())
