#!/usr/bin/env python3
from __future__ import annotations

"""BS-owned Pure-BS native discovery refresh.

This wrapper consolidates operational ownership without changing the native
discovery/scanner algorithm. It refreshes the existing V4 native discovery
tracker only when stale, then emits the bounded point-in-time selection
snapshot consumed by Unified Opportunity Phase 1.

No READY, Paper, Telegram, BE, or live-order authority exists here.
"""

import argparse
from datetime import UTC, datetime, timedelta
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile
from typing import Any, Mapping

from screener_v33.config import is_excluded_spot_symbol
from screener_v33.high_mover_continuation import (
    canonical_continuation_observations,
    tracker_rows,
)

MODEL = "SPOT_V4_BS_PURE_DISCOVERY_REFRESH_V1"
SCHEMA_VERSION = "1.0.0"
SNAPSHOT_MODEL = "SPOT_V4_SCHEDULER_POINT_IN_TIME_LEDGER_V1"
SELECTION_POLICY = "SAME_NATIVE_CYCLE_PRE_PUMP_ARMED_THEN_EXISTING_RANKING"
DISCOVERY_OWNER = "SPOT_V4_UNIFIED_BS"

DEFAULT_APP_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/app")
DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_STATE_ROOT = (
    DEFAULT_RUNTIME_ROOT / "research" / "spot_v4_bs_pure_discovery_refresh_v1"
)
DEFAULT_MAX_AGE_MINUTES = 12.0
# Legacy is unchanged (300s). S8 measured native discovery PASS at 330.883s;
# candidate-only policy gives native 450s plus isolated group cleanup.
S8_CODE_ROOT_ENABLED = bool(os.environ.get("SPOT_V4_S8_TRUSTED_CODE_ROOT", "").strip())
DEFAULT_REFRESH_TIMEOUT_SECONDS = 450 if S8_CODE_ROOT_ENABLED else 300
DEFAULT_ACTIVE_HOURS = 8.0
DEFAULT_MAX_SYMBOLS = 60

EXPECTED_BLOBS = {
    "coin_screener_v3_3.py": "83d845e737862e173bac270751604452397fb50f",
    "scripts/spot_v4_discovery_cycle_rc1.py": "248560006f88dd85af35e3ad2dab18d56f34e50f",
    "scripts/run_spot_v4_discovery_rc1.sh": "e634eb42ceca9220bc0c2caaa9ca8b48f69801ea",
}


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, delete=False
    ) as handle:
        json.dump(
            dict(payload),
            handle,
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
            default=str,
        )
        handle.write("\n")
        temp = Path(handle.name)
    os.replace(temp, path)
    path.chmod(0o644)


def _json(path: Path, default: Any = None) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        stamp = value
    else:
        try:
            stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except ValueError:
            return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC)


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _git_blob(path: Path) -> str:
    proc = subprocess.run(
        ["git", "hash-object", str(path)],
        check=False,
        capture_output=True,
        text=True,
        timeout=10,
    )
    return (proc.stdout or "").strip() if proc.returncode == 0 else ""


def _source_parity(app_root: Path) -> tuple[bool, dict[str, Any]]:
    rows = {}
    passed = True
    for relative, expected in EXPECTED_BLOBS.items():
        path = app_root / relative
        actual = _git_blob(path) if path.is_file() else ""
        ok = actual == expected
        rows[relative] = {
            "expected_blob": expected,
            "actual_blob": actual or None,
            "pass": ok,
        }
        passed = passed and ok
    return passed, rows


def _discovery_completed_at(runtime_root: Path) -> datetime | None:
    status = _json(runtime_root / "state" / "discovery_status.json", {})
    if not isinstance(status, Mapping):
        return None
    if str(status.get("cycle_status") or "").upper() != "PASS":
        return None
    return _ts(status.get("completed_at"))


def _tracker_fresh(
    runtime_root: Path,
    *,
    now: datetime,
    max_age_minutes: float,
) -> tuple[bool, float | None]:
    tracker = runtime_root / "state" / "forward_high_mover_v4.json"
    if not tracker.is_file():
        return False, None
    completed = _discovery_completed_at(runtime_root)
    if completed is None:
        return False, None
    age = max(0.0, (now - completed).total_seconds() / 60.0)
    return age <= max(1.0, float(max_age_minutes)), age


