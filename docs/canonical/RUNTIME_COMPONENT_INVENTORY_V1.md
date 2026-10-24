# Runtime Component Inventory V1

Status: **CURRENT AFTER P0**
Updated: **2026-09-19**
Change: `P0_RUNTIME_COMPONENT_CONSOLIDATION_V1`

Purpose: operational inventory only. Canonical trading authority remains defined by `SECTOR_REGISTRY.md`.

> **CURRENT DELTA — 24 Oktober 2026.** Bagian P0 di bawah dipertahankan sebagai baseline historis dan **bukan daftar lengkap current units**. Current repair/operational lookup wajib memakai exact systemd runtime + [BOTTRADE_SPOT_MODULE_ACCESS_RUNBOOK_20261024.md](../operations/BOTTRADE_SPOT_MODULE_ACCESS_RUNBOOK_20261024.md). Runtime snapshot audit terbaru:
>
> - Unified BS: `spot-v4-unified-bs-v1.timer` active; service runs as `spotv4bs` UID979 from immutable release `a5ce67a...`, writable root `/var/lib/bottrade-spot-s8/bs`.
> - Canonical PAPER: 1-minute timer active; service user `spotv4paper` UID978, state `/var/lib/bottrade-spot-s8/paper` mode 0700; current network private/AF_UNIX.
> - Web: `fresh-rotation-web.service/socket` active; current process root, active presentation release `web-canonical-snapshot-stability-a34f32a0-20261024`. Existing M37 read boundary is atomic against producer-generation changes: stable fingerprint required to commit a new cache; bounded `UPDATING / LAST_COMPLETED_CANONICAL` reuse is allowed only <=600s by canonical source age, otherwise fail-closed. Manual write paths remain limited to Custom Signal and Focused Position namespaces.
> - M37 Primary-4: `M37_PRIMARY4_TRADEABILITY_V1`, no weak padding; READY > exact-M19 NEAR_ENTRY > reclaim-only REENTRY.
> - External Intelligence: existing BS sidecar production-verified fresh after scoped `t.me` egress repair; all non-approved IP egress remains denied.
> - `spot-v4-dev-micro-uid980.service` and `spot-v4-etf-institutional-flow-v1.service` were FAILED at the latest audit and must be treated as source-specific runtime issues.
> - Atomic-Web production verification also observed Unified BS remaining `activating` beyond the nominal 5-minute timer interval. This is a separate M36 producer-performance observation, not part of the M37 read-model repair and not evidence to weaken snapshot freshness/fail-closed rules.
>
> Do not infer current enabled/healthy status from the historical 12-timer list below.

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
