#!/usr/bin/env python3
from __future__ import annotations

"""Read-only Unified BS / Web UI parity export for SOP analysis."""

import argparse
import importlib.util
import json
from pathlib import Path
import sys
import time
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "screener_v33" / "spot_v4" / "sop_analysis_packet_v2.py"

DEFAULT_RESEARCH_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/research")
DEFAULT_DISCOVERY = Path("/home/market-intelligence-research/fresh_rotation_top10_latest.json")
DEFAULT_WEB_ADAPTER = Path(
    "/home/coin_screener_v4_0_0_rc1_1/presentation/current/spot_v4_web/adapter.py"
)
TRANSIENT_SNAPSHOT_REASON = "CONSUMER_SNAPSHOT_IN_PROGRESS"
TRANSIENT_SNAPSHOT_ATTEMPTS = 10
TRANSIENT_SNAPSHOT_DELAY_SECONDS = 2.0


def _load_module(path: Path, name: str):
    if not path.is_file():
        raise RuntimeError(f"SOP_V2_MODULE_NOT_FOUND:{path}")
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"SOP_V2_MODULE_LOAD_FAILED:{name}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


MODEL = _load_module(MODEL_PATH, "spot_v4_sop_analysis_packet_v2_model")


def _load_adapter(path: Path):
    module = _load_module(path, "spot_v4_web_adapter_for_sop_v2")
    if not callable(getattr(module, "snapshot", None)):
        raise RuntimeError("SOP_V2_WEB_SNAPSHOT_CALLABLE_MISSING")
    return module


def build_from_runtime(
    *,
    research_root: Path,
    discovery_path: Path,
    web_adapter_path: Path,
) -> dict[str, Any]:
    adapter = _load_adapter(web_adapter_path)
    unavailable = getattr(adapter, "Unavailable", Exception)
    last_exc = None
    for attempt in range(TRANSIENT_SNAPSHOT_ATTEMPTS):
        try:
            source = adapter.snapshot(research_root, discovery_path)
            if not isinstance(source, Mapping):
                raise RuntimeError("SOP_V2_WEB_SNAPSHOT_INVALID")
            return MODEL.build_packet(source)
        except unavailable as exc:
            last_exc = exc
            if str(exc) != TRANSIENT_SNAPSHOT_REASON:
                raise
            if attempt >= TRANSIENT_SNAPSHOT_ATTEMPTS - 1:
                raise
            time.sleep(TRANSIENT_SNAPSHOT_DELAY_SECONDS)
    raise last_exc or RuntimeError(TRANSIENT_SNAPSHOT_REASON)


def _write(path: Path | None, payload: Mapping[str, Any]) -> None:
    text = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False, default=str) + "\n"
    if path is None:
        print(text, end="")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build a read-only SOP Analysis Packet from the exact Unified BS Web snapshot."
    )
    parser.add_argument("view", choices=("latest", "symbol"))
    parser.add_argument("--symbol")
    parser.add_argument("--research-root", type=Path, default=DEFAULT_RESEARCH_ROOT)
    parser.add_argument("--discovery", type=Path, default=DEFAULT_DISCOVERY)
    parser.add_argument("--web-adapter", type=Path, default=DEFAULT_WEB_ADAPTER)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    packet = build_from_runtime(
        research_root=args.research_root,
        discovery_path=args.discovery,
        web_adapter_path=args.web_adapter,
    )
    if args.view == "symbol":
        if not args.symbol:
            parser.error("--symbol is required for symbol view")
        payload = MODEL.symbol_view(packet, args.symbol)
    else:
        payload = packet
    _write(args.output, payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
