# Spot V4 Market Mover Forward Evidence V1

Status: **PASS_PRODUCTION_ACTIVATION / FORWARD COLLECTION ACTIVE**
Date: 2026-09-24

## Purpose

Turn Market Mover V2 from display-only telemetry into a prospective research
evidence loop without granting it trading authority.

The observer answers:

```text
Do causal mover states that existed before a Canonical BS decision correlate
with better or worse later Canonical BS outcomes?
```

It does not answer that question by changing the live decision path.

## Pipeline

```text
MARKET MOVER V2
  1H / 4H / 24H
        ↓
UNIFIED OPPORTUNITY
Fresh Rotation provenance
        ↓
FORWARD EVIDENCE FREEZER
classification before outcome
        ↓
future CANONICAL READY
exact opportunity_id + generation_id
        ↓
Signal Dev
exact signal_id + opportunity_id + generation_id
        ↓
TP1_FIRST / SL_FIRST / WAIT
MFE / MAE / highest TP / time-to-TP1
        ↓
CATEGORY VS BASELINE REPORT
```

No new timer or service is added. The observer is invoked by the existing
Unified BS cycle after the canonical pipeline has completed.

## Activation boundary

The first production cycle creates an activation watermark.

All Canonical READY signal IDs already present at activation become baseline
exclusions.

```text
historical_backfill = false
no_backfill_forward = true
```

Only causal Market Mover observations at-or-after activation may enter the
forward evidence cohort.

## Causal freezer

The observer reads only the Fresh Rotation source provenance already stored in
`SPOT_V4_UNIFIED_OPPORTUNITY_V1`.

Eligible source evidence requires:

```text
source = FRESH_ROTATION
market_mover_model = SPOT_V4_MARKET_MOVER_ROTATION_V2
market_mover_observational_only = true
```

Classification is frozen immediately from that payload, before any Signal Dev
or outcome source is read.

Each frozen observation records:

```text
observation_id
opportunity_id
symbol
observed_at
category_tags
1H/4H/24H changes
1H/4H/24H gainer ranks
1H/4H/24H loser ranks
prior ranks
rank deltas
per-window states
window_alignment
```

## Pre-registered categories

Categories are non-exclusive.

### EARLY_RANK_ACCELERATION

```text
gainer_rank_1h <= 20
AND gainer_state_1h in {NEW_GAINER, GAINER_ACCELERATING}
AND change_1h_pct > 0
```

### MATURE_GAINER

```text
gainer_rank_24h <= 20
AND gainer_state_24h = GAINER_STABLE
```

This definition deliberately uses rank persistence rather than an arbitrary
large 24H percentage threshold, so it does not simply reproduce the Fresh
Rotation anti-chase boundary.

### LOSER_RECOVERY

```text
change_24h_pct < 0
AND change_1h_pct > 0
AND loser_rank_24h <= 50
AND loser_rank_delta_24h < 0
```

A negative loser-rank delta means the symbol is moving away from the strongest
loser ranks under the existing OLD_RANK_MINUS_NEW_RANK convention.

### Window alignment

Direct mapping from the frozen V2 value:

```text
UP_1H_4H_24H    -> WINDOW_ALIGNED_UP
DOWN_1H_4H_24H  -> WINDOW_ALIGNED_DOWN
MIXED_1H_4H_24H -> WINDOW_MIXED
other explicit  -> WINDOW_PARTIAL
```

Rows with none of the primary tags receive `NO_PRIMARY_MOVER_TAG`.

## Exact READY binding

A future Canonical READY row may be registered only when:

```text
ready_at > activation_at
signal_id not in activation baseline
same exact opportunity_id
mover_observed_at <= ready_at
```

If multiple causal mover observations exist for the same opportunity, the
latest observation at-or-before `ready_at` is frozen to the READY generation.

A same-symbol observation from a different opportunity episode is forbidden.

```text
symbol_only_join = false
```

## Exact outcome join

The later Signal Dev file must match all:

```text
signal_id
opportunity_id
generation_id
```

An identity mismatch is recorded as an integrity error and is not treated as an
outcome.

Outcome semantics:

```text
highest_tp_hit >= 1
-> TP1_FIRST

invalid_at present AND highest_tp_hit = 0
-> SL_FIRST

otherwise
-> WAIT
```

Additional observational outcome fields:

```text
highest_tp_hit
mfe_pct
mae_pct
fill_at
tp1_at
invalid_at
time_to_tp1_min
```

## Forward comparison

Every category is compared with the complete causal registered cohort:

```text
ALL_CAUSAL_MOVER_READY
```

Metrics include:

