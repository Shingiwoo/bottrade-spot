#!/usr/bin/env python3
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from typing import Any, Mapping

MODEL = "SPOT_V4_EPLR_FAILURE_ATTRIBUTION_V1_SCORE"
SCHEMA_VERSION = "1.0.0"
APP_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/app")
ROOT = Path(__file__).resolve().parents[1]
FORENSIC_PATH = ROOT / "scripts" / "spot_v4_entry_timing_forensic_v1.py"

EXPECTED_FORENSIC_SHA = "d64dd00fe96d536013800bc41198f881a1648b651b2ec35a0f96e6c56c6efaf7"
EXPECTED_PREREG_FILE_SHA = "4846621744d6ce43d721ff52b81c89f44155449bcbc8f72252901cffea261ddd"
EXPECTED_PREREG_DATASET_SHA = "222bd67d91ed708a720e771969f75c5a4c8eecbf87cd5be55a06e46ba8058d61"
EXPECTED_TRACK_C_SCORE_FILE_SHA = "fb20b4133c31d929cc6b18904923e4067605aaf2a501e19194a3f75463c37f64"
EXPECTED_TRACK_C_SCORE_DATASET_SHA = "4996e33294fcd573fbb548d5bc94d178d4f7825ba32c4fdec889ddc4d92da160"

PREREG_COMMIT = "29e1329e84c7028ed8c9ffdeb78221e65f00c8d9"

SAFETY = {
    "authority": "RETROSPECTIVE_RESEARCH_ONLY",
    "execution_effect": "NONE",
    "classifier_created": False,
    "profile_promotion": False,
    "production_repair": False,
    "runtime_mutation": False,
    "new_shadow": False,
    "ready_mutation": False,
    "telegram_mutation": False,
    "be_mutation": False,
    "live_order_change": False,
    "early_setup_v1_1_backfill": False,
}


def canonical_json(value: Any) -> str:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str
    )


def semantic_sha(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def file_sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, Mapping):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return dict(value)


def ts(value: Any) -> datetime:
    if isinstance(value, datetime):
        parsed = value
    elif hasattr(value, "to_pydatetime"):
        parsed = value.to_pydatetime()
    else:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def iso(value: Any) -> str:
    return ts(value).isoformat().replace("+00:00", "Z")


