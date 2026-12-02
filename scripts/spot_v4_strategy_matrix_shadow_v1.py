from __future__ import annotations

import argparse
from collections import Counter
from datetime import UTC, datetime
import json
import os
from pathlib import Path
import statistics
import subprocess
from subprocess import TimeoutExpired
import sys
import time
from typing import Any, Iterable, Mapping

# S8 candidate-only code/data separation. Before loading any BS package,
# require the same exact-release path contract as Signal Dev. No env flag:
# the legacy runtime and subprocess locations remain unchanged.
_S8_UNIFIED_CODE_ROOT = None
if os.environ.get("SPOT_V4_S8_TRUSTED_CODE_ROOT", "").strip():
    from spot_v4_s8_hotpath_opt_in_v1 import (
        select as _s8_select_hotpath,
        candidate_child_environment as _s8_candidate_child_environment,
        protected_micro_latest as _s8_protected_micro_latest,
        PathContractError as _S8MicroPathError,
    )

    _s8_unified_selection = _s8_select_hotpath(__file__)
    _S8_UNIFIED_CODE_ROOT = Path(_s8_unified_selection["code_root"])
    _s8_mutable_runtime = Path(_s8_unified_selection["runtime_root"])
    if Path(sys.executable).resolve(strict=False).is_relative_to(
        _s8_mutable_runtime.resolve(strict=False)
    ):
        raise RuntimeError("S8 Unified BS candidate interpreter remains in mutable runtime")
    sys.path.insert(0, str(_S8_UNIFIED_CODE_ROOT))


def _s8_unified_code_app(app_root: Path) -> Path:
    """Root for existing Unified BS children; state always stays in app_root."""
    return _S8_UNIFIED_CODE_ROOT if _S8_UNIFIED_CODE_ROOT is not None else app_root / "app"



# In candidate S8 only, make all existing subprocess.run call sites share one
# reviewed credential boundary. Do NOT monkeypatch the stdlib module globally.
# Keeping the original .run call sites also preserves historical legacy dispatch.
if _S8_UNIFIED_CODE_ROOT is not None:
    _s8_original_subprocess = subprocess

    class _S8CandidateSubprocess:
        def run(self, *args: Any, **kwargs: Any) -> subprocess.CompletedProcess:
            if "env" in kwargs:
                raise RuntimeError("S8 child environment owner collision")
            kwargs["env"] = _s8_candidate_child_environment(
                _s8_unified_selection, os.environ
            )
            return _s8_original_subprocess.run(*args, **kwargs)

    subprocess = _S8CandidateSubprocess()


from screener_v33.spot_v4.strategy_matrix_shadow import (
    EXECUTION_EFFECT,
    MATRIX_CELLS,
    MODEL,
    SCHEMA_VERSION,
    UNDER_SPECIFIED_CELLS,
    evaluate_matrix,
    extract_facts,
    matrix_contract,
)


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, dict) else {}


def _records(path: Path) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    if not path.exists():
        return result
    for item in path.glob("*.json"):
        row = _load(item)
        detection_id = str(row.get("detection_id") or item.stem)
        if row:
            result[detection_id] = row
    return result


def _float(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _median(values: Iterable[Any]) -> float | None:
    clean = [number for value in values if (number := _float(value)) is not None]
    if not clean:
        return None
    return round(float(statistics.median(clean)), 6)


def _hit_rate(rows: list[dict[str, Any]], threshold: float) -> dict[str, Any]:
    eligible = [row for row in rows if _float(row.get("mfe_pct")) is not None]
    hits = sum(1 for row in eligible if float(row["mfe_pct"]) >= threshold)
    n = len(eligible)
    return {"hit": hits, "n": n, "pct": round(hits / n * 100.0, 6) if n else None}


def _outcome(current: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "mfe_pct": _float(current.get("mfe_pct")),
        "mae_pct": _float(current.get("mae_pct")),
        "terminal": bool(current.get("terminal")),
        "age_min": _float(current.get("age_min")),
        "current_return_pct": _float(current.get("current_return_pct")),
    }


def _atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)



def _s8_emit_stage_receipt(app_root: Path, name: str, result: Mapping[str, Any]) -> None:
    """Persist one sanitized candidate stage receipt before the next stage.

    Stdout alone is not trustworthy while systemd-run --pipe is buffered or
    the root operator reaches its external deadline. Legacy stays unchanged.
    """
    if _S8_UNIFIED_CODE_ROOT is None:
        return
    import re

    if not re.fullmatch(r"[A-Z][A-Z0-9_]{2,80}_SIDECAR", name):
        raise RuntimeError("S8_INVALID_STAGE_RECEIPT_NAME")
    status = str(result.get("status") or "UNKNOWN")
    if not re.fullmatch(r"[A-Z][A-Z0-9_]{0,80}", status):
        status = "INVALID_STATUS"
    payload = {
        "model": "SPOT_V4_S8_BS_STAGE_RECEIPT_V1",
        "stage": name,
        "status": status,
        "time_utc": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "source_release": str(_S8_UNIFIED_CODE_ROOT.parent),
        "execution_effect": "NONE",
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }
    returncode = result.get("returncode")
    if type(returncode) is int:
        payload["returncode"] = returncode
    error_type = result.get("error_type")
    if isinstance(error_type, str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,63}", error_type):
        payload["error_type"] = error_type
    _atomic_json(
        app_root / "research" / "spot_v4_s8_bs_stage_receipts_v1"
        / (name.lower() + ".json"),
        payload,
    )

def run(*, early_root: Path, macro_root: Path, output_root: Path, active_max_age_min: float = 180.0) -> dict[str, Any]:
    observed_at = datetime.now(UTC).isoformat().replace("+00:00", "Z")
    early = _records(early_root / "registrations")
    current = _records(early_root / "current")
    macro = _records(macro_root / "registrations")
    cell_rows: dict[str, list[dict[str, Any]]] = {cell: [] for cell in MATRIX_CELLS}
    cell_samples: dict[str, list[dict[str, Any]]] = {cell: [] for cell in MATRIX_CELLS}
    overlap = Counter()
    active_matches: list[dict[str, Any]] = []
    macro_join_count = 0
    baseline_rows: list[dict[str, Any]] = []

    for detection_id, registration in early.items():
        macro_row = macro.get(detection_id)
        if macro_row:
            macro_join_count += 1
        facts = extract_facts(registration, macro_row)
        matrix = evaluate_matrix(facts)
        outcome = _outcome(current.get(detection_id, {}))
        if outcome["mfe_pct"] is not None:
            baseline_rows.append(outcome)
        matched_cells = [cell for cell, result in matrix.items() if result["matched"]]
        overlap[len(matched_cells)] += 1

        for cell in matched_cells:
            row = {
                "detection_id": detection_id,
                "symbol": facts.get("symbol"),
                "detection_at": facts.get("detection_at"),
                "macro_regime": facts.get("macro_regime"),
                "rs_1h_vs_btc_pp": facts.get("rs_1h_vs_btc_pp"),
                "rs_4h_vs_btc_pp": facts.get("rs_4h_vs_btc_pp"),
                "ema5_hold": facts.get("ema5_hold"),
                "ema15_hold": facts.get("ema15_hold"),
                "fill_move_pct": facts.get("fill_move_pct"),
                "mfe_pct": outcome.get("mfe_pct"),
                "mae_pct": outcome.get("mae_pct"),
                "terminal": outcome.get("terminal"),
            }
            cell_rows[cell].append(row)
            if len(cell_samples[cell]) < 5:
                cell_samples[cell].append({key: row[key] for key in (
                    "detection_id", "symbol", "detection_at", "macro_regime", "rs_4h_vs_btc_pp", "ema15_hold"
                )})

        age = outcome.get("age_min")
        if matched_cells and not outcome.get("terminal") and age is not None and age <= active_max_age_min:
            active_matches.append({
                "detection_id": detection_id,
                "symbol": facts.get("symbol"),
                "detection_at": facts.get("detection_at"),
                "age_min": age,
                "matched_cells": matched_cells,
                "macro_regime": facts.get("macro_regime"),
                "rs_1h_vs_btc_pp": facts.get("rs_1h_vs_btc_pp"),
                "rs_4h_vs_btc_pp": facts.get("rs_4h_vs_btc_pp"),
                "ema5_hold": facts.get("ema5_hold"),
                "ema15_hold": facts.get("ema15_hold"),
                "fill_move_pct": facts.get("fill_move_pct"),
                "outcome_used_for_selection": False,
            })

    cell_summary: dict[str, Any] = {}
    for cell in MATRIX_CELLS:
        rows = cell_rows[cell]
        if cell in UNDER_SPECIFIED_CELLS:
            cell_summary[cell] = {
                "status": "EVIDENCE_MISSING",
                "missing_evidence": list(UNDER_SPECIFIED_CELLS[cell]),
                "qualified": 0,
                "selection_uses_outcome": False,
            }
            continue
        cell_summary[cell] = {
            "status": "RESEARCH_HYPOTHESIS_ACTIVE",
            "qualified": len(rows),
            "terminal": sum(1 for row in rows if row.get("terminal")),
            "macro_favorable": sum(1 for row in rows if row.get("macro_regime") == "BTC_NEUTRAL_USDTD_FALLING"),
            "median_mfe_pct": _median(row.get("mfe_pct") for row in rows),
            "median_mae_pct": _median(row.get("mae_pct") for row in rows),
            "hit_rates": {
                "plus_4": _hit_rate(rows, 4.0),
                "plus_8": _hit_rate(rows, 8.0),
                "plus_20": _hit_rate(rows, 20.0),
                "plus_50": _hit_rate(rows, 50.0),
            },
            "samples": cell_samples[cell],
            "selection_uses_outcome": False,
        }

    active_matches.sort(key=lambda row: str(row.get("detection_at") or ""), reverse=True)
    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "observed_at": observed_at,
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "outcome_selection_feedback": "FORBIDDEN",
        "selection_uses_outcome": False,
        "source_contract": {
            "early_entry": "POINT_IN_TIME_REGISTRATION",
            "macro_context": "EXACT_DETECTION_ID_JOIN",
            "outcome": "POST_SELECTION_AGGREGATION_ONLY",
            "market_fetch": "NO",
        },
        "matrix_contract": matrix_contract(),
        "source_counts": {
            "buy_all_registrations": len(early),
            "current_outcome_rows": len(current),
            "macro_join_count": macro_join_count,
        },
        "buy_all_control": {
            "n": len(baseline_rows),
            "median_mfe_pct": _median(row.get("mfe_pct") for row in baseline_rows),
            "median_mae_pct": _median(row.get("mae_pct") for row in baseline_rows),
            "hit_rates": {
                "plus_4": _hit_rate(baseline_rows, 4.0),
                "plus_8": _hit_rate(baseline_rows, 8.0),
                "plus_20": _hit_rate(baseline_rows, 20.0),
                "plus_50": _hit_rate(baseline_rows, 50.0),
            },
        },
        "match_overlap_distribution": {str(key): value for key, value in sorted(overlap.items())},
        "cells": cell_summary,
        "active_matches": active_matches[:20],
        "active_match_count": len(active_matches),
    }
    _atomic_json(output_root / "latest_summary.json", summary)
    return summary


