#!/usr/bin/env python3
from __future__ import annotations

"""Source-only bounded paper-owner canary wrapper for RC1.1.

Default behavior is identical to RC1.1 because the canary is disabled unless
``SPOT_V4_INCREMENTAL_OWNER_CANARY_ENABLED`` is explicitly true and a bounded
symbol allowlist is supplied.  When enabled, the normal RC1.1 patch stack is
installed except for the Phase-C full-owner observer, then the bounded owner
runtime adapter is installed last.
"""

import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]
RC11_PATH = ROOT / "scripts" / "spot_v4_paper_rearm_rc1_1.py"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"DEPENDENCY_LOAD_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


RC11 = _load(RC11_PATH, "spot_v4_paper_rearm_rc1_1_for_owner_canary_v1")
from screener_v33.spot_v4 import incremental_generation_paper_owner_runtime_v1 as OWNER_RUNTIME  # noqa: E402
from screener_v33.spot_v4 import incremental_generation_frame_cache_v1 as FRAME_CACHE  # noqa: E402

MODEL = "SPOT_V4_RC1_1_INCREMENTAL_OWNER_CANARY_WRAPPER_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "PAPER_OWNER_BOUNDED_CANARY_SOURCE_ONLY_NOT_INSTALLED"
PRODUCTION_INSTALLED = False
LIVE_OWNER = False
DEFAULT_ENABLED = False

_ORIGINAL_PATCH = RC11.BASE.patch_live_module
_ORIGINAL_NORMALIZE = RC11.BASE.normalize_status


def _configuration():
    return OWNER_RUNTIME.selection_from_environment()


def status_payload(live: Any | None = None) -> dict[str, Any]:
    enabled, selection = _configuration()

    full_selected_universe = bool(
        getattr(
            selection,
            "full_selected_universe",
            False,
        )
    )

    ownership_mode = str(
        getattr(
            selection,
            "ownership_mode",
            "BOUNDED_CANARY",
        )
    )

    non_canary_owner = (
        "NONE_FOR_SELECTED_UNIVERSE_PRE_OWNER_EVALUABLE_SYMBOLS"
        if full_selected_universe
        else "UNTOUCHED_INLINE_CANONICAL_OWNER"
    )

    payload = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "production_installed": PRODUCTION_INSTALLED,
        "live_owner": LIVE_OWNER,
        "default_enabled": DEFAULT_ENABLED,
        "configured_enabled": enabled,
        "configured_symbols": list(selection.enabled_symbols),
        "ownership_mode": ownership_mode,
        "full_selected_universe": full_selected_universe,
        "ownership_scope": (
            "DYNAMIC_SELECTED_UNIVERSE_PRE_OWNER_EVALUABLE"
            if full_selected_universe
            else "EXPLICIT_BOUNDED_CANARY_ALLOWLIST"
        ),
        "max_canary_symbols": (
            OWNER_RUNTIME.DEFAULT_MAX_CANARY_SYMBOLS
            if full_selected_universe
            else selection.max_symbols
        ),
        "max_owner_symbols": selection.max_symbols,
        "strategy_version": RC11.STRATEGY_VERSION,
        "runtime_patch_version": RC11.RUNTIME_PATCH_VERSION,
        "runtime_adapter_model": OWNER_RUNTIME.MODEL,
        "non_canary_owner": non_canary_owner,
        "phase_c_observer_policy": "ACTIVE_WHEN_OWNER_DISABLED_BYPASSED_WHEN_OWNER_ENABLED",
        "strategy_qualification_changed": False,
        "risk_policy_changed": False,
        "room_policy_changed": False,
        "smc_policy_changed": False,
        "anti_chase_policy_changed": False,
        "freshness_policy_changed": False,
        "scheduler_policy_changed": False,
        "fair_policy_changed": False,
        "max_symbols_changed": False,
        "telegram_policy_changed": False,
        "live_order_changed": False,
    }
    if live is not None:
        payload["runtime_adapter"] = OWNER_RUNTIME.status_payload(live)
    return payload


