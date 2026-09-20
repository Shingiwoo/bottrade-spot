# Spot V4 — Early Setup/Profile Forward V1.1.1 Latency + Fairness Patch

Status: **DEPLOYED / RUNTIME PARITY PASS / NATURAL FORWARD CYCLE PASS / RESEARCH-ONLY**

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

## Deployment closeout

PR #165 was merged as:

```text
DEPLOY_SHA=af144679acfdc5a35401bbfb74f6db1601a406df
DEPLOYED_AT_UTC=2026-09-20T08:08:12Z
SOURCE_HASH=692b3c59b6a4e3ee78d027596c4cb07ef4e3a1843a97ab91a5c01c6d9fef0d06
RUNTIME_HASH=692b3c59b6a4e3ee78d027596c4cb07ef4e3a1843a97ab91a5c01c6d9fef0d06
RUNTIME_HASH_PARITY=PASS
CADENCE_SOURCE_UNCHANGED=YES
COMPILE=PASS
SERVICE_RESTART=NO
NEW_SERVICE=NO
NEW_TIMER=NO
NEW_SHADOW=NO
```

Runtime receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/
  spot_v4_early_setup_profile_forward_v1_1_1_latency_fairness/
  deploy.receipt.txt

RECEIPT_SHA256=444119e26fd96466703795321fe39dd7e807b3ac748cf242ea924a87abba0f53
```

A direct post-deploy runtime-import smoke at 08:09:18 UTC confirmed schema
1.1.1 and scanned all four then-active WATCH episodes. It was intentionally
recorded as a smoke, not substituted for natural cadence evidence.

The pre-deploy cadence process had imported schema 1.1.0 before the file copy
and continued its bounded five-loop lifetime. It was allowed to exit naturally;
no service restart was used.

A fresh RC1.1 wrapper launch began at 08:15:01 UTC and its detached MTF cadence
child began at 08:15:14 UTC, both after deployment. The first natural cycle
under the new runtime produced:

```text
observed_at=2026-09-20T08:15:15.704422Z
schema_version=1.1.1
status=PASS_FORWARD_FEATURE_FREEZE
active_watch_count=5
configured_budget=3
effective_budget=5
scanned_this_cycle=5
same_cycle_freshness_coverage=true
max_kline_requests_this_cycle=11
max_kline_request_weight_this_cycle=22
registration_count=0
new_registration_count=0
error_count=0
```

The starvation witness also advanced:

```text
AXLUSDT pre-patch last_observed_at=2026-09-20T07:00:11.076084Z
AXLUSDT post-patch last_observed_at=2026-09-20T08:15:15.704422Z
AXLUSDT state=WATCH
AXLUSDT reason=NO_CAUSAL_HH_HL_BREAK_CANDIDATE
```

This closes the scheduler defect. It does not promote any entry rule. No
candidate was frozen in this first natural post-deploy cycle, so the next
research state remains forward evidence accumulation.

### Final verdict

```text
FINAL_STATUS=DEPLOYED_FORWARD_VALIDATION_ACTIVE
RUNTIME_HASH_PARITY=PASS
MERGED_HEAD_REGRESSION=24_PASS
DOCUMENTATION_SYNC=PASS
CANONICAL_GOVERNANCE=PASS
NATURAL_POST_DEPLOY_CYCLE=PASS
FAIRNESS_STARVATION_REPAIR=PASS
AXL_REOBSERVED=PASS
LATENCY_OBSERVABILITY_ACTIVE=PASS
FORWARD_ONLY=PASS
HISTORICAL_BACKFILL=NO
READY_MUTATION=NO
STRATEGY_MUTATION=NO
PROFILE_AUTHORITY_MUTATION=NO
TARGET_AUTHORITY_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
SERVICE_RESTART=NO
NEW_SHADOW=NO
PRODUCTION_PROMOTION=NO
NEXT_STATE=ACCUMULATE_NEW_POST_PATCH_FORWARD_REGISTRATIONS
```
