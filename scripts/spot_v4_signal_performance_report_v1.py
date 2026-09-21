#!/usr/bin/env python3
from __future__ import annotations

"""Signal Performance Report V1 dispatcher + Major Mover internal research host.

One 5-minute dispatcher replaces the public Major Mover Telegram timer:
- Major Mover research still runs every cycle with telegram_enabled=False;
- DAILY/WEEKLY/MONTHLY reports share one idempotent dispatcher;
- reports are presentation/reporting only and never feed decisions;
- one period is sent at most once, tracked by UTC period-end watermark.
"""

from datetime import UTC, datetime, time, timedelta
import importlib.util
import json
import os
from pathlib import Path
import sys
from typing import Any, Mapping
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SOP_PATH = ROOT / "scripts" / "spot_v4_sop_analysis_packet_v1_2.py"
MAJOR_MOVER_PATH = ROOT / "scripts" / "spot_v4_major_mover_telegram_v1.py"

from screener_v33.spot_v4.signal_performance_report_v1 import (  # noqa: E402
    aggregate,
    render_report_telegram,
)
from screener_v33.spot_v4.telegram_public_signal_id_v1 import (  # noqa: E402
    PublicSignalIdStore,
)

MODEL = "SPOT_V4_SIGNAL_PERFORMANCE_REPORT_DISPATCHER_V1"
SCHEMA_VERSION = "1.0.0"
WIB = ZoneInfo("Asia/Jakarta")
DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"DEPENDENCY_LOAD_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


SOP = _load(SOP_PATH, "spot_v4_sop_analysis_packet_v1_2_for_report_dispatcher")
MAJOR = _load(MAJOR_MOVER_PATH, "spot_v4_major_mover_internal_for_report_dispatcher")


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(
        json.dumps(dict(payload), indent=2, sort_keys=True, ensure_ascii=False, default=str)
        + "\n",
        encoding="utf-8",
    )
    os.replace(tmp, path)


def _load_json(path: Path, default: Any) -> Any:
    if not path.is_file():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def _parse_ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        stamp = value
    else:
        try:
            stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except ValueError:
            return None
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC)


def _iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _period(
    cadence: str,
    now: datetime,
) -> tuple[datetime, datetime]:
    local = now.astimezone(WIB)
    cadence = cadence.upper()
    if cadence == "DAILY":
        end_local = datetime.combine(local.date(), time.min, WIB)
        start_local = end_local - timedelta(days=1)
    elif cadence == "WEEKLY":
        current_week_start = datetime.combine(
            local.date() - timedelta(days=local.weekday()),
            time.min,
            WIB,
        )
        end_local = current_week_start
        start_local = end_local - timedelta(days=7)
    elif cadence == "MONTHLY":
        end_local = datetime(local.year, local.month, 1, tzinfo=WIB)
        if local.month == 1:
            start_local = datetime(local.year - 1, 12, 1, tzinfo=WIB)
        else:
            start_local = datetime(local.year, local.month - 1, 1, tzinfo=WIB)
    else:
        raise ValueError("REPORT_CADENCE_INVALID")
    return start_local.astimezone(UTC), end_local.astimezone(UTC)


def due_periods(
    *,
    now: datetime,
    state: Mapping[str, Any],
) -> list[tuple[str, datetime, datetime]]:
    local = now.astimezone(WIB)
    result: list[tuple[str, datetime, datetime]] = []

    for cadence in ("DAILY", "WEEKLY", "MONTHLY"):
        if cadence == "WEEKLY" and local.weekday() != 0:
            continue
        if cadence == "MONTHLY" and local.day != 1:
            continue

        start, end = _period(cadence, now)
        key = f"last_{cadence.lower()}_period_end"
        previous = _parse_ts(state.get(key))
        if previous is None or end > previous:
            result.append((cadence, start, end))
    return result


