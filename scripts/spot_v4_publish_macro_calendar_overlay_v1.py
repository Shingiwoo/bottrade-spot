#!/usr/bin/env python3
"""Publish an immutable approved W41 macro calendar overlay; no trading effects.

Defaults to PREVIEW. Explicit --publish is required to modify the overlay
pointer. Never rewrites macro_baseline_active.json, macro_revision_active.json,
baseline content, or the active M7 revision.
"""
from __future__ import annotations

import argparse
from datetime import UTC, datetime
import json
from pathlib import Path

from screener_v33.spot_v4.macro_event_dispatcher_v1 import load_active_baseline
from screener_v33.spot_v4.macro_revision_v1 import _active_revision, validate_revision
from screener_v33.spot_v4.macro_calendar_overlay_v1 import (
    prepare_overlay_from_review, publish_overlay,
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--state-root", type=Path, required=True)
    parser.add_argument("--review-file", type=Path, required=True)
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()

    root = args.state_root
    baseline = load_active_baseline(root)
    if baseline is None:
        raise RuntimeError("ACTIVE_BASELINE_REQUIRED")
    revision = _active_revision(root)
    if revision is None:
        raise RuntimeError("ACTIVE_REVISION_REQUIRED")
    revision = validate_revision(revision, baseline=baseline, require_content_hash=True)
    review = json.loads(args.review_file.read_text(encoding="utf-8"))
    overlay = prepare_overlay_from_review(
        review, baseline=baseline, revision=revision,
        published_at=datetime.now(UTC),
    )
    result = {
        "mode": "PUBLISH" if args.publish else "PREVIEW",
        "baseline_id": overlay["baseline_id"],
        "baseline_content_hash": overlay["baseline_content_hash"],
        "revision_id": overlay["revision_id"],
        "revision_content_hash": overlay["revision_content_hash"],
        "calendar_overlay_hash": overlay["content_hash"],
        "scheduled_events": [
            {"event_id": e["event_id"], "release_time_wib": e["release_time_wib"]}
            for e in overlay["scheduled_events"]
        ],
        "decision_authority": "NONE",
        "ready_effect": "NONE",
        "execution_effect": "NONE",
    }
    if args.publish:
        result["pointer"] = publish_overlay(
            overlay, state_root=root, baseline=baseline, revision=revision,
        )
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())