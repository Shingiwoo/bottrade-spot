#!/usr/bin/env python3
from __future__ import annotations

"""Forward-only SPOT V4 live generation-rearm shadow stream.

This is the challenger stream.  v3.3.35 remains the production/control scanner,
but its canonical READY decision is *not* an input to V4 qualification.  The
v3.3.35 forward high-mover journal is used only as a symbol-discovery universe.
After an immutable cutover, every V4 decision is rebuilt from closed-candle
market data with the already-validated V4 continuation/rearm contracts.

The stream is intentionally non-executing:

* no canonical READY mutation;
* no production/paper order creation;
* no production Telegram mutation;
* room >=4%, risk caps, SMC and anti-chase remain unchanged;
* qualifying V4 candidates are frozen pre-outcome into a separate ledger;
* settlements are written separately and may be used for forward evaluation.

A 5-minute cadence is expected.  Stale qualified candidates are never backfilled
into the forward denominator.
"""

import argparse
from datetime import UTC, datetime, timedelta
import fcntl
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import sys
from typing import Any, Iterable, Mapping, Optional

import requests

MODEL = "SPOT_V4_LIVE_REARM_SHADOW_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"
DISCOVERY_SOURCE_POLICY = "V3335_SYMBOL_DISCOVERY_ONLY_V4_DECISION_INDEPENDENT"
DEFAULT_ACTIVE_HOURS = 8.0
DEFAULT_MAX_SYMBOLS = 60
DEFAULT_MAX_CANDIDATE_AGE_MINUTES = 12.0
DEFAULT_ACCEPTANCE_WINDOW_MINUTES = 180
DEFAULT_SETTLEMENT_INTERVAL_MINUTES = 15.0

GIT_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = Path(__file__).resolve().parent


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"DEPENDENCY_LOAD_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


# Repair the mixed runtime/Git package path before importing V4 modules.
BOOT = _load(
    SCRIPTS / "spot_v4_armed_miss_generation_rearm_replay_v1_r1.py",
    "spot_v4_live_rearm_bootstrap_dep_v1",
)
BOOT.bootstrap_checkout_package(GIT_ROOT)
REPLAY = _load(
    SCRIPTS / "spot_v4_armed_miss_generation_rearm_replay_v1.py",
    "spot_v4_live_rearm_replay_dep_v1",
)
FEATURES = _load(
    SCRIPTS / "spot_v4_armed_miss_generation_rearm_replay_v1_r2.py",
    "spot_v4_live_rearm_feature_dep_v1",
)
HARNESS = _load(
    SCRIPTS / "spot_v4_forward_shadow_harness_p4_v1.py",
    "spot_v4_live_rearm_harness_dep_v1",
)

from screener_v33.high_mover_continuation import canonical_continuation_observations, tracker_rows  # noqa: E402
from screener_v33.indicators import calc_atr, calc_ema_stack, detect_hhll  # noqa: E402
from screener_v33.smc import extract_smc_confluence  # noqa: E402
from screener_v33.spot_v4.contracts import stable_generation_id, stable_lineage_id, stable_plan_snapshot_id  # noqa: E402
from screener_v33.spot_v4.structure_provenance_observability_v1 import build_structure_provenance  # noqa: E402
from screener_v33.spot_v4.generation_rearm_v2 import V4_ARMED_SHADOW, V4_READY_CANDIDATE_SHADOW, evaluate_fresh_generation_rearm  # noqa: E402
from screener_v33.support_resistance import extract_support_resistance  # noqa: E402


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}

def alist(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []

def fnum(value: Any) -> Optional[float]:
    try: number=float(value)
    except (TypeError,ValueError): return None
    return number if math.isfinite(number) else None

def ts(value: Any) -> Optional[datetime]:
    if value in (None,""): return None
    if isinstance(value,datetime): return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    text=str(value).strip().replace("Z","+00:00")
    try: stamp=datetime.fromisoformat(text)
    except ValueError: return None
    return stamp.astimezone(UTC) if stamp.tzinfo else stamp.replace(tzinfo=UTC)

def truthy(name:str, default:bool=False)->bool:
    raw=os.environ.get(name)
    if raw is None:return default
    return str(raw).strip().lower() in {"1","true","yes","on","enabled"}

def stable_id(prefix:str,*parts:Any,size:int=20)->str:
    raw="|".join(str(part) for part in parts).encode("utf-8"); return f"{prefix}-{hashlib.sha256(raw).hexdigest()[:size]}"

def atomic_json(path:Path,payload:Any)->None:
    path.parent.mkdir(parents=True,exist_ok=True); temp=path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temp.write_text(json.dumps(payload,ensure_ascii=False,sort_keys=True,indent=2,default=str)+"\n",encoding="utf-8"); os.replace(temp,path)

def append_jsonl(path:Path,payload:Mapping[str,Any])->None:
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("a",encoding="utf-8") as handle: handle.write(json.dumps(dict(payload),ensure_ascii=False,sort_keys=True,default=str)+"\n")

def load_json(path:Path,default:Any)->Any:
    try:return json.loads(path.read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError):return default

def read_cutover(path:Path)->datetime:
    try:raw=path.read_text(encoding="utf-8").strip()
    except OSError as exc:raise RuntimeError(f"CUTOVER_FILE_REQUIRED:{path}") from exc
    stamp=ts(raw)
    if stamp is None:raise RuntimeError(f"CUTOVER_FILE_INVALID:{path}")
    return stamp

def lock_cutover(state_dir:Path,cutover:datetime,now:datetime)->None:
    path=state_dir/"CUTOVER_LOCK.json"; existing=load_json(path,None)
    if existing is None:
        atomic_json(path,{"model":MODEL,"cutover_at":cutover.isoformat(),"locked_at":now.isoformat(),"immutable":True});return
    locked=ts(amap(existing).get("cutover_at"))
    if locked!=cutover:raise RuntimeError(f"CUTOVER_IMMUTABILITY_VIOLATION:locked={locked.isoformat() if locked else None}:requested={cutover.isoformat()}")

def candidate_is_fresh(candidate_at:Any,now:datetime,max_age_minutes:float)->bool:
    stamp=ts(candidate_at)
    if stamp is None:return False
    age=(now-stamp).total_seconds()/60.0;return -1.0<=age<=max(1.0,float(max_age_minutes))

def discovery_anchor(observation:Mapping[str,Any],cutover:datetime)->datetime:
    discovered=ts(observation.get("first_discovered_at"));return cutover if discovered is None or discovered<cutover else discovered

def _stage_rank(observation:Mapping[str,Any])->int:
    if observation.get("first_armed_at"):return 4
    if observation.get("first_watch_at"):return 3
    return 2

# NOTE: remainder byte-exact restored from validated stage via subsequent correction if required.