def _run_bs_pure_discovery_sidecar(app_root: Path) -> dict[str, Any]:
    """Refresh the native Pure-BS discovery snapshot under Unified BS ownership."""
    script = _s8_unified_code_app(app_root) / "scripts" / "spot_v4_bs_pure_discovery_refresh_v1.py"
    state_root = app_root / "research" / "spot_v4_bs_pure_discovery_refresh_v1"
    if not script.is_file():
        return {"status": "SKIP_SOURCE_MISSING", "execution_effect": "NONE"}
    try:
        proc = subprocess.run(
            [
                sys.executable,
                str(script),
                "--app-root",
                str(_s8_unified_code_app(app_root)),
                "--runtime-root",
                str(app_root),
                "--state-root",
                str(state_root),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=540 if _S8_UNIFIED_CODE_ROOT is not None else 360,
        )
    except Exception as exc:
        return {
            "status": "FAIL_CLOSED",
            "execution_effect": "NONE",
            "error_type": type(exc).__name__,
        }
    return {
        "status": "PASS" if proc.returncode == 0 else "FAIL_CLOSED",
        "execution_effect": "NONE",
        "returncode": int(proc.returncode),
        "stdout_tail": (proc.stdout or "")[-2000:],
        "stderr_tail": (proc.stderr or "")[-2000:],
    }


S8_FRESH_ROTATION_DEFAULT_MAX_AGE_MINUTES = 12.0
S8_FRESH_ROTATION_STAGGER_TRIGGER_MINUTES = 5.5
S8_FRESH_ROTATION_PROACTIVE_MAX_AGE_MINUTES = 3.0


def _s8_fresh_rotation_stagger_max_age(app_root: Path) -> float:
    """Phase-shift Fresh before the next 5-minute cadence can make Pure heavy.

The previous 9m trigger can be skipped when a natural timer step moves Pure
from roughly 7m to >12m. A 5.5m trigger plus a strict 3m Fresh max-age moves
Fresh heavy work into the prior non-Pure-heavy cycle without accepting older
evidence.
"""
    if _S8_UNIFIED_CODE_ROOT is None:
        return S8_FRESH_ROTATION_DEFAULT_MAX_AGE_MINUTES
    summary = _load(
        app_root
        / "research"
        / "spot_v4_bs_pure_discovery_refresh_v1"
        / "latest_summary.json"
    )
    if str(summary.get("status") or "") != "PASS":
        return S8_FRESH_ROTATION_DEFAULT_MAX_AGE_MINUTES
    if summary.get("refreshed") is not False:
        return S8_FRESH_ROTATION_DEFAULT_MAX_AGE_MINUTES
    age = _float(summary.get("tracker_age_minutes_after"))
    if age is None:
        return S8_FRESH_ROTATION_DEFAULT_MAX_AGE_MINUTES
    if (
        S8_FRESH_ROTATION_STAGGER_TRIGGER_MINUTES
        <= age
        <= S8_FRESH_ROTATION_DEFAULT_MAX_AGE_MINUTES
    ):
        return S8_FRESH_ROTATION_PROACTIVE_MAX_AGE_MINUTES
    return S8_FRESH_ROTATION_DEFAULT_MAX_AGE_MINUTES


def _run_bs_fresh_rotation_sidecar(
    app_root: Path,
    *,
    max_age_minutes: float | None = None,
) -> dict[str, Any]:
    """Refresh Fresh Rotation under Unified BS scheduler ownership."""
    script = _s8_unified_code_app(app_root) / "scripts" / "spot_v4_bs_fresh_rotation_refresh_v1.py"
    state_root = app_root / "research" / "spot_v4_bs_fresh_rotation_refresh_v1"
    if not script.is_file():
        return {"status": "SKIP_SOURCE_MISSING", "execution_effect": "NONE"}
    try:
        requested_max_age = (
            12.0 if max_age_minutes is None else float(max_age_minutes)
        )
        command = [sys.executable, str(script), "--state-root", str(state_root)]
        if _S8_UNIFIED_CODE_ROOT is not None:
            command.extend(["--max-age-minutes", str(requested_max_age)])
        proc = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            timeout=210,
        )
    except Exception as exc:
        return {
            "status": "FAIL_CLOSED",
            "execution_effect": "NONE",
            "error_type": type(exc).__name__,
        }
    result = {
        "status": "PASS" if proc.returncode == 0 else "FAIL_CLOSED",
        "execution_effect": "NONE",
        "returncode": int(proc.returncode),
        "stdout_tail": (proc.stdout or "")[-2000:],
        "stderr_tail": (proc.stderr or "")[-2000:],
    }
    if _S8_UNIFIED_CODE_ROOT is not None:
        result["cadence_stagger_policy"] = "PURE_PREHEAVY_REFRESH_FRESH_EARLY_V2"
        result["requested_max_age_minutes"] = float(requested_max_age)
        result["proactive_refresh_requested"] = bool(
            requested_max_age < 12.0
        )
    return result


def _run_fast_strength_ingress_sidecar(
    app_root: Path,
    *,
    upstream_status: str,
) -> dict[str, Any]:
    """Refresh FAST-only current-strength ingress before Phase-1 union."""
    if upstream_status != "PASS":
        return {
            "status": "SKIP_UPSTREAM_NOT_PASS",
            "execution_effect": "NONE",
            "upstream_status": upstream_status,
        }
    script = _s8_unified_code_app(app_root) / "scripts" / "spot_v4_fast_strength_ingress_v1.py"
    state_root = app_root / "research" / "spot_v4_fast_strength_ingress_v1"
    if not script.is_file():
        return {"status": "SKIP_SOURCE_MISSING", "execution_effect": "NONE"}
    command = [sys.executable, str(script), "--state-root", str(state_root)]
    if _S8_UNIFIED_CODE_ROOT is not None:
        try:
            micro_latest = _s8_protected_micro_latest()
        except _S8MicroPathError:
            return {"status": "SKIP_S8_MICRO_PROTECTED_STATE_UNTRUSTED", "execution_effect": "NONE"}
        # S8 reads only the dedicated observer handoff, never protected /home.
        # The Sonar writer publishes this file atomically after a successful pass;
        # FAST Strength's existing freshness gate rejects missing/stale content.
        command.extend([
            "--sonar-latest",
            str(state_root / "sonar_input_latest.json"),
            "--fresh-rotation",
            str(app_root / "research" / "spot_v4_bs_fresh_rotation_refresh_v1" / "fresh_rotation_top10_latest.json"),
            "--micro-latest",
            str(micro_latest),
        ])
    try:
        proc = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            timeout=20,
        )
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "execution_effect": "NONE",
            "error_type": type(exc).__name__,
        }
    return {
        "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
        "execution_effect": "NONE",
        "decision_authority": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "live_order_change": False,
        "returncode": int(proc.returncode),
        "stdout_tail": (proc.stdout or "")[-2000:],
        "stderr_tail": (proc.stderr or "")[-2000:],
    }

def _run_unified_opportunity_sidecar(
    app_root: Path,
    *,
    upstream_status: str,
) -> dict[str, Any]:
    """Run Phase-1 only after same-cycle BS discovery refresh succeeds."""
    if upstream_status != "PASS":
        return {
            "status": "SKIP_UPSTREAM_NOT_PASS",
            "execution_effect": "NONE",
            "upstream_status": upstream_status,
        }
    script = _s8_unified_code_app(app_root) / "scripts" / "spot_v4_unified_opportunity_v1.py"
    state_root = app_root / "research" / "spot_v4_unified_opportunity_v1"
    if not script.is_file():
        return {"status": "SKIP_SOURCE_MISSING", "execution_effect": "NONE"}
    try:
        args = [sys.executable, str(script), "--state-root", str(state_root)]
        if _S8_UNIFIED_CODE_ROOT is not None:
            trusted_root = Path(_s8_unified_selection["runtime_root"])
            if app_root != trusted_root or trusted_root != Path("/var/lib/bottrade-spot-s8/bs"):
                raise RuntimeError("S8_OPPORTUNITY_ROOT_MISMATCH")
            research = trusted_root / "research"
            args.extend([
                "--pure-bs-ledger", str(research / "spot_v4_bs_pure_discovery_refresh_v1" / "latest.json"),
                "--fresh-rotation-snapshot", str(research / "spot_v4_bs_fresh_rotation_refresh_v1" / "fresh_rotation_top10_latest.json"),
                "--fast-strength-snapshot", str(research / "spot_v4_fast_strength_ingress_v1" / "latest.json"),
            ])
        proc = subprocess.run(
            args,
            check=False,
            capture_output=True,
            text=True,
            timeout=45,
        )
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "execution_effect": "NONE",
            "error_type": type(exc).__name__,
        }
    return {
        "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
        "execution_effect": "NONE",
        "returncode": int(proc.returncode),
        "stdout_tail": (proc.stdout or "")[-2000:],
        "stderr_tail": (proc.stderr or "")[-2000:],
    }



