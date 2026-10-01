#!/usr/bin/env python3
from __future__ import annotations

import json
import os
from pathlib import Path
import sys
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screener_v33.spot_v4.early_evidence_bridge_v1 import MODEL, build_ledger

RESEARCH_ROOT = Path(
    os.environ.get(
        "SPOT_V4_RESEARCH_ROOT",
        "/home/coin_screener_v4_0_0_rc1_1/research",
    )
)
STATE_ROOT = Path(
    os.environ.get(
        "SPOT_V4_EARLY_EVIDENCE_ROOT",
        str(RESEARCH_ROOT / "spot_v4_early_evidence_bridge_v1"),
    )
)
EXTERNAL_ROOT = Path(
    os.environ.get(
        "SPOT_V4_EXTERNAL_INTEL_ROOT",
        str(RESEARCH_ROOT / "spot_v4_external_intelligence_shadow_v1"),
    )
)
MICRO_ROOT = Path(
    os.environ.get(
        "SPOT_V4_MICRO_SONAR_ROOT",
        str(RESEARCH_ROOT / "spot_v4_micro_sonar_observer_v1"),
    )
)
ATTENTION_ROOT = Path(
    os.environ.get(
        "SPOT_V4_ATTENTION_SONAR_ROOT",
        str(RESEARCH_ROOT / "spot_v4_unified_attention_sonar_v1"),
    )
)

OPPORTUNITY_ROOT = Path(
    os.environ.get(
        "SPOT_V4_UNIFIED_OPPORTUNITY_ROOT",
        str(RESEARCH_ROOT / "spot_v4_unified_opportunity_v1"),
    )
)
GENERATION_ROOT = Path(
    os.environ.get(
        "SPOT_V4_UNIFIED_GENERATION_ROOT",
        str(RESEARCH_ROOT / "spot_v4_unified_generation_requalification_v1"),
    )
)
QUALIFICATION_ROOT = Path(
    os.environ.get(
        "SPOT_V4_FINAL_QUALIFICATION_ROOT",
        str(RESEARCH_ROOT / "spot_v4_unified_final_qualification_v1"),
    )
)
READY_ROOT = Path(
    os.environ.get(
        "SPOT_V4_CANONICAL_READY_ROOT",
        str(RESEARCH_ROOT / "spot_v4_canonical_bs_plan_ready_v1"),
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


def main() -> int:
    STATE_ROOT.mkdir(parents=True, exist_ok=True)
    snapshot, state, _ = build_ledger(
        external_state=load_json(EXTERNAL_ROOT / "state.json"),
        micro_snapshot=load_json(MICRO_ROOT / "latest.json"),
        attention_snapshot=load_json(ATTENTION_ROOT / "latest.json"),
        opportunity_state=load_json(OPPORTUNITY_ROOT / "latest.json"),
        generation_state=load_json(GENERATION_ROOT / "latest.json"),
        qualification_state=load_json(QUALIFICATION_ROOT / "latest.json"),
        ready_state=load_json(READY_ROOT / "latest.json"),
        prior_state=load_json(STATE_ROOT / "state.json") or None,
    )
    atomic_json(STATE_ROOT / "latest.json", snapshot)
    atomic_json(STATE_ROOT / "state.json", state)

    counts = snapshot.get("counts") or {}
    print(f"MODEL={MODEL}")
    print(f"EPISODES_RETAINED={counts.get('episodes_retained', 0)}")
    print(f"FRESH_EPISODES={counts.get('fresh_episodes', 0)}")
    print(f"PERSISTENT_EPISODES={counts.get('persistent_episodes', 0)}")
    print(f"MULTI_HIT_EPISODES={counts.get('multi_hit_episodes', 0)}")
    print(f"CURRENT_BS_JOINED={counts.get('current_bs_joined', 0)}")
    print(f"CURRENT_BS_ABSENT={counts.get('current_bs_absent', 0)}")
    print(f"CURRENT_BS_UNKNOWN={counts.get('current_bs_unknown', 0)}")
    print(f"CURRENT_GENERATION_JOINED={counts.get('current_generation_joined', 0)}")
    print(f"CURRENT_READY={counts.get('current_ready', 0)}")
    print(f"CHANGED_EPISODES={counts.get('changed_episodes', 0)}")
    print("BS_JOIN=CURRENT_CAUSAL_JOIN_SEB2")
    print("DECISION_AUTHORITY=NONE")
    print("EXECUTION_EFFECT=NONE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