```text
registered_ready
paper_signal_joined
decisive
tp1_first
sl_first
tp1_first_rate_pct
sl_first_rate_pct
tp1_first_uplift_vs_all_pp
sl_first_delta_vs_all_pp
median_mfe_pct
median_mae_pct
median_time_to_tp1_min
```

The first review threshold is:

```text
minimum_decisive_sample = 30 per category
```

`review_eligible=true` means only that there is enough sample for the first
review. It does not promote the category.

## Authority

```text
decision_authority       = NONE
execution_effect         = NONE
changes_admission        = false
changes_score            = false
ranking_hint_applied     = false
automatic_promotion      = false
ready_mutation           = false
paper_mutation           = false
telegram_mutation        = false
be_mutation              = false
live_order_change        = false
new_timer                = false
new_service              = false
```

## Market Mover provenance extension

Unified Opportunity already preserved V2 ranks/rank deltas. This release also
preserves the window-specific mover state and prior-rank fields needed by the
freezer:

```text
gainer_state_1h / 4h / 24h
loser_state_1h / 4h / 24h
prior_gainer_rank_1h / 4h / 24h
prior_loser_rank_1h / 4h / 24h
```

These remain observational payload fields and do not enter admission or score.

## Validation

```text
Python compile               = PASS
Mover Forward Evidence       = 5/5 PASS
Existing Market Mover        = 8/8 PASS
Unified Opportunity          = 13/13 PASS
TOTAL targeted               = 26/26 PASS
```

Official Binance Spot market-data documentation was rechecked before this
change. This release adds no new Binance market-data requests; it consumes the
already-deployed Market Mover V2 telemetry.

## Deployment requirements

Production activation must prove:

```text
exact Git SHA
runtime blob parity
no new timer/service
first activation baseline created
no historical READY registered
causal observations begin forward-only
natural Unified BS invocation PASS
all mutation flags remain false
deployment receipt written
Git closeout updated
```


## Production activation closeout

Exact implementation/deployment:

```text
IMPLEMENTATION_PR = 304
DEPLOY_SHA        = e4822f0204eb974d051aecf2e0cb25e15bb5316e
FINAL_STATUS      = PASS_PRODUCTION_ACTIVATION_FORWARD_COLLECTION_ACTIVE
```

Runtime acceptance:

```text
RUNTIME_PARITY    = 3/3 PASS
RUNTIME_COMPILE   = 3/3 PASS
TARGETED_TESTS    = 26/26 PASS
NEW_TIMER         = NO
NEW_SERVICE       = NO
SERVICE_RESTART   = NO
ROOT_REQUIRED     = NO
```

Natural activation through the existing Unified BS timer:

```text
activation_at                    = 2026-09-24T17:35:46.539779Z
baseline READY signal IDs        = 232
no_backfill_forward              = true
classification_before_outcome    = true
activation registered READY      = 0
activation observations          = 0
```

The zero-observation activation cycle is intentional. The Market Mover snapshot
for that same cycle existed before the activation watermark and therefore was
not retroactively admitted.

The next natural Unified BS cycle completed successfully and started forward
collection:

```text
observed_at                      = 2026-09-24T17:44:29.804326Z
new forward observations         = 10
total forward observations       = 10
missing opportunity_id           = 0
outcome-selected observations    = 0
symbol-only joins                = 0
mutation rows                    = 0

EARLY_RANK_ACCELERATION          = 1 observation
WINDOW_MIXED                     = 10 observations
```

Unified Opportunity provenance in the same natural cycle:

```text
evaluated_at                     = 2026-09-24T17:43:50.099085+00:00
Fresh Rotation rows              = 10
Market Mover V2 rows             = 10
1H mover-state rows              = 10
prior-rank rows                  = 10
```

No new post-activation Canonical READY had appeared at closeout:

```text
registered_ready_count           = 0
paper_signal_joined_count        = 0
decisive_count                   = 0
sample_status                    = WAIT_NEW_POST_ACTIVATION_CANONICAL_READY
minimum_decisive_per_category    = 30
promotion_decision               = NOT_PERFORMED
```

This is the required forward-only behavior; the system must wait for future
READY/outcome events rather than pull historical READY signals into the cohort.

Production state:

```text
/home/coin_screener_v4_0_0_rc1_1/research/
spot_v4_market_mover_forward_evidence_v1/
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/
SPOT_V4_MARKET_MOVER_FORWARD_EVIDENCE_V1.deploy.receipt.txt
```

Final authority remains:

```text
decision_authority       = NONE
changes_admission        = false
changes_score            = false
ranking_hint_applied     = false
automatic_promotion      = false
ready_mutation           = false
paper_mutation           = false
telegram_mutation        = false
be_mutation              = false
live_order_change        = false
```