def _native_watch_cycle_telemetry_verified(state_root: Path, stdout: str) -> bool:
    """Fail closed when opt-in owner has no persisted same-cycle Native proof.

    Observational telemetry is not a Stage transition, READY, or trade grant.
    The original Stage-only scheduler path does not call this validator.
    """
    import stat
    try:
        if not isinstance(stdout,str) or len(stdout)>12000:
            return False
        out=json.loads(stdout)
        path=state_root/"stage_provenance_cycle_diagnostics.json"
        meta=path.lstat()
        if (not stat.S_ISREG(meta.st_mode) or path.is_symlink()
            or meta.st_uid not in (0,979) or meta.st_mode & 0o002
            or not 0<meta.st_size<=12000):
            return False
        stored=json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(out,dict) or not isinstance(stored,dict):
            return False
        if (out.get("status")!="PASS_RESEARCH_STAGE_RECEIPT_CYCLE"
            or stored.get("status")!=out["status"]
            or stored.get("model")!="SPOT_V4_STAGE_RECEIPT_CYCLE_DIAGNOSTICS_V1"
            or stored.get("schema_version")!="1.0.0"):
            return False
        observed=out.get("evaluated_at")
        if not isinstance(observed,str) or not observed or stored.get("evaluated_at")!=observed:
            return False
        checked=out.get("checked")
        native=out.get("native_watch_checked")
        appended=out.get("native_watch_appended")
        if (type(checked) is not int or not 0<=checked<=8
            or type(native) is not int or native!=checked
            or type(appended) is not int or not 0<=appended<=native
            or out.get("native_watch_enabled") is not True):
            return False
        for key in ("checked","receipts_appended","blocker_counts",
                    "native_watch_enabled","native_watch_checked",
                    "native_watch_appended","native_watch_blocker_counts"):
            if stored.get(key)!=out.get(key):
                return False
        for packet in (out,stored):
            if (packet.get("decision_authority")!="NONE"
                or packet.get("execution_effect")!="NONE"
                or any(packet.get(key) is not False for key in (
                    "ready_mutation","paper_mutation","be_mutation",
                    "live_order_change","stage_carryover_authorized"))):
                return False
        return True
    except (OSError,ValueError,TypeError,UnicodeError,OverflowError):
        return False


def _native_watch_capacity_hold_verified(state_root: Path, stdout: str) -> bool:
    """Same-cycle proof that the Native lane stopped only on archive capacity.

    A capacity HOLD is neither PASS nor corruption. It still requires the
    persisted same-cycle diagnostics to mirror stdout and carry no authority.
    """
    import stat
    try:
        if not isinstance(stdout,str) or len(stdout)>12000:
            return False
        out=json.loads(stdout)
        path=state_root/"stage_provenance_cycle_diagnostics.json"
        meta=path.lstat()
        if (not stat.S_ISREG(meta.st_mode) or path.is_symlink()
            or meta.st_uid not in (0,979) or meta.st_mode & 0o002
            or not 0<meta.st_size<=12000):
            return False
        stored=json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(out,dict) or not isinstance(stored,dict):
            return False
        if (out.get("status")!="HOLD_NATIVE_LEDGER_CAPACITY"
            or out.get("reason")!="NATIVE_LEDGER_SEGMENT_LIMIT_REACHED"
            or stored.get("status")!=out["status"]
            or stored.get("reason")!=out["reason"]
            or stored.get("model")!="SPOT_V4_STAGE_RECEIPT_CYCLE_DIAGNOSTICS_V1"
            or stored.get("schema_version")!="1.0.0"):
            return False
        observed=out.get("evaluated_at")
        if not isinstance(observed,str) or not observed or stored.get("evaluated_at")!=observed:
            return False
        if out.get("native_watch_enabled") is True:
            blockers=stored.get("native_watch_blocker_counts") or {}
            if blockers.get("NATIVE_LEDGER_ARCHIVE_SEGMENT_LIMIT")!=1:
                return False
            if out.get("native_watch_appended")!=0:
                return False
        for key in ("checked","receipts_appended","blocker_counts",
                    "native_watch_enabled","native_watch_checked",
                    "native_watch_appended","native_watch_blocker_counts"):
            if stored.get(key)!=out.get(key):
                return False
        for packet in (out,stored):
            if (packet.get("decision_authority")!="NONE"
                or packet.get("execution_effect")!="NONE"
                or any(packet.get(key) is not False for key in (
                    "ready_mutation","paper_mutation","be_mutation",
                    "live_order_change","stage_carryover_authorized"))):
                return False
        return True
    except (OSError,ValueError,TypeError,UnicodeError,OverflowError):
        return False


def _run_unified_opportunity_stage_receipt_sidecar(
    app_root: Path, *, upstream_status: str,
) -> dict[str, Any]:
    """Existing Opportunity owner post-Phase4 research-only mode.

    One invocation of the SAME owner runner during the SAME Unified BS
    scheduler cycle. Never a READY/BE input or a second service/timer.
    """
    if upstream_status != "PASS":
        return {"status":"SKIP_UPSTREAM_NOT_PASS","execution_effect":"NONE"}
    # The active canonical BS uses its own current four source packets.
    # This is the SAME existing Stage sidecar slot, not an S8 candidate,
    # second scanner or promotion to READY. Default Stage-only unchanged.
    active_native_mode=os.environ.get("SPOT_V4_ACTIVE_NATIVE_WATCH_MODE", "")
    if active_native_mode:
        from screener_v33.spot_v4.native_watch_active_bs_bridge_v1 import (
            emit_from_existing_active_bs_owner,
        )
        return emit_from_existing_active_bs_owner(app_root)
    script=_s8_unified_code_app(app_root) / "scripts" / "spot_v4_unified_opportunity_v1.py"
    root=app_root / "research" / "spot_v4_unified_opportunity_v1"
    if not script.is_file():
        return {"status":"SKIP_SOURCE_MISSING","execution_effect":"NONE"}
    # Only the same existing Stage receipt owner, and only under the
    # independently attested immutable S8 trusted-code selection, may emit
    # optional Native 14 Pattern + FAST/MEDIUM/SWING WATCH evidence. The
    # ordinary live BS owner continues Stage-only with the default flag OFF.
    native_flag=os.environ.get(
        "SPOT_V4_S8_NATIVE_PATTERN_LANE_WATCH_OPT_IN",""
    ).strip()
    if native_flag not in ("", "WATCH_ONLY"):
        return {"status":"FAIL_CLOSED_STAGE_RESEARCH_ONLY",
                "reason":"NATIVE_WATCH_OPT_IN_UNRECOGNIZED",
                "execution_effect":"NONE","decision_authority":"NONE",
                "ready_mutation":False,"paper_mutation":False,
                "be_mutation":False,"live_order_change":False}
    if native_flag=="WATCH_ONLY" and _S8_UNIFIED_CODE_ROOT is None:
        return {"status":"FAIL_CLOSED_STAGE_RESEARCH_ONLY",
                "reason":"NATIVE_WATCH_REQUIRES_TRUSTED_S8_IMMUTABLE_OWNER",
                "execution_effect":"NONE","decision_authority":"NONE",
                "ready_mutation":False,"paper_mutation":False,
                "be_mutation":False,"live_order_change":False}
    try:
        proc=subprocess.run(
            [sys.executable,str(script),"--state-root",str(root),
             "--stage-receipts-only",
             *(["--emit-native-lane-watch"] if native_flag=="WATCH_ONLY" else [])],
            check=False,capture_output=True,text=True,timeout=70,
        )
    except Exception as exc:
        return {"status":"FAIL_CLOSED_STAGE_RESEARCH_ONLY",
                "error_type":type(exc).__name__,"execution_effect":"NONE"}
    if (native_flag=="WATCH_ONLY" and proc.returncode==3
            and _native_watch_capacity_hold_verified(root,proc.stdout or "")):
        # Healthy ledger, no append capacity. Never reported as PASS, never as
        # corruption; the operator must open capacity (A4c) or stay frozen (A3).
        return {
            "status":"HOLD_NATIVE_LEDGER_CAPACITY",
            "reason":"NATIVE_LEDGER_ARCHIVE_SEGMENT_LIMIT",
            "returncode":int(proc.returncode),"execution_effect":"NONE",
            "decision_authority":"NONE","ready_mutation":False,
            "paper_mutation":False,"be_mutation":False,"live_order_change":False,
            "stdout_tail":(proc.stdout or "")[-1000:],
        }
    native_attested = (native_flag != "WATCH_ONLY"
        or (proc.returncode == 0 and
            _native_watch_cycle_telemetry_verified(root,proc.stdout or "")))
    if native_flag=="WATCH_ONLY" and proc.returncode==3:
        reason="NATIVE_WATCH_CAPACITY_HOLD_UNVERIFIED"
    elif native_flag=="WATCH_ONLY" and not native_attested:
        reason="NATIVE_WATCH_TELEMETRY_MISSING_OR_UNTRUSTED"
    else:
        reason=""
    return {
        "status":("PASS" if proc.returncode==0 and native_attested
                  else "FAIL_CLOSED_STAGE_RESEARCH_ONLY"),
        "reason":reason,
        "returncode":int(proc.returncode),"execution_effect":"NONE",
        "decision_authority":"NONE","ready_mutation":False,
        "paper_mutation":False,"be_mutation":False,"live_order_change":False,
        "stdout_tail":(proc.stdout or "")[-1000:],
    }

