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

from screener_v33.spot_v4.a4_exact_strategy_profile_integration_v2 import build_overlay

APP_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_R3 = APP_ROOT / "research/spot_v4_r3_strategy_owner_v2/forward_owners.jsonl"
DEFAULT_R41 = APP_ROOT / "research/spot_v4_r4_1_target_depth_profile_evidence_v1"
DEFAULT_A32 = APP_ROOT / "research/spot_v4_a3_2_expected_move_calibration_v1"
DEFAULT_OUT = APP_ROOT / "research/spot_v4_a4_exact_strategy_profile_integration_v2"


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
    p.add_argument("--r3", type=Path, default=DEFAULT_R3)
    p.add_argument("--r4-1-root", dest="r41", type=Path, default=DEFAULT_R41)
    p.add_argument("--a3-2-root", dest="a32", type=Path, default=DEFAULT_A32)
    p.add_argument("--output-root", type=Path, default=DEFAULT_OUT)
    args = p.parse_args()

    registrations = [
        load_json(path)
        for path in sorted((args.r41 / "registrations").glob("BSP-*.json"))
    ]
    result = build_overlay(
        registrations=registrations,
        r3_owners=load_jsonl(args.r3),
        a3_cells=load_jsonl(args.a32 / "cell_calibration.jsonl"),
        a3_summary=load_json(args.a32 / "summary.json"),
        r41_evaluations=load_jsonl(args.r41 / "evaluation_dataset.jsonl"),
    )
    args.output_root.mkdir(parents=True, exist_ok=True)
    (args.output_root / "overlay.jsonl").write_text(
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