def _native_discovery_python(*, app_root: Path, runtime_root: Path) -> Path:
    """S8 must use the immutable release interpreter, never a state-root venv."""
    code_root = os.environ.get("SPOT_V4_S8_TRUSTED_CODE_ROOT", "").strip()
    if not code_root:
        return runtime_root / ".venv" / "bin" / "python"

    sha = os.environ.get("SPOT_V4_S8_EXACT_MERGED_SHA", "").strip()
    trusted = os.environ.get("SPOT_V4_S8_TRUSTED_PYTHON", "").strip()
    expected_code = Path("/opt/bottrade-spot/releases") / sha / "app"
    expected_python = expected_code.parent / "venv/bin/python"
    if (len(sha) != 40 or any(ch not in "0123456789abcdef" for ch in sha)
            or app_root != expected_code or code_root != str(expected_code)
            or trusted != str(expected_python)):
        raise RuntimeError("S8_NATIVE_DISCOVERY_EXACT_INTERPRETER_CONTRACT")

    path = expected_python
    st = path.lstat()
    if (path.is_symlink() or not path.is_file() or st.st_uid != 0
            or st.st_mode & 0o022 or not os.access(path, os.X_OK)):
        raise RuntimeError("S8_NATIVE_DISCOVERY_INTERPRETER_UNTRUSTED")

    # The legacy discovery runner sources runtime_root/.env if present.
    # Candidate S8 must never load an environment file from mutable state.
    env_file = runtime_root / ".env"
    if env_file.exists() or env_file.is_symlink():
        raise RuntimeError("S8_NATIVE_DISCOVERY_MUTABLE_ENV_DENIED")
    return path


def _refresh_native_discovery(
    *,
    app_root: Path,
    runtime_root: Path,
    timeout_seconds: int,
) -> subprocess.CompletedProcess[str]:
    runner = app_root / "scripts" / "run_spot_v4_discovery_rc1.sh"
    if not runner.is_file():
        raise RuntimeError("PURE_BS_NATIVE_DISCOVERY_RUNNER_MISSING")
    python = _native_discovery_python(app_root=app_root, runtime_root=runtime_root)
    env = dict(os.environ)
    env.update(
        {
            "SPOT_V4_RUNTIME_ROOT": str(runtime_root),
            "SPOT_V4_APP_ROOT": str(app_root),
            "SPOT_V4_PYTHON": str(python),
            "LIVE_TRADING": "false",
            "BLOCK_LIVE_ORDER": "true",
        }
    )
    if S8_CODE_ROOT_ENABLED:
        # S8-only: kill the *whole* scanner/Bash process group on deadline,
        # not just the Bash parent. Legacy subprocess.run path stays intact.
        from spot_v4_s8_native_subprocess_v1 import run_native_group

        return run_native_group(
            ["/bin/bash", str(runner)], env=env,
            timeout_seconds=max(60, int(timeout_seconds)),
        )
    return subprocess.run(
        ["/bin/bash", str(runner)],
        check=False,
        capture_output=True,
        text=True,
        timeout=max(60, int(timeout_seconds)),
        env=env,
    )



