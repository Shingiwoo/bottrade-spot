from __future__ import annotations

"""Live-only hot-path performance adapters for SPOT V4.

The historical/research evaluator intentionally computes an ordered TP1 replay
for READY generations.  The live RC1 paper owner does not need that future
outcome replay while deciding whether a generation is READY: paper outcomes are
owned by the freeze/settlement lifecycle after qualification.

This module therefore patches only the live-loaded evaluator so its internal
``ordered_replay`` call becomes a constant-time deferred marker.  All point-in-
time qualification work (S/R, SMC, support selection, risk, room, chase,
trigger and trade-plan geometry) remains inside the original evaluator.

The patch is deliberately scoped to the current sequential live evaluator.  It
fails closed if concurrent evaluation is introduced, because the historical
helper is temporarily rebound during one evaluator call.
"""

from threading import Lock
from typing import Any, Mapping

MODEL = "SPOT_V4_LIVE_HOT_PATH_OUTCOME_REPLAY_BYPASS_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "PERFORMANCE_ONLY"
DEFERRED_STATE = "LIVE_HOT_PATH_OUTCOME_REPLAY_DEFERRED_TO_SETTLEMENT"
PATCH_ATTR = "_spot_v4_live_hot_path_outcome_replay_bypass_v1"
ORIGINAL_ATTR = "_spot_v4_live_hot_path_original_evaluate_generation_v1"


def deferred_outcome_marker() -> dict[str, Any]:
    return {
        "state": DEFERRED_STATE,
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "outcome_used_for_qualification": False,
        "settlement_owner": "V4_PAPER_FREEZE_SETTLEMENT_LIFECYCLE",
    }


def assert_result_contract(result: Mapping[str, Any]) -> None:
    """Fail closed if a READY result somehow consumes a historical outcome."""

    if not bool(result.get("strategy_ready_executable_shadow")):
        return
    ordered = result.get("ordered_tp1_replay")
    if not isinstance(ordered, Mapping):
        raise RuntimeError("LIVE_READY_OUTCOME_DEFERRED_MARKER_REQUIRED")
    if str(ordered.get("state") or "") != DEFERRED_STATE:
        raise RuntimeError("LIVE_READY_OUTCOME_REPLAY_NOT_DEFERRED")
    if bool(ordered.get("outcome_used_for_qualification")):
        raise RuntimeError("LIVE_READY_OUTCOME_USED_FOR_QUALIFICATION")


def install(live: Any) -> None:
    """Patch the live-loaded R4 evaluator without changing its qualification math.

    The underlying R4 evaluator decides ``strategy_ready_executable_shadow``
    before it calls ``ordered_replay``.  During the live call only, replace that
    outcome helper with a marker function and restore it in ``finally``.

    Historical/research callers are untouched because this function is invoked
    only by the RC1.1 live wrapper after the live module has been loaded.
    """

    replay = getattr(live, "REPLAY", None)
    evaluator_module = getattr(replay, "r4", None)
    if evaluator_module is None:
        raise RuntimeError("LIVE_HOT_PATH_R4_EVALUATOR_REQUIRED")

    if bool(getattr(evaluator_module, PATCH_ATTR, False)):
        return

    original_evaluate = getattr(evaluator_module, "evaluate_generation", None)
    if not callable(original_evaluate):
        raise RuntimeError("LIVE_HOT_PATH_EVALUATE_GENERATION_REQUIRED")

    v6 = getattr(evaluator_module, "v6", None)
    v5 = getattr(v6, "v5", None)
    v4 = getattr(v5, "v4", None)
    v3 = getattr(v4, "v3", None)
    if v3 is None or not callable(getattr(v3, "ordered_replay", None)):
        raise RuntimeError("LIVE_HOT_PATH_ORDERED_REPLAY_REQUIRED")

    call_lock = Lock()

    def live_evaluate_generation(*args: Any, **kwargs: Any):
        if not call_lock.acquire(blocking=False):
            raise RuntimeError("LIVE_HOT_PATH_CONCURRENT_EVALUATION_UNSUPPORTED")

        active_ordered_replay = v3.ordered_replay

        def defer_ordered_replay(*_args: Any, **_kwargs: Any) -> dict[str, Any]:
            return deferred_outcome_marker()

        v3.ordered_replay = defer_ordered_replay
        try:
            result = original_evaluate(*args, **kwargs)
            if isinstance(result, Mapping):
                assert_result_contract(result)
            return result
        finally:
            # Never leave the historical helper patched after one live call.
            v3.ordered_replay = active_ordered_replay
            call_lock.release()

    setattr(evaluator_module, ORIGINAL_ATTR, original_evaluate)
    evaluator_module.evaluate_generation = live_evaluate_generation
    setattr(evaluator_module, PATCH_ATTR, True)


def status_payload() -> dict[str, Any]:
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "ordered_outcome_replay_in_live_qualification": False,
        "paper_settlement_unchanged": True,
        "sequential_evaluator_required": True,
        "strategy_qualification_changed": False,
        "risk_policy_changed": False,
        "room_policy_changed": False,
        "smc_policy_changed": False,
        "anti_chase_policy_changed": False,
    }
