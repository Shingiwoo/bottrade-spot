#!/usr/bin/env python3
from __future__ import annotations

"""Refresh Capital Rotation V1 shadow/UI artifacts from frozen memory + live Sonar."""

import argparse
import fcntl
from datetime import UTC, datetime
import json
import os
from pathlib import Path
import sys
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screener_v33.spot_v4.capital_rotation_base_adapter_v1 import (
    build_base_adapter_snapshot,
)
from screener_v33.spot_v4.capital_rotation_flow_adapter_v1 import (
    build_flow_adapter_snapshot,
)
from screener_v33.spot_v4.capital_rotation_live_context_v1 import build_live_context
from screener_v33.spot_v4.capital_rotation_oi_adapter_v1 import (
    build_oi_adapter_snapshot,
)
from screener_v33.spot_v4.capital_rotation_room_adapter_v1 import (
    build_room_adapter_snapshot,
)
from screener_v33.spot_v4.capital_rotation_structure_adapter_v1 import (
    build_structure_adapter_snapshot,
)
from screener_v33.spot_v4.capital_rotation_daily_return_cache_v1 import (
    read_closed_daily_returns_7d,
)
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
FINAL_TAXONOMY_REL = Path(
    "research/spot_v4_global_taxonomy_v2/t10/primary_breadth_taxonomy.json"
)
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