def _verified_native_pre_pump_candidates(
    runtime_root: Path, *, now: datetime
) -> dict[str, dict[str, Any]]:
    """Reuse the same completed native scanner cycle, never a historic ARMED flag.

    No new scan, network read or scheduler. If source provenance or freshness
    is not independently verified, retain the original priority ordering.
    """
    status = _json(runtime_root / "state" / "discovery_status.json", {})
    if not isinstance(status, Mapping) or status.get("cycle_status") != "PASS":
        return {}
    completed = _ts(status.get("completed_at"))
    started = _ts(status.get("started_at"))
    if not completed or not (0 <= (now - completed).total_seconds() <=
                             DEFAULT_MAX_AGE_MINUTES * 60):
        return {}
    if started is not None and (started > completed or
                                (completed - started).total_seconds() > 450):
        return {}
    path_text = status.get("output_dir")
    if not isinstance(path_text, str) or not path_text:
        return {}
    directory = Path(path_text)
    # Existing native owner publishes runs directly below discovery, never an
    # arbitrary path; prevent crossing the S8 discovery source trust boundary.
    root = runtime_root / "discovery"
    if (not directory.is_absolute()
            or directory.parent != root
            or directory.is_symlink()
            or not directory.name.startswith("run_")
            or not directory.is_dir()):
        return {}
    snapshot = directory / "hasil_screener_v3_3.json"
    try:
        if (snapshot.is_symlink() or not snapshot.is_file()
                or snapshot.stat().st_size > 12_000_000):
            return {}
    except OSError:
        return {}
    rows = _json(snapshot)
    if not isinstance(rows, list):
        return {}
    output: dict[str, dict[str, Any]] = {}
    for row in rows:
        if not isinstance(row, Mapping):
            continue
        symbol = str(row.get("symbol") or "").upper()
        observed = _ts(row.get("snapshot_as_of"))
        if (not symbol or is_excluded_spot_symbol(symbol)
                or row.get("best_mode") != "PRE_PUMP_STRUCTURE_ARMED"
                or row.get("status") not in ("ARMED", "WAIT_TRIGGER", "PRE_PUMP_WATCH")
                or row.get("closed_candle_only") is not True
                or not isinstance(row.get("market_guard"), Mapping)
                or row["market_guard"].get("passed") is not True
                or not isinstance(row.get("market_data_freshness"), Mapping)
                or row["market_data_freshness"].get("passed") is not True
                or not observed
                or not (0 <= (completed - observed).total_seconds()
                        <= DEFAULT_MAX_AGE_MINUTES * 60)
                or (started is not None and observed < started)
                or not (0 <= (now - observed).total_seconds()
                        <= (DEFAULT_MAX_AGE_MINUTES * 60 + 450))):
            continue
        score = _float(row.get("score"))
        if score is None or score <= 0 or symbol in output:
            continue
        output[symbol] = {
            "status": row["status"],
            "score": score,
        }
    return output


