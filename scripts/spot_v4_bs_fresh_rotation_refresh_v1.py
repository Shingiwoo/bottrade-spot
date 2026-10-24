#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
from datetime import UTC, datetime
from pathlib import Path
import subprocess
import tempfile
from typing import Any, Callable

MODEL = "SPOT_V4_BS_FRESH_ROTATION_REFRESH_V2"
SCHEMA_VERSION = "2.2.0"
EXPECTED_SCANNER_BLOB = "97a2c25e3127bb5ca6408568ba994b85a6cdf77e"
EXPECTED_CLIENT_BLOB = "b854d9364525b095bf88fa4557958aec87af88ed"  # Legacy pin unchanged
S8_EXPECTED_CLIENT_BLOB = "2df74dc44a212f4da05dcacb6e6af69379ec031f"
DEFAULT_SCANNER = Path(
    "/home/coin_screener_v4_0_0_rc1_1/app/scripts/"
    "spot_v4_bs_fresh_rotation_top10_v1.py"
)
DEFAULT_RUNTIME_PYTHON = Path(
    "/home/coin_screener_v4_0_0_rc1_1/.venv/bin/python"
)
DEFAULT_CLIENT = Path(
    "/home/coin_screener_v4_0_0_rc1_1/app/screener_v33/client.py"
)
DEFAULT_SNAPSHOT = Path(
    "/home/market-intelligence-research/fresh_rotation_top10_latest.json"
)
DEFAULT_STATE_ROOT = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_bs_fresh_rotation_refresh_v1"
)
DEFAULT_MAX_AGE_MINUTES = 12.0
MODEL_PREFIX = "FRESH_ROTATION_TOP10_"

# Optional, branch-only S8R-4L release wiring. Without the opt-in env flag
# all default paths and execution behavior remain unchanged.
_S8_CODE_ROOT_OPT_IN = bool(os.environ.get("SPOT_V4_S8_TRUSTED_CODE_ROOT", "").strip())
S8_FRESH_ROTATION_WORKERS = 14
# In candidate mode, pin the reviewed immutable-release UDS client, not the
# legacy HTTP client. Both modes still fail closed on any unpinned blob.
DEFAULT_EXPECTED_CLIENT_BLOB = (
    S8_EXPECTED_CLIENT_BLOB if _S8_CODE_ROOT_OPT_IN else EXPECTED_CLIENT_BLOB
)
if _S8_CODE_ROOT_OPT_IN:
    from spot_v4_s8_hotpath_opt_in_v1 import (
        candidate_child_environment as _s8_candidate_child_environment,
        child_code_path as _s8_child_code_path,
        select as _s8_select,
    )

    _S8_ROOTS = _s8_select(__file__)
    DEFAULT_SCANNER = _s8_child_code_path(
        _S8_ROOTS, "scripts/spot_v4_bs_fresh_rotation_top10_v1.py"
    )
    DEFAULT_CLIENT = _s8_child_code_path(_S8_ROOTS, "screener_v33/client.py")
    DEFAULT_RUNTIME_PYTHON = Path(
        os.environ.get("SPOT_V4_S8_TRUSTED_PYTHON", "")
    )
    # In S8 only, both snapshot and rejection evidence belong to the
    # isolated candidate BS state root, never the legacy /home writers.
    _S8_FRESH_ROOT = Path(_S8_ROOTS["runtime_root"])
    if _S8_FRESH_ROOT != Path("/var/lib/bottrade-spot-s8/bs"):
        raise RuntimeError("S8_FRESH_ROTATION_BS_STATE_ROOT_REQUIRED")
    DEFAULT_SNAPSHOT = (
        _S8_FRESH_ROOT / "research" /
        "spot_v4_bs_fresh_rotation_refresh_v1" /
        "fresh_rotation_top10_latest.json"
    )
    DEFAULT_STATE_ROOT = (
        _S8_FRESH_ROOT / "research" /
        "spot_v4_bs_fresh_rotation_refresh_v1"
    )
    _S8_FRESH_EVIDENCE = (
        _S8_FRESH_ROOT / "research" /
        "spot_v4_fresh_rotation_funnel_evidence_v1" / "rejections.jsonl"
    )


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, dict) else {}


