# Runtime Component Inventory V1

Snapshot source: read-only SentinelX inspection of `vmi3305168`
Snapshot UTC: **2026-09-19T03:28:36Z**
Git baseline observed for governance: `main@a66d8864778e7d862bcf86a77b6b28904a6497e9`

Purpose: inventory only. **No timer/service is retired by G0.**

## Safety baseline observed

```text
PAPER_TRADING=true
LIVE_TRADING=false
BLOCK_LIVE_ORDER=true
```

Runtime source contains explicit paper/live guards and verifier coverage. G0 must not weaken them.

## Classification

### KEEP — canonical/runtime support

- V4 native discovery / current paper owner.
- V4 tracker, admission, generation/rearm and scheduler path.
- current canonical READY / paper lifecycle.
- required storage housekeeping.
- canonical READY feed used at the BS→BE boundary.
- market-context data required by the active paper path.

### REVIEW_P0 — research/challenger/legacy sidecars

Observed scheduled components include:

- `spot-v4-strategy-matrix-shadow-v1`
- `spot-v4-rise-profile-shadow-v1`
- `spot-v4-rise-profile-shadow-v2`
- `spot-v4-rise-profile-shadow-v3`
- `spot-v4-rise-profile-noise-overlay-v31`
- `spot-v4-early-entry-shadow-v1`
- `spot-v4-entry-planner-persistent-episode-shadow-v1`
- `spot-v4-entry-planner-v11-forward`
- `spot-v4-entry-structure-confirmation-rearm-shadow-v1`
- `spot-v4-forward-latency-fastpath-v1_1`
- `spot-v4-candidate-quality-mi-forward-shadow-v1`
- `spot-v4-candidate-quality-mi-forward-shadow-v1-1`
- `spot-v4-terminal-impulse-forward-shadow-v1`
- `spot-v4-never-ready-forward-outcome-tracker-v1`
- `spot-v4-causal-geometry-freezer-adapter-v1`
- `spot-v4-major-mover-telegram-v1`
- `spot-v4-macro-context-shadow-v1`
- durable research feed / settlement feed publishers.

These components have **no canonical authority merely because they are scheduled**. P0 must classify each as KEEP_RESEARCH, MERGE, RETIRE, or BLOCKED_BY_FROZEN_COHORT before any lifecycle mutation.

### EXTERNAL_BE — not BS authority

Observed `bottrade-execute-*` services/timers belong to the executor project. G0 records the boundary only; it does not mutate BE.

## Runtime-health note

The read-only snapshot also showed some failed/activating Spot/BE services. This inventory does not diagnose or repair them because G0 is governance-only. Any operational repair must be handled under its own owner/change manifest.

## Frozen-evidence protection

The P2 forward cohort currently remains governed by its preregistration contract. G0 must not reset, rewrite, backfill, or alter its profile/blocker/replay semantics.
