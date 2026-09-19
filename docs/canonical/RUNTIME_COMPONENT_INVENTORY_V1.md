# Runtime Component Inventory V1

Status: **CURRENT AFTER P0**
Updated: **2026-09-19**
Change: `P0_RUNTIME_COMPONENT_CONSOLIDATION_V1`

Purpose: operational inventory only. Canonical trading authority remains defined by `SECTOR_REGISTRY.md`.

## Current enabled Spot timers — 12

```text
spot-v4-research-feed-v2.timer
spot-v4-research-settlement-feed-v1.timer
spot-v4-terminal-impulse-forward-shadow-v1.timer
spot-v4-forward-latency-fastpath-v1_1.timer
spot-v4-early-entry-shadow-v1.timer
spot-v4-strategy-matrix-shadow-v1.timer
spot-v4-rise-profile-shadow-v3.timer
spot-v4-entry-planner-v11-forward.timer
spot-v4-major-mover-telegram-v1.timer
spot-v4-macro-context-shadow-v1.timer
spot-v4-storage-housekeeping.timer
spot-v4-multi-strategy-paper-v1.timer
```

Every enabled timer has a documented current function or consumer. No enabled orphan timer remains.

## Retired by P0 — preserved, not deleted

```text
spot-v4-rise-profile-shadow-v1.timer
spot-v4-rise-profile-shadow-v2.timer
spot-v4-rise-profile-noise-overlay-v31.timer
spot-v4-causal-geometry-freezer-adapter-v1.timer
spot-v4-entry-planner-persistent-episode-shadow-v1.timer
spot-v4-entry-structure-confirmation-rearm-shadow-v1.timer
spot-v4-candidate-quality-mi-forward-shadow-v1.timer
spot-v4-candidate-quality-mi-forward-shadow-v1-1.timer
spot-v4-never-ready-forward-outcome-tracker-v1.timer
```

All nine are `disabled + inactive`. Historical evidence/state/unit definitions are retained.

The historical static `spot-v4-terminal-impulse-historical-replay-12m-v1.service` has no active timer and remains non-running; it is not restarted.

## Safety

```text
CANONICAL_OWNER_CHANGED=NO
STRATEGY_LOGIC_CHANGED=NO
PROFILE_LOGIC_CHANGED=NO
ENTRY_LOGIC_CHANGED=NO
READY_LOGIC_CHANGED=NO
TELEGRAM_LOGIC_CHANGED=NO
P2_FROZEN_COHORT_MUTATED=NO
LIVE_TRADING=FALSE
BLOCK_LIVE_ORDER=TRUE
```

Detailed dependency graph, classifications, hashes, batch evidence and runtime receipt are recorded in `docs/releases/P0_RUNTIME_COMPONENT_CONSOLIDATION_V1.md`.