def _parse_ts(raw: Any) -> datetime | None:
    try:
        value = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _snapshot_age_minutes(
    snapshot: dict[str, Any],
    now: datetime,
) -> float | None:
    meta = (
        snapshot.get("metadata")
        if isinstance(snapshot.get("metadata"), dict)
        else {}
    )
    captured = _parse_ts(meta.get("captured_at_utc"))
    if captured is None:
        return None
    return max(0.0, (now - captured).total_seconds() / 60.0)


def _snapshot_valid(snapshot: dict[str, Any]) -> bool:
    meta = (
        snapshot.get("metadata")
        if isinstance(snapshot.get("metadata"), dict)
        else {}
    )
    model = str(meta.get("model") or "")
    candidates = snapshot.get("candidates")
    return model.startswith(MODEL_PREFIX) and isinstance(candidates, list)


def _atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w",
        encoding="utf-8",
        dir=path.parent,
        delete=False,
    ) as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")
        temp = Path(handle.name)
    os.replace(temp, path)
    path.chmod(0o644)


def _git_blob(path: Path) -> str:
    if not path.is_file():
        return ""
    proc = subprocess.run(
        ["git", "hash-object", str(path)],
        check=False,
        capture_output=True,
        text=True,
        timeout=10,
    )
    return (proc.stdout or "").strip() if proc.returncode == 0 else ""


