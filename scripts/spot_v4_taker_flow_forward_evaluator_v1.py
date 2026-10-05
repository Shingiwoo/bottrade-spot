#!/usr/bin/env python3
from __future__ import annotations

"""Manual bounded runner for Spot V4 taker-flow forward evaluator V1."""

import argparse
from datetime import UTC, datetime
import importlib.util
import json
from pathlib import Path
import sys
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "screener_v33" / "spot_v4" / "taker_flow_forward_evaluator_v1.py"

DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_CAUSAL = (
    DEFAULT_RUNTIME_ROOT
    / "research"
    / "spot_v4_causal_feature_snapshot_v1"
    / "feature_snapshots.jsonl"
)
DEFAULT_A2 = (
    DEFAULT_RUNTIME_ROOT
    / "research"
    / "spot_v4_multi_horizon_outcome_dataset_v1"
    / "dataset.jsonl"
)
DEFAULT_R4_ROOT = (
    DEFAULT_RUNTIME_ROOT
    / "research"
    / "spot_v4_r4_exact_forward_outcome_adjudicator_v1"
)
DEFAULT_STATE_ROOT = (
    DEFAULT_RUNTIME_ROOT
    / "research"
    / "spot_v4_taker_flow_forward_evaluator_v1"
)


def _load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"MODULE_LOAD_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


MODEL = _load_module(MODEL_PATH, "spot_v4_taker_flow_forward_evaluator_v1_model")


def _parse_dt(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        out = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if out.tzinfo is None:
        out = out.replace(tzinfo=UTC)
    return out.astimezone(UTC)


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        raise FileNotFoundError(path)
    rows: list[dict[str, Any]] = []
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"JSONL_INVALID:{path}:{lineno}") from exc
        if not isinstance(value, Mapping):
            raise ValueError(f"JSONL_ROW_NOT_OBJECT:{path}:{lineno}")
        rows.append(dict(value))
    return rows


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return dict(value) if isinstance(value, Mapping) else {}


def _read_r4(root: Path) -> list[dict[str, Any]]:
    if not root.is_dir():
        return []

    terminals: dict[str, dict[str, Any]] = {}
    terminal_dir = root / "terminal"
    if terminal_dir.is_dir():
        for path in sorted(terminal_dir.glob("BSP-*.json")):
            row = _read_json(path)
            signal = str(row.get("signal_id") or "")
            if signal:
                terminals[signal] = row

    rows = list(terminals.values())
    current_dir = root / "current"
    if current_dir.is_dir():
        for path in sorted(current_dir.glob("BSP-*.json")):
            row = _read_json(path)
            signal = str(row.get("signal_id") or "")
            if signal and signal not in terminals:
                rows.append(row)
    return rows


def _atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)


def _atomic_jsonl(path: Path, rows: list[Mapping[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_text(
        "".join(json.dumps(dict(row), sort_keys=True) + "\n" for row in rows),
        encoding="utf-8",
    )
    tmp.replace(path)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Evaluate frozen taker-flow causal snapshots against exact existing outcomes."
    )
    parser.add_argument("--causal-snapshots", type=Path, default=DEFAULT_CAUSAL)
    parser.add_argument("--a2-outcomes", type=Path, default=DEFAULT_A2)
    parser.add_argument("--r4-root", type=Path, default=DEFAULT_R4_ROOT)
    parser.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    parser.add_argument("--activation-at", required=True)
    parser.add_argument("--evaluated-at", default=None)
    parser.add_argument("--source-git-sha", default=None)
    args = parser.parse_args()

    activation = _parse_dt(args.activation_at)
    if activation is None:
        raise SystemExit("ACTIVATION_AT_INVALID")
    evaluated = _parse_dt(args.evaluated_at) if args.evaluated_at else datetime.now(UTC)
    if evaluated is None:
        raise SystemExit("EVALUATED_AT_INVALID")

    causal = _read_jsonl(args.causal_snapshots)
    a2 = _read_jsonl(args.a2_outcomes)
    r4 = _read_r4(args.r4_root)

    result = MODEL.evaluate_forward_cohort(
        causal_snapshots=causal,
        a2_outcomes=a2,
        r4_outcomes=r4,
        activation_at=activation,
        evaluated_at=evaluated,
    )
    MODEL.validate_evaluation(result)

    rows = list(result.get("rows") or [])
    summary = {key: value for key, value in result.items() if key != "rows"}
    summary["source_git_sha"] = args.source_git_sha
    summary["source_paths"] = {
        "causal_snapshots": str(args.causal_snapshots),
        "a2_outcomes": str(args.a2_outcomes),
        "r4_root": str(args.r4_root),
    }
    summary["joined_rows_path"] = str(args.state_root / "joined_rows.jsonl")
    summary["evaluation_path"] = str(args.state_root / "evaluation.json")

    args.state_root.mkdir(parents=True, exist_ok=True)
    _atomic_jsonl(args.state_root / "joined_rows.jsonl", rows)
    _atomic_json(args.state_root / "evaluation.json", result)
    _atomic_json(args.state_root / "latest_summary.json", summary)

    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