def _selection_snapshot(
    *,
    runtime_root: Path,
    now: datetime,
    active_hours: float,
    max_symbols: int,
) -> dict[str, Any]:
    tracker = runtime_root / "state" / "forward_high_mover_v4.json"
    if not tracker.is_file():
        raise RuntimeError("PURE_BS_TRACKER_MISSING")

    raw_rows = tracker_rows(tracker)
    observations = canonical_continuation_observations(raw_rows)
    cutoff = now - timedelta(hours=max(1.0, float(active_hours)))

    ranked: list[dict[str, Any]] = []
    for symbol, raw in observations.items():
        symbol_text = str(symbol or "").upper()
        if not symbol_text or is_excluded_spot_symbol(symbol_text):
            continue
        if not isinstance(raw, Mapping):
            continue
        observation = dict(raw)
        discovered = _ts(observation.get("first_discovered_at"))
        if discovered is None:
            continue
        last_seen = _ts(
            observation.get("last_observed_at") or observation.get("checkpoint_at")
        )
        if last_seen is not None and last_seen < cutoff:
            continue

        current_move = _float(observation.get("last_forward_return_pct")) or 0.0
        peak_move = _float(observation.get("max_forward_return_pct")) or 0.0
        watch_rank = (
            2
            if observation.get("first_armed_at")
            else 1
            if observation.get("first_watch_at")
            else 0
        )
        ranked.append(
            {
                "symbol": symbol_text,
                "observation": observation,
                "priority": (
                    watch_rank,
                    max(current_move, peak_move, 0.0),
                    discovered.timestamp(),
                    last_seen.timestamp() if last_seen else 0.0,
                ),
            }
        )

    # The existing native scanner already computes current closed-bar
    # PRE_PUMP_STRUCTURE_ARMED evidence with market and freshness guards.
    # Before this repair, stale historical max-forward-return dominated all
    # 60 Pure BS slots and excluded most CURRENT native ARMED candidates.
    ranked.sort(key=lambda row: row["priority"], reverse=True)
    limit = max(1, int(max_symbols))
    native_current = _verified_native_pre_pump_candidates(
        runtime_root, now=now
    )
    native_priority = [
        row for row in ranked if row["symbol"] in native_current
    ]
    native_priority.sort(
        key=lambda row: (
            {"ARMED": 2, "WAIT_TRIGGER": 1, "PRE_PUMP_WATCH": 0}[
                native_current[row["symbol"]]["status"]
            ],
            native_current[row["symbol"]]["score"],
            row["priority"][3],
        ),
        reverse=True,
    )
    # Bounded portion of the EXISTING capacity; never allow unverified
    # historical first_armed_at or checkpoint-relative <4% alone to displace.
    selected_native = native_priority[:max(1, limit // 3)]
    already = {row["symbol"] for row in selected_native}
    selected_active = [
        row for row in ranked if row["symbol"] not in already
    ][:max(0, limit - len(selected_native))]
    selected_rows = selected_native + selected_active
    selected_symbols = {row["symbol"] for row in selected_rows}
    ordered = selected_rows + [
        row for row in ranked if row["symbol"] not in selected_symbols
    ]
    candidates = []
    for rank, row in enumerate(ordered, start=1):
        observation = row["observation"]
        priority = row["priority"]
        candidates.append(
            {
                "symbol": row["symbol"],
                "rank": rank,
                "selected": rank <= limit,
                "watch_rank": int(priority[0]),
                "ranking_move_pct": float(priority[1]),
                "current_move_pct": observation.get("last_forward_return_pct"),
                "peak_move_pct": observation.get("max_forward_return_pct"),
                "checkpoint_price": observation.get("checkpoint_price"),
                "checkpoint_at": observation.get("checkpoint_at"),
                "first_discovered_at": observation.get("first_discovered_at"),
                "first_watch_at": observation.get("first_watch_at"),
                "first_armed_at": observation.get("first_armed_at"),
                "last_seen_at": (
                    observation.get("last_observed_at")
                    or observation.get("checkpoint_at")
                ),
                # Legacy generation overlay was observability-only. Phase-4 owns
                # canonical generation identity; do not import legacy generation
                # authority into the new BS discovery snapshot.
                "generation_episode_id": None,
                "generation_trigger_at": None,
            }
        )

    return {
        "model": SNAPSHOT_MODEL,
        "schema_version": "1.0.0",
        "producer_model": MODEL,
        "producer_schema_version": SCHEMA_VERSION,
        "execution_effect": "NONE",
        "production_gate_change": "NO",
        "scheduler_policy_changed": False,
        "observed_at": now.isoformat(),
        "active_hours": float(active_hours),
        "max_last_seen_age_hours": float(active_hours),
        "active_hours_semantics": "LAST_SEEN_RECENCY_NOT_SETUP_AGE",
        "setup_age_timeout": False,
        "max_symbols": limit,
        "eligible_count": len(ranked),
        "selected_count": min(len(ranked), limit),
        "selection_policy": SELECTION_POLICY,
        "ranking_policy": (
            "PASS_A_CURRENT_VERIFIED_NATIVE_PRE_PUMP_ARMED,"
            "CAPACITY_ONE_THIRD_MAX,"
            "PASS_B_EXISTING_WATCH_RANK_AND_HISTORICAL_PRIORITY,"
            "PHASE3_PLUS_DECIDES_STRUCTURE_NOT_DISCOVERY"
        ),
        "discovery_owner": DISCOVERY_OWNER,
        "legacy_generation_overlay_imported": False,
        "candidates": candidates,
    }


def run(
    *,
    app_root: Path = DEFAULT_APP_ROOT,
    runtime_root: Path = DEFAULT_RUNTIME_ROOT,
    state_root: Path = DEFAULT_STATE_ROOT,
    now: datetime | None = None,
    max_age_minutes: float = DEFAULT_MAX_AGE_MINUTES,
    active_hours: float = DEFAULT_ACTIVE_HOURS,
    max_symbols: int = DEFAULT_MAX_SYMBOLS,
    refresh_timeout_seconds: int = DEFAULT_REFRESH_TIMEOUT_SECONDS,
    refresh_fn: Any = _refresh_native_discovery,
) -> dict[str, Any]:
    now = (now or datetime.now(UTC)).astimezone(UTC)
    state_root.mkdir(parents=True, exist_ok=True)

    parity_ok, parity = _source_parity(app_root)
    summary: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": now.isoformat().replace("+00:00", "Z"),
        "discovery_owner": DISCOVERY_OWNER,
        "source_parity": parity,
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "max_age_minutes": float(max_age_minutes),
        "tracker_refresh_max_age_minutes": float(max_age_minutes),
        "active_hours": float(active_hours),
        "max_last_seen_age_hours": float(active_hours),
        "active_hours_semantics": "LAST_SEEN_RECENCY_NOT_SETUP_AGE",
        "setup_age_timeout": False,
        "max_symbols": int(max_symbols),
    }
    if not parity_ok:
        summary.update(
            {
                "status": "FAIL_CLOSED_SOURCE_BLOB_MISMATCH",
                "refreshed": False,
            }
        )
        _atomic_json(state_root / "latest_summary.json", summary)
        return summary

    fresh, age = _tracker_fresh(
        runtime_root, now=now, max_age_minutes=max_age_minutes
    )
    summary["tracker_age_minutes_before"] = round(age, 6) if age is not None else None
    refreshed = False

    if not fresh:
        try:
            proc = refresh_fn(
                app_root=app_root,
                runtime_root=runtime_root,
                timeout_seconds=refresh_timeout_seconds,
            )
        except subprocess.TimeoutExpired:
            if not S8_CODE_ROOT_ENABLED:
                raise  # Never alter legacy error semantics.
            summary.update({
                "status": "FAIL_CLOSED_NATIVE_DISCOVERY_TIMEOUT",
                "refreshed": False,
                "native_timeout_seconds": int(refresh_timeout_seconds),
                "native_subprocess_group_cleanup": "SIGTERM_THEN_SIGKILL",
                "scanner_returncode": None,
            })
            _atomic_json(state_root / "latest_summary.json", summary)
            return summary
        except Exception as exc:
            if not S8_CODE_ROOT_ENABLED:
                raise
            summary.update({
                "status": "FAIL_CLOSED_NATIVE_DISCOVERY_EXCEPTION",
                "refreshed": False,
                "error_type": type(exc).__name__,
                "scanner_returncode": None,
            })
            _atomic_json(state_root / "latest_summary.json", summary)
            return summary
        summary["scanner_returncode"] = int(proc.returncode)
        summary["scanner_stdout_tail"] = (proc.stdout or "")[-2000:]
        summary["scanner_stderr_tail"] = (proc.stderr or "")[-2000:]
        if proc.returncode != 0:
            summary.update(
                {
                    "status": "FAIL_CLOSED_NATIVE_DISCOVERY_REFRESH",
                    "refreshed": False,
                }
            )
            _atomic_json(state_root / "latest_summary.json", summary)
            return summary
        refreshed = True

    fresh_after, age_after = _tracker_fresh(
        runtime_root, now=datetime.now(UTC), max_age_minutes=max_age_minutes
    )
    if not fresh_after:
        summary.update(
            {
                "status": "FAIL_CLOSED_TRACKER_STALE_AFTER_REFRESH",
                "refreshed": refreshed,
                "tracker_age_minutes_after": (
                    round(age_after, 6) if age_after is not None else None
                ),
            }
        )
        _atomic_json(state_root / "latest_summary.json", summary)
        return summary

    snapshot_now = datetime.now(UTC)
    snapshot = _selection_snapshot(
        runtime_root=runtime_root,
        now=snapshot_now,
        active_hours=active_hours,
        max_symbols=max_symbols,
    )
    _atomic_json(state_root / "latest.json", snapshot)

    summary.update(
        {
            "status": "PASS",
            "refreshed": refreshed,
            "refresh_reason": "TRACKER_STALE_OR_MISSING" if refreshed else "TRACKER_FRESH",
            "tracker_age_minutes_after": (
                round(age_after, 6) if age_after is not None else None
            ),
            "snapshot_path": str(state_root / "latest.json"),
            "snapshot_model": snapshot["model"],
            "eligible_count": snapshot["eligible_count"],
            "selected_count": snapshot["selected_count"],
            "legacy_paper_owner_used": False,
            "legacy_signal_dev_used": False,
        }
    )
    _atomic_json(state_root / "latest_summary.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--app-root", type=Path, default=DEFAULT_APP_ROOT)
    parser.add_argument("--runtime-root", type=Path, default=DEFAULT_RUNTIME_ROOT)
    parser.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    parser.add_argument("--max-age-minutes", type=float, default=DEFAULT_MAX_AGE_MINUTES)
    parser.add_argument("--active-hours", type=float, default=DEFAULT_ACTIVE_HOURS)
    parser.add_argument("--max-symbols", type=int, default=DEFAULT_MAX_SYMBOLS)
    parser.add_argument("--refresh-timeout-seconds", type=int, default=DEFAULT_REFRESH_TIMEOUT_SECONDS)
    args = parser.parse_args()

    summary = run(
        app_root=args.app_root,
        runtime_root=args.runtime_root,
        state_root=args.state_root,
        max_age_minutes=args.max_age_minutes,
        active_hours=args.active_hours,
        max_symbols=args.max_symbols,
        refresh_timeout_seconds=args.refresh_timeout_seconds,
    )
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True))
    return 0 if summary.get("status") == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
