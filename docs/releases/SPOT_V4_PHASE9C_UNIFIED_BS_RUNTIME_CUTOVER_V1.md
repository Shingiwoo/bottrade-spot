# SPOT V4 — Phase 9C Unified BS Runtime Cutover V1

**Status:** IMPLEMENTED / PRE-DEPLOY VALIDATION PENDING  
**Date:** 2026-09-23

## Scope

Phase 9C makes the Unified BS pipeline the single operational owner from
Discovery through Canonical READY, and completes the physical consolidation of
Fresh Rotation into the BOTTRADE Spot repository/runtime.

The target runtime is:

```text
PURE BS native discovery ─┐
                          ├→ Unified BS Discovery
Fresh Rotation Top-10 ────┘
                               ↓
                  SPOT_V4_UNIFIED_OPPORTUNITY_V1
                               ↓
                       Phase 2 → Phase 8
                               ↓
                    Canonical BS READY
                               ↓
                 Signal Dev PAPER consumer
```

BE remains disconnected.

## Unified BS scheduler

New systemd owner:

```text
spot-v4-unified-bs-v1.timer
→ spot-v4-unified-bs-v1.service
→ spot_v4_strategy_matrix_shadow_v1.py
```

The runner now orders the complete BS cycle:

1. Pure-BS discovery refresh;
2. Fresh Rotation refresh;
3. Unified Opportunity;
4. Market Context;
5. Invalidation;
6. Generation/Requalification;
7. Final Entry Policy;
8. Final Qualification;
9. Target/Exit Plan;
10. Canonical BS READY.

A discovery-source failure blocks Phase 1 for that cycle.

## Fresh Rotation physical consolidation

The scanner that previously lived in the Market Intelligence worktree is now
stored inside BOTTRADE Spot:

```text
scripts/spot_v4_bs_fresh_rotation_top10_v1.py
git blob = 4ca127deb4e17307d1e654dd301bbd9fbbd2b958
```

The imported source is byte-identical to the frozen runtime implementation used
before this cutover. Ranking/admission semantics are therefore unchanged.

The refresh owner verifies that blob fail-closed before running the scanner:

```text
SPOT_V4_BS_FRESH_ROTATION_REFRESH_V2
source_ownership = BOTTRADE_SPOT_INTERNAL
external_market_intelligence_runtime_dependency = false
```

After cutover the following standalone scheduler is retired:

```text
fresh-rotation-top10.timer
```

## Pure-BS discovery consolidation

Pure-BS native discovery is refreshed through:

```text
SPOT_V4_BS_PURE_DISCOVERY_REFRESH_V1
```

It preserves the existing native discovery implementation and creates the
point-in-time selection snapshot consumed by Unified Opportunity. Legacy
generation overlays are not imported; Phase 4 remains generation authority.

## Signal Dev / paper consumer state

Phase 9B already established:

```text
SPOT_V4_CANONICAL_SIGNAL_DEV_PAPER_V1
```

as the non-retroactive PAPER representation of post-activation Canonical READY.

Phase 9C exposes consumer connection state on the Canonical READY feed without
changing BS plan contents:

```text
paper_consumer_connected
telegram_consumer_connected
be_consumer_connected
consumer_cutover_at
```

BE remains disconnected and live-order behavior is unchanged.

## Runtime retirement

After controlled deployment and acceptance:

```text
fresh-rotation-top10.timer       → RETIRED
fresh-rotation-signal-dev.timer  → RETIRED
legacy Spot V4 timers            → REMAIN RETIRED
spot-v4-unified-bs-v1.timer      → ACTIVE
spot-v4-canonical-signal-dev-paper-v1.timer → ACTIVE
fresh-rotation-web.service       → presentation/UI only
```

The maintenance guard used during VPS upgrade must be removed only after exact
SHA deployment and immediately before the two approved new timers are enabled.

## Safety invariants

```text
READY_OWNER = SPOT_V4_CANONICAL_BS_PLAN_READY_V1
DUPLICATE_READY_OWNER = FORBIDDEN
RETROACTIVE_READY = FORBIDDEN

Fresh Rotation READY authority = NO
Fresh Rotation Paper authority = NO
Fresh Rotation Telegram authority = NO

BE consumer connected = NO
LIVE_ORDER_CHANGE = NO
STOP_WIDENING = FORBIDDEN
```

## Telegram presentation

Phase 9B presentation contract is unchanged:

- Indonesian language;
- existing Signal Dev layout;
- `BS#...` public ID style;
- `DD-MM-YY | HH:MM WIB`;
- copyable numeric values;
- one-message lifecycle edit when compatible;
- explicit Signal Dev topic/thread required;
- missing route blocks delivery;
- generic General fallback is forbidden;
- renderer contains no trading-decision logic.

## Exchange reference check

Official Binance documentation was rechecked before the runtime cutover.
Public market-data endpoints used by existing Spot clients remain available.
This change does not modify exchange order submission or live execution.

## Pre-deploy validation targets

```text
Internal Fresh Rotation scanner blob parity  = REQUIRED
Phase 9C targeted discovery tests            = REQUIRED
Phase 9C consumer-state tests                = REQUIRED
Existing Phase 1–9 relevant regression       = REQUIRED
Runtime Git parity                           = REQUIRED
Natural Unified BS cycle                     = REQUIRED
Natural Signal Dev paper cycle               = REQUIRED
Standalone Fresh Rotation scanner retired    = REQUIRED
Legacy Fresh Rotation Signal Dev retired     = REQUIRED
Telegram General leakage                     = 0
BE mutation                                  = 0
Live order change                            = 0
```

## Documentation rule

The post-deploy closeout must append the exact deployed SHA, test totals,
runtime parity hashes, scheduler state, first natural cycle evidence, consumer
connection state, Telegram route result, and deployment receipt path before
Phase 9C is considered complete.
