# Spot V4 — Early Setup/Profile Forward V1.1.1 Latency + Fairness Patch

Status: **PATCH READY / RESEARCH-ONLY / NO TRADING AUTHORITY CHANGE**

Date: 2026-09-20

Base Git:

```text
7634113dec8213de81d9f7239a04b0f1403bbf5c
```

## Why this patch exists

The V1.1 observer is the existing forward-only path for causal 15M setup plus
5M execution refinement. It correctly rejects backdated next-open entries, but
its scheduler selected the newest unresolved detections first and then applied a
three-symbol budget.

The live pre-patch state exposed the failure mode directly:

```text
cutover_at          = 2026-09-20T04:20:34.880887Z
registration_count  = 0
active WATCH rows   = 4
scanned_this_cycle  = 3
summary observed_at = 2026-09-20T07:57:19.781159Z

AXLUSDT
first_detected_at   = 2026-09-20T05:32:38.533249Z
last_observed_at    = 2026-09-20T07:00:11.076084Z
```

HUMAUSDT, SIGNUSDT and HYPERUSDT were newer. Because V1.1 sorted by newest
detection and then truncated to three rows, AXLUSDT could remain unscanned
while newer rows continued to occupy the cycle budget.

That is incompatible with a 90-second stale-next-open guard: scheduler
starvation can turn an otherwise causal candidate into
`MISSED_ENTRY_OPEN_LATENCY`.

## Patch

The same observer and same artifact directory are retained.

```text
MODEL          = SPOT_V4_EARLY_SETUP_PROFILE_FORWARD_V1_1
SCHEMA_VERSION = 1.1.1
NEW_SHADOW     = NO
NEW_SERVICE    = NO
NEW_TIMER      = NO
```

### 1. Fair scheduler

Unresolved episodes are ordered by:

```text
UNSEEN FIRST
→ LEAST RECENTLY OBSERVED
→ FIRST DETECTION TIME
→ SYMBOL
```

The configured default budget remains three. When the active WATCH set is
small, the observer may auto-burst up to six symbols so that all active
episodes can be covered in one cadence cycle.

The burst is bounded. With six symbols the observer issues at most:

```text
1 shared BTC 5M kline request
+ 2 kline requests per symbol (5M + 15M)
= 13 kline requests/cycle
```

Current Binance Spot documentation assigns request weight 2 to
`GET /api/v3/klines`, so this bounded path represents at most 26 kline request
weight per cycle. This is an observability budget only; it does not place
orders.

### 2. Latency decomposition

For every causal break candidate, V1.1.1 now separates:

```text
detection_to_break_seconds
break_to_entry_open_seconds
entry_open_age_at_observation_seconds
break_to_observed_seconds
detection_to_observed_seconds
entry_open_at
```

For stale candidates, the first and last stale candidate snapshots are retained
in the cycle result. This allows the next forward study to distinguish:

```text
STRUCTURE FORMED LATE
vs
OBSERVER MATERIALIZED LATE
vs
NEXT-OPEN OPPORTUNITY ALREADY STALE
```

Legacy `entry_latency_seconds` remains present as a compatibility alias for
`entry_open_age_at_observation_seconds`.

## What this patch does not change

```text
READY_MUTATION             = NO
STRATEGY_MUTATION          = NO
PROFILE_AUTHORITY_MUTATION = NO
TARGET_AUTHORITY_MUTATION  = NO
TELEGRAM_MUTATION          = NO
BE_MUTATION                = NO
LIVE_ORDER_CHANGE          = NO
ENTRY_POLICY_CHANGE        = NO
INVALIDATION_POLICY_CHANGE = NO
HISTORICAL_BACKFILL        = NO
NEW_SHADOW                 = NO
```

The observer remains outcome-free at feature freeze.

## Validation before merge

Targeted tests:

```text
tests/test_spot_v4_early_setup_profile_forward_v1.py
tests/test_spot_v4_mtf_early_w3_telegram_cadence_v1.py

15 passed
```

Additional broad regression, canonical governance, documentation sync and
runtime parity are required before this patch is closed.

## Forward interpretation boundary

This patch does **not** prove the SKL repair generalizes. It only makes the
existing forward path capable of collecting the correct timing evidence
without newest-first starvation.

Promotion remains blocked until new post-patch registrations provide
independent forward evidence.
