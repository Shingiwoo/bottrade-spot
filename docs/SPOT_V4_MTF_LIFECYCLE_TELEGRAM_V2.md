# Spot V4 MTF Telegram Lifecycle V2

## Goal

Use the MTF Early-W3 observer as a user-visible lifecycle without creating any new Telegram topic:

`DETEKSI AWAL -> PEMANTAUAN -> canonical SIAP ENTRY`

The observer remains observability/research only. It does not create READY, change strategy/risk/room, or place orders.

## Existing-topic routing only

No Telegram topic creation is permitted.

- `DETECTION` -> existing `DETEKSI AWAL` route (`TELEGRAM_THREAD_HM_INITIAL_DETECTION` / existing initial-detection state fallback).
- `MONITORING` -> existing `HM_EARLY_WATCH` / `PEMANTAUAN AWAL` route.
- `ENTRY_CANDIDATE` -> existing `PEMANTAUAN AWAL` route with an explicit `Belum SIAP ENTRY` warning.
- `SIGNAL ENTRY` / `SIAP ENTRY` -> unchanged canonical READY pipeline only (`HM_SMC_CONFIRMED`). Research MTF V2 MUST NOT write into that topic.
- `INVALID` -> existing lifecycle route, never a new topic.

## Stage mapping

### DETECTION

- `EARLY_STRUCTURE_DETECTED`
- `LH_RECLAIM_PENDING`

Purpose: surface the structural transition as early as possible. No entry authority.

### MONITORING

- `W1_IMPULSE_CONFIRMED`
- `W2_30M_PULLBACK`
- `W2_30M_FIB_ZONE_PROVISIONAL`
- `W2_30M_FIB_ZONE`

Purpose: active setup observation using 15m primary / 30m secondary context, Fib, FVG/demand and volume evidence.

### ENTRY_CANDIDATE

- `ENTRY_REFINEMENT_15M`
- `W3_ENTRY_CANDIDATE`

Purpose: indicate that the research geometry has reached entry-refinement state. It stays in the existing PEMANTAUAN topic. Canonical READY remains required before the existing SIAP ENTRY topic can be used.

### INVALID

- raw classifier `INVALID`, or
- destructive same-setup stage regression after W1/W2.

V2 specifically prevents silent regression such as the observed XVG-style `W2_30M_FIB_ZONE_PROVISIONAL -> W1_IMPULSE_CONFIRMED`. For the same setup ID, W2-or-later falling back to W1-or-earlier is treated as `POST_W1_W2_STRUCTURE_REGRESSION` and terminal for the V2 lifecycle. Small W2-family reclassification remains non-terminal.

## Version isolation

V1 and V2 evidence are not silently mixed.

V2 state:

`<runtime>/research/mtf_lifecycle_telegram_v2.json`

V2 journal:

`<runtime>/research/mtf_lifecycle_telegram_v2.jsonl`

Every V2 record carries:

- `schema_version = 2.0.0`
- `lifecycle_version = MTF_LIFECYCLE_V2`

The existing V1 state/journal remain untouched for historical comparison.

## Bootstrap / cutover

V2 performs a bounded one-time baseline of the current undiscovered universe. Current setups are recorded without Telegram backfill. If a baseline setup later advances to a new lifecycle phase after cutover, that new phase may be notified. This avoids flooding existing topics while preserving forward progression evidence.

## Timing and causality

- 15m is primary.
- 30m is derived locally from already-fetched 15m bars; no second market-data request is needed for 30m context.
- Price and time in lifecycle messages come from the same closed 15m candle.
- The detached cadence remains outside canonical DETEKSI AWAL and READY critical paths.

## Safety invariants

- `TOPIC_CREATION = NO`
- `READY_MUTATION = NO`
- `STRATEGY_MUTATION = NO`
- `RISK_MUTATION = NO`
- `ROOM_MUTATION = NO`
- `LIVE_ORDER_CHANGE = NO`
- `SIAP_ENTRY_AUTHORITY = CANONICAL_READY_ONLY`

## MTF Lifecycle V2 state metadata persistence fix

V2 explicit model/schema metadata is now preserved by the shared atomic JSON writer; V1 defaults remain unchanged when metadata is absent. No Telegram routing, READY authority, risk, room, strategy, or live-order behavior changes.

## MTF Lifecycle V2 bootstrap no-backfill correction

Bootstrap-baseline setups no longer emit the same or lower lifecycle stage after bootstrap completes. They become Telegram-eligible only after a genuinely higher post-cutover stage appears. This fixes baseline leakage observed during root bootstrap validation. Routing remains on existing topics only; SIAP ENTRY remains canonical READY only. No strategy, READY, risk, room, or live-order mutation.