def run(
    *,
    scanner_path: Path = DEFAULT_SCANNER,
    runtime_python: Path = DEFAULT_RUNTIME_PYTHON,
    client_path: Path = DEFAULT_CLIENT,
    snapshot_path: Path = DEFAULT_SNAPSHOT,
    state_root: Path = DEFAULT_STATE_ROOT,
    expected_scanner_blob: str = EXPECTED_SCANNER_BLOB,
    expected_client_blob: str = DEFAULT_EXPECTED_CLIENT_BLOB,
    max_age_minutes: float = DEFAULT_MAX_AGE_MINUTES,
    now: datetime | None = None,
    blob_fn: Callable[[Path], str] = _git_blob,
    runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
) -> dict[str, Any]:
    # Reject explicit old-app or old-interpreter overrides before reading
    # snapshots, writing diagnostics or executing a scanner.
    _s8_child_env: dict[str, str] | None = None
    if _S8_CODE_ROOT_OPT_IN:
        from spot_v4_s8_hotpath_opt_in_v1 import (
            reject_legacy_executable as _s8_reject_legacy_executable,
        )

        _s8_reject_legacy_executable(
            _S8_ROOTS, scanner=scanner_path, client=client_path,
            interpreter=runtime_python,
        )
        _s8_child_env = _s8_candidate_child_environment(
            _S8_ROOTS, os.environ
        )
    now = (now or datetime.now(UTC)).astimezone(UTC)
    scanner_blob = blob_fn(scanner_path)
    client_blob = blob_fn(client_path)

    summary: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": now.isoformat().replace("+00:00", "Z"),
        "execution_effect": "NONE",
        "canonical_signal_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "discovery_owner": "SPOT_V4_UNIFIED_BS",
        "source_component": "FRESH_ROTATION_TOP10_V1_2+EARLY_SPOT_EXPANSION_V1",
        "source_ownership": "BOTTRADE_SPOT_INTERNAL",
        "external_market_intelligence_runtime_dependency": False,
        "scanner_path": str(scanner_path),
        "scanner_blob": scanner_blob,
        "expected_scanner_blob": expected_scanner_blob,
        "client_path": str(client_path),
        "client_blob": client_blob,
        "expected_client_blob": expected_client_blob,
        "snapshot_path": str(snapshot_path),
        "max_age_minutes": float(max_age_minutes),
    }

    if scanner_blob != expected_scanner_blob:
        summary.update(
            {
                "status": "FAIL_CLOSED_SCANNER_BLOB_MISMATCH",
                "refreshed": False,
            }
        )
        _atomic_json(state_root / "latest_summary.json", summary)
        return summary

    if client_blob != expected_client_blob:
        summary.update(
            {
                "status": "FAIL_CLOSED_CLIENT_BLOB_MISMATCH",
                "refreshed": False,
            }
        )
        _atomic_json(state_root / "latest_summary.json", summary)
        return summary

    before = _read_json(snapshot_path)
    age = _snapshot_age_minutes(before, now)
    summary["snapshot_age_minutes_before"] = (
        round(age, 6) if age is not None else None
    )

    if _snapshot_valid(before) and age is not None and age <= max_age_minutes:
        meta = before.get("metadata") or {}
        summary.update(
            {
                "status": "PASS",
                "refreshed": False,
                "refresh_reason": "SNAPSHOT_FRESH",
                "fresh_model": meta.get("model"),
                "top_n": len(before.get("candidates") or []),
                "candidate_pool_n": len(before.get("candidate_pool") or []),
                "early_spot_expansion_count": int(meta.get("early_spot_expansion_count") or 0),
                "early_hyper_watch_count": int(meta.get("early_hyper_watch_count") or 0),
                "hyper_armed_count": int(meta.get("hyper_armed_count") or 0),
            }
        )
        _atomic_json(state_root / "latest_summary.json", summary)
        return summary

    if not runtime_python.is_file():
        summary.update(
            {
                "status": "FAIL_CLOSED_RUNTIME_PYTHON_MISSING",
                "refreshed": False,
            }
        )
        _atomic_json(state_root / "latest_summary.json", summary)
        return summary

    proc = runner(
        [
            str(runtime_python),
            str(scanner_path),
            "--json-out",
            str(snapshot_path),
            *(
                [
                    "--workers",
                    str(S8_FRESH_ROTATION_WORKERS),
                    "--spot-root",
                    str(_S8_ROOTS["code_root"]),
                ]
                if _S8_CODE_ROOT_OPT_IN else []
            ),
            *(
                ["--evidence-jsonl", str(_S8_FRESH_EVIDENCE)]
                if _S8_CODE_ROOT_OPT_IN else []
            ),
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=180,
        **({"env": _s8_child_env} if _s8_child_env is not None else {}),
    )
    summary["scanner_returncode"] = int(proc.returncode)
    summary["scanner_stdout_tail"] = (proc.stdout or "")[-2000:]
    summary["scanner_stderr_tail"] = (proc.stderr or "")[-2000:]

    after = _read_json(snapshot_path)
    after_age = _snapshot_age_minutes(after, datetime.now(UTC))
    if proc.returncode not in {0, 2} or not _snapshot_valid(after):
        summary.update(
            {
                "status": "FAIL_CLOSED_REFRESH",
                "refreshed": False,
                "snapshot_age_minutes_after": (
                    round(after_age, 6)
                    if after_age is not None
                    else None
                ),
            }
        )
        _atomic_json(state_root / "latest_summary.json", summary)
        return summary

    meta = after.get("metadata") or {}
    summary.update(
        {
            "status": "PASS",
            "refreshed": True,
            "refresh_reason": "MISSING_OR_STALE",
            "snapshot_age_minutes_after": (
                round(after_age, 6)
                if after_age is not None
                else None
            ),
            "fresh_model": meta.get("model"),
            "top_n": len(after.get("candidates") or []),
            "candidate_pool_n": len(after.get("candidate_pool") or []),
            "early_spot_expansion_count": int(meta.get("early_spot_expansion_count") or 0),
            "early_hyper_watch_count": int(meta.get("early_hyper_watch_count") or 0),
            "hyper_armed_count": int(meta.get("hyper_armed_count") or 0),
        }
    )
    _atomic_json(state_root / "latest_summary.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scanner-path", type=Path, default=DEFAULT_SCANNER)
    parser.add_argument(
        "--runtime-python",
        type=Path,
        default=DEFAULT_RUNTIME_PYTHON,
    )
    parser.add_argument(
        "--client-path",
        type=Path,
        default=DEFAULT_CLIENT,
    )
    parser.add_argument(
        "--snapshot-path",
        type=Path,
        default=DEFAULT_SNAPSHOT,
    )
    parser.add_argument(
        "--state-root",
        type=Path,
        default=DEFAULT_STATE_ROOT,
    )
    parser.add_argument(
        "--expected-scanner-blob",
        default=EXPECTED_SCANNER_BLOB,
    )
    parser.add_argument(
        "--expected-client-blob",
        default=DEFAULT_EXPECTED_CLIENT_BLOB,
    )
    parser.add_argument(
        "--max-age-minutes",
        type=float,
        default=DEFAULT_MAX_AGE_MINUTES,
    )
    args = parser.parse_args()

    summary = run(
        scanner_path=args.scanner_path,
        runtime_python=args.runtime_python,
        client_path=args.client_path,
        snapshot_path=args.snapshot_path,
        state_root=args.state_root,
        expected_scanner_blob=args.expected_scanner_blob,
        expected_client_blob=args.expected_client_blob,
        max_age_minutes=args.max_age_minutes,
    )
    print(json.dumps(summary, sort_keys=True))
    return 0 if summary.get("status") == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