# Explicit source paths used ONLY after S8 trusted-code and state-root opt-in.
_S8_PHASE_INPUTS: dict[str, tuple[tuple[str, str], ...]] = {
    "market": (
        ("--unified-opportunity-state", "research/spot_v4_unified_opportunity_v1/latest.json"),
        ("--usdt-d-history", "research/spot_v4_macro_context_v1/usdt_d_history.jsonl"),
        ("--macro-state-root", "research/spot_v4_weekly_macro_context_v1_official_ro"),
    ),
    "invalidation": (
        ("--market-context-state", "research/spot_v4_unified_market_context_v1/latest.json"),
    ),
    "generation": (
        ("--invalidation-state", "research/spot_v4_unified_invalidation_research_v1/latest.json"),
        ("--opportunity-state", "research/spot_v4_unified_opportunity_v1/latest.json"),
        ("--generation-request-state", "research/spot_v4_sonar_canonical_generation_bridge_v1/latest.json"),
    ),
    "entry": (
        ("--generation-state", "research/spot_v4_unified_generation_requalification_v1/latest.json"),
    ),
    "qualification_evidence": (
        ("--entry-state", "research/spot_v4_final_entry_policy_v1/latest.json"),
        ("--market-state", "research/spot_v4_unified_market_context_v1/latest.json"),
    ),
    "qualification": (
        ("--entry-state", "research/spot_v4_final_entry_policy_v1/latest.json"),
        ("--market-state", "research/spot_v4_unified_market_context_v1/latest.json"),
        ("--evidence-state", "research/spot_v4_final_qualification_inputs_v1/latest.json"),
        # BS-private optional owner state, never protected PAPER runtime.
        ("--owner-state", "paper/latest_states.json"),
    ),
    "parent_thesis": (
        ("--generation-state", "research/spot_v4_unified_generation_requalification_v1/latest.json"),
        ("--qualification-state", "research/spot_v4_unified_final_qualification_v1/latest.json"),
        ("--evidence-state", "research/spot_v4_final_qualification_inputs_v1/latest.json"),
    ),
    "lane_timing": (
        ("--qualification-state", "research/spot_v4_unified_final_qualification_v1/latest.json"),
        ("--evidence-state", "research/spot_v4_final_qualification_inputs_v1/latest.json"),
        ("--parent-state", "research/spot_v4_lane_parent_thesis_lifecycle_v1/latest.json"),
    ),
    "lane_regime": (
        ("--timing-state", "research/spot_v4_lane_entry_timing_v1/latest.json"),
        ("--market-context-state", "research/spot_v4_unified_market_context_v1/latest.json"),
        ("--evidence-state", "research/spot_v4_final_qualification_inputs_v1/latest.json"),
        ("--qualification-state", "research/spot_v4_unified_final_qualification_v1/latest.json"),
    ),
    "target_exit": (
        ("--qualification-state", "research/spot_v4_unified_final_qualification_v1/latest.json"),
        # Optional research evidence; never substitute Phase-6 evidence.
        ("--evidence-state", "research/spot_v4_final_target_exit_inputs_v1/latest.json"),
        ("--parent-state", "research/spot_v4_lane_parent_thesis_lifecycle_v1/latest.json"),
        ("--timing-state", "research/spot_v4_lane_entry_timing_v1/latest.json"),
    ),
    "lane_native_target_exit": (
        ("--s7-state", "research/spot_v4_lane_regime_remaining_move_v1/latest.json"),
        ("--phase7-state", "research/spot_v4_final_target_exit_plan_v1/latest.json"),
        ("--evidence-state", "research/spot_v4_final_qualification_inputs_v1/latest.json"),
    ),
    "canonical_plan": (
        ("--target-exit-state", "research/spot_v4_final_target_exit_plan_v1/latest.json"),
        ("--qualification-state", "research/spot_v4_unified_final_qualification_v1/latest.json"),
        ("--market-context-state", "research/spot_v4_unified_market_context_v1/latest.json"),
        ("--opportunity-state", "research/spot_v4_unified_opportunity_v1/latest.json"),
        ("--parent-state", "research/spot_v4_lane_parent_thesis_lifecycle_v1/latest.json"),
        ("--timing-state", "research/spot_v4_lane_entry_timing_v1/latest.json"),
        # S8 uses a BS-private authority path: missing/invalid remains
        # CANONICAL_PENDING, never the legacy shared READY activation.
        ("--authority-state", "research/spot_v4_ready_authority_v1/authority.json"),
        ("--consumer-state", "research/spot_v4_phase9_consumer_cutover_v1/state.json"),
    ),
}


def _s8_phase_input_args(app_root: Path, stage: str) -> list[str]:
    """Bind explicit S8 BS-owned paths, preserving non-S8 legacy defaults."""
    if _S8_UNIFIED_CODE_ROOT is None:
        return []
    canonical = Path("/var/lib/bottrade-spot-s8/bs")
    trusted = Path(_s8_unified_selection["runtime_root"])
    if app_root != canonical or trusted != canonical:
        raise RuntimeError("S8_DOWNSTREAM_RUNTIME_ROOT_MISMATCH")
    if stage not in _S8_PHASE_INPUTS:
        raise RuntimeError("S8_DOWNSTREAM_UNKNOWN_STAGE")
    args: list[str] = []
    for flag, relative in _S8_PHASE_INPUTS[stage]:
        candidate = canonical / relative
        if not candidate.is_relative_to(canonical):
            raise RuntimeError("S8_DOWNSTREAM_OUTSIDE_BS_ROOT")
        args.extend([flag, str(candidate)])
    return args


def _run_unified_market_context_sidecar(
    app_root: Path,
    *,
    upstream_status: str,
) -> dict[str, Any]:
    """Run Phase-2 market context only after same-cycle Phase-1 success."""
    if upstream_status != "PASS":
        return {
            "status": "SKIP_UPSTREAM_NOT_PASS",
            "execution_effect": "NONE",
            "upstream_status": upstream_status,
        }
    script = _s8_unified_code_app(app_root) / "scripts" / "spot_v4_unified_market_context_v1.py"
    state_root = app_root / "research" / "spot_v4_unified_market_context_v1"
    if not script.is_file():
        return {"status": "SKIP_SOURCE_MISSING", "execution_effect": "NONE"}
    try:
        proc = subprocess.run(
            [
                sys.executable,
                str(script),
                "--state-root",
                str(state_root),
                *_s8_phase_input_args(app_root, "market"),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=90,
        )
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "execution_effect": "NONE",
            "error_type": type(exc).__name__,
        }
    return {
        "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
        "execution_effect": "NONE",
        "returncode": int(proc.returncode),
        "stdout_tail": (proc.stdout or "")[-2000:],
        "stderr_tail": (proc.stderr or "")[-2000:],
    }



def _run_unified_invalidation_sidecar(
    app_root: Path,
    *,
    upstream_status: str,
) -> dict[str, Any]:
    """Run Phase-3 invalidation research only after same-cycle Phase-2 success."""
    if upstream_status != "PASS":
        return {
            "status": "SKIP_UPSTREAM_NOT_PASS",
            "execution_effect": "NONE",
            "upstream_status": upstream_status,
        }
    script = (
        _s8_unified_code_app(app_root)
        / "scripts"
        / "spot_v4_unified_invalidation_research_v1.py"
    )
    state_root = (
        app_root
        / "research"
        / "spot_v4_unified_invalidation_research_v1"
    )
    if not script.is_file():
        return {"status": "SKIP_SOURCE_MISSING", "execution_effect": "NONE"}
    try:
        proc = subprocess.run(
            [
                sys.executable,
                str(script),
                "--state-root",
                str(state_root),
                *_s8_phase_input_args(app_root, "invalidation"),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=120,
        )
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "execution_effect": "NONE",
            "error_type": type(exc).__name__,
        }
    return {
        "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
        "execution_effect": "NONE",
        "returncode": int(proc.returncode),
        "stdout_tail": (proc.stdout or "")[-2000:],
        "stderr_tail": (proc.stderr or "")[-2000:],
    }


def _run_unified_generation_requalification_sidecar(
    app_root: Path,
    *,
    upstream_status: str,
) -> dict[str, Any]:
    """Run Phase-4 lifecycle research only after same-cycle Phase-3 success."""
    if upstream_status != "PASS":
        return {
            "status": "SKIP_UPSTREAM_NOT_PASS",
            "execution_effect": "NONE",
            "upstream_status": upstream_status,
        }
    # S8 candidate Phase-4 must consume the exact trusted release executable.
    # State and request payloads remain in the original mutable runtime root.
    script = _s8_unified_code_app(app_root) / "scripts" / "spot_v4_unified_generation_requalification_v1.py"
    state_root = (
        app_root
        / "research"
        / "spot_v4_unified_generation_requalification_v1"
    )
    if not script.is_file():
        return {"status": "SKIP_SOURCE_MISSING", "execution_effect": "NONE"}
    try:
        proc = subprocess.run(
            [
                sys.executable,
                str(script),
                "--state-root",
                str(state_root),
                *_s8_phase_input_args(app_root, "generation"),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=45,
        )
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "execution_effect": "NONE",
            "error_type": type(exc).__name__,
        }
    return {
        "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
        "execution_effect": "NONE",
        "returncode": int(proc.returncode),
        "stdout_tail": (proc.stdout or "")[-2000:],
        "stderr_tail": (proc.stderr or "")[-2000:],
    }

def _run_final_entry_policy_sidecar(
    app_root: Path,
    *,
    upstream_status: str,
) -> dict[str, Any]:
    """Run Phase-5 entry-policy research only after same-cycle Phase-4 success."""
    if upstream_status != "PASS":
        return {
            "status": "SKIP_UPSTREAM_NOT_PASS",
            "execution_effect": "NONE",
            "upstream_status": upstream_status,
        }
    script = _s8_unified_code_app(app_root) / "scripts" / "spot_v4_final_entry_policy_v1.py"
    state_root = app_root / "research" / "spot_v4_final_entry_policy_v1"
    if not script.is_file():
        return {"status": "SKIP_SOURCE_MISSING", "execution_effect": "NONE"}
    try:
        proc = subprocess.run(
            [
                sys.executable,
                str(script),
                "--state-root",
                str(state_root),
                *_s8_phase_input_args(app_root, "entry"),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=45,
        )
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "execution_effect": "NONE",
            "error_type": type(exc).__name__,
        }
    return {
        "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
        "execution_effect": "NONE",
        "returncode": int(proc.returncode),
        "stdout_tail": (proc.stdout or "")[-2000:],
        "stderr_tail": (proc.stderr or "")[-2000:],
    }


def _run_final_qualification_evidence_sidecar(
    app_root: Path,
    *,
    upstream_status: str,
) -> dict[str, Any]:
    """Build exact-generation Phase-6 evidence after same-cycle Phase-5 success."""
    if upstream_status != "PASS":
        return {
            "status": "SKIP_UPSTREAM_NOT_PASS",
            "execution_effect": "NONE",
            "upstream_status": upstream_status,
        }
    script = _s8_unified_code_app(app_root) / "scripts" / "spot_v4_final_qualification_evidence_v1.py"
    state_root = app_root / "research" / "spot_v4_final_qualification_inputs_v1"
    if not script.is_file():
        return {"status": "SKIP_SOURCE_MISSING", "execution_effect": "NONE"}
    try:
        proc = subprocess.run(
            [sys.executable, str(script), "--state-root", str(state_root), *_s8_phase_input_args(app_root, "qualification_evidence")],
            check=False,
            capture_output=True,
            text=True,
            timeout=90,
        )
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "execution_effect": "NONE",
            "error_type": type(exc).__name__,
        }
    return {
        "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
        "execution_effect": "NONE",
        "returncode": int(proc.returncode),
        "stdout_tail": (proc.stdout or "")[-2000:],
        "stderr_tail": (proc.stderr or "")[-2000:],
    }