def _route() -> tuple[str, str, int | None]:
    MAJOR.hm.load_env_file()
    token = (
        os.environ.get("SPOT_V4_REPORT_TELEGRAM_TOKEN")
        or os.environ.get("TELEGRAM_BOT_TOKEN")
        or os.environ.get("TELEGRAM_SPOT_BOT_TOKEN")
        or os.environ.get("TELEGRAM_TOKEN")
        or ""
    ).strip()
    chat = (
        os.environ.get("SPOT_V4_REPORT_TELEGRAM_CHAT_ID")
        or os.environ.get("TELEGRAM_CHAT_MAJOR_MOVER")
        or os.environ.get("TELEGRAM_MAJOR_MOVER_CHAT_ID")
        or os.environ.get("TELEGRAM_CHAT_ID")
        or os.environ.get("TELEGRAM_SPOT_CHAT_ID")
        or ""
    ).strip()
    raw_thread = (
        os.environ.get("SPOT_V4_REPORT_TELEGRAM_THREAD_ID")
        or os.environ.get("TELEGRAM_THREAD_MAJOR_MOVER")
        or os.environ.get("TELEGRAM_MAJOR_MOVER_THREAD_ID")
        or ""
    ).strip()
    try:
        thread = int(raw_thread) if raw_thread else None
    except ValueError:
        thread = None
    return token, chat, thread


def _send_report(text: str, *, dry_run: bool) -> dict[str, Any]:
    if dry_run:
        return {"action": "DRY_RUN", "message_id": None}
    token, chat, thread = _route()
    if not token or not chat:
        return {"action": "ERROR", "error": "TELEGRAM_TOKEN_OR_CHAT_MISSING"}
    payload: dict[str, str] = {
        "chat_id": chat,
        "text": text,
        "disable_web_page_preview": "true",
    }
    if thread is not None:
        payload["message_thread_id"] = str(thread)
    body = urllib.parse.urlencode(payload).encode("utf-8")
    request = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=body,
        headers={"User-Agent": MODEL},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            result = json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        return {"action": "ERROR", "error": f"TELEGRAM_REQUEST_FAILED:{type(exc).__name__}"}
    if not isinstance(result, Mapping) or not result.get("ok"):
        return {"action": "ERROR", "error": "TELEGRAM_API_NOT_OK"}
    row = result.get("result") if isinstance(result.get("result"), Mapping) else {}
    return {"action": "SENT", "message_id": row.get("message_id")}


def _packet_pairs(runtime_root: Path) -> tuple[list[tuple[dict[str, Any], dict[str, Any]]], list[dict[str, Any]]]:
    decisions = runtime_root / "research/spot_v4_multi_strategy_paper_v1/decisions"
    pairs: list[tuple[dict[str, Any], dict[str, Any]]] = []
    errors: list[dict[str, Any]] = []
    for path in sorted(decisions.glob("MSP-*.json")):
        try:
            row = json.loads(path.read_text(encoding="utf-8"))
            signal_id = str(row.get("signal_id") or path.stem)
            decision = SOP.build_decision_packet(
                runtime_root=runtime_root,
                signal_id=signal_id,
            )
            update = SOP.build_update_packet(
                runtime_root=runtime_root,
                signal_id=signal_id,
                decision_packet=decision,
            )
            pairs.append((decision, update))
        except Exception as exc:
            errors.append(
                {
                    "path": str(path),
                    "error": f"{type(exc).__name__}:{exc}",
                }
            )
    return pairs, errors


