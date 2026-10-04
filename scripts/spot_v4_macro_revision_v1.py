#!/usr/bin/env python3
from __future__ import annotations

import argparse
from datetime import UTC, datetime
import json
from pathlib import Path

from screener_v33.spot_v4.macro_revision_v1 import (
    DEFAULT_STATE_ROOT,
    prepare_revision,
    publish_revision,
)


def _read(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise SystemExit("REVISION_INPUT_MUST_BE_OBJECT")
    return value


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate/publish immutable Weekly Macro M7 revision")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    parser.add_argument("--validate-only", action="store_true")
    parser.add_argument("--activated-at")
    args = parser.parse_args()
    row = _read(args.input)
    if args.validate_only:
        prepared = prepare_revision(row)
        print(json.dumps(prepared, indent=2, sort_keys=True))
        print("FINAL_STATUS=PASS_REVISION_VALIDATION")
        return 0
    activated = None
    if args.activated_at:
        activated = datetime.fromisoformat(args.activated_at.replace("Z", "+00:00"))
        if activated.tzinfo is None:
            activated = activated.replace(tzinfo=UTC)
    result = publish_revision(row, state_root=args.state_root, activated_at=activated)
    for key, value in result.as_dict().items():
        print(f"{key.upper()}={value}")
    print("FINAL_STATUS=PASS_REVISION_PUBLICATION")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
