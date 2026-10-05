#!/usr/bin/env python3
from __future__ import annotations

"""Refresh Capital Rotation V1 shadow/UI artifacts from frozen memory + live Sonar."""

import argparse
from datetime import UTC, datetime
import json
import os
from pathlib import Path
import sys
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screener_v33.spot_v4.capital_rotation_live_context_v1 import build_live_context
from screener_v33.spot_v4.capital_rotation_sector_map_v1 import build_sector_map
from screener_v33.spot_v4.capital_rotation_shadow_v1 import (
    DECISION_AUTHORITY,
    EXECUTION_EFFECT,
    MODEL,
    build_shadow_snapshot,
    project_ui_files,
)

DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_DATA_ROOT = Path("/mnt/bottrade-data")
DEFAULT_TAXONOMY = ROOT / "config/spot_v4_capital_rotation_sector_taxonomy_v1.json"
CAPITAL_DATA_REL = Path("market/binance/spot/capital_rotation_v1")


def load_json(path: Path, *, required: bool = False) -> Mapping[str, Any]:
    if not path.is_file():
        if required:
            raise FileNotFoundError(str(path))
        return {}
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        if required:
            raise
        return {}
    if not isinstance(value, Mapping):
        if required:
            raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
        return {}
    return value


def atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False, default=str)
        + "\n",
        encoding="utf-8",
    )
    os.replace(tmp, path)


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=MODEL)
    p.add_argument("--runtime-root", type=Path, default=DEFAULT_RUNTIME_ROOT)
    p.add_argument("--data-root", type=Path, default=DEFAULT_DATA_ROOT)
    p.add_argument("--memory-latest", type=Path)
    p.add_argument("--taxonomy", type=Path, default=DEFAULT_TAXONOMY)
    p.add_argument("--state-root", type=Path)
    p.add_argument("--evaluated-at")
    return p


def parse_evaluated_at(value: str | None) -> datetime:
    if not value:
        return datetime.now(UTC)
    stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC)


def main() -> int:
    args = parser().parse_args()
    runtime_root = args.runtime_root
    memory_path = args.memory_latest or (
        args.data_root / CAPITAL_DATA_REL / "memory" / "latest.json"
    )
    state_root = args.state_root or (
        runtime_root / "research" / "spot_v4_capital_rotation_v1"
    )

    paths = {
        "unified_sonar": (
            runtime_root
            / "research"
            / "spot_v4_unified_attention_sonar_v1"
            / "latest.json"
        ),
        "micro_sonar": (
            runtime_root
            / "research"
            / "spot_v4_micro_sonar_observer_v1"
            / "latest.json"
        ),
        "major_mover": (
            runtime_root
            / "research"
            / "spot_v4_major_mover_precursor_v1"
            / "latest.json"
        ),
        "fast_qualification": (
            runtime_root
            / "research"
            / "spot_v4_sonar_fast_qualification_v1"
            / "latest.json"
        ),
        "entry_decision": (
            runtime_root
            / "research"
            / "spot_v4_sonar_entry_decision_v1"
            / "latest.json"
        ),
    }

    memory = load_json(memory_path, required=True)
    taxonomy = load_json(args.taxonomy, required=True)
    unified = load_json(paths["unified_sonar"], required=True)
    micro = load_json(paths["micro_sonar"], required=True)
    major = load_json(paths["major_mover"], required=True)
    qualification = load_json(paths["fast_qualification"])
    entry = load_json(paths["entry_decision"])
    evaluated_at = parse_evaluated_at(args.evaluated_at)

    sector_map = build_sector_map(memory, taxonomy)
    live_context = build_live_context(
        unified_sonar=unified,
        micro_sonar=micro,
        major_mover=major,
        evaluated_at=evaluated_at,
    )
    snapshot = build_shadow_snapshot(
        memory_snapshot=memory,
        sector_map=sector_map,
        live_context=live_context,
        fast_qualification=qualification or None,
        entry_decision=entry or None,
        evaluated_at=evaluated_at,
    )
    snapshot["runtime_sources"] = {
        key: str(path) for key, path in paths.items()
    }
    snapshot["memory_source"] = str(memory_path)
    snapshot["taxonomy_source"] = str(args.taxonomy)

    for filename, payload in project_ui_files(snapshot).items():
        atomic_json(state_root / filename, payload)
    atomic_json(state_root / "live_context.json", live_context)

    candidates = snapshot.get("candidates") or []
    print(f"MODEL={MODEL}")
    print(f"CANDIDATES={len(candidates)}")
    print(f"SECTORS={len(snapshot.get('sectors') or [])}")
    print(f"TAXONOMY_COVERAGE_PCT={snapshot.get('taxonomy_coverage_pct')}")
    print(
        "STATE_COUNTS="
        + json.dumps((snapshot.get("counts") or {}).get("states") or {}, sort_keys=True)
    )
    print(
        "DOWNSTREAM_COUNTS="
        + json.dumps(
            (snapshot.get("counts") or {}).get("downstream") or {},
            sort_keys=True,
        )
    )
    print(f"DECISION_AUTHORITY={DECISION_AUTHORITY}")
    print(f"EXECUTION_EFFECT={EXECUTION_EFFECT}")
    print("READY_MUTATION=NO")
    print("PAPER_MUTATION=NO")
    print("TELEGRAM_MUTATION=NO")
    print("BE_MUTATION=NO")
    print("LIVE_ORDER_CHANGE=NO")
    print(f"LATEST={state_root / 'latest.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