def run_once(
    runtime_root: Path,
    *,
    now: datetime | None = None,
    dry_run: bool = False,
    run_major_mover_internal: bool = True,
) -> dict[str, Any]:
    now = (now or datetime.now(UTC)).astimezone(UTC)
    root = Path(runtime_root)
    state_dir = root / "research/spot_v4_signal_performance_report_v1"
    state_path = state_dir / "dispatcher_state.json"
    state = _load_json(state_path, {})
    if not isinstance(state, dict):
        state = {}

    major_result: dict[str, Any] = {
        "status": "SKIPPED_DRY_RUN" if dry_run else "SKIPPED"
    }
    if run_major_mover_internal and not dry_run:
        try:
            major_summary = MAJOR.run_once(
                root,
                top_n=5,
                max_market_scan=60,
                dry_run=False,
                telegram_enabled=False,
            )
            major_result = {
                "status": "PASS",
                "current_candidate_count": major_summary.get("current_candidate_count"),
                "shortlist_count": major_summary.get("shortlist_count"),
                "telegram_action": (major_summary.get("telegram") or {}).get("action"),
            }
        except Exception as exc:
            major_result = {
                "status": "ERROR",
                "error": f"{type(exc).__name__}:{exc}",
            }

    due = due_periods(now=now, state=state)
    public_signal_ids = PublicSignalIdStore(
        root
        / "research/spot_v4_multi_strategy_paper_v1/public_signal_ids_v1.json"
    ).public_mapping()
    pairs: list[tuple[dict[str, Any], dict[str, Any]]] | None = None
    packet_errors: list[dict[str, Any]] = []
    deliveries: list[dict[str, Any]] = []

    for cadence, start, end in due:
        if pairs is None:
            pairs, packet_errors = _packet_pairs(root)
        report = aggregate(
            pairs,
            cadence=cadence,
            period_start=start,
            period_end=end,
            public_signal_ids=public_signal_ids,
        )
        text = render_report_telegram(report)
        delivery = _send_report(text, dry_run=dry_run)
        item = {
            "cadence": cadence,
            "period_start": _iso(start),
            "period_end": _iso(end),
            "report": report,
            "delivery": delivery,
        }
        deliveries.append(item)
        if delivery.get("action") in {"SENT", "DRY_RUN"}:
            if not dry_run:
                state[f"last_{cadence.lower()}_period_end"] = _iso(end)
                state[f"last_{cadence.lower()}_message_id"] = delivery.get("message_id")
            if not dry_run:
                report_path = (
                    state_dir
                    / "reports"
                    / cadence.lower()
                    / f"{end.astimezone(WIB).strftime('%Y%m%dT%H%M%S')}.json"
                )
                _atomic_json(report_path, item)

    state.update(
        {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "last_observed_at": _iso(now),
            "telegram_topic": "📊 LAPORAN",
            "major_mover_public_telegram": False,
            "major_mover_internal_research": True,
        }
    )
    if not dry_run:
        _atomic_json(state_path, state)

    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "observed_at": _iso(now),
        "dry_run": dry_run,
        "major_mover_internal": major_result,
        "due_count": len(due),
        "deliveries": deliveries,
        "packet_error_count": len(packet_errors),
        "packet_errors": packet_errors[:50],
        "state": state,
    }
    if not dry_run:
        _atomic_json(state_dir / "latest_summary.json", summary)
    return summary


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime-root", type=Path, default=DEFAULT_RUNTIME_ROOT)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--no-major-mover", action="store_true")
    args = parser.parse_args()

    summary = run_once(
        args.runtime_root,
        dry_run=args.dry_run,
        run_major_mover_internal=not args.no_major_mover,
    )
    print(f"MODEL={summary['model']}")
    print(f"MAJOR_MOVER_INTERNAL_STATUS={summary['major_mover_internal'].get('status')}")
    print("MAJOR_MOVER_PUBLIC_TELEGRAM=NO")
    print(f"REPORT_DUE_COUNT={summary['due_count']}")
    print(f"PACKET_ERROR_COUNT={summary['packet_error_count']}")
    for item in summary["deliveries"]:
        print(
            "REPORT_"
            + str(item["cadence"])
            + "_ACTION="
            + str((item["delivery"] or {}).get("action"))
        )
    return 0 if summary["packet_error_count"] == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
