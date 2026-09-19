#!/usr/bin/env python3
from __future__ import annotations

"""SOP Analysis Packet V1.2 CLI wrapper.

This wrapper reuses the V1.1 source reader, then applies V1.2 normalization.
It never sends Telegram and has no execution authority.
"""

import argparse
import importlib.util
import json
from pathlib import Path
import sys
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screener_v33.spot_v4.sop_analysis_packet_v1_2 import (
    assert_update_cannot_feed_decision,
    normalize_decision_packet,
    normalize_update_packet,
)


def _load_v1():
    path = Path(__file__).with_name("spot_v4_sop_analysis_packet_v1.py")
    spec = importlib.util.spec_from_file_location("spot_v4_sop_analysis_packet_v1_base", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("SOP_V1_BASE_LOAD_FAILED")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


V1 = _load_v1()


def build_decision_packet(*, runtime_root: Path, signal_id: str) -> dict[str, Any]:
    return normalize_decision_packet(
        V1.build_decision_packet(runtime_root=runtime_root, signal_id=signal_id)
    )


def build_update_packet(
    *,
    runtime_root: Path,
    signal_id: str,
    decision_packet: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    decision = (
        dict(decision_packet)
        if isinstance(decision_packet, Mapping)
        else build_decision_packet(runtime_root=runtime_root, signal_id=signal_id)
    )
    base_update = V1.build_update_packet(
        runtime_root=runtime_root,
        signal_id=signal_id,
        decision_packet=None,
    )
    _path, lifecycle = V1._find_multi_strategy_signal(runtime_root, signal_id)
    packet = normalize_update_packet(
        base_update,
        decision_packet=decision,
        lifecycle_signal=lifecycle,
    )
    assert_update_cannot_feed_decision(packet)
    return packet


def _write(path: Path | None, payload: Mapping[str, Any]) -> None:
    text = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False, default=str) + "\n"
    if path is None:
        print(text, end="")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("packet", choices=("decision", "update"))
    parser.add_argument("--runtime-root", type=Path, required=True)
    parser.add_argument("--signal-id", required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    if args.packet == "decision":
        packet = build_decision_packet(
            runtime_root=args.runtime_root,
            signal_id=args.signal_id,
        )
    else:
        decision = build_decision_packet(
            runtime_root=args.runtime_root,
            signal_id=args.signal_id,
        )
        packet = build_update_packet(
            runtime_root=args.runtime_root,
            signal_id=args.signal_id,
            decision_packet=decision,
        )
    _write(args.output, packet)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