def _score_bucket(value: Any, size: float = 5.0) -> int | None:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return None
    return int(parsed // size)


def _append_jsonl(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(
            json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
            + "\n"
        )
        fh.flush()
        os.fsync(fh.fileno())


def _append_transition_events_unlocked(
    state_root: Path,
    snapshot: Mapping[str, Any],
) -> dict[str, Any]:
    state_path = state_root / "state.json"
    events_path = state_root / "events.jsonl"
    prior = dict(load_json(state_path))
    prior_symbols = (
        dict(prior.get("symbols") or {})
        if isinstance(prior.get("symbols"), Mapping)
        else {}
    )
    current_symbols: dict[str, Any] = {}
    appended = 0

    for raw in snapshot.get("candidates") or []:
        if not isinstance(raw, Mapping):
            continue
        symbol = str(raw.get("symbol") or "").upper()
        if not symbol:
            continue
        scores = raw.get("scores") if isinstance(raw.get("scores"), Mapping) else {}
        downstream = (
            raw.get("downstream")
            if isinstance(raw.get("downstream"), Mapping)
            else {}
        )
        fingerprint = {
            "rotation_state": raw.get("rotation_state"),
            "rotation_bucket": _score_bucket(scores.get("rotation_potential")),
            "ignition_bucket": _score_bucket(scores.get("ignition_now")),
            "downstream_action": downstream.get("action"),
            "health": raw.get("health"),
        }
        old = (
            prior_symbols.get(symbol)
            if isinstance(prior_symbols.get(symbol), Mapping)
            else None
        )
        reasons: list[str] = []
        if old is None:
            reasons.append("FIRST_OBSERVED")
        else:
            for key, reason in (
                ("rotation_state", "STATE_CHANGED"),
                ("rotation_bucket", "ROTATION_BUCKET_CHANGED"),
                ("ignition_bucket", "IGNITION_BUCKET_CHANGED"),
                ("downstream_action", "DOWNSTREAM_CHANGED"),
                ("health", "HEALTH_CHANGED"),
            ):
                if old.get(key) != fingerprint.get(key):
                    reasons.append(reason)

        if reasons:
            _append_jsonl(
                events_path,
                {
                    "model": "SPOT_V4_CAPITAL_ROTATION_FORWARD_EVENT_V1",
                    "schema_version": "1.0.0",
                    "evaluated_at": snapshot.get("evaluated_at"),
                    "symbol": symbol,
                    "event_reasons": reasons,
                    "rotation_state": raw.get("rotation_state"),
                    "scores": {
                        "rotation_potential": scores.get("rotation_potential"),
                        "ignition_now": scores.get("ignition_now"),
                        "final_priority": scores.get("final_priority"),
                        "confidence": scores.get("confidence"),
                    },
                    "latest_close": raw.get("latest_close"),
                    "health": raw.get("health"),
                    "downstream": {
                        "action": downstream.get("action"),
                        "actionable_entry_shadow": bool(
                            downstream.get("actionable_entry_shadow")
                        ),
                    },
                    "taxonomy_version": (
                        snapshot.get("source") or {}
                    ).get("taxonomy_version"),
                    "decision_authority": DECISION_AUTHORITY,
                    "execution_effect": EXECUTION_EFFECT,
                },
            )
            appended += 1
        current_symbols[symbol] = fingerprint

    atomic_json(
        state_path,
        {
            "model": "SPOT_V4_CAPITAL_ROTATION_FORWARD_STATE_V1",
            "schema_version": "1.0.0",
            "updated_at": snapshot.get("evaluated_at"),
            "symbols": current_symbols,
            "decision_authority": DECISION_AUTHORITY,
            "execution_effect": EXECUTION_EFFECT,
        },
    )
    return {
        "events_appended": appended,
        "tracked_symbols": len(current_symbols),
        "events_path": str(events_path),
        "state_path": str(state_path),
    }


def append_transition_events(
    state_root: Path, snapshot: Mapping[str, Any]
) -> dict[str, Any]:
    """Serialize research-event/state writers. No market or trade authority."""
    if state_root.is_symlink():
        raise ValueError("CAPITAL_ROTATION_STATE_ROOT_SYMLINK_BLOCKED")
    state_root.mkdir(parents=True, exist_ok=True)
    lock = state_root / ".events-writer.lock"
    fd = os.open(str(lock), os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "r+b") as handle:
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError("CAPITAL_ROTATION_EVENT_WRITER_BUSY") from exc
        return _append_transition_events_unlocked(state_root, snapshot)


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=MODEL)
    p.add_argument("--runtime-root", type=Path, default=DEFAULT_RUNTIME_ROOT)
    p.add_argument("--data-root", type=Path, default=DEFAULT_DATA_ROOT)
    p.add_argument("--memory-latest", type=Path)
    p.add_argument("--taxonomy", type=Path)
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
    taxonomy_path = args.taxonomy or (runtime_root / FINAL_TAXONOMY_REL)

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
        "unified_market_context": (
            runtime_root
            / "research"
            / "spot_v4_unified_market_context_v1"
            / "latest.json"
        ),
        "major_mover": (
            runtime_root
            / "research"
            / "spot_v4_major_mover_precursor_v1"
            / "latest.json"
        ),
        "major_mover_context": (
            runtime_root
            / "research"
            / "spot_v4_major_mover_context_v1"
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
    taxonomy = load_json(taxonomy_path, required=True)
    unified = load_json(paths["unified_sonar"], required=True)
    micro = load_json(paths["micro_sonar"], required=True)
    market_context = load_json(paths["unified_market_context"])
    major = load_json(paths["major_mover"], required=True)
    major_context = load_json(paths["major_mover_context"])
    qualification = load_json(paths["fast_qualification"])
    entry = load_json(paths["entry_decision"])
    evaluated_at = parse_evaluated_at(args.evaluated_at)

    active_symbols = [
        str(row.get("symbol") or "").upper()
        for row in (memory.get("rows") or [])
        if isinstance(row, dict) and row.get("active_at_snapshot")
    ]
    daily_return_cache = read_closed_daily_returns_7d(
        data_root=args.data_root,
        symbols=sorted(set(active_symbols) | {"BTCUSDT"}),
        evaluated_at=evaluated_at,
    )
    sector_map = build_sector_map(
        memory, taxonomy, market_context,
        unified_sonar=unified,
        daily_return_cache=daily_return_cache,
        evaluated_at=evaluated_at,
    )
    structure_adapter = build_structure_adapter_snapshot(
        fast_qualification=qualification,
        unified_sonar=unified,
    )
    room_adapter = build_room_adapter_snapshot(
        fast_qualification=qualification,
    )
    base_adapter = build_base_adapter_snapshot(
        fast_qualification=qualification,
        unified_sonar=unified,
    )
    oi_adapter = build_oi_adapter_snapshot(
        major_mover_context=major_context,
    )
    flow_adapter = build_flow_adapter_snapshot(
        major_mover_context=major_context,
    )
    live_context = build_live_context(
        unified_sonar=unified,
        micro_sonar=micro,
        major_mover=major,
        unified_market_context=market_context,
        structure_adapter=structure_adapter,
        room_adapter=room_adapter,
        base_adapter=base_adapter,
        oi_adapter=oi_adapter,
        flow_adapter=flow_adapter,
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
    snapshot["taxonomy_source"] = str(taxonomy_path)

    for filename, payload in project_ui_files(snapshot).items():
        atomic_json(state_root / filename, payload)
    atomic_json(state_root / "live_context.json", live_context)
    atomic_json(state_root / "structure_adapter.json", structure_adapter)
    atomic_json(state_root / "room_adapter.json", room_adapter)
    atomic_json(state_root / "base_adapter.json", base_adapter)
    atomic_json(state_root / "daily_return_cache.json", daily_return_cache)
    atomic_json(state_root / "oi_adapter.json", oi_adapter)
    atomic_json(state_root / "flow_adapter.json", flow_adapter)
    forward = append_transition_events(state_root, snapshot)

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
    print(f"STRUCTURE_ADAPTER_SYMBOLS={structure_adapter.get('symbol_count')}")
    print(f"ROOM_ADAPTER_SYMBOLS={room_adapter.get('symbol_count')}")
    print(f"BASE_ADAPTER_SYMBOLS={base_adapter.get('symbol_count')}")
    print(f"OI_ADAPTER_SYMBOLS={oi_adapter.get('symbol_count')}")
    print(f"FLOW_ADAPTER_SYMBOLS={flow_adapter.get('symbol_count')}")
    print("READY_MUTATION=NO")
    print("PAPER_MUTATION=NO")
    print("TELEGRAM_MUTATION=NO")
    print("BE_MUTATION=NO")
    print("LIVE_ORDER_CHANGE=NO")
    print(f"FORWARD_EVENTS_APPENDED={forward['events_appended']}")
    print(f"FORWARD_TRACKED_SYMBOLS={forward['tracked_symbols']}")
    print(f"LATEST={state_root / 'latest.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