def _load_forensic():
    if file_sha(FORENSIC_PATH) != EXPECTED_FORENSIC_SHA:
        raise ValueError("FORENSIC_SOURCE_SHA_DRIFT")
    spec = importlib.util.spec_from_file_location("spot_v4_entry_timing_forensic_v1_pinned", FORENSIC_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError("FORENSIC_IMPORT_SPEC_FAILED")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    if float(module.DEFAULT_POST_STOP_LOOKAHEAD_HOURS) != 48.0:
        raise ValueError("FORENSIC_POST_STOP_WINDOW_DRIFT")
    if float(module.DEFAULT_DIRECTION_RECOVERY_FLOOR_PCT) != 2.0:
        raise ValueError("FORENSIC_RECOVERY_FLOOR_DRIFT")
    return module


def _load_client():
    if str(APP_ROOT) not in sys.path:
        sys.path.insert(0, str(APP_ROOT))
    from screener_v33.client import BinancePublicClient
    return BinancePublicClient()


def _closed_post_stop_bars(frame: Any, stop_at: datetime, evaluation_end: datetime) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if frame is None:
        return rows
    for raw in frame.to_dict(orient="records"):
        open_at = ts(raw.get("open_time"))
        close_at = ts(raw.get("close_time"))
        if open_at <= stop_at or close_at > evaluation_end:
            continue
        try:
            high = float(raw.get("high"))
            low = float(raw.get("low"))
            close = float(raw.get("close"))
        except (TypeError, ValueError):
            continue
        rows.append(
            {
                "open_time": iso(open_at),
                "close_time": iso(close_at),
                "high": high,
                "low": low,
                "close": close,
            }
        )
    rows.sort(key=lambda row: row["open_time"])
    return rows


def _recovery_probe(
    plan: Mapping[str, Any],
    outcome: Mapping[str, Any],
    *,
    observed_at: datetime,
    client: Any,
) -> dict[str, Any]:
    stop_at = ts(outcome["event_at"])
    window_end = stop_at + timedelta(hours=48)
    evaluation_end = min(observed_at, window_end)
    frame = client.get_klines_between(
        str(plan["symbol"]),
        "5m",
        stop_at,
        evaluation_end,
        limit=1000,
    )
    bars = _closed_post_stop_bars(frame, stop_at, evaluation_end)
    tp1 = float(plan["tp1_price"])
    entry = float(plan["entry_reference"])

    hit_at = None
    max_high = None
    for row in bars:
        high = float(row["high"])
        max_high = high if max_high is None else max(max_high, high)
        if hit_at is None and high >= tp1:
            hit_at = row["close_time"]

    mfe_pct = (
        round((max_high / entry - 1.0) * 100.0, 6)
        if max_high is not None and entry > 0
        else None
    )
    delay_min = (
        round((ts(hit_at) - stop_at).total_seconds() / 60.0, 6)
        if hit_at is not None
        else None
    )
    return {
        "stop_at": iso(stop_at),
        "window_end": iso(window_end),
        "evaluation_end": iso(evaluation_end),
        "window_complete": observed_at >= window_end,
        "bar_count": len(bars),
        "market_evidence_sha256": semantic_sha(bars),
        "original_tp1_hit_after_stop": hit_at is not None,
        "original_tp1_hit_after_stop_at": hit_at,
        "minutes_stop_to_original_tp1": delay_min,
        "max_high_after_stop": max_high,
        "post_stop_mfe_pct_from_frozen_entry": mfe_pct,
    }


def score(
    prereg_path: Path,
    track_c_score_path: Path,
    *,
    observed_at: Any,
    client: Any,
) -> dict[str, Any]:
    if file_sha(prereg_path) != EXPECTED_PREREG_FILE_SHA:
        raise ValueError("PREREG_FILE_SHA_DRIFT")
    if file_sha(track_c_score_path) != EXPECTED_TRACK_C_SCORE_FILE_SHA:
        raise ValueError("TRACK_C_SCORE_FILE_SHA_DRIFT")
    prereg = load_json(prereg_path)
    track_c = load_json(track_c_score_path)
    if prereg.get("dataset_sha256") != EXPECTED_PREREG_DATASET_SHA:
        raise ValueError("PREREG_DATASET_SHA_DRIFT")
    if track_c.get("dataset_sha256") != EXPECTED_TRACK_C_SCORE_DATASET_SHA:
        raise ValueError("TRACK_C_SCORE_DATASET_SHA_DRIFT")

    forensic = _load_forensic()
    observed = ts(observed_at)
    outcome_by_id = {
        str(row.get("entry_plan_id")): row
        for row in track_c.get("rows") or []
        if isinstance(row, Mapping)
    }

    rows: list[dict[str, Any]] = []
    for frozen in prereg.get("rows") or []:
        plan_id = str(frozen["entry_plan_id"])
        outcome = outcome_by_id.get(plan_id)
        if outcome is None:
            raise ValueError(f"TRACK_C_OUTCOME_MISSING:{plan_id}")
        if outcome.get("planner_admissible") is not True:
            raise ValueError(f"TRACK_C_ADMISSION_DRIFT:{plan_id}")

        state = str(outcome.get("state") or "")
        recovery = None

        if state == "TP1_FIRST":
            classified = forensic.classify_signal(
                canonical_outcome=state,
                post_stop_tp1_hit=False,
                post_stop_mfe_pct=None,
                post_stop_window_complete=False,
                direction_recovery_floor_pct=2.0,
            )
        elif state == "STOP_FIRST":
            recovery = _recovery_probe(
                frozen,
                outcome,
                observed_at=observed,
                client=client,
            )
            classified = forensic.classify_signal(
                canonical_outcome=state,
                post_stop_tp1_hit=bool(recovery["original_tp1_hit_after_stop"]),
                post_stop_mfe_pct=recovery["post_stop_mfe_pct_from_frozen_entry"],
                post_stop_window_complete=bool(recovery["window_complete"]),
                direction_recovery_floor_pct=2.0,
            )
        elif state.startswith("AMBIGUOUS"):
            classified = {
                "classification": "AMBIGUOUS_NO_DECISION",
                "recommended_action": "FAIL_CLOSED_NO_DIRECTION_OR_TIMING_CONCLUSION",
                "reason_codes": [state],
            }
        else:
            classified = {
                "classification": "OPEN_NO_DECISION",
                "recommended_action": "KEEP_OPEN_OUT_OF_WIN_LOSS_DENOMINATOR",
                "reason_codes": [state or "UNKNOWN"],
            }

        rows.append(
            {
                **dict(frozen),
                "track_c_state": state,
                "track_c_event_at": outcome.get("event_at"),
                "track_c_horizon_complete": outcome.get("horizon_complete"),
                "post_stop_recovery": recovery,
                **classified,
            }
        )

    if len(rows) != 10:
        raise ValueError(f"ATTRIBUTION_ROW_COUNT_CHANGED:{len(rows)}")

    classes = Counter(str(row["classification"]) for row in rows)
    stop_rows = [row for row in rows if row["track_c_state"] == "STOP_FIRST"]
    result: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "observed_at": iso(observed),
        "preregistration": {
            "commit": PREREG_COMMIT,
            "file_sha256": EXPECTED_PREREG_FILE_SHA,
            "dataset_sha256": EXPECTED_PREREG_DATASET_SHA,
        },
        "forensic_source_sha256": EXPECTED_FORENSIC_SHA,
        "track_c_score": {
            "file_sha256": EXPECTED_TRACK_C_SCORE_FILE_SHA,
            "dataset_sha256": EXPECTED_TRACK_C_SCORE_DATASET_SHA,
        },
        "summary": {
            "row_count": len(rows),
            "track_c_state_counts": dict(sorted(Counter(str(row["track_c_state"]) for row in rows).items())),
            "classification_counts": dict(sorted(classes.items())),
            "stop_first_count": len(stop_rows),
            "stop_recovered_original_tp1_count": sum(
                bool((row.get("post_stop_recovery") or {}).get("original_tp1_hit_after_stop"))
                for row in stop_rows
            ),
            "stop_complete_48h_window_count": sum(
                bool((row.get("post_stop_recovery") or {}).get("window_complete"))
                for row in stop_rows
            ),
            "direction_failure_candidate_count": classes.get("DIRECTION_FAILURE_CANDIDATE", 0),
            "repair_late_or_tight_execution_count": classes.get("REPAIR_LATE_OR_TIGHT_EXECUTION", 0),
            "unresolved_direction_or_execution_count": classes.get("UNRESOLVED_DIRECTION_OR_EXECUTION", 0),
            "promotion_authorized": False,
        },
        "rows": rows,
        **SAFETY,
    }
    result["dataset_sha256"] = semantic_sha(
        {key: value for key, value in result.items() if key != "dataset_sha256"}
    )
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--preregister", type=Path, required=True)
    parser.add_argument("--track-c-score", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--observed-at", required=True)
    args = parser.parse_args()
    result = score(
        args.preregister,
        args.track_c_score,
        observed_at=args.observed_at,
        client=_load_client(),
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({"dataset_sha256": result["dataset_sha256"], "summary": result["summary"]}, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
