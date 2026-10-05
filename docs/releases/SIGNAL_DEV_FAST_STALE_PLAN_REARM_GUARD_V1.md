# Signal Dev FAST Stale-Plan Rearm Guard V1

**Date:** 2026-10-05  
**Status:** IMPLEMENTED / PRE-DEPLOY VALIDATION  
**Scope:** Canonical READY -> Signal Dev PAPER FAST admission only

## Incident

Signal Dev could admit a historical immutable FAST Canonical READY plan when a later, fresh Sonar decision and a newly active FAST-strength episode appeared for the same symbol. The previous binding string contained READY generation + current FAST-strength episode + current Sonar decision, but it did not prove that the current strength episode already existed when the READY plan was frozen.

Observed production-shaped example:

- ACEUSDT READY: 2026-09-28T04:03:56Z
- Signal Dev admitted: 2026-10-05T04:50:48Z
- READY age at admission: ~168.8h
- current FAST-strength episode and Sonar decision were fresh at admission
- old immutable entry/SL/TP geometry was reused

This violates the current-entry contract in SOP-ANALISIS-CRYPTO-v2.1: historical READY is evidence, not automatic current entry authority; a stale plan must be refreshed from current evidence rather than moved/reused.

## Root cause

`evaluate_fast_admission()` verified:

1. fresh Sonar evaluation;
2. current FAST-strength episode ID;
3. matching Sonar/FAST-strength episode ID;
4. current flow and RS;
5. current execution geometry.

It did **not** verify the causal ordering:

```text
FAST-strength episode_started_at <= canonical READY ready_at
```

Therefore a newer market episode could re-arm an older immutable READY generation by symbol.

## Guard V1

For FAST rows in enforced PAPER admission:

```text
current FAST-strength episode exists
        ↓
episode_started_at available
        ↓
episode_started_at <= READY ready_at
        ↓
existing Sonar / flow / RS / stage / geometry gates
        ↓
admission may continue
```

If:

```text
episode_started_at > READY ready_at
```

then admission fails closed with:

```text
FAST_READY_PRECEDES_CURRENT_STRENGTH_EPISODE_REQUIRE_FRESH_PLAN
```

If episode-start provenance is missing, it fails closed with:

```text
FAST_STRENGTH_EPISODE_STARTED_AT_MISSING
```

## Why this is not a global timeout

No fixed 1h/24h/72h plan expiry is introduced. A READY plan is rejected when it belongs to an earlier causal episode, not merely because its wall-clock age is large. This preserves persistent-setup semantics while preventing a new episode from resurrecting stale geometry.

## Non-regression boundaries

Unchanged:

- Canonical READY producer and immutable plan contents
- MEDIUM/SWING admission
- entry/SL/TP values
- execution-geometry thresholds
- Signal Dev Telegram presentation
- PAPER lifecycle settlement
- BE
- LIVE orders

## Regression

Added deterministic cases:

1. READY frozen 7 days earlier + new FAST-strength episode + fresh actionable Sonar -> **SUPPRESSED**.
2. Current FAST-strength episode without `episode_started_at` -> **FAIL CLOSED**.
3. Same causal episode (episode started before READY) remains eligible subject to all existing gates.

Deployment evidence and exact merge SHA are appended after production cutover.
