#!/usr/bin/env python3
from __future__ import annotations

"""Operational RC1.1 wrapper for the active SPOT V4 paper engine.

Strategy/qualification semantics remain 4.0.0-rc1-paper. RC1.1 keeps the
approved Telegram presentation/lossless delivery contract, applies the
performance-only outcome-replay bypass, and may attach the Phase-C incremental
generation observer. Full replay remains the sole qualification/output owner.
"""

import importlib.util
import os
from pathlib import Path
import sys
from typing import Any, Mapping

RUNTIME_PATCH_VERSION = "4.0.0-rc1.1-paper"
STRATEGY_VERSION = "4.0.0-rc1-paper"
DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")

ROOT = Path(__file__).resolve().parents[1]
BASE_PATH = ROOT / "scripts" / "spot_v4_paper_rearm_rc1.py"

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


BASE = _load(BASE_PATH, "spot_v4_paper_rearm_rc1_base_for_rc1_1")
from screener_v33.spot_v4 import incremental_generation_shadow as INCREMENTAL_SHADOW  # noqa: E402
from screener_v33.spot_v4 import live_hot_path as LIVE_HOT_PATH  # noqa: E402
from screener_v33.spot_v4 import telegram_delivery_queue as DELIVERY_QUEUE  # noqa: E402
from screener_v33.spot_v4 import telegram_initial_detection_v1 as INITIAL_DETECTION  # noqa: E402
from screener_v33.spot_v4 import telegram_presentation as PRESENTATION  # noqa: E402

if BASE.VERSION != STRATEGY_VERSION:
    raise RuntimeError(f"STRATEGY_VERSION_DRIFT:{BASE.VERSION}!={STRATEGY_VERSION}")
PRESENTATION.assert_canonical_contract()

_ORIGINAL_PATCH_LIVE_MODULE = BASE.patch_live_module
_ORIGINAL_NORMALIZE_STATUS = BASE.normalize_status


def _runtime_root() -> Path:
    return Path(
        os.environ.get(
            "SPOT_V4_RUNTIME_ROOT",
            str(DEFAULT_RUNTIME_ROOT),
        )
    ).absolute()


def patch_live_module(live: Any) -> None:
    """Keep RC1 qualification math; patch only operations around it."""
    _ORIGINAL_PATCH_LIVE_MODULE(live)
    LIVE_HOT_PATH.install(live)

    def format_alert(event: Mapping[str, Any]) -> str:
        observations = PRESENTATION.load_observations(_runtime_root())
        return PRESENTATION.build_presentation_event(
            event,
            observations=observations,
            signal_id_factory=BASE.signal_id,
        ).text

    def send_stage_events(events):
        # DETEKSI AWAL is deliberately isolated from the canonical monitoring
        # queue.  It is one-shot per episode, and any notifier error must never
        # suppress, delay, or mutate PEMANTAUAN AWAL / SIAP ENTRY delivery.
        event_rows = list(events)
        try:
            observations = PRESENTATION.load_observations(_runtime_root())
            initial_result = INITIAL_DETECTION.deliver_initial_detections(
                event_rows,
                observations=observations,
                runtime_root=_runtime_root(),
            )
        except Exception as exc:  # observability sidecar is fail-open
            initial_result = {
                "enabled": True,
                "model": INITIAL_DETECTION.MODEL,
                "sent": 0,
                "deduplicated": 0,
                "failed": 1,
                "errors": [{"error": f"{type(exc).__name__}:{exc}", "retryable": True}],
            }

        canonical_result = DELIVERY_QUEUE.deliver_stage_events(
            event_rows,
            runtime_root=_runtime_root(),
            signal_id_factory=BASE.signal_id,
        )
        canonical_result["initial_detection"] = initial_result
        return canonical_result

    live._format_alert = format_alert
    live.send_stage_events = send_stage_events

    # Install last so the observer sees the final RC1.1 feed/qualification path.
    # It is research-only and fail-open; full replay remains output owner.
    INCREMENTAL_SHADOW.install(live)


def normalize_status(
    live: Any,
    status: Mapping[str, Any],
    runtime_root: Path,
) -> dict[str, Any]:
    out = _ORIGINAL_NORMALIZE_STATUS(
        live,
        status,
        runtime_root,
    )
    telegram = dict(out.get("telegram") or {})
    telegram.update(
        {
            "presentation_contract": PRESENTATION.PRESENTATION_CONTRACT,
            "presentation_version": PRESENTATION.PRESENTATION_VERSION,
            "strict_firewall_version": PRESENTATION.STRICT_FIREWALL_VERSION,
            "runtime_presentation_patch": PRESENTATION.RUNTIME_PRESENTATION_PATCH,
            "lossless_delivery_queue": DELIVERY_QUEUE.MODEL,
            "lossless_delivery_queue_schema_version": DELIVERY_QUEUE.SCHEMA_VERSION,
            "initial_detection_notifier": INITIAL_DETECTION.MODEL,
            "initial_detection_topic": INITIAL_DETECTION.TOPIC_NAME,
            "initial_detection_delivery": "ONE_SHOT_PER_EPISODE_NON_BLOCKING",
        }
    )
    out["telegram"] = telegram

    performance = dict(out.get("performance") or {})
    performance["live_hot_path"] = LIVE_HOT_PATH.status_payload()
    performance["incremental_generation_shadow"] = (
        INCREMENTAL_SHADOW.status_payload(live)
    )
    out["performance"] = performance

    out["strategy_version"] = STRATEGY_VERSION
    out["runtime_patch_version"] = RUNTIME_PATCH_VERSION
    out["telegram_presentation_contract"] = PRESENTATION.PRESENTATION_CONTRACT
    out["telegram_presentation_version"] = PRESENTATION.PRESENTATION_VERSION
    out["telegram_strict_firewall_version"] = PRESENTATION.STRICT_FIREWALL_VERSION
    out["telegram_delivery_queue"] = DELIVERY_QUEUE.MODEL
    out["telegram_initial_detection_notifier"] = INITIAL_DETECTION.MODEL
    out["live_hot_path_outcome_replay"] = LIVE_HOT_PATH.MODEL
    out["incremental_generation_shadow_model"] = INCREMENTAL_SHADOW.MODEL
    live.atomic_json(
        runtime_root / "paper" / "stream_status.json",
        out,
    )
    return out


BASE.patch_live_module = patch_live_module
BASE.normalize_status = normalize_status
BASE.DEFAULT_RUNTIME_ROOT = DEFAULT_RUNTIME_ROOT


def main() -> int:
    os.environ.setdefault(
        "SPOT_V4_RUNTIME_ROOT",
        str(DEFAULT_RUNTIME_ROOT),
    )
    rc = BASE.main()
    return int(rc)


if __name__ == "__main__":
    raise SystemExit(main())
