#!/usr/bin/env python3
from __future__ import annotations

from datetime import UTC, datetime
import json
import os
from pathlib import Path
import tempfile
from typing import Any, Mapping

import requests

ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_custom_signal_v1")
SIGNAL_DEV_ROUTE = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_signal_dev_paper_v1/telegram/route.json"
)
TOPIC_NAME = "Custom Signal"


def _iso() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _json(path: Path, default: Any = None) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def _atomic(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as h:
        json.dump(payload, h, ensure_ascii=False, indent=2, sort_keys=True)
        h.write("\n")
        temp = Path(h.name)
    os.replace(temp, path)
    path.chmod(0o600)


def _load_env(path: Path) -> None:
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


def _token() -> str:
    for path in (
        Path("/home/coin_screener_v4_0_0_rc1_1/.env"),
        Path("/home/coin_screener_v4_0_0_rc1_1/app/.env"),
        Path("/etc/spot-v4-major-mover-telegram-v1.env"),
    ):
        _load_env(path)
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


def main() -> int:
    token = _token()
    if not token:
        raise SystemExit("TELEGRAM_TOKEN_MISSING")

    signal_dev = _json(SIGNAL_DEV_ROUTE, {})
    if not isinstance(signal_dev, Mapping) or not signal_dev.get("chat_id"):
        raise SystemExit("SIGNAL_DEV_ROUTE_MISSING")
    chat_id = str(signal_dev["chat_id"])

    route_path = ROOT / "telegram" / "route.json"
    current = _json(route_path, {})
    if isinstance(current, Mapping) and current.get("chat_id") and current.get("message_thread_id") is not None:
        if str(current.get("chat_id")) != chat_id:
            raise SystemExit("CUSTOM_SIGNAL_ROUTE_CHAT_DRIFT")
        print("FINAL_STATUS=PASS_EXISTING_CUSTOM_SIGNAL_TOPIC")
        print("TOPIC_NAME="+str(current.get("topic_name") or TOPIC_NAME))
        print("CHAT_ID="+chat_id)
        print("MESSAGE_THREAD_ID="+str(current["message_thread_id"]))
        return 0

    response = requests.post(
        f"https://api.telegram.org/bot{token}/createForumTopic",
        json={"chat_id": chat_id, "name": TOPIC_NAME},
        timeout=15,
    )
    body = response.json()
    if not response.ok or not body.get("ok"):
        raise SystemExit("CREATE_FORUM_TOPIC_FAILED:" + str(body.get("description") or response.status_code))
    result = body.get("result") or {}
    thread_id = result.get("message_thread_id")
    if thread_id is None:
        raise SystemExit("CUSTOM_SIGNAL_THREAD_ID_MISSING")

    route = {
        "model": "SPOT_V4_CUSTOM_SIGNAL_TELEGRAM_ROUTE_V1",
        "schema_version": "1.0.0",
        "topic_name": TOPIC_NAME,
        "chat_id": chat_id,
        "message_thread_id": int(thread_id),
        "source": "SIGNAL_DEV_CHAT_NEW_CUSTOM_SIGNAL_TOPIC",
        "signal_dev_topic_reused": False,
        "signal_dev_evaluation_mixed": False,
        "created_at": _iso(),
    }
    _atomic(route_path, route)

    print("FINAL_STATUS=PASS_CREATED_CUSTOM_SIGNAL_TOPIC")
    print("TOPIC_NAME="+TOPIC_NAME)
    print("CHAT_ID="+chat_id)
    print("MESSAGE_THREAD_ID="+str(thread_id))
    print("SIGNAL_DEV_TOPIC_REUSED=NO")
    print("SIGNAL_DEV_EVALUATION_MIXED=NO")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
