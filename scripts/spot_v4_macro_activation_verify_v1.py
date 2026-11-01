#!/usr/bin/env python3
from __future__ import annotations

import argparse
from datetime import UTC, datetime
import json
from pathlib import Path

from screener_v33.spot_v4.macro_activation_verifier_v1 import (
    authorize_canary,
    automation_activation_tick,
    publish_candidate,
    verify_activation,
)

DEFAULT_STATE_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_weekly_macro_context_v1")


def _read(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise SystemExit(f"JSON_OBJECT_REQUIRED:{path}")
    return value


def _write(value: dict) -> None:
    print(json.dumps(value, sort_keys=True, ensure_ascii=False))


def _now(raw: str | None) -> datetime:
    if raw:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    return datetime.now(UTC)


def main() -> int:
    parser = argparse.ArgumentParser(description="Weekly Macro M9D guarded activation verifier")
    sub = parser.add_subparsers(dest="command", required=True)

    auth = sub.add_parser("authorize-canary")
    auth.add_argument("--candidate", type=Path, required=True)
    auth.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    auth.add_argument("--authorized-at")
    auth.add_argument("--operator-reference", required=True)

    pub = sub.add_parser("publish-candidate")
    pub.add_argument("--candidate", type=Path, required=True)
    pub.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    pub.add_argument("--now")
    pub.add_argument("--auto-publish", action="store_true")

    verify = sub.add_parser("verify")
    verify.add_argument("--activation-receipt", type=Path, required=True)
    verify.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    verify.add_argument("--now")
    verify.add_argument("--live-root", type=Path)
    verify.add_argument("--umc-state", type=Path)
    verify.add_argument("--allow-loopback-fetch", action="store_true")
    verify.add_argument("--persist", action="store_true")

    tick = sub.add_parser("tick")
    tick.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    tick.add_argument("--week-id", required=True)
    tick.add_argument("--now")
    tick.add_argument("--auto-publish", action="store_true")
    tick.add_argument("--no-loopback-fetch", action="store_true")
    tick.add_argument("--no-auto-rollback", action="store_true")

    args = parser.parse_args()

    if args.command == "authorize-canary":
        _write(authorize_canary(
            _read(args.candidate),
            state_root=args.state_root,
            authorized_at=_now(args.authorized_at),
            operator_reference=args.operator_reference,
        ))
        return 0
    if args.command == "publish-candidate":
        _write(publish_candidate(
            _read(args.candidate),
            state_root=args.state_root,
            now=_now(args.now),
            auto_publish_enabled=args.auto_publish,
        ))
        return 0
    if args.command == "verify":
        _write(verify_activation(
            state_root=args.state_root,
            activation_receipt=_read(args.activation_receipt),
            now=_now(args.now),
            live_root=_read(args.live_root) if args.live_root else None,
            umc_state_path=args.umc_state,
            allow_loopback_fetch=args.allow_loopback_fetch,
            persist=args.persist,
        ))
        return 0

    _write(automation_activation_tick(
        state_root=args.state_root,
        expected_week_id=args.week_id,
        now=_now(args.now),
        auto_publish_enabled=args.auto_publish,
        allow_loopback_fetch=not args.no_loopback_fetch,
        auto_rollback_hard_failure=not args.no_auto_rollback,
    ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
