#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import logging
import sys
import time
from pathlib import Path

from screener_v33.client import BinancePublicClient
from screener_v33.config import VERSION, LOGGER, EvaluationContext, ensure_utc_timestamp
from screener_v33.engine import (
    partition_main_results, partition_main_blocked_results,
    partition_pump_results, print_main_results,
    print_pump_results, print_ready_signals, ready_signals,
    run_full_scan, save_outputs, scan_one_symbol,
)
from screener_v33.signals import revalidate_scan_results
from screener_v33.observability import print_scan_observability
from screener_v33.historical import historical_replay_summary
from screener_v33.telegram_notifier import notify_scan


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=f"Binance Coin Screener v{VERSION} — closed-candle, point-in-time")
    parser.add_argument("--symbol", help="Analisis satu symbol, contoh ERAUSDT")
    parser.add_argument("--as-of", help="Timestamp ISO-8601 UTC; wajib bersama --symbol untuk historical")
    pump_group = parser.add_mutually_exclusive_group()
    pump_group.add_argument("--no-pump", action="store_true", help="Lewati Pump Watch")
    pump_group.add_argument("--pump-only", action="store_true", help="Jalankan Pump Watch saja")
    parser.add_argument(
        "--max-symbols", type=int,
        help=("Batasi Main Core untuk smoke test; kandidat Pump yang lolos " "promotion gate tetap dapat masuk Main"),
    )
    parser.add_argument(
        "--max-pump-symbols", type=int,
        help="Batas eksplisit Pump Watch; default tanpa batas dan admission multi-lane",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=None,
        help="Worker scan paralel berbatas; default dari CONFIG",
    )
    parser.add_argument(
        "--revalidation-workers",
        type=int,
        default=None,
        help="Worker revalidasi trigger 15M",
    )
    parser.add_argument(
        "--pump-table-mode",
        choices=["compact", "auto", "full"],
        default=None,
        help=(
            "Format tabel Pump. Default compact agar tidak overflow; "
            "auto memakai full hanya pada terminal sangat lebar."
        ),
    )
    parser.add_argument(
        "--no-revalidate",
        action="store_true",
        help="Lewwati revalidasi live; tidak disarankan untuk keputusan entry",
    )
    parser.add_argument(
        "--replay-hours",
        type=int,
        default=0,
        help=(
            "Historical single-symbol plan TTL. Replays "
            "WAIT_TRIGGER -> READY_SIGNAL -> outcome until expiry."
        ),
    )
    parser.add_argument("--output-dir", default=".", help="Folder output CSV/JSON")
    parser.add_argument(
        "--omit-csv", action="store_true",
        help="Optional artifact-only storage reduction; retain all JSON/JSONL and decisions",
    )
    parser.add_argument(
        "--compact-json", action="store_true",
        help="Optional compact serialization of scanner JSON outputs, retaining full data",
    )
    parser.add_argument("--log-level", default="WARNING", choices=["DEBUG", "INFO", "WARNING", "ERROR"])
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    if args.as_of and not args.symbol:
        print("ERROR: --as-of hanya didukung bersama --symbol", file=sys.stderr)
        return 2
    if args.replay_hours and not (args.as_of and args.symbol):
        print("ERROR: --replay-hours wajib bersama --symbol dan --as-of", file=sys.stderr)
        return 2
    context = (
        EvaluationContext(as_of=ensure_utc_timestamp(args.as_of), historical=True)
        if args.as_of else EvaluationContext.live()
    )
    if context.historical:
        os.environ.pop("SCREENER_ENFORCE_MODE_QUARANTINE", None)
        os.environ.pop("SCREENER_LIFECYCLE_STORE", None)
    else:
        os.environ.setdefault("SCREENER_ENFORCE_MODE_QUARANTINE", "1")
        os.environ.setdefault(
            "SCREENER_LIFECYCLE_STORE",
            str((Path(".screener_state") / "lifecycle_store_v3335.json").resolve()),
        )
    run_main = not args.pump_only
    run_pump = not args.no_pump
    client = BinancePublicClient()
    started = time.time()
    print(f"Binance Coin Screener v{VERSION}")
    print(f"as_of={context.as_of.isoformat()} closed_candle_only=true execution=false")
    scan_metrics: dict = {}
    try:
        if args.symbol:
            main_results, pump_results = scan_one_symbol(
                client, args.symbol.upper(), context, run_main, run_pump, args.replay_hours
            )
        else:
            main_results, pump_results = run_full_scan(
                client,
                context,
                run_main,
                run_pump,
                args.max_symbols,
                args.max_pump_symbols,
                max_workers=args.workers,
                output_dir=Path(args.output_dir),
                revalidation_workers=args.revalidation_workers,
                stream_revalidate=not args.no_revalidate,
                metrics_sink=scan_metrics,
            )
    except Exception as exc:
        LOGGER.exception("Screener gagal: %s", exc)
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    revalidation_summary = {
        "mode": (
            "post_batch"
            if args.symbol else "streaming"
        ),
        "elapsed_seconds": 0.0,
        "candidate_count": 0,
        "ready_signal_count": 0,
    }
    if (
        args.symbol
        and not context.historical
        and not args.no_revalidate
        and (main_results or pump_results)
    ):
        main_results, pump_results, revalidation_summary = (
            revalidate_scan_results(
                client,
                main_results,
                pump_results,
                max_workers=args.revalidation_workers,
            )
        )

    if scan_metrics:
        print_scan_observability(scan_metrics)

    if run_main:
        print_main_results(main_results)
    if run_pump:
        print_pump_results(
            pump_results,
            table_mode=args.pump_table_mode,
        )
    print_ready_signals(main_results, pump_results)
    save_outputs(
        Path(args.output_dir),
        main_results,
        pump_results,
        scan_metrics=scan_metrics or None,
        write_csv=not args.omit_csv,
        compact_json=args.compact_json,
    )
    telegram_summary = notify_scan(
        main_results,
        pump_results,
        historical=context.historical,
        shadow_mode=os.environ.get("SCREENER_SHADOW_MODE") == "1",
    )
    output_path = Path(args.output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    telegram_artifact = {
        "artifact_type": "TELEGRAM_SCAN_SUMMARY",
        "schema_version": "1.0.0",
        **telegram_summary,
        "delivered_count": int(telegram_summary.get("delivered", 0) or 0),
        "deduplicated_count": int(telegram_summary.get("deduplicated", 0) or 0),
    }
    (output_path / "telegram_scan_summary_v3335.json").write_text(
        json.dumps(telegram_artifact, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    if telegram_summary.get("enabled"):
        print(
            "TELEGRAM_DELIVERY="
            f"delivered={telegram_summary.get('delivered', 0)} "
            f"deduplicated={telegram_summary.get('deduplicated', 0)} "
            f"errors={len(telegram_summary.get('errors', []))}"
        )
    main_sendable, main_risk, main_blocked = partition_main_results(
        main_results
    )
    main_blocked_rr, main_blocked_trade_plan = (
        partition_main_blocked_results(main_blocked)
    )
    pump_sendable, pump_risk = partition_pump_results(pump_results)
    historical_summary = historical_replay_summary(
        main_results,
        pump_results,
    )
    if context.historical and args.replay_hours > 0:
        print("\nHISTORICAL REPLAY SUMMARY")
        print(
            f"historical_records={historical_summary['historical_record_count']} "
            f"historical_ready_signal={historical_summary['ready_signal_count']} "
            f"detection_checkpoint_ready="
            f"{historical_summary['detection_checkpoint_ready_count']} "
            f"before_pump_complete={historical_summary['before_pump_complete_count']} "
            f"no_severe_chase={historical_summary['no_severe_chase_count']}"
        )
        print(f"historical_trigger_intervals={historical_summary['trigger_intervals']}")
        print(f"historical_statuses={historical_summary['statuses']}")
        print(f"historical_outcomes={historical_summary['outcomes']}")
    universe = scan_metrics.get("universe", {})
    print(
        f"\nmain_market_total={universe.get('market_total', 0)} "
        f"main_core_threshold_usdt="
        f"{universe.get('main_core_volume_threshold_usdt', 0)} "
        f"main_core_admitted="
        f"{universe.get('main_core_admitted', 0)} "
        f"main_promoted_from_pump="
        f"{universe.get('main_promoted_from_pump', 0)} "
        f"main_promotion_rejected="
        f"{universe.get('main_promotion_rejected', 0)} "
        f"main_selected={scan_metrics.get('main', {}).get('selected', 0)} "
        f"main_evaluated={scan_metrics.get('main', {}).get('evaluated', 0)} "
        f"main_matched={scan_metrics.get('main', {}).get('matched', len(main_results))} "
        f"main_no_match={scan_metrics.get('main', {}).get('no_lane_match', 0)} "
        f"main_errors={scan_metrics.get('main', {}).get('errors', 0)} "
        f"main_sendable={len(main_sendable)} "
        f"main_risk={len(main_risk)} "
        f"main_blocked={len(main_blocked)} "
        f"main_blocked_trade_plan="
        f"{len(main_blocked_trade_plan)} "
        f"main_blocked_rr={len(main_blocked_rr)} "
        f"pump_sendable={len(pump_sendable)} "
        f"pump_risk={len(pump_risk)} "
        f"ready_signal={len(ready_signals(main_results, pump_results))} "
        f"revalidation_mode={revalidation_summary.get('mode', 'streaming')} "
        f"elapsed={time.time()-started:.1f}s"
    )
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
