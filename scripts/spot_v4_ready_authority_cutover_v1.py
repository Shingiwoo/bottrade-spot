#!/usr/bin/env python3
from __future__ import annotations

"""Explicit Phase-8D READY authority activation utility.

Writing the shared authority file is the atomic cutover action. Deployment of
code alone does not transfer authority.
"""

import argparse
import json
import os
from pathlib import Path
from typing import Any

from screener_v33.spot_v4.ready_authority_cutover_v1 import (
    DEFAULT_STATE_ROOT,
    make_authority_state,
    validate_authority_state,
)


def _read(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return dict(payload) if isinstance(payload, dict) else None


def _atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    with tmp.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, sort_keys=True, indent=2)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    parser.add_argument("--activate", action="store_true")
    parser.add_argument("--cutover-at")
    parser.add_argument("--deployed-source-sha")
    parser.add_argument("--status", action="store_true")
    args = parser.parse_args()

    path = args.state_root / "authority.json"
    existing = _read(path)

    if args.status and not args.activate:
        print(json.dumps({
            "path": str(path),
            "exists": path.is_file(),
            "authority": validate_authority_state(existing),
        }, ensure_ascii=False, sort_keys=True))
        return 0

    if not args.activate:
        raise SystemExit("--activate or --status is required")
    if not args.cutover_at:
        raise SystemExit("--cutover-at is required with --activate")
    if not args.deployed_source_sha:
        raise SystemExit("--deployed-source-sha is required with --activate")

    wanted = make_authority_state(
        cutover_at=args.cutover_at,
        deployed_source_sha=args.deployed_source_sha,
    )

    if path.is_file():
        current = validate_authority_state(existing)
        if current is None:
            raise RuntimeError("READY_AUTHORITY_EXISTING_STATE_INVALID")
        immutable_fields = (
            "cutover_at",
            "active_ready_owner",
            "superseded_ready_owner",
            "deployed_source_sha",
        )
        if any(str(current.get(k)) != str(wanted.get(k)) for k in immutable_fields):
            raise RuntimeError("READY_AUTHORITY_CONFLICTING_ACTIVATION_FORBIDDEN")
        print(json.dumps({
            "status": "NOOP_ALREADY_ACTIVE",
            "path": str(path),
            "authority": current,
        }, ensure_ascii=False, sort_keys=True))
        return 0

    _atomic_json(path, wanted)
    check = validate_authority_state(_read(path))
    if check is None:
        raise RuntimeError("READY_AUTHORITY_POST_WRITE_VALIDATION_FAILED")

    print(json.dumps({
        "status": "ACTIVATED",
        "path": str(path),
        "authority": check,
    }, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
