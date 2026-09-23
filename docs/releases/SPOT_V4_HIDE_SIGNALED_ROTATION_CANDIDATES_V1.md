# Spot V4 — Hide Signaled Opportunities From Rotation Candidates V1

**Status:** IMPLEMENTATION CANDIDATE  
**Date:** 2026-09-23

## Objective

Rotation Candidates is a pre-signal presentation surface.

An exact opportunity must no longer be shown in Rotation Candidates once it:

1. is currently `CANONICAL_READY`; or
2. has already produced a Signal Dev record, even if its current P8 observer
   later returns to a WAIT state.

This prevents the same trading opportunity from appearing simultaneously as a
candidate and as an issued signal.

## Identity rule

Exclusion is scoped to:

```text
opportunity_id
```

It is not a permanent symbol blacklist.

Therefore:

```text
same symbol + same opportunity_id + already signaled -> hidden
same symbol + genuinely new opportunity_id            -> may appear
```

## Production snapshot replay

Before the change, current Top-10 presentation contained:

```text
10 rotation rows
3 current CANONICAL_READY rows
5 rows whose exact opportunity_id already had Signal Dev history
```

The two additional already-signaled opportunities whose current P8 state had
returned to WAIT were:

```text
OGUSDT   BS#900000128   INVALID
ZKCUSDT  BS#900000155   INVALID
```

Staged adapter result:

```text
ROTATION_AFTER              = 5
READY_IN_ROTATION           = 0
READY_OR_SIGNALED_EXCLUDED  = 5
```

Remaining candidates:

```text
TLMUSDT
REUSDT
AIUSDT
NMRUSDT
RIFUSDT
```

## Safety

This is presentation-only.

```text
DISCOVERY_MUTATION               = NO
OPPORTUNITY_MUTATION             = NO
READY_MUTATION                   = NO
SIGNAL_DEV_MUTATION              = NO
PAPER_LIFECYCLE_MUTATION         = NO
TARGET_MUTATION                  = NO
BE_MUTATION                      = NO
LIVE_ORDER_CHANGE                = NO
SYMBOL_BLACKLIST                 = NO
EXCLUSION_SCOPE                  = EXACT_OPPORTUNITY_ID
```
