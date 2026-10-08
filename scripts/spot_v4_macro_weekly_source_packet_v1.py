#!/usr/bin/env python3
from __future__ import annotations

import argparse
from datetime import UTC, datetime
import importlib.util
import json
from pathlib import Path
import sys
from typing import Any, Mapping

from screener_v33.spot_v4.macro_weekly_source_packet_v1 import (
    build_weekly_source_packet,
    publish_weekly_source_packet,
)
from screener_v33.spot_v4.macro_fred_daily_cache_v1 import load_fred_m9b_historical_records
from screener_v33.spot_v4.macro_fred_daily_momentum_v1 import summarize_fred_daily_history

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STATE_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_weekly_macro_context_v1")
SOP_RUNNER = ROOT / "scripts" / "spot_v4_sop_analysis_data_packet_v2.py"
SOP_MODEL = ROOT / "screener_v33" / "spot_v4" / "sop_analysis_data_packet_v2.py"


def _read(path: Path | None, default: Any) -> Any:
    if path is None:
        return default
    value = json.loads(path.read_text(encoding="utf-8"))
    return value


def _load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"MODULE_LOAD_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _collect_btc_packet() -> dict[str, Any]:
    """Reuse the existing SOP V2 Binance/public collector; do not reimplement it."""
    runner = _load_module(SOP_RUNNER, "m9b_existing_sop_packet_runner")
    model = _load_module(SOP_MODEL, "m9b_existing_sop_packet_model")
    live_data, source_errors = runner.collect_live_data("BTCUSDT", None)
    now = datetime.now(UTC)
    packet = model.build_packet(
        symbol="BTCUSDT",
        live_data=live_data,
        web_snapshot=None,
        generated_at=now.isoformat().replace("+00:00", "Z"),
        generated_at_wib=now.astimezone(runner.WIB).isoformat(),
        source_errors=source_errors,
    )
    model.validate_packet(packet)
    return packet


