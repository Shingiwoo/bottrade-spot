#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any, Mapping

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from screener_v33.spot_v4.p3_expected_move_capture_alignment_v1 import build_alignment

APP_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_A4 = APP_ROOT / "research/spot_v4_a4_exact_strategy_profile_integration_v2/overlay.jsonl"
DEFAULT_R41 = APP_ROOT / "research/spot_v4_r4_1_target_depth_profile_evidence_v1"
DEFAULT_OUT = APP_ROOT / "research/spot_v4_p3_expected_move_capture_alignment_v1"


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, Mapping):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return dict(value)


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        value = json.loads(line)
        if isinstance(value, Mapping):
            out.append(dict(value))
    return out


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--a4", type=Path, default=DEFAULT_A4)
    p.add_argument("--r4-1-root", dest="r41", type=Path, default=DEFAULT_R41)
    p.add_argument("--output-root", type=Path, default=DEFAULT_OUT)
    args = p.parse_args()

    registrations = [
        load_json(path)
        for path in sorted((args.r41 / "registrations").glob("BSP-*.json"))
    ]
    result = build_alignment(
        a4_rows=load_jsonl(args.a4),
        registrations=registrations,
        evaluations=load_jsonl(args.r41 / "evaluation_dataset.jsonl"),
    )
    args.output_root.mkdir(parents=True, exist_ok=True)
    (args.output_root / "alignment.jsonl").write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in result["rows"]),
        encoding="utf-8",
    )
    (args.output_root / "latest_summary.json").write_text(
        json.dumps(result["summary"], indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(result["summary"], indent=2, sort_keys=True))
    return 0 if result["summary"]["integrity_failure_count"] == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