def _run_final_qualification_sidecar(
    app_root: Path,
    *,
    upstream_status: str,
) -> dict[str, Any]:
    """Run Phase-6 final qualification research after same-cycle Phase-5 success."""
    if upstream_status != "PASS":
        return {"status": "SKIP_UPSTREAM_NOT_PASS", "execution_effect": "NONE", "upstream_status": upstream_status}
    script = _s8_unified_code_app(app_root) / "scripts" / "spot_v4_final_qualification_v1.py"
    state_root = app_root / "research" / "spot_v4_unified_final_qualification_v1"
    if not script.is_file():
        return {"status": "SKIP_SOURCE_MISSING", "execution_effect": "NONE"}
    # Shadow-only post-M19 observation. OFF unless explicitly opted in by
    # the Unified BS operator; no new service and no default kline requests.
    fast_1m_args: list[str] = []
    if os.environ.get("SPOT_V4_FAST_1M_SHADOW_ENABLED", "0") == "1":
        fast_1m_args = ["--fast-1m-shadow"]
    swing_1w_args: list[str] = []
    if os.environ.get("SPOT_V4_SWING_1W_SHADOW_ENABLED", "0") == "1":
        swing_1w_args = ["--swing-1w-shadow"]
    try:
        proc = subprocess.run(
            [sys.executable, str(script), "--state-root", str(state_root),
             *fast_1m_args, *swing_1w_args,
             *_s8_phase_input_args(app_root, "qualification")],
            check=False, capture_output=True, text=True, timeout=60,
        )
    except Exception as exc:
        return {"status": "FAIL_OPEN", "execution_effect": "NONE", "error_type": type(exc).__name__}
    return {"status": "PASS" if proc.returncode == 0 else "FAIL_OPEN", "execution_effect": "NONE", "returncode": int(proc.returncode), "stdout_tail": (proc.stdout or "")[-2000:], "stderr_tail": (proc.stderr or "")[-2000:]}


def _run_lane_parent_thesis_lifecycle_sidecar(
    app_root: Path,
    *,
    upstream_status: str,
) -> dict[str, Any]:
    """Persist MEDIUM/SWING parent thesis state after same-cycle Phase-6."""
    if upstream_status != "PASS":
        return {
            "status": "SKIP_UPSTREAM_NOT_PASS",
            "execution_effect": "NONE",
            "upstream_status": upstream_status,
        }
    script = (
        _s8_unified_code_app(app_root)
        / "scripts"
        / "spot_v4_lane_parent_thesis_lifecycle_v1.py"
    )
    state_root = (
        app_root
        / "research"
        / "spot_v4_lane_parent_thesis_lifecycle_v1"
    )
    if not script.is_file():
        return {"status": "SKIP_SOURCE_MISSING", "execution_effect": "NONE"}
    try:
        proc = subprocess.run(
            [sys.executable, str(script), "--state-root", str(state_root), *_s8_phase_input_args(app_root, "parent_thesis")],
            check=False,
            capture_output=True,
            text=True,
            timeout=90,
        )
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "execution_effect": "NONE",
            "error_type": type(exc).__name__,
        }
    return {
        "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
        "execution_effect": "NONE",
        "decision_authority": "CANONICAL_MEDIUM_SWING_PARENT_THESIS",
        "canonical_dependency": "MEDIUM_SWING_PARENT_THESIS",
        "canonical_consumer_gate": "PHASE7_PHASE8_CANONICAL_ADMISSION",
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "returncode": int(proc.returncode),
        "stdout_tail": (proc.stdout or "")[-2000:],
        "stderr_tail": (proc.stderr or "")[-2000:],
    }


def _run_lane_entry_timing_sidecar(
    app_root: Path,
    *,
    upstream_status: str,
) -> dict[str, Any]:
    """Evaluate lane-aware MEDIUM/SWING entry timing after S5 parent state."""
    if upstream_status != "PASS":
        return {
            "status": "SKIP_UPSTREAM_NOT_PASS",
            "execution_effect": "NONE",
            "upstream_status": upstream_status,
        }
    script = _s8_unified_code_app(app_root) / "scripts" / "spot_v4_lane_entry_timing_v1.py"
    state_root = app_root / "research" / "spot_v4_lane_entry_timing_v1"
    if not script.is_file():
        return {"status": "SKIP_SOURCE_MISSING", "execution_effect": "NONE"}
    try:
        proc = subprocess.run(
            [sys.executable, str(script), "--state-root", str(state_root), *_s8_phase_input_args(app_root, "lane_timing")],
            check=False,
            capture_output=True,
            text=True,
            timeout=45,
        )
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "execution_effect": "NONE",
            "error_type": type(exc).__name__,
        }
    return {
        "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
        "execution_effect": "NONE",
        "decision_authority": "CANONICAL_MEDIUM_SWING_LANE_ENTRY_TIMING",
        "canonical_dependency": "MEDIUM_SWING_LANE_ENTRY_TIMING",
        "canonical_consumer_gate": "PHASE7_PHASE8_CANONICAL_ADMISSION",
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "returncode": int(proc.returncode),
        "stdout_tail": (proc.stdout or "")[-2000:],
        "stderr_tail": (proc.stderr or "")[-2000:],
    }


def _run_lane_regime_remaining_move_sidecar(
    app_root: Path,
    *,
    upstream_status: str,
) -> dict[str, Any]:
    """Evaluate S7 regime + causal remaining move after S6 timing."""
    if upstream_status != "PASS":
        return {
            "status": "SKIP_UPSTREAM_NOT_PASS",
            "execution_effect": "NONE",
            "upstream_status": upstream_status,
        }
    script = (
        _s8_unified_code_app(app_root)
        / "scripts"
        / "spot_v4_lane_regime_remaining_move_v1.py"
    )
    state_root = (
        app_root
        / "research"
        / "spot_v4_lane_regime_remaining_move_v1"
    )
    if not script.is_file():
        return {"status": "SKIP_SOURCE_MISSING", "execution_effect": "NONE"}
    try:
        proc = subprocess.run(
            [sys.executable, str(script), "--state-root", str(state_root), *_s8_phase_input_args(app_root, "lane_regime")],
            check=False,
            capture_output=True,
            text=True,
            timeout=45,
        )
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "execution_effect": "NONE",
            "error_type": type(exc).__name__,
        }
    return {
        "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
        "execution_effect": "NONE",
        "decision_authority": "RESEARCH_REGIME_ROOM_ONLY",
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "returncode": int(proc.returncode),
        "stdout_tail": (proc.stdout or "")[-2000:],
        "stderr_tail": (proc.stderr or "")[-2000:],
    }


def _run_final_target_exit_plan_sidecar(
    app_root: Path,
    *,
    upstream_status: str,
) -> dict[str, Any]:
    """Run Phase-7 target/exit research after same-cycle Phase-6 success."""
    if upstream_status != "PASS":
        return {
            "status": "SKIP_UPSTREAM_NOT_PASS",
            "execution_effect": "NONE",
            "upstream_status": upstream_status,
        }
    script = _s8_unified_code_app(app_root) / "scripts" / "spot_v4_final_target_exit_plan_v1.py"
    state_root = app_root / "research" / "spot_v4_final_target_exit_plan_v1"
    if not script.is_file():
        return {"status": "SKIP_SOURCE_MISSING", "execution_effect": "NONE"}
    try:
        proc = subprocess.run(
            [sys.executable, str(script), "--state-root", str(state_root), *_s8_phase_input_args(app_root, "target_exit")],
            check=False,
            capture_output=True,
            text=True,
            timeout=60,
        )
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "execution_effect": "NONE",
            "error_type": type(exc).__name__,
        }
    return {
        "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
        "execution_effect": "NONE",
        "returncode": int(proc.returncode),
        "stdout_tail": (proc.stdout or "")[-2000:],
        "stderr_tail": (proc.stderr or "")[-2000:],
    }


