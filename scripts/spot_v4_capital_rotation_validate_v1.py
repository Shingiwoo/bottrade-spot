#!/usr/bin/env python3
from __future__ import annotations

"""Produce Capital Rotation V1 fixture + independent holdout validation artifacts."""

import argparse
from datetime import UTC, date, datetime, timedelta
import json
import os
from pathlib import Path
import sys
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screener_v33.spot_v4.capital_rotation_validation_v1 import (
    DECISION_AUTHORITY,
    EXECUTION_EFFECT,
    MODEL,
    SCHEMA_VERSION,
    build_fixture_validation,
    build_holdout_validation,
    load_klines,
)

DEFAULT_DATA_ROOT = Path("/mnt/bottrade-data")
DEFAULT_REPLAY_REL = Path("market/binance/spot/capital_rotation_v1/replay")
DEFAULT_FIXTURE = ROOT / "config/spot_v4_capital_rotation_fixture_cohort_v1.json"
DEFAULT_OUTPUT = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_capital_rotation_v1/validation"
)


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, Mapping):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return dict(value)


def atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False, default=str)
        + "\n",
        encoding="utf-8",
    )
    os.replace(tmp, path)


def mature_holdout_end(data_root: Path) -> date:
    btc = load_klines(data_root, symbol="BTCUSDT", interval="1h")
    if not btc:
        raise RuntimeError("BTC_1H_HISTORY_REQUIRED")
    mature_ms = btc[-1].close_time_ms - 72 * 60 * 60 * 1000
    return datetime.fromtimestamp(mature_ms / 1000.0, tz=UTC).date()


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=MODEL)
    p.add_argument("--data-root", type=Path, default=DEFAULT_DATA_ROOT)
    p.add_argument("--replay-root", type=Path)
    p.add_argument("--fixture-config", type=Path, default=DEFAULT_FIXTURE)
    p.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT)
    p.add_argument("--holdout-start", type=date.fromisoformat, default=date(2026, 7, 1))
    p.add_argument("--holdout-end", type=date.fromisoformat)
    return p


def main() -> int:
    args = parser().parse_args()
    replay_root = args.replay_root or (args.data_root / DEFAULT_REPLAY_REL)
    end = args.holdout_end or mature_holdout_end(args.data_root)
    if end < args.holdout_start:
        raise SystemExit("HOLDOUT_NOT_MATURE")

    fixture_config = load_json(args.fixture_config)
    fixture = build_fixture_validation(
        data_root=args.data_root,
        fixture_config=fixture_config,
    )
    holdout = build_holdout_validation(
        data_root=args.data_root,
        replay_root=replay_root,
        holdout_start=args.holdout_start,
        holdout_end=end,
    )

    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "plan_10_fixture_validation": {
            "status": "PASS_RESEARCH_FIXTURE_VALIDATION",
            "fixture_count": fixture["counts"]["fixtures"],
            "micro_data_available": fixture["counts"]["micro_data_available"],
            "pre_reference_micro_capture": fixture["counts"][
                "pre_reference_micro_capture"
            ],
            "pre_reference_micro_capture_rate_pct": fixture[
                "pre_reference_micro_capture_rate_pct"
            ],
            "derivatives_status": "EXPLICIT_UNAVAILABLE_IN_FIXTURE_DATASET",
            "threshold_tuning_allowed": False,
        },
        "plan_11_holdout_validation": {
            "status": "PASS_MEASUREMENT_NOT_PROMOTABLE",
            "holdout_start": holdout["holdout_start"],
            "holdout_end": holdout["holdout_end"],
            "detection_count": holdout["detections"]["count"],
            "plus_5_hit_rate_pct": holdout["detections"]["plus_5_hit_rate_pct"],
            "plus_10_hit_rate_pct": holdout["detections"]["plus_10_hit_rate_pct"],
            "plus_20_hit_rate_pct": holdout["detections"]["plus_20_hit_rate_pct"],
            "false_rotation_no_plus_5_rate_pct": holdout["detections"][
                "false_rotation_no_plus_5_rate_pct"
            ],
            "median_mfe_72h_pct": holdout["detections"]["median_mfe_72h_pct"],
            "median_mae_72h_pct": holdout["detections"]["median_mae_72h_pct"],
            "plus_10_episode_recall_pct": holdout["recall"][
                "plus_10_episode_recall_pct"
            ],
            "median_lead_to_plus_10_min": holdout["recall"][
                "median_lead_to_plus_10_min"
            ],
            "promotion_review": holdout["promotion_review"],
        },
        "promotion_status": "BLOCKED_SHADOW_ONLY",
        "promotion_blocked_reasons": holdout["promotion_review"]["blocked_reasons"],
    }

    atomic_json(args.output_root / "fixtures_latest.json", fixture)
    atomic_json(args.output_root / "holdout_latest.json", holdout)
    atomic_json(args.output_root / "summary.json", summary)

    print(f"MODEL={MODEL}")
    print(f"FIXTURES={fixture['counts']['fixtures']}")
    print(
        "FIXTURE_MICRO_CAPTURE_RATE_PCT="
        f"{fixture['pre_reference_micro_capture_rate_pct']}"
    )
    print(f"HOLDOUT_START={holdout['holdout_start']}")
    print(f"HOLDOUT_END={holdout['holdout_end']}")
    print(f"DETECTIONS={holdout['detections']['count']}")
    print(f"PLUS_5_HIT_RATE_PCT={holdout['detections']['plus_5_hit_rate_pct']}")
    print(f"PLUS_10_HIT_RATE_PCT={holdout['detections']['plus_10_hit_rate_pct']}")
    print(f"PLUS_20_HIT_RATE_PCT={holdout['detections']['plus_20_hit_rate_pct']}")
    print(
        "FALSE_ROTATION_NO_PLUS_5_RATE_PCT="
        f"{holdout['detections']['false_rotation_no_plus_5_rate_pct']}"
    )
    print(f"MEDIAN_MFE_72H_PCT={holdout['detections']['median_mfe_72h_pct']}")
    print(f"MEDIAN_MAE_72H_PCT={holdout['detections']['median_mae_72h_pct']}")
    print(
        "PLUS_10_EPISODE_RECALL_PCT="
        f"{holdout['recall']['plus_10_episode_recall_pct']}"
    )
    print(
        "MEDIAN_LEAD_TO_PLUS_10_MIN="
        f"{holdout['recall']['median_lead_to_plus_10_min']}"
    )
    print("PROMOTION_STATUS=BLOCKED_SHADOW_ONLY")
    print(f"OUTPUT={args.output_root / 'summary.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
