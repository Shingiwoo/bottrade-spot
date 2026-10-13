#!/usr/bin/env python3
"""User-owned, isolated research shadow runner. No imports from trading runtime."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import fcntl

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from screener_v33.spot_v4.public_social_source_radar_v1 import (
    MODEL, build_snapshot, collect_snapshot, render_operator_brief, utc_iso,
)

DEFAULT = Path("/mnt/spot/ext/tmp/spot-social-source-radar-v1")


def read_object(path: Path) -> dict:
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
        return obj if isinstance(obj, dict) else {}
    except (OSError, ValueError):
        return {}


def write_atomic(path: Path, obj: dict) -> None:
    tmp = path.with_name("." + path.name + f".{os.getpid()}.tmp")
    try:
        tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--state-root", type=Path, default=DEFAULT)
    parser.add_argument("--fixture-json", type=Path, help="Offline test-only sample claims array")
    args = parser.parse_args()
    path = args.state_root
    path.mkdir(parents=True, exist_ok=True, mode=0o750)
    with (path / ".runner.lock").open("w") as lock:
        try:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("SOCIAL_RADAR=SKIP_ALREADY_RUNNING")
            return 0
        old = read_object(path / "latest.json")
        if args.fixture_json:
            payload = json.loads(args.fixture_json.read_text(encoding="utf-8"))
            data = build_snapshot(payload, [], previous=old)
        else:
            data = collect_snapshot(previous=old)
        write_atomic(path / "latest.json", data)
        text = render_operator_brief(data)
        (path / "latest_brief.md").write_text(text, encoding="utf-8")
        status = {
            "model": MODEL, "as_of_utc": data["as_of_utc"],
            "sources_configured": data["sources_configured"],
            "index_available": data["sources_index_available"],
            "claim_count": data["claim_count"],
            "new_claim_count": data["new_claim_count"],
            "stories": data["story_count"],
            "new_material_claims": data["material_new_claim_count"],
            "verified_primary": data["verified_primary_count"],
            "view_changes_verified": len(data["verified_view_changes"]),
            "status": "INDEX_DISCOVERY_ONLY" if data["sources_index_available"] else "UNAVAILABLE",
            "decision_authority": "NONE", "execution_effect": "NONE",
        }
        write_atomic(path / "latest_summary.json", status)
        print("SOCIAL_RADAR=" + json.dumps(status, ensure_ascii=False))
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
