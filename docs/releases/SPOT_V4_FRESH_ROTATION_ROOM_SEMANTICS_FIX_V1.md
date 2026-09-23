# Spot V4 — Fresh Rotation Room Semantics Regression Fix V1

**Status:** IMPLEMENTATION CANDIDATE  
**Date:** 2026-09-23  
**Release:** `SPOT_V4_FRESH_ROTATION_ROOM_SEMANTICS_FIX_V1`

## Defect

Fresh Rotation V1.2 reintroduced a historical semantic error:

```text
room_to_30d_high < 4% -> Stage-1 hard reject
```

The canonical Spot V4 support/resistance contract had already separated these
concepts:

```text
room distance            = observational
room_distance_hard_gate  = false
S/R hard gate            = INSIDE_ACTIVE_RESISTANCE_ONLY
TP1 minimum              = max(4%, 2R)
```

Therefore the Fresh Rotation rule incorrectly reused the TP1 floor as a
discovery room threshold and could discard breakout/reclaim/continuation
candidates before the strategy pipeline evaluated them.

## Fix

Fresh Rotation now:

- never rejects solely because `room_to_30d_high_pct < 4`;
- treats distance to the prior 30D high as ranking/context only;
- uses continuous room scoring with no 4% threshold;
- emits explicit 30D-high context labels instead of `ROOM_GE_4PCT`;
- exposes `room_distance_hard_gate=false` and
  `room_tp1_semantic_link=false`;
- exposes Stage-1 and 1H-flow pass rates;
- identifies Stage 2 as a capacity-selection/enrichment pool, not a hard gate;
- emits `LOW_COVERAGE` when fewer than requested Top-N candidates survive;
- never relaxes thresholds merely to fill Top-N.

The monitor labels the funnel as:

```text
UNIVERSE
PREFILTER
D1/4H QUALIFIED
1H FLOW POOL
TOP ROTATION
```

and labels room as `Room (obs)`.

## Safety boundaries

```text
Canonical READY mutation   = NO
Paper mutation             = NO
Telegram mutation          = NO
BE mutation                = NO
Live-order change          = NO
Automatic threshold relax  = NO
```

This release changes Fresh Rotation discovery admission only by removing an
incorrect hard rejection. It does not promote Fresh Rotation to READY authority.

## Binance documentation check

Current official Binance Spot documentation was checked before implementation.
Exchange-side filters such as PRICE_FILTER, LOT_SIZE, MIN_NOTIONAL and NOTIONAL
remain BE/execution feasibility concerns. This release does not change order
placement or exchange filter handling.

## Required validation

Before production cutover:

```text
room <4% positive control survives Stage 1
ROOM_GE_4PCT absent
room hard gate absent
refresh scanner blob parity
Python compile
presentation JavaScript syntax
frozen/current scanner dry-run
Unified BS natural-cycle acceptance
BE enabled timers = 0
```

Production exact-SHA and deployment receipt are appended only after acceptance.
