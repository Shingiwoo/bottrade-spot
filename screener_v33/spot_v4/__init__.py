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
selecting candidates by future outcome. It remains research/shadow only.

Dev.4 adds point-in-time ex-ante feature enrichment and richer precision
attribution for the fixed earliest-candidate cohort. It does not add or relax a
production gate; same-cohort rule sweeps remain exploratory until forward
validation.
"""

DEV_VERSION = "4.0.0-dev.4"
ARCHITECTURE_VERSION = "SPOT_V4_GENERATION_SCOPED_REARM_V2"
EXECUTION_EFFECT = "NONE"

__all__ = ["DEV_VERSION", "ARCHITECTURE_VERSION", "EXECUTION_EFFECT"]