def _run_research_continuation_sidecar(
    app_root: Path,
    *,
    upstream_status: str,
) -> dict[str, Any]:
    """Track taxonomy research rows across Unified BS cycles."""
    if upstream_status != "PASS":
        return {
            "status": "SKIP_UPSTREAM_NOT_PASS",
            "execution_effect": "NONE",
            "upstream_status": upstream_status,
        }
    script = _s8_unified_code_app(app_root) / "scripts" / "spot_v4_research_continuation_lane_v1.py"
    taxonomy = app_root / "research" / "spot_v4_blocker_taxonomy_research_v1" / "latest.json"
    state_root = app_root / "research" / "spot_v4_research_continuation_lane_v1"
    if not script.is_file() or not taxonomy.is_file():
        return {"status": "SKIP_SOURCE_MISSING", "execution_effect": "NONE"}
    try:
        proc = subprocess.run(
            [
                sys.executable,
                str(script),
                "--taxonomy-state",
                str(taxonomy),
                "--state-root",
                str(state_root),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "execution_effect": "NONE",
            "error_type": type(exc).__name__,
        }
    return {
        "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
        "execution_effect": "NONE",
        "returncode": int(proc.returncode),
        "stdout_tail": (proc.stdout or "")[-2000:],
        "stderr_tail": (proc.stderr or "")[-2000:],
    }



def _run_research_conversion_evidence_sidecar(
    app_root: Path,
    *,
    upstream_status: str,
) -> dict[str, Any]:
    """Aggregate Phase-10C longitudinal conversion evidence after Phase 10B."""
    if upstream_status != "PASS":
        return {
            "status": "SKIP_UPSTREAM_NOT_PASS",
            "execution_effect": "NONE",
            "upstream_status": upstream_status,
        }
    script = _s8_unified_code_app(app_root) / "scripts" / "spot_v4_research_conversion_evidence_v1.py"
    continuation = app_root / "research" / "spot_v4_research_continuation_lane_v1" / "latest.json"
    state_root = app_root / "research" / "spot_v4_research_conversion_evidence_v1"
    if not script.is_file() or not continuation.is_file():
        return {"status": "SKIP_SOURCE_MISSING", "execution_effect": "NONE"}
    try:
        proc = subprocess.run(
            [
                sys.executable,
                str(script),
                "--continuation-state",
                str(continuation),
                "--state-root",
                str(state_root),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "execution_effect": "NONE",
            "error_type": type(exc).__name__,
        }
    return {
        "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
        "execution_effect": "NONE",
        "returncode": int(proc.returncode),
        "stdout_tail": (proc.stdout or "")[-2000:],
        "stderr_tail": (proc.stderr or "")[-2000:],
    }


def _run_blocker_taxonomy_sidecar(
    app_root: Path,
    *,
    upstream_status: str,
) -> dict[str, Any]:
    """Run non-authoritative Phase-10A blocker taxonomy after Phase-8 output."""
    if upstream_status != "PASS":
        return {
            "status": "SKIP_UPSTREAM_NOT_PASS",
            "execution_effect": "NONE",
            "upstream_status": upstream_status,
        }
    script = _s8_unified_code_app(app_root) / "scripts" / "spot_v4_blocker_taxonomy_research_v1.py"
    state_root = app_root / "research" / "spot_v4_blocker_taxonomy_research_v1"
    if not script.is_file():
        return {"status": "SKIP_SOURCE_MISSING", "execution_effect": "NONE"}
    try:
        proc = subprocess.run(
            [
                sys.executable,
                str(script),
                "--research-root",
                str(app_root / "research"),
                "--state-root",
                str(state_root),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "execution_effect": "NONE",
            "error_type": type(exc).__name__,
        }
    return {
        "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
        "execution_effect": "NONE",
        "returncode": int(proc.returncode),
        "stdout_tail": (proc.stdout or "")[-2000:],
        "stderr_tail": (proc.stderr or "")[-2000:],
    }


def _run_market_mover_forward_evidence_sidecar(app_root: Path) -> dict[str, Any]:
    """Collect forward-only Market Mover V2 -> Canonical BS outcome evidence."""
    script = _s8_unified_code_app(app_root) / "scripts" / "spot_v4_market_mover_forward_evidence_v1.py"
    state_root = app_root / "research" / "spot_v4_market_mover_forward_evidence_v1"
    opportunity = app_root / "research" / "spot_v4_unified_opportunity_v1" / "latest.json"
    ready_feed = app_root / "research" / "spot_v4_canonical_bs_plan_ready_v1" / "ready_feed.json"
    signal_dir = app_root / "research" / "spot_v4_signal_dev_paper_v1" / "signals"
    if (
        not script.is_file()
        or not opportunity.is_file()
        or not ready_feed.is_file()
        or not signal_dir.is_dir()
    ):
        return {
            "status": "SKIP_SOURCE_MISSING",
            "execution_effect": "NONE",
            "decision_authority": "NONE",
        }
    try:
        proc = subprocess.run(
            [
                sys.executable,
                str(script),
                "--app-root",
                str(app_root),
                "--state-root",
                str(state_root),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "execution_effect": "NONE",
            "decision_authority": "NONE",
            "error_type": type(exc).__name__,
        }
    return {
        "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
        "execution_effect": "NONE",
        "decision_authority": "NONE",
        "returncode": int(proc.returncode),
        "stdout_tail": (proc.stdout or "")[-3000:],
        "stderr_tail": (proc.stderr or "")[-2000:],
    }


def _run_unified_attention_sonar_sidecar(app_root: Path) -> dict[str, Any]:
    """Observe pre-READY attention transitions after discovery evidence refresh."""
    script = _s8_unified_code_app(app_root) / "scripts" / "spot_v4_unified_attention_sonar_v1.py"
    unified = app_root / "research" / "spot_v4_unified_opportunity_v1" / "latest.json"
    state_root = app_root / "research" / "spot_v4_unified_attention_sonar_v1"
    mover_registrations = (
        app_root
        / "research"
        / "spot_v4_market_mover_forward_evidence_v1"
        / "registrations.json"
    )
    fresh_rotation_latest = Path(
        "/home/market-intelligence-research/fresh_rotation_top10_latest.json"
    )
    micro_sonar_latest = (
        app_root
        / "research"
        / "spot_v4_micro_sonar_observer_v1"
        / "latest.json"
    )
    if not script.is_file() or not unified.is_file():
        return {
            "status": "SKIP_SOURCE_MISSING",
            "execution_effect": "NONE",
            "decision_authority": "NONE",
        }

    # New S8 state paths must never silently bootstrap a second historical
    # pulse/forward ledger. A separately attested one-owner migration must
    # restore the full original cohort before the first candidate write.
    if _S8_UNIFIED_CODE_ROOT is not None:
        required = ("state.json", "latest.json",
                    "forward_state.json", "forward_v2_state.json")
        try:
            continuity_ready = all(
                (state_root / name).is_file()
                and not (state_root / name).is_symlink()
                and (state_root / name).stat().st_size > 0
                for name in required
            )
        except OSError:
            continuity_ready = False
        if not continuity_ready:
            return {
                "status": "SKIP_S8_SONAR_STATE_NOT_RESTORED",
                "execution_effect": "NONE",
                "decision_authority": "NONE",
                "history_reset": False,
            }

    command = [
        sys.executable,
        str(script),
        "--unified-latest",
        str(unified),
        "--state",
        str(state_root / "state.json"),
        "--latest",
        str(state_root / "latest.json"),
        "--events",
        str(state_root / "events.jsonl"),
        "--audit-output",
        str(state_root / "audit.json"),
    ]
    if mover_registrations.is_file():
        command.extend(["--mover-registrations", str(mover_registrations)])
    if fresh_rotation_latest.is_file():
        command.extend(["--fresh-rotation-latest", str(fresh_rotation_latest)])
    if _S8_UNIFIED_CODE_ROOT is not None:
        try:
            micro_sonar_latest = _s8_protected_micro_latest()
        except _S8MicroPathError:
            return {"status": "SKIP_S8_MICRO_PROTECTED_STATE_UNTRUSTED", "execution_effect": "NONE"}
    if micro_sonar_latest.is_file():
        command.extend(["--micro-sonar-latest", str(micro_sonar_latest)])

    # Deliberately omit legacy paper/events.jsonl here. The 28 MB historical
    # ledger is forensic evidence only and must not be rescanned every 5 min.
    # Measured full-size isolated Sonar cycle completed in 17.993 s on
    # 2026-10-22, so the legacy 15 s budget always killed an otherwise
    # successful analysis run. Give this observer a bounded 45 s budget
    # within the existing 10-minute Unified BS service envelope.
    # Fail-open and the separate BE order-execution boundary remain intact.
    timeout_seconds = 45
    started = time.monotonic()
    try:
        proc = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,  # Sonar observer only; measured and bounded.
        )
    except TimeoutExpired:
        return {
            "status": "FAIL_OPEN",
            "execution_effect": "NONE",
            "decision_authority": "NONE",
            "error_type": "TimeoutExpired",
            "timed_out": True,
            "timeout_seconds": timeout_seconds,
            "elapsed_ms": max(0, round((time.monotonic() - started) * 1000)),
        }
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "execution_effect": "NONE",
            "decision_authority": "NONE",
            "error_type": type(exc).__name__,
            "timed_out": False,
            "timeout_seconds": timeout_seconds,
            "elapsed_ms": max(0, round((time.monotonic() - started) * 1000)),
        }

    return {
        "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
        "execution_effect": "NONE",
        "decision_authority": "NONE",
        "returncode": int(proc.returncode),
        "stdout_tail": (proc.stdout or "")[-2000:],
        "stderr_tail": (proc.stderr or "")[-2000:],
        "timed_out": False,
        "timeout_seconds": timeout_seconds,
        "elapsed_ms": max(0, round((time.monotonic() - started) * 1000)),
    }


def _run_external_intelligence_shadow_sidecar(app_root: Path) -> dict[str, Any]:
    """Collect public external-intelligence evidence without decision authority."""
    script = _s8_unified_code_app(app_root) / "scripts" / "spot_v4_external_intelligence_shadow_v1.py"
    if not script.is_file():
        return {
            "status": "SKIP_SOURCE_MISSING",
            "execution_effect": "NONE",
            "decision_authority": "NONE",
        }
    try:
        proc = subprocess.run(
            [sys.executable, str(script)],
            check=False,
            capture_output=True,
            text=True,
            timeout=45,
        )
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "execution_effect": "NONE",
            "decision_authority": "NONE",
            "error_type": type(exc).__name__,
        }
    return {
        "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
        "execution_effect": "NONE",
        "decision_authority": "NONE",
        "returncode": int(proc.returncode),
        "stdout_tail": (proc.stdout or "")[-2000:],
        "stderr_tail": (proc.stderr or "")[-2000:],
    }


def _run_sonar_threshold_shadow_sidecar(app_root: Path) -> dict[str, Any]:
    """Evaluate EMA50/Change24 threshold matrix on detected Sonar rows only."""
    script = _s8_unified_code_app(app_root) / "scripts" / "spot_v4_sonar_threshold_shadow_v1.py"
    sonar = (
        app_root
        / "research"
        / "spot_v4_unified_attention_sonar_v1"
        / "latest.json"
    )
    fresh_rotation = Path(
        "/home/market-intelligence-research/fresh_rotation_top10_latest.json"
    )
    if not script.is_file() or not sonar.is_file() or not fresh_rotation.is_file():
        return {
            "status": "SKIP_SOURCE_MISSING",
            "execution_effect": "NONE",
            "decision_authority": "NONE",
        }
    try:
        proc = subprocess.run(
            [
                sys.executable,
                str(script),
                "--runtime-root",
                str(app_root),
                "--fresh-rotation-latest",
                str(fresh_rotation),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=20,
        )
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "execution_effect": "NONE",
            "decision_authority": "NONE",
            "error_type": type(exc).__name__,
        }

    return {
        "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
        "execution_effect": "NONE",
        "decision_authority": "NONE",
        "returncode": int(proc.returncode),
        "stdout_tail": (proc.stdout or "")[-2000:],
        "stderr_tail": (proc.stderr or "")[-2000:],
    }


def _run_market_pressure_resilience_evidence_sidecar(app_root: Path) -> dict[str, Any]:
    """Collect 5M-primary market-pressure resilience evidence without decision authority."""
    script = _s8_unified_code_app(app_root) / "scripts" / "spot_v4_market_pressure_resilience_evidence_v2.py"
    state_root = app_root / "research" / "spot_v4_market_pressure_resilience_evidence_v2_1"
    if not script.is_file():
        return {"status": "SKIP_SOURCE_MISSING", "execution_effect": "NONE"}
    try:
        proc = subprocess.run(
            [
                sys.executable,
                str(script),
                "--app-root",
                str(app_root),
                "--state-root",
                str(state_root),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "execution_effect": "NONE",
            "decision_authority": "NONE",
            "error_type": type(exc).__name__,
        }
    return {
        "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
        "execution_effect": "NONE",
        "decision_authority": "NONE",
        "returncode": int(proc.returncode),
        "stdout_tail": (proc.stdout or "")[-2000:],
        "stderr_tail": (proc.stderr or "")[-2000:],
    }


def _run_strategy_forward_validation_sidecar(app_root: Path) -> dict[str, Any]:
    """Collect exact-generation Strategy outcomes without decision authority."""
    script = _s8_unified_code_app(app_root) / "scripts" / "spot_v4_strategy_forward_validation_v1.py"
    state_root = app_root / "research" / "spot_v4_strategy_forward_validation_v1"
    preregister = state_root / "preregister.json"
    if not script.is_file() or not preregister.is_file():
        return {
            "status": "SKIP_SOURCE_MISSING",
            "execution_effect": "NONE",
            "decision_authority": "NONE",
        }
    try:
        proc = subprocess.run(
            [
                sys.executable,
                str(script),
                "--app-root",
                str(app_root),
                "--state-root",
                str(state_root),
                "--preregister",
                str(preregister),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "execution_effect": "NONE",
            "decision_authority": "NONE",
            "error_type": type(exc).__name__,
        }
    return {
        "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
        "execution_effect": "NONE",
        "decision_authority": "NONE",
        "returncode": int(proc.returncode),
        "stdout_tail": (proc.stdout or "")[-2000:],
        "stderr_tail": (proc.stderr or "")[-2000:],
    }


def _run_p4_fast_pullback_holdout_sidecar(
    app_root: Path,
    *,
    upstream_status: str,
) -> dict[str, Any]:
    """Collect P4 FAST_PULLBACK holdout from existing exact-generation evidence."""
    if upstream_status != "PASS":
        return {
            "status": "SKIP_UPSTREAM_NOT_PASS",
            "execution_effect": "NONE",
            "decision_authority": "NONE",
            "upstream_status": upstream_status,
        }
    script = (
        _s8_unified_code_app(app_root)
        / "scripts"
        / "spot_v4_p4_fast_pullback_repair_shadow_v1.py"
    )
    if not script.is_file():
        return {
            "status": "SKIP_SOURCE_MISSING",
            "execution_effect": "NONE",
            "decision_authority": "NONE",
        }
    try:
        proc = subprocess.run(
            [sys.executable, str(script)],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "execution_effect": "NONE",
            "decision_authority": "NONE",
            "error_type": type(exc).__name__,
        }
    return {
        "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
        "execution_effect": "NONE",
        "decision_authority": "NONE",
        "new_scheduler": False,
        "new_market_request": False,
        "returncode": int(proc.returncode),
        "stdout_tail": (proc.stdout or "")[-2000:],
        "stderr_tail": (proc.stderr or "")[-2000:],
    }


def _run_lane_native_target_exit_sidecar(
    app_root: Path,
    *,
    s7_status: str,
    phase7_status: str,
) -> dict[str, Any]:
    """Evaluate S8 lane-native target/exit semantics after Phase-7."""
    if s7_status != "PASS" or phase7_status != "PASS":
        return {
            "status": "SKIP_UPSTREAM_NOT_PASS",
            "execution_effect": "NONE",
            "s7_status": s7_status,
            "phase7_status": phase7_status,
        }
    script = _s8_unified_code_app(app_root) / "scripts" / "spot_v4_lane_native_target_exit_v1.py"
    state_root = app_root / "research" / "spot_v4_lane_native_target_exit_v1"
    if not script.is_file():
        return {"status": "SKIP_SOURCE_MISSING", "execution_effect": "NONE"}
    try:
        proc = subprocess.run(
            [sys.executable, str(script), "--state-root", str(state_root), *_s8_phase_input_args(app_root, "lane_native_target_exit")],
            check=False,
            capture_output=True,
            text=True,
            timeout=45,
        )
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "execution_effect": "NONE",
            "error_type": type(exc).__name__,
        }
    return {
        "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
        "execution_effect": "NONE",
        "decision_authority": "RESEARCH_TARGET_EXIT_ONLY",
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "returncode": int(proc.returncode),
        "stdout_tail": (proc.stdout or "")[-2000:],
        "stderr_tail": (proc.stderr or "")[-2000:],
    }


def _run_canonical_bs_plan_ready_sidecar(
    app_root: Path,
    *,
    upstream_status: str,
) -> dict[str, Any]:
    """Run Phase-8 CANONICAL_PENDING assembler after same-cycle Phase-7 success."""
    if upstream_status != "PASS":
        return {
            "status": "SKIP_UPSTREAM_NOT_PASS",
            "execution_effect": "NONE",
            "upstream_status": upstream_status,
        }
    script = _s8_unified_code_app(app_root) / "scripts" / "spot_v4_canonical_bs_plan_ready_v1.py"
    state_root = app_root / "research" / "spot_v4_canonical_bs_plan_ready_v1"
    if not script.is_file():
        return {"status": "SKIP_SOURCE_MISSING", "execution_effect": "NONE"}
    try:
        proc = subprocess.run(
            [sys.executable, str(script), "--state-root", str(state_root), *_s8_phase_input_args(app_root, "canonical_plan")],
            check=False,
            capture_output=True,
            text=True,
            timeout=60,
        )
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "execution_effect": "NONE",
            "error_type": type(exc).__name__,
        }
    return {
        "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
        "execution_effect": "NONE",
        "returncode": int(proc.returncode),
        "stdout_tail": (proc.stdout or "")[-2000:],
        "stderr_tail": (proc.stderr or "")[-2000:],
    }


def _run_macro_automation_sidecar(app_root: Path) -> dict[str, Any]:
    """Run M9A local control-plane tick before the Unified BS hot path.

    Feature flags default disabled. The M9A implementation is network-free and
    fail-open: any automation error is isolated from canonical BS execution.
    """
    try:
        from screener_v33.spot_v4.macro_automation_v1 import (
            AutomationConfig,
            automation_tick,
        )

        return automation_tick(
            state_root=app_root / "research" / "spot_v4_weekly_macro_context_v1",
            config=AutomationConfig.from_environ(),
        )
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "error_type": type(exc).__name__,
            "network_call_count": 0,
            "external_work_executed": False,
            "pointer_mutation": False,
            "decision_authority": "NONE",
            "ready_effect": "NONE",
            "execution_effect": "NONE",
        }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--app-root", type=Path, default=Path("/home/coin_screener_v4_0_0_rc1_1"))
    parser.add_argument("--early-root", type=Path)
    parser.add_argument("--macro-root", type=Path)
    parser.add_argument("--output-root", type=Path)
    parser.add_argument("--active-max-age-min", type=float, default=180.0)
    args = parser.parse_args()
    research = args.app_root / "research"
    early_root = args.early_root or research / "spot_v4_early_entry_shadow_v1"
    macro_root = args.macro_root or research / "spot_v4_macro_context_v1"
    output_root = args.output_root or research / "spot_v4_strategy_matrix_shadow_v1"
    macro_automation_sidecar = _run_macro_automation_sidecar(args.app_root)
    _s8_emit_stage_receipt(args.app_root, "MACRO_AUTOMATION_SIDECAR", macro_automation_sidecar)
    print("MACRO_AUTOMATION_SIDECAR=" + json.dumps(macro_automation_sidecar, ensure_ascii=False, sort_keys=True))
    summary = run(early_root=early_root, macro_root=macro_root, output_root=output_root, active_max_age_min=args.active_max_age_min)
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True))
    _s8_emit_stage_receipt(args.app_root, "BS_PURE_DISCOVERY_SIDECAR", {"status": "RUNNING"})
    pure_discovery_sidecar = _run_bs_pure_discovery_sidecar(args.app_root)
    _s8_emit_stage_receipt(args.app_root, "BS_PURE_DISCOVERY_SIDECAR", pure_discovery_sidecar)
    print("BS_PURE_DISCOVERY_SIDECAR=" + json.dumps(pure_discovery_sidecar, ensure_ascii=False, sort_keys=True))
    _s8_emit_stage_receipt(args.app_root, "BS_FRESH_ROTATION_SIDECAR", {"status": "RUNNING"})
    fresh_discovery_sidecar = _run_bs_fresh_rotation_sidecar(
        args.app_root,
        max_age_minutes=_s8_fresh_rotation_stagger_max_age(args.app_root),
    )
    _s8_emit_stage_receipt(args.app_root, "BS_FRESH_ROTATION_SIDECAR", fresh_discovery_sidecar)
    print("BS_FRESH_ROTATION_SIDECAR=" + json.dumps(fresh_discovery_sidecar, ensure_ascii=False, sort_keys=True))
    discovery_status = (
        "PASS"
        if str(pure_discovery_sidecar.get("status") or "") == "PASS"
        and str(fresh_discovery_sidecar.get("status") or "") == "PASS"
        else "FAIL_CLOSED"
    )
    fast_strength_ingress_sidecar = _run_fast_strength_ingress_sidecar(
        args.app_root,
        upstream_status=discovery_status,
    )
    print(
        "FAST_STRENGTH_INGRESS_SIDECAR="
        + json.dumps(fast_strength_ingress_sidecar, ensure_ascii=False, sort_keys=True)
    )
    # FAST ingress is additive/fail-open. Core Unified Opportunity remains
    # gated only by the two canonical discovery refreshes.
    sidecar = _run_unified_opportunity_sidecar(
        args.app_root,
        upstream_status=discovery_status,
    )
    _s8_emit_stage_receipt(args.app_root, "UNIFIED_OPPORTUNITY_SIDECAR", sidecar)
    print("UNIFIED_OPPORTUNITY_SIDECAR=" + json.dumps(sidecar, ensure_ascii=False, sort_keys=True))
    market_sidecar = _run_unified_market_context_sidecar(
        args.app_root,
        upstream_status=str(sidecar.get("status") or ""),
    )
    _s8_emit_stage_receipt(args.app_root, "UNIFIED_MARKET_CONTEXT_SIDECAR", market_sidecar)
    print("UNIFIED_MARKET_CONTEXT_SIDECAR=" + json.dumps(market_sidecar, ensure_ascii=False, sort_keys=True))
    invalidation_sidecar = _run_unified_invalidation_sidecar(
        args.app_root,
        upstream_status=str(market_sidecar.get("status") or ""),
    )
    _s8_emit_stage_receipt(args.app_root, "UNIFIED_INVALIDATION_SIDECAR", invalidation_sidecar)
    print("UNIFIED_INVALIDATION_SIDECAR=" + json.dumps(invalidation_sidecar, ensure_ascii=False, sort_keys=True))
    generation_sidecar = _run_unified_generation_requalification_sidecar(
        args.app_root,
        upstream_status=str(invalidation_sidecar.get("status") or ""),
    )
    _s8_emit_stage_receipt(args.app_root, "UNIFIED_GENERATION_REQUALIFICATION_SIDECAR", generation_sidecar)
    print("UNIFIED_GENERATION_REQUALIFICATION_SIDECAR=" + json.dumps(generation_sidecar, ensure_ascii=False, sort_keys=True))
    stage_receipt_sidecar = _run_unified_opportunity_stage_receipt_sidecar(
        args.app_root, upstream_status=str(generation_sidecar.get("status") or ""),
    )
    print("UNIFIED_OPPORTUNITY_STAGE_RECEIPT_SIDECAR=" + json.dumps(stage_receipt_sidecar, ensure_ascii=False, sort_keys=True))
    # Research failure does NOT change upstream strategy/READY eligibility.
    entry_policy_sidecar = _run_final_entry_policy_sidecar(
        args.app_root,
        upstream_status=str(generation_sidecar.get("status") or ""),
    )
    _s8_emit_stage_receipt(args.app_root, "FINAL_ENTRY_POLICY_SIDECAR", entry_policy_sidecar)
    print("FINAL_ENTRY_POLICY_SIDECAR=" + json.dumps(entry_policy_sidecar, ensure_ascii=False, sort_keys=True))
    qualification_evidence_sidecar = _run_final_qualification_evidence_sidecar(
        args.app_root,
        upstream_status=str(entry_policy_sidecar.get("status") or ""),
    )
    _s8_emit_stage_receipt(args.app_root, "FINAL_QUALIFICATION_EVIDENCE_SIDECAR", qualification_evidence_sidecar)
    print("FINAL_QUALIFICATION_EVIDENCE_SIDECAR=" + json.dumps(qualification_evidence_sidecar, ensure_ascii=False, sort_keys=True))
    qualification_sidecar = _run_final_qualification_sidecar(
        args.app_root,
        upstream_status=str(qualification_evidence_sidecar.get("status") or ""),
    )
    _s8_emit_stage_receipt(args.app_root, "FINAL_QUALIFICATION_SIDECAR", qualification_sidecar)
    print("FINAL_QUALIFICATION_SIDECAR=" + json.dumps(qualification_sidecar, ensure_ascii=False, sort_keys=True))
    parent_thesis_sidecar = _run_lane_parent_thesis_lifecycle_sidecar(
        args.app_root,
        upstream_status=str(qualification_sidecar.get("status") or ""),
    )
    _s8_emit_stage_receipt(args.app_root, "LANE_PARENT_THESIS_LIFECYCLE_SIDECAR", parent_thesis_sidecar)
    print("LANE_PARENT_THESIS_LIFECYCLE_SIDECAR=" + json.dumps(parent_thesis_sidecar, ensure_ascii=False, sort_keys=True))
    lane_entry_timing_sidecar = _run_lane_entry_timing_sidecar(
        args.app_root,
        upstream_status=str(parent_thesis_sidecar.get("status") or ""),
    )
    _s8_emit_stage_receipt(args.app_root, "LANE_ENTRY_TIMING_SIDECAR", lane_entry_timing_sidecar)
    print("LANE_ENTRY_TIMING_SIDECAR=" + json.dumps(lane_entry_timing_sidecar, ensure_ascii=False, sort_keys=True))
    lane_regime_room_sidecar = _run_lane_regime_remaining_move_sidecar(
        args.app_root,
        upstream_status=str(lane_entry_timing_sidecar.get("status") or ""),
    )
    _s8_emit_stage_receipt(args.app_root, "LANE_REGIME_REMAINING_MOVE_SIDECAR", lane_regime_room_sidecar)
    print("LANE_REGIME_REMAINING_MOVE_SIDECAR=" + json.dumps(lane_regime_room_sidecar, ensure_ascii=False, sort_keys=True))
    target_exit_sidecar = _run_final_target_exit_plan_sidecar(
        args.app_root,
        # PR916 S4: Parent Thesis + Lane Timing gate MEDIUM/SWING inside
        # Phase-7 by exact row identity. Keep process-level gating on Phase-6
        # so FAST remains an explicit dependency bypass.
        upstream_status=str(qualification_sidecar.get("status") or ""),
    )
    _s8_emit_stage_receipt(args.app_root, "FINAL_TARGET_EXIT_PLAN_SIDECAR", target_exit_sidecar)
    print("FINAL_TARGET_EXIT_PLAN_SIDECAR=" + json.dumps(target_exit_sidecar, ensure_ascii=False, sort_keys=True))
    lane_native_target_exit_sidecar = _run_lane_native_target_exit_sidecar(
        args.app_root,
        s7_status=str(lane_regime_room_sidecar.get("status") or ""),
        phase7_status=str(target_exit_sidecar.get("status") or ""),
    )
    _s8_emit_stage_receipt(args.app_root, "LANE_NATIVE_TARGET_EXIT_SIDECAR", lane_native_target_exit_sidecar)
    print("LANE_NATIVE_TARGET_EXIT_SIDECAR=" + json.dumps(lane_native_target_exit_sidecar, ensure_ascii=False, sort_keys=True))
    canonical_plan_sidecar = _run_canonical_bs_plan_ready_sidecar(
        args.app_root,
        # Regime/Remaining Move and lane-native Target/Exit remain research-only.
        # Phase-8 itself revalidates canonical Parent Thesis + Lane Timing for
        # MEDIUM/SWING before first READY; FAST bypass is preserved.
        upstream_status=str(target_exit_sidecar.get("status") or ""),
    )
    _s8_emit_stage_receipt(args.app_root, "CANONICAL_BS_PLAN_READY_SIDECAR", canonical_plan_sidecar)
    print("CANONICAL_BS_PLAN_READY_SIDECAR=" + json.dumps(canonical_plan_sidecar, ensure_ascii=False, sort_keys=True))
    blocker_taxonomy_sidecar = _run_blocker_taxonomy_sidecar(
        args.app_root,
        upstream_status=str(canonical_plan_sidecar.get("status") or ""),
    )
    _s8_emit_stage_receipt(args.app_root, "BLOCKER_TAXONOMY_RESEARCH_SIDECAR", blocker_taxonomy_sidecar)
    print("BLOCKER_TAXONOMY_RESEARCH_SIDECAR=" + json.dumps(blocker_taxonomy_sidecar, ensure_ascii=False, sort_keys=True))
    research_continuation_sidecar = _run_research_continuation_sidecar(
        args.app_root,
        upstream_status=str(blocker_taxonomy_sidecar.get("status") or ""),
    )
    _s8_emit_stage_receipt(args.app_root, "RESEARCH_CONTINUATION_LANE_SIDECAR", research_continuation_sidecar)
    print("RESEARCH_CONTINUATION_LANE_SIDECAR=" + json.dumps(research_continuation_sidecar, ensure_ascii=False, sort_keys=True))
    research_conversion_evidence_sidecar = _run_research_conversion_evidence_sidecar(
        args.app_root,
        upstream_status=str(research_continuation_sidecar.get("status") or ""),
    )
    _s8_emit_stage_receipt(args.app_root, "RESEARCH_CONVERSION_EVIDENCE_SIDECAR", research_conversion_evidence_sidecar)
    print("RESEARCH_CONVERSION_EVIDENCE_SIDECAR=" + json.dumps(research_conversion_evidence_sidecar, ensure_ascii=False, sort_keys=True))

    market_pressure_sidecar = _run_market_pressure_resilience_evidence_sidecar(args.app_root)
    _s8_emit_stage_receipt(args.app_root, "MARKET_PRESSURE_RESILIENCE_EVIDENCE_SIDECAR", market_pressure_sidecar)
    print("MARKET_PRESSURE_RESILIENCE_EVIDENCE_SIDECAR=" + json.dumps(market_pressure_sidecar, ensure_ascii=False, sort_keys=True))

    market_mover_forward_sidecar = _run_market_mover_forward_evidence_sidecar(args.app_root)
    _s8_emit_stage_receipt(args.app_root, "MARKET_MOVER_FORWARD_EVIDENCE_SIDECAR", market_mover_forward_sidecar)
    print("MARKET_MOVER_FORWARD_EVIDENCE_SIDECAR=" + json.dumps(market_mover_forward_sidecar, ensure_ascii=False, sort_keys=True))

    attention_sonar_sidecar = _run_unified_attention_sonar_sidecar(args.app_root)
    _s8_emit_stage_receipt(args.app_root, "UNIFIED_ATTENTION_SONAR_SIDECAR", attention_sonar_sidecar)
    print("UNIFIED_ATTENTION_SONAR_SIDECAR=" + json.dumps(attention_sonar_sidecar, ensure_ascii=False, sort_keys=True))

    external_intelligence_sidecar = _run_external_intelligence_shadow_sidecar(args.app_root)
    _s8_emit_stage_receipt(args.app_root, "EXTERNAL_INTELLIGENCE_SHADOW_SIDECAR", external_intelligence_sidecar)
    print("EXTERNAL_INTELLIGENCE_SHADOW_SIDECAR=" + json.dumps(external_intelligence_sidecar, ensure_ascii=False, sort_keys=True))

    threshold_shadow_sidecar = _run_sonar_threshold_shadow_sidecar(args.app_root)
    _s8_emit_stage_receipt(args.app_root, "SONAR_THRESHOLD_SHADOW_SIDECAR", threshold_shadow_sidecar)
    print("SONAR_THRESHOLD_SHADOW_SIDECAR=" + json.dumps(threshold_shadow_sidecar, ensure_ascii=False, sort_keys=True))

    strategy_forward_validation_sidecar = _run_strategy_forward_validation_sidecar(args.app_root)
    _s8_emit_stage_receipt(args.app_root, "STRATEGY_FORWARD_VALIDATION_SIDECAR", strategy_forward_validation_sidecar)
    print("STRATEGY_FORWARD_VALIDATION_SIDECAR=" + json.dumps(strategy_forward_validation_sidecar, ensure_ascii=False, sort_keys=True))

    p4_fast_pullback_holdout_sidecar = _run_p4_fast_pullback_holdout_sidecar(
        args.app_root,
        upstream_status=str(strategy_forward_validation_sidecar.get("status") or ""),
    )
    _s8_emit_stage_receipt(args.app_root, "P4_FAST_PULLBACK_HOLDOUT_SIDECAR", p4_fast_pullback_holdout_sidecar)
    print("P4_FAST_PULLBACK_HOLDOUT_SIDECAR=" + json.dumps(p4_fast_pullback_holdout_sidecar, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
