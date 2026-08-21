from __future__ import annotations

"""Bounded Phase-D paper-owner canary routing contract.

This module is source-only and not installed into the active RC1.1 runtime.
It allows an explicit bounded symbol allowlist to use the incremental owner
candidate while every non-canary symbol remains canonical full replay.

For canary symbols, missing/invalid checkpoint state or incremental exceptions
must fail closed through ``canonical_generation_full_replay``.  This fallback is
independent from the Phase-D incremental replay core.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping

from screener_v33.spot_v4 import canonical_generation_full_replay as CANONICAL
from screener_v33.spot_v4 import incremental_generation_owner as OWNER

MODEL = "SPOT_V4_INCREMENTAL_GENERATION_PAPER_OWNER_CANARY_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "PAPER_OWNER_CANARY_SOURCE_ONLY_NOT_INSTALLED"
OUTPUT_OWNER = "CANONICAL_FULL_REPLAY_WITH_BOUNDED_INCREMENTAL_CANARY"
PRODUCTION_INSTALLED = False
LIVE_OWNER = False
CANARY_ENABLED = False
DEFAULT_MAX_CANARY_SYMBOLS = 3


@dataclass(frozen=True)
class CanarySelection:
    enabled_symbols: tuple[str, ...]
    max_symbols: int

    def contains(self, symbol: str) -> bool:
        return str(symbol).upper() in set(self.enabled_symbols)

    def as_dict(self) -> dict[str, Any]:
        return {
            "enabled_symbols": list(self.enabled_symbols),
            "max_symbols": self.max_symbols,
        }


def status_payload() -> dict[str, Any]:
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "output_owner": OUTPUT_OWNER,
        "production_installed": PRODUCTION_INSTALLED,
        "live_owner": LIVE_OWNER,
        "canary_enabled": CANARY_ENABLED,
        "default_max_canary_symbols": DEFAULT_MAX_CANARY_SYMBOLS,
        "independent_canonical_fallback_model": CANONICAL.MODEL,
        "full_replay_fallback_required": True,
        "strategy_qualification_changed": False,
        "risk_policy_changed": False,
        "room_policy_changed": False,
        "smc_policy_changed": False,
        "anti_chase_policy_changed": False,
        "freshness_policy_changed": False,
        "scheduler_policy_changed": False,
        "max_symbols_changed": False,
        "telegram_changed": False,
        "live_order_changed": False,
    }


def make_selection(
    symbols: Iterable[Any],
    *,
    max_symbols: int = DEFAULT_MAX_CANARY_SYMBOLS,
) -> CanarySelection:
    limit = max(1, int(max_symbols))
    normalized: list[str] = []
    for raw in symbols:
        symbol = str(raw or "").strip().upper()
        if not symbol or symbol in normalized:
            continue
        normalized.append(symbol)
    if len(normalized) > limit:
        raise ValueError(
            f"CANARY_ALLOWLIST_EXCEEDS_LIMIT:{len(normalized)}>{limit}"
        )
    return CanarySelection(
        enabled_symbols=tuple(normalized),
        max_symbols=limit,
    )


def _canonical_callback(
    *,
    live: Any,
    target_root: Path,
    observed_at: Any,
    cutover: Any,
    max_candidate_age_minutes: float,
    acceptance_window_minutes: int,
    horizon_hours: float,
    client: Any,
    config: Mapping[str, Any],
    symbol: str,
    observation: Mapping[str, Any],
    lineage_id: str,
    detections: list[Mapping[str, Any]],
    frames: Mapping[str, Any],
    baseline_prior: Mapping[str, Any],
):
    return CANONICAL.replay_symbol(
        live=live,
        target_root=target_root,
        observed_at=observed_at,
        cutover=cutover,
        max_candidate_age_minutes=max_candidate_age_minutes,
        acceptance_window_minutes=acceptance_window_minutes,
        horizon_hours=horizon_hours,
        client=client,
        config=config,
        symbol=symbol,
        observation=observation,
        lineage_id=lineage_id,
        detections=detections,
        frames=frames,
        baseline_prior=baseline_prior,
    )


def execute_symbol(
    *,
    selection: CanarySelection,
    live: Any,
    target_root: Path,
    observed_at: Any,
    cutover: Any,
    max_candidate_age_minutes: float,
    acceptance_window_minutes: int,
    horizon_hours: float,
    client: Any,
    config: Mapping[str, Any],
    symbol: str,
    observation: Mapping[str, Any],
    lineage_id: str,
    detections: list[Mapping[str, Any]],
    frames: Mapping[str, Any],
    identity: Mapping[str, Any],
    baseline_prior: Mapping[str, Any],
    checkpoint: Mapping[str, Any] | None,
) -> Mapping[str, Any]:
    """Route one symbol through canonical control or bounded canary ownership."""
    symbol = str(symbol).upper()

    def full_replay():
        return _canonical_callback(
            live=live,
            target_root=target_root,
            observed_at=observed_at,
            cutover=cutover,
            max_candidate_age_minutes=max_candidate_age_minutes,
            acceptance_window_minutes=acceptance_window_minutes,
            horizon_hours=horizon_hours,
            client=client,
            config=config,
            symbol=symbol,
            observation=observation,
            lineage_id=lineage_id,
            detections=detections,
            frames=frames,
            baseline_prior=baseline_prior,
        )

    if not selection.contains(symbol):
        canonical = full_replay()
        return {
            "symbol": symbol,
            "canary": False,
            "mode": "CANONICAL_FULL_REPLAY_CONTROL",
            "fallback_reason": None,
            "result": dict(canonical.get("result") or {}),
            "records": [dict(row) for row in (canonical.get("records") or [])],
            "counters": dict(canonical.get("counters") or {}),
            "checkpoint": checkpoint,
        }

    owner_result = OWNER.execute_symbol(
        live=live,
        target_root=target_root,
        observed_at=observed_at,
        cutover=cutover,
        max_candidate_age_minutes=max_candidate_age_minutes,
        acceptance_window_minutes=acceptance_window_minutes,
        horizon_hours=horizon_hours,
        client=client,
        config=config,
        symbol=symbol,
        observation=observation,
        lineage_id=lineage_id,
        detections=detections,
        frames=frames,
        identity=identity,
        baseline_prior=baseline_prior,
        checkpoint=checkpoint,
        full_replay=full_replay,
    )
    payload = owner_result.as_dict()
    payload.update({
        "symbol": symbol,
        "canary": True,
        "canonical_fallback_model": CANONICAL.MODEL,
    })
    return payload
