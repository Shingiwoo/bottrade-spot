#!/usr/bin/env python3
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screener_v33.spot_v4.external_intelligence_shadow_v1 import MODEL, build_snapshot

STATE_ROOT = Path(
    os.environ.get(
        "SPOT_V4_EXTERNAL_INTEL_ROOT",
        "/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_external_intelligence_shadow_v1",
    )
)
RESEARCH_ROOT = Path(
    os.environ.get(
        "SPOT_V4_RESEARCH_ROOT",
        "/home/coin_screener_v4_0_0_rc1_1/research",
    )
)


def load_json(path: Path) -> Mapping[str, Any]:
    if not path.is_file():
        return {}
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, Mapping) else {}


def atomic_json(path: Path, value: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temp.write_text(
        json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    os.replace(temp, path)


def append_jsonl(path: Path, rows: list[Mapping[str, Any]]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")



def run_early_evidence_bridge_fail_open() -> dict[str, Any]:
    script = ROOT / "scripts" / "spot_v4_early_evidence_bridge_v1.py"
    if not script.is_file():
        return {
            "status": "SKIP_SOURCE_MISSING",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }
    try:
        proc = subprocess.run(
            [sys.executable, str(script)],
            check=False,
            capture_output=True,
            text=True,
            timeout=5,
        )
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "error_type": type(exc).__name__,
        }
    return {
        "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "returncode": int(proc.returncode),
        "stdout_tail": (proc.stdout or "")[-1200:],
        "stderr_tail": (proc.stderr or "")[-1200:],
    }


def run_early_evidence_forward_validation_fail_open() -> dict[str, Any]:
    script = ROOT / "scripts" / "spot_v4_early_evidence_forward_validation_v1.py"
    if not script.is_file():
        return {
            "status": "SKIP_SOURCE_MISSING",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }
    try:
        proc = subprocess.run(
            [sys.executable, str(script)],
            check=False,
            capture_output=True,
            text=True,
            timeout=5,
        )
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "error_type": type(exc).__name__,
        }
    return {
        "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "returncode": int(proc.returncode),
        "stdout_tail": (proc.stdout or "")[-1200:],
        "stderr_tail": (proc.stderr or "")[-1200:],
    }


def run_sonar_bs_conversion_attribution_fail_open() -> dict[str, Any]:
    script = ROOT / "scripts" / "spot_v4_sonar_bs_conversion_attribution_v1.py"
    if not script.is_file():
        return {
            "status": "SKIP_SOURCE_MISSING",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }
    try:
        proc = subprocess.run(
            [sys.executable, str(script)],
            check=False,
            capture_output=True,
            text=True,
            timeout=8,
        )
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "error_type": type(exc).__name__,
        }
    return {
        "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "returncode": int(proc.returncode),
        "stdout_tail": (proc.stdout or "")[-1600:],
        "stderr_tail": (proc.stderr or "")[-1600:],
    }


def run_sonar_evidence_lineage_fail_open() -> dict[str, Any]:
    script = ROOT / "scripts" / "spot_v4_sonar_evidence_lineage_v1.py"
    if not script.is_file():
        return {
            "status": "SKIP_SOURCE_MISSING",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }
    try:
        proc = subprocess.run(
            [sys.executable, str(script)],
            check=False,
            capture_output=True,
            text=True,
            timeout=5,
        )
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "error_type": type(exc).__name__,
        }
    return {
        "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "returncode": int(proc.returncode),
        "stdout_tail": (proc.stdout or "")[-1600:],
        "stderr_tail": (proc.stderr or "")[-1600:],
    }


def run_sonar_persistent_generation_requalification_fail_open() -> dict[str, Any]:
    script = ROOT / "scripts" / "spot_v4_sonar_persistent_generation_requalification_v1.py"
    if not script.is_file():
        return {
            "status": "SKIP_SOURCE_MISSING",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }
    try:
        proc = subprocess.run(
            [sys.executable, str(script)],
            check=False,
            capture_output=True,
            text=True,
            timeout=5,
        )
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "error_type": type(exc).__name__,
        }
    return {
        "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "returncode": int(proc.returncode),
        "stdout_tail": (proc.stdout or "")[-1800:],
        "stderr_tail": (proc.stderr or "")[-1800:],
    }


