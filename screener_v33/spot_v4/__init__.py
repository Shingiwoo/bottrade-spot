from __future__ import annotations

"""SPOT V4 research/shadow architecture.

The package is intentionally non-executing while V4 acceptance is in progress.
Canonical v3.3.35 READY ownership, risk/room/SMC/anti-chase thresholds and paper
execution remain unchanged until a separate promotion commit is validated.

Dev.2 adds generation-scoped recovery: a blocker invalidates one trade-plan
generation rather than permanently poisoning the macro lineage. A fresh
generation must still revalidate structure, EMA13 hold, trigger, room >=4%,
stop/risk, SMC, anti-chase, data freshness and current CVD confirmation before it
can become a shadow READY candidate.

Dev.3 adds the fixed-denominator ARMED-before-4 replay used to measure whether
that recovery architecture improves historical high-mover recall without
selecting candidates by future outcome.

Dev.4 adds point-in-time ex-ante feature enrichment and richer precision
attribution for the fixed earliest-candidate cohort. Same-cohort rule sweeps
remain exploratory and are not promoted.

Dev.5 moves the already-validated V4 generation/rearm architecture into a
forward-only live challenger stream. v3.3.35 remains production/control and is
used only as the symbol-discovery feed; v3 READY/blockers are not inherited by
V4 qualification. Fresh V4 candidates are frozen pre-outcome into a separate
ledger and settled independently.
"""

DEV_VERSION = "4.0.0-dev.5"
ARCHITECTURE_VERSION = "SPOT_V4_LIVE_REARM_SHADOW_V1"
EXECUTION_EFFECT = "NONE"

__all__ = ["DEV_VERSION", "ARCHITECTURE_VERSION", "EXECUTION_EFFECT"]
