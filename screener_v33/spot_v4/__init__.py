from __future__ import annotations

"""SPOT V4 versioned paper architecture.

V4 was developed from the v3.3.35 false-negative evidence, especially the
ARMED -> READY bottleneck.  Generation-scoped rearm, fresh room recomputation,
immutable blocker snapshots, stable lineage/generation/plan identity, adaptive
targets and forward pre-entry freeze were validated before this RC cohort.

4.0.0-rc1-paper changes the operational ownership model.  v3.3.35 is retained
as historical baseline/rollback evidence, but no longer supplies mutable state,
READY decisions, blockers or the forward high-mover tracker to the active V4
paper cohort. V4 runs a fresh, version-owned discovery state. READY authority
is selected by the shared Phase-8D authority contract: the generation-rearm
paper owner remains authoritative before cutover, while Unified BS owns new
post-cutover canonical READY after activation.

The inherited discovery implementation is intentionally retained where evidence
did not show it to be the dominant defect; its state and journal are nevertheless
new V4-owned state.  Legacy/core READY rows emitted by that inherited discovery
cycle are diagnostic only and are not consumed by V4 READY qualification.

Live Binance order execution remains blocked.  Risk caps, room >=4%, SMC,
anti-chase and current-generation safety revalidation are not relaxed by this
paper-owner cutover.
"""

DEV_VERSION = "4.0.0-rc1-paper"
ARCHITECTURE_VERSION = "SPOT_V4_RC1_VERSIONED_PAPER_OWNER_V1"
EXECUTION_EFFECT = "PAPER_ONLY"
LIVE_ORDER_EFFECT = "NONE"

__all__ = [
    "DEV_VERSION",
    "ARCHITECTURE_VERSION",
    "EXECUTION_EFFECT",
    "LIVE_ORDER_EFFECT",
]