def run_sonar_generation_entry_timing_fail_open() -> dict[str, Any]:
    script = ROOT / "scripts" / "spot_v4_sonar_generation_entry_timing_v1.py"
    if not script.is_file():
        return {
            "status": "SKIP_SOURCE_MISSING",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }
    try:
        proc = subprocess.run(
            [sys.executable, str(script)],
            check=False,
            capture_output=True,
            text=True,
            timeout=8,
        )
    except Exception as exc:
        return {
            "status": "FAIL_OPEN",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "error_type": type(exc).__name__,
        }
    return {
        "status": "PASS" if proc.returncode == 0 else "FAIL_OPEN",
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "returncode": int(proc.returncode),
        "stdout_tail": (proc.stdout or "")[-2000:],
        "stderr_tail": (proc.stderr or "")[-2000:],
    }


def main() -> int:
    STATE_ROOT.mkdir(parents=True, exist_ok=True)
    state_path = STATE_ROOT / "state.json"
    latest_path = STATE_ROOT / "latest.json"
    events_path = STATE_ROOT / "events.jsonl"

    snapshot, state, new_events = build_snapshot(
        prior_state=load_json(state_path) or None,
        research_root=RESEARCH_ROOT,
    )
    atomic_json(latest_path, snapshot)
    atomic_json(state_path, state)
    append_jsonl(events_path, new_events)

    bridge = run_early_evidence_bridge_fail_open()
    print("EARLY_EVIDENCE_BRIDGE=" + json.dumps(bridge, sort_keys=True))

    if bridge.get("status") == "PASS":
        forward_validation = run_early_evidence_forward_validation_fail_open()
    else:
        forward_validation = {
            "status": "SKIP_UPSTREAM_BRIDGE_NOT_PASS",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }
    print("EARLY_EVIDENCE_FORWARD_VALIDATION=" + json.dumps(
        forward_validation,
        sort_keys=True,
    ))

    if forward_validation.get("status") == "PASS":
        conversion_attribution = run_sonar_bs_conversion_attribution_fail_open()
    else:
        conversion_attribution = {
            "status": "SKIP_UPSTREAM_FORWARD_VALIDATION_NOT_PASS",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }
    print("SONAR_BS_CONVERSION_ATTRIBUTION=" + json.dumps(
        conversion_attribution,
        sort_keys=True,
    ))

    if conversion_attribution.get("status") == "PASS":
        evidence_lineage = run_sonar_evidence_lineage_fail_open()
    else:
        evidence_lineage = {
            "status": "SKIP_UPSTREAM_CONVERSION_ATTRIBUTION_NOT_PASS",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }
    print("SONAR_EVIDENCE_LINEAGE=" + json.dumps(
        evidence_lineage,
        sort_keys=True,
    ))

    if evidence_lineage.get("status") == "PASS":
        persistent_generation_requalification = (
            run_sonar_persistent_generation_requalification_fail_open()
        )
    else:
        persistent_generation_requalification = {
            "status": "SKIP_UPSTREAM_LINEAGE_NOT_PASS",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }
    print("SONAR_PERSISTENT_GENERATION_REQUALIFICATION=" + json.dumps(
        persistent_generation_requalification,
        sort_keys=True,
    ))

    if persistent_generation_requalification.get("status") == "PASS":
        sonar_generation_entry_timing = run_sonar_generation_entry_timing_fail_open()
    else:
        sonar_generation_entry_timing = {
            "status": "SKIP_UPSTREAM_S3_NOT_PASS",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }
    print("SONAR_GENERATION_ENTRY_TIMING_S4=" + json.dumps(
        sonar_generation_entry_timing,
        sort_keys=True,
    ))

    counts = snapshot.get("counts") or {}
    print(f"MODEL={MODEL}")
    print(f"SOURCES_FRESH={counts.get('sources_fresh', 0)}")
    print(f"SOURCES_ERROR={counts.get('sources_error', 0)}")
    print(f"EVENTS_NEW={counts.get('events_new', 0)}")
    print(f"EVENTS_15M={counts.get('events_15m', 0)}")
    print(f"SYMBOLS_15M={counts.get('symbols_15m', 0)}")
    print(f"INTERNAL_MATCHED={counts.get('internal_matched', 0)}")
    print(f"EXTERNAL_LED_INTERNAL={counts.get('external_led_internal', 0)}")
    print("DECISION_AUTHORITY=NONE")
    print("EXECUTION_EFFECT=NONE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