def patch_live_module(live: Any) -> None:
    enabled, selection = _configuration()
    if not enabled:
        _ORIGINAL_PATCH(live)
        return

    # RC1.1's patch stack must remain intact (RC1 owner semantics, hot-path
    # outcome replay bypass, presentation, lossless Telegram delivery).  Only
    # the Phase-C observer install is suppressed because it assumes full replay
    # remains sole owner and would observe synthetic canary projection events.
    original_shadow_install = RC11.INCREMENTAL_SHADOW.install
    RC11.INCREMENTAL_SHADOW.install = lambda _live: RC11.INCREMENTAL_SHADOW.status_payload(_live)
    try:
        _ORIGINAL_PATCH(live)
    finally:
        RC11.INCREMENTAL_SHADOW.install = original_shadow_install

    FRAME_CACHE.install(
        live,
        selection=selection,
    )
    OWNER_RUNTIME.install(live, selection=selection)


def normalize_status(
    live: Any,
    status: Mapping[str, Any],
    runtime_root: Path,
) -> dict[str, Any]:
    out = _ORIGINAL_NORMALIZE(live, status, runtime_root)
    canary = status_payload(live)
    out["paper_owner_canary_wrapper"] = canary
    performance = dict(out.get("performance") or {})
    performance["paper_owner_canary"] = OWNER_RUNTIME.status_payload(live)
    frame_cache = FRAME_CACHE.status_payload()
    out["incremental_frame_cache"] = frame_cache
    performance["incremental_frame_cache"] = frame_cache
    out["performance"] = performance
    live.atomic_json(runtime_root / "paper" / "stream_status.json", out)
    return out


RC11.BASE.patch_live_module = patch_live_module
RC11.BASE.normalize_status = normalize_status
RC11.BASE.DEFAULT_RUNTIME_ROOT = RC11.DEFAULT_RUNTIME_ROOT


def _launch_mtf_early_w3_observer(runtime_root: Path) -> None:
    """Launch fast MTF cadence after canonical DETEKSI AWAL returns.

    The detached cadence runner holds the observer flock and performs bounded
    one-minute research cycles between the five-minute paper-owner launches.
    It is therefore independent from canonical notification/READY latency.
    """
    raw = os.environ.get("SPOT_V4_MTF_EARLY_W3_TELEGRAM_ENABLED", "true")
    if str(raw).strip().lower() not in {"1", "true", "yes", "on", "enabled"}:
        return
    script = ROOT / "scripts" / "spot_v4_mtf_early_w3_telegram_cadence_v1.py"
    if not script.is_file():
        return
    env = os.environ.copy()
    env["SPOT_V4_RUNTIME_ROOT"] = str(runtime_root)
    try:
        subprocess.Popen(
            [sys.executable, str(script)],
            cwd=str(ROOT),
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
            close_fds=True,
        )
    except Exception:
        # Research observer is fail-open and cannot block the paper owner.
        pass


def main() -> int:
    if "--contract-only" in sys.argv:
        print(json.dumps(status_payload(), ensure_ascii=False, sort_keys=True))
        return 0
    os.environ.setdefault("SPOT_V4_RUNTIME_ROOT", str(RC11.DEFAULT_RUNTIME_ROOT))
    runtime_root = Path(os.environ["SPOT_V4_RUNTIME_ROOT"]).absolute()
    # The active production cron enters through this canary wrapper rather than
    # RC11.main(). Keep research/initial-detection observers independent and
    # fail-open so neither can change READY or block the paper owner.
    try:
        RC11.EARLY_SETUP_PROFILE.observe_from_tracker(runtime_root=runtime_root)
    except Exception:
        pass
    try:
        RC11.INITIAL_DETECTION.deliver_from_tracker(runtime_root=runtime_root)
    except Exception:
        pass
    # MTF Early-W3 runs only after the existing DETEKSI AWAL attempt and in a
    # detached child process. It may emit an earlier pattern-observer message on
    # subsequent cycles, but it cannot delay the canonical notifier or READY.
    _launch_mtf_early_w3_observer(runtime_root)
    return int(RC11.BASE.main())


if __name__ == "__main__":
    raise SystemExit(main())
