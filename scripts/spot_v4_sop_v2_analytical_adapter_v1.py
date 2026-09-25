#!/usr/bin/env python3
from __future__ import annotations

"""Build SOP_ANALYSIS_DATA_PACKET_V2 and enrich it with S1 A3 research evidence.

The base packet still performs live/public data collection. S1 itself reads only
frozen F2 PRECALIBRATION predictions and never reads A2 outcomes.
"""

import argparse
from datetime import UTC, datetime, timedelta, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]
BASE_RUNNER_PATH = ROOT / "scripts" / "spot_v4_sop_analysis_data_packet_v2.py"
BASE_MODEL_PATH = ROOT / "screener_v33" / "spot_v4" / "sop_analysis_data_packet_v2.py"
ADAPTER_PATH = ROOT / "screener_v33" / "spot_v4" / "sop_v2_analytical_adapter_v1.py"

DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_RESEARCH_ROOT = DEFAULT_RUNTIME_ROOT / "research"
DEFAULT_DISCOVERY = Path("/home/market-intelligence-research/fresh_rotation_top10_latest.json")
DEFAULT_WEB_ADAPTER = DEFAULT_RUNTIME_ROOT / "presentation" / "current" / "spot_v4_web" / "adapter.py"
DEFAULT_F2_ROOT = DEFAULT_RESEARCH_ROOT / "spot_v4_expected_move_research_v1"
WIB = timezone(timedelta(hours=7))


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"MODULE_LOAD_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


BASE_RUNNER = _load(BASE_RUNNER_PATH, "sop_v2_packet_base_runner_for_s1")
BASE_MODEL = _load(BASE_MODEL_PATH, "sop_v2_packet_base_model_for_s1")
ADAPTER = _load(ADAPTER_PATH, "sop_v2_analytical_adapter_v1_model")


def _resolve_f2_dataset(root: Path, explicit: Path | None) -> Path:
    if explicit is not None:
        if not explicit.is_file():
            raise RuntimeError(f"A3_DATASET_NOT_FOUND:{explicit}")
        return explicit
    frozen = root / "frozen"
    candidates = sorted(frozen.glob("*/expected_move.jsonl")) if frozen.is_dir() else []
    if not candidates:
        raise RuntimeError(f"A3_DATASET_NOT_FOUND:{frozen}")
    return candidates[-1]


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise RuntimeError(f"SOURCE_INVALID:{path}:{exc}") from exc
    if not isinstance(value, dict):
        raise RuntimeError(f"SOURCE_NOT_OBJECT:{path}")
    return value


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise RuntimeError(f"SOURCE_UNAVAILABLE:{path}:{exc}") from exc
    for line in lines:
        if not line.strip():
            continue
        value = json.loads(line)
        if not isinstance(value, Mapping):
            raise RuntimeError(f"SOURCE_ROW_NOT_OBJECT:{path}")
        rows.append(dict(value))
    return rows


def _write(path: Path | None, payload: Mapping[str, Any]) -> None:
    text = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False, default=str) + "\n"
    if path is None:
        print(text, end="")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build SOP V2 packet enriched with frozen A3 PRECALIBRATION research evidence."
    )
    parser.add_argument("view", choices=("symbol",))
    parser.add_argument("--symbol", required=True)
    parser.add_argument("--research-root", type=Path, default=DEFAULT_RESEARCH_ROOT)
    parser.add_argument("--discovery", type=Path, default=DEFAULT_DISCOVERY)
    parser.add_argument("--web-adapter", type=Path, default=DEFAULT_WEB_ADAPTER)
    parser.add_argument("--f2-root", type=Path, default=DEFAULT_F2_ROOT)
    parser.add_argument("--f2-dataset", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--no-unified-bs", action="store_true")
    args = parser.parse_args()

    web_snapshot = None
    source_errors: list[dict[str, Any]] = []
    if not args.no_unified_bs:
        try:
            web_snapshot = BASE_RUNNER._load_adapter_snapshot(
                research_root=args.research_root,
                discovery_path=args.discovery,
                web_adapter_path=args.web_adapter,
            )
        except Exception as exc:
            source_errors.append({
                "source": "unified_bs.web_snapshot",
                "error_type": type(exc).__name__,
                "error": str(exc)[:500],
            })

    live_data, live_errors = BASE_RUNNER.collect_live_data(args.symbol, web_snapshot)
    source_errors.extend(live_errors)
    now = datetime.now(UTC)
    base_packet = BASE_MODEL.build_packet(
        symbol=args.symbol,
        live_data=live_data,
        web_snapshot=web_snapshot,
        generated_at=now.isoformat().replace("+00:00", "Z"),
        generated_at_wib=now.astimezone(WIB).isoformat(),
        source_errors=source_errors,
    )
    BASE_MODEL.validate_packet(base_packet)

    dataset_path = _resolve_f2_dataset(args.f2_root, args.f2_dataset)
    summary_path = dataset_path.parent / "summary.json"
    summary = _read_json(summary_path)
    a3_rows = _read_jsonl(dataset_path)
    dataset_sha = hashlib.sha256(dataset_path.read_bytes()).hexdigest()

    packet = ADAPTER.apply_adapter(
        packet=base_packet,
        a3_rows=a3_rows,
        a3_summary=summary,
        a3_dataset_sha256=dataset_sha,
    )
    BASE_MODEL.validate_packet(packet)
    ADAPTER.validate_adapted_packet(packet)
    _write(args.output, packet)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
