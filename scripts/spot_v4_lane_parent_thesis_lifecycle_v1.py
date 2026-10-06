#!/usr/bin/env python3
from __future__ import annotations

import argparse
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import tempfile
import time
from typing import Any, Mapping

from screener_v33.client import BinancePublicClient
from screener_v33.spot_v4.lane_parent_thesis_lifecycle_v1 import (
    CANONICAL_CONSUMER_GATE,
    CANONICAL_DEPENDENCY,
    PARENT_LANES,
    build_parent_thesis_registry,
    classify_parent_thesis_changes,
)
from screener_v33.spot_v4.native_htf_structure_v1 import build_native_htf_structure


APP_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_GENERATION_STATE = (
    APP_ROOT / "research" / "spot_v4_unified_generation_requalification_v1" / "latest.json"
)
DEFAULT_QUALIFICATION_STATE = (
    APP_ROOT / "research" / "spot_v4_unified_final_qualification_v1" / "latest.json"
)
DEFAULT_EVIDENCE_STATE = (
    APP_ROOT / "research" / "spot_v4_final_qualification_inputs_v1" / "latest.json"
)
DEFAULT_STATE_ROOT = (
    APP_ROOT / "research" / "spot_v4_lane_parent_thesis_lifecycle_v1"
)


def _read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return value


def _read_optional(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    return _read_json(path)


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, delete=False
    ) as tmp:
        json.dump(dict(payload), tmp, indent=2, sort_keys=True)
        tmp.write("\n")
        temp = Path(tmp.name)
    os.replace(temp, path)
    path.chmod(0o644)


def _append_events(path: Path, events: list[dict[str, Any]]) -> None:
    if not events:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_APPEND | os.O_CREAT | os.O_WRONLY, 0o644)
    try:
        for event in events:
            os.write(
                fd,
                (json.dumps(event, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8"),
            )
    finally:
        os.close(fd)
    path.chmod(0o644)


@contextmanager
def _exclusive_state_lock(state_root: Path):
    state_root.mkdir(parents=True, exist_ok=True)
    lock_path = state_root / ".runner.lock"
    with lock_path.open("a+", encoding="utf-8") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield lock_path
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def _symbols_for_htf(
    prior: Mapping[str, Any] | None,
    qualification: Mapping[str, Any],
) -> list[str]:
    symbols: set[str] = set()
    for row in ((prior or {}).get("contexts") or []):
        if not isinstance(row, Mapping):
            continue
        if str(row.get("lane") or "").upper() not in PARENT_LANES:
            continue
        if str(row.get("thesis_state") or "") == "INVALID":
            continue
        symbol = str(row.get("symbol") or "").upper().strip()
        if symbol:
            symbols.add(symbol)

    for row in qualification.get("contexts") or []:
        if not isinstance(row, Mapping):
            continue
        if str(row.get("lane") or "").upper() not in PARENT_LANES:
            continue
        symbol = str(row.get("symbol") or "").upper().strip()
        if symbol:
            symbols.add(symbol)
    return sorted(symbols)


def _current_htf(
    *,
    symbols: list[str],
    generation_state: Mapping[str, Any],
    client: Any,
) -> dict[str, dict[str, Any]]:
    upstream = (
        generation_state.get("upstream")
        if isinstance(generation_state.get("upstream"), Mapping)
        else {}
    )
    as_of = upstream.get("market_data_as_of") or generation_state.get("evaluated_at")
    output: dict[str, dict[str, Any]] = {}
    for symbol in symbols:
        output[symbol] = build_native_htf_structure(
            client=client,
            symbol=symbol,
            as_of=as_of,
        )
    return output


def _run_once(args) -> int:
    started = time.monotonic()
    latest_path = args.state_root / "latest.json"
    summary_path = args.state_root / "latest_summary.json"
    events_path = args.state_root / "events.jsonl"

    prior = _read_optional(latest_path)
    generation = _read_json(args.generation_state)
    qualification = _read_json(args.qualification_state)
    evidence = _read_optional(args.evidence_state)

    symbols = _symbols_for_htf(prior, qualification)
    current_htf = _current_htf(
        symbols=symbols,
        generation_state=generation,
        client=BinancePublicClient(),
    )

    current = build_parent_thesis_registry(
        generation_state=generation,
        qualification_state=qualification,
        qualification_evidence_state=evidence,
        prior_state=prior,
        current_htf_by_symbol=current_htf,
        upstream_max_age_minutes=args.upstream_max_age_min,
    )
    events = classify_parent_thesis_changes(prior, current)

    _atomic_json(latest_path, current)
    _append_events(events_path, events)

    summary = {
        "model": current["model"],
        "schema_version": current["schema_version"],
        "evaluated_at": current["evaluated_at"],
        "counts": current["counts"],
        "events_emitted": len(events),
        "htf_symbols_refreshed": symbols,
        "htf_symbol_count": len(symbols),
        "runtime_seconds": round(time.monotonic() - started, 6),
        "runner_lock": "EXCLUSIVE_FLOCK",
        "identity_contract": current["identity_contract"],
        "reentry_contract": current["reentry_contract"],
        "terminal_contract": current["terminal_contract"],
        "legacy_phase4_15m_thesis_semantics": current["legacy_phase4_15m_thesis_semantics"],
        "stop_widening": current["stop_widening"],
        "canonical_dependency": CANONICAL_DEPENDENCY,
        "canonical_consumer_gate": CANONICAL_CONSUMER_GATE,
        "decision_authority": current["decision_authority"],
        "execution_effect": current["execution_effect"],
        "shadow_only": current["shadow_only"],
        "ready_mutation": current["ready_mutation"],
        "paper_mutation": current["paper_mutation"],
        "telegram_mutation": current["telegram_mutation"],
        "be_mutation": current["be_mutation"],
        "live_order_change": current["live_order_change"],
    }
    _atomic_json(summary_path, summary)
    print(json.dumps(summary, sort_keys=True))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--generation-state", type=Path, default=DEFAULT_GENERATION_STATE)
    parser.add_argument("--qualification-state", type=Path, default=DEFAULT_QUALIFICATION_STATE)
    parser.add_argument("--evidence-state", type=Path, default=DEFAULT_EVIDENCE_STATE)
    parser.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    parser.add_argument("--upstream-max-age-min", type=float, default=15.0)
    args = parser.parse_args()
    with _exclusive_state_lock(args.state_root):
        return _run_once(args)


if __name__ == "__main__":
    raise SystemExit(main())
