# SPOT V4 — Phase 9B Canonical Signal Dev Paper Cutover V1

**Status:** IMPLEMENTED / PRE-DEPLOY VALIDATION PASS  
**Date:** 2026-09-23

## Objective

Replace Fresh-Rotation-specific Signal Dev decision logic with a paper consumer
of the immutable Unified BS Canonical READY feed.

```text
Unified BS Phase 1–8
        ↓
CANONICAL READY
        ↓
SPOT_V4_CANONICAL_SIGNAL_DEV_PAPER_V1
        ↓
Signal Dev PAPER lifecycle
        ↓
existing Telegram presentation surface
```

Signal Dev does not recalculate discovery, strategy, entry, invalidation,
qualification, targets, or exit policy. Those values come from the immutable
Canonical BS Plan.

## Non-retroactive activation

The first consumer run freezes an activation watermark and all Canonical READY
signals already present at that time.

Existing READY rows are baseline only:

```text
pre-activation READY → NOT admitted retroactively
post-activation READY → eligible for Signal Dev PAPER admission
```

This prevents a Phase-9 cutover from flooding Telegram with historical READY
plans.

## Admission contract

A Signal Dev paper episode requires:

- READY owner = `SPOT_V4_CANONICAL_BS_PLAN_READY_V1`;
- `canonical_ready=true`;
- `immutable=true`;
- canonical signal ID;
- canonical plan hash recomputation parity;
- valid entry reference;
- structural invalidation below LONG entry;
- strictly ascending target ladder;
- supported canonical exit policy.

Current Phase-7 canonical cohort uses:

```text
FULL_TP1_V1
allocation = 100% TP1
runner = false
trailing = false
```

Unsupported future runner/trailing semantics fail closed until their paper
lifecycle implementation is explicitly promoted.

## Paper fill/lifecycle

The existing proven 1-minute paper lifecycle primitive is reused:

- first forward 1m open at/after decision = paper fill;
- MFE/MAE tracked after fill;
- target first-hit timestamps tracked;
- structural invalidation tracked;
- same-bar TP + SL ambiguity resolves conservatively as INVALID first;
- immutable targets and plan hash cannot mutate.

This is PAPER only and has no exchange order effect.

## Telegram presentation

The existing Indonesian Telegram Presentation V2 surface is retained.

Required presentation properties remain:

- Bahasa Indonesia;
- `BS#...` public ID;
- `DD-MM-YY | HH:MM WIB`;
- Entry / Invalid / TP values rendered with Telegram `<code>` markup so they
  remain easy to copy;
- one Signal Dev message per episode, edited through lifecycle.

Only source semantics change:

```text
OLD: Fresh Rotation-specific DEV qualification
NEW: Unified BS Canonical READY plan
```

## Telegram route firewall

Signal Dev delivery is fail closed.

```text
explicit Signal Dev chat_id  = REQUIRED
explicit Signal Dev thread_id = REQUIRED
missing explicit route        = BLOCK
generic Telegram chat fallback = FORBIDDEN
General topic fallback         = FORBIDDEN
```

The current explicit Signal Dev topic route may be migrated once from the
legacy route file. It is then frozen in the new consumer state.

## Public ID continuity

The new consumer seeds its numeric `BS#` sequence from the isolated legacy
Signal Dev public-ID registry so user-facing IDs do not collide or move
backwards. Canonical internal IDs remain `BSP-...`.

## Sector authority

```text
BS decision owner    = SPOT_V4_CANONICAL_BS_PLAN_READY_V1
Signal Dev role      = PAPER consumer
Telegram role        = presentation
BE role              = disconnected / unchanged
LIVE order           = NO
```

Lane/Strategy/Profile remain explicit N/A in presentation when those canonical
sectors are UNPROMOTED. Research annotations are not substituted.

## Validation

```text
Python compile                         PASS
Targeted semantic tests                6/6 PASS
Activation baseline                    11 READY frozen
Retroactive admission                  0
Second activation-only cycle           0 admissions
Plan-hash mutation                     FAIL CLOSED
Canonical geometry preservation        PASS
Same-bar TP+SL conservative invalid     PASS
Existing Telegram value/code surface   PASS
WIB timestamp surface                  PASS
Generic Telegram route fallback        FORBIDDEN
BE mutation                            NO
LIVE order change                      NO
```

## Deployment boundary

Deploy while BS remains maintenance-frozen.

Do not enable the new consumer timer until the final Phase-9 cutover also:

1. retires legacy Fresh Rotation Signal Dev producer;
2. retires standalone Fresh Rotation Top-10 scheduling;
3. restores the selected Unified BS scheduler;
4. verifies one READY owner and no retroactive READY;
5. keeps BE disconnected;
6. verifies explicit Signal Dev Telegram topic routing.

## Remaining Phase 9 work

- Phase 9C: controlled service/Telegram cutover;
- Phase 9D: UI feed cutover and legacy DEV archive;
- Phase 9E: natural-cycle acceptance, recovery validation, Git closeout.