def main() -> int:
    parser = argparse.ArgumentParser(description="Build/verify Weekly Macro M9B source evidence packet.")
    parser.add_argument("--week-id", required=True)
    parser.add_argument("--generated-at")
    btc = parser.add_mutually_exclusive_group()
    btc.add_argument("--btc-packet", type=Path)
    btc.add_argument("--collect-btc", action="store_true")
    parser.add_argument("--calendar", type=Path)
    historical = parser.add_mutually_exclusive_group()
    historical.add_argument("--historical", type=Path)
    historical.add_argument("--fred-cache-root", type=Path,
        help="Read FRED historical cache for M9B evidence-only preview; never publish")
    parser.add_argument("--cross-market", type=Path)
    parser.add_argument("--liquidity", type=Path)
    parser.add_argument("--institutional", type=Path)
    parser.add_argument("--pre-pricing", type=Path)
    parser.add_argument("--consensus-nowcast", type=Path)
    parser.add_argument("--macro-cluster-inputs", type=Path)
    parser.add_argument("--event-clusters", type=Path)
    parser.add_argument("--weekend-events", type=Path)
    parser.add_argument("--weekend-deadline-reached", action="store_true")
    parser.add_argument(
        "--weekend-deadline-policy",
        choices=("FAIL_CLOSED_NO_BASELINE", "PUBLISH_PARTIAL_WITH_WAIT_OFFICIAL"),
        default="FAIL_CLOSED_NO_BASELINE",
    )
    parser.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    parser.add_argument("--publish", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    # This opt-in FRED-to-M9B preview cannot publish or create packet files.
    # Canonical M9B publication must be approved as a separate reviewed phase.
    if args.fred_cache_root is not None and (args.publish or args.output is not None):
        parser.error("FRED_CACHE_PREVIEW_IS_READ_ONLY_NO_PUBLISH_OR_OUTPUT")

    if args.collect_btc:
        btc_packet = _collect_btc_packet()
    else:
        btc_packet = _read(args.btc_packet, None)

    generated = args.generated_at or datetime.now(UTC).isoformat().replace("+00:00", "Z")
    fred_audit = None
    if args.fred_cache_root is not None:
        fred_audit = load_fred_m9b_historical_records(
            root=args.fred_cache_root,
            as_of=datetime.fromisoformat(str(generated).replace("Z", "+00:00")),
        )
        if fred_audit["status"] != "M9B_HISTORICAL_RECORDS_AVAILABLE":
            # Fail closed: do not silently replace official series with empty
            # historical input and misrepresent the macro source packet.
            print(json.dumps({
                "schema":"SPOT_V4_M9B_FRED_HISTORY_PREVIEW_V1",
                "status":"WAIT_FRED_CACHE",
                "reason":fred_audit.get("reason"),
                "weekly_source_packet_published":False,
                "canonical_macro_pointer_mutation":False,
                "m9f_reaction_eligible":False,
                "network_call_count":0,
            },sort_keys=True))
            return 2
        historical_rows={}
        for sid,row in fred_audit["historical_macro_series"].items():
            item=dict(row)
            item["data"]={
                **dict(item["data"]),
                "source_snapshot_sha256":fred_audit["source_snapshot_sha256"],
                "source_cache_as_of_utc":fred_audit["source_as_of_utc"],
                "historical_momentum":summarize_fred_daily_history(sid,item["data"]),
            }
            historical_rows[sid]=item
    else:
        historical_rows=_read(args.historical, {})
    packet = build_weekly_source_packet(
        week_id=args.week_id,
        generated_at=generated,
        btc_sop_packet=btc_packet,
        calendar_events=_read(args.calendar, []),
        historical_macro_series=historical_rows,
        cross_market=_read(args.cross_market, {}),
        liquidity_context=_read(args.liquidity, None),
        institutional_context=_read(args.institutional, None),
        pre_pricing_state=_read(args.pre_pricing, None),
        consensus_nowcast_inputs=_read(args.consensus_nowcast, None),
        macro_cluster_inputs=_read(args.macro_cluster_inputs, None),
        event_clusters=_read(args.event_clusters, []),
        weekend_events=_read(args.weekend_events, None),
        weekend_deadline_reached=args.weekend_deadline_reached,
        weekend_deadline_policy=args.weekend_deadline_policy,
    )
    if fred_audit is not None:
        # Print only source identity, provenance and completeness. No price
        # histories, secret, or hidden canonical file write.
        print(json.dumps({
            "schema":"SPOT_V4_M9B_FRED_HISTORY_PREVIEW_V1",
            "status":"M9B_FRED_HISTORICAL_PREVIEW_READY",
            "packet_schema":packet["schema"],
            "packet_id":packet["packet_id"],
            "fred_cache_sha256":fred_audit["source_snapshot_sha256"],
            "fred_cache_as_of_utc":fred_audit["source_as_of_utc"],
            "historical_sources":{
                key:{
                    "status":item["status"],
                    "freshness":item["freshness"],
                    "source_id":item["source_id"],
                    "observation_date":item["data"].get("latest_observation_date"),
                    "change_5_obs_direction":item["data"]["historical_momentum"]["windows"]["5"]["direction"],
                    "change_5_obs":item["data"]["historical_momentum"]["windows"]["5"]["change"],
                } for key,item in packet["historical_macro_series"].items()
            },
            "m9b_gate_status":packet["completeness"]["gate_status"],
            "m9b_core_cross_market_status":packet["completeness"]["section_status"]["rates_dxy_transmission"] if "section_status" in packet["completeness"] else None,
            "weekly_source_packet_published":False,
            "canonical_macro_pointer_mutation":False,
            "baseline_mutation":False,
            "revision_mutation":False,
            "m9f_reaction_eligible":False,
            "network_call_count":0,
            "decision_authority":"NONE",
            "execution_effect":"NONE",
        },sort_keys=True,ensure_ascii=False))
        return 0
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(packet, indent=2, sort_keys=True, ensure_ascii=False)+"\n", encoding="utf-8")
    if args.publish:
        print(json.dumps(publish_weekly_source_packet(packet, state_root=args.state_root), sort_keys=True))
    elif not args.output:
        print(json.dumps(packet, indent=2, sort_keys=True, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())