# Spot V4 — PR-F FAST_PULLBACK P4 Holdout Resolution

Status: **COMPLETE / RUNTIME ACCEPTANCE PASS / HOLDOUT COLLECTING**
Date: **2026-10-03**

## Objective

Resolve the P4 FAST_PULLBACK independent holdout that was frozen on
2026-10-02 but had no recurring collection path.

The backlog allowed only two outcomes:

```text
A. integrate bounded evaluator into existing Unified BS cadence
   without new scheduler / duplicate market fetch / new authority

or

B. retire P4 if research value is insufficient
```

PR-F selects **A**.

## Why P4 is retained

Frozen development evidence remains weak but not sufficient to reject the H2
entry/setup hypothesis:

```text
H0 current FAST_PULLBACK
  16 decisive
  2 TP1 / 14 STOP
  12.50%

H1 structural risk <=2%
  8 decisive
  2 TP1 / 6 STOP
  25.00%

H2 risk<=2% + 15M pullback + preserved 1H leadership
  4 decisive
  2 TP1 / 2 STOP
  50.00%
```

H2 has only four decisive development observations. It must not be promoted,
but retiring it without an independent holdout would also leave the hypothesis
unresolved.

The original independent watermark remains immutable:

```text
2026-10-02T06:57:51.549203Z
```

Thresholds remain frozen:

```text
minimum independent decisive per hypothesis = 30
minimum TP1_FIRST rate                       = 65%
automatic promotion                         = false
```

## Problem found

The P4 v1.0 runner consumed:

```text
R5 cohort_dataset.jsonl
+
Canonical READY
```

but P4 itself had no scheduler.

PR-E subsequently rejected the R1→R5 promotion hypothesis and marked R5 for
retirement. Therefore leaving P4 attached to R5 would guarantee that its
independent holdout cannot become a durable current-system research cohort.

## Replacement source

P4 schema advances:

```text
1.0.0 -> 1.1.0
```

The collector now consumes:

```text
SPOT_V4_STRATEGY_FORWARD_VALIDATION_V1
        +
immutable Canonical READY
        ↓
exact FAST_PULLBACK identity
        ↓
frozen P4 H0 / H1 / H2 membership
        ↓
independent holdout summary
```

The Strategy Forward source already has:

```text
decision_authority      = NONE
execution_effect        = NONE
selection_uses_outcome  = false
historical_backfill     = false
automatic_promotion     = false
market_fetch            = false
```

It freezes exact strategy identity from Canonical READY and resolves outcome
from the existing Signal Dev PAPER lifecycle.

## Cadence integration

The existing Strategy Matrix runner already invokes Strategy Forward Validation
as a sidecar.

PR-F adds only one downstream research sidecar:

```text
Strategy Matrix existing cadence
        ↓
Strategy Forward Validation
        ↓
P4 FAST_PULLBACK holdout collector
```

There is:

```text
new scheduler      = NO
new timer          = NO
new market request = NO
new authority      = NO
R5 dependency      = NO
```

The P4 sidecar runs only when Strategy Forward Validation returns PASS.

## Exact integrity contract

For every post-watermark row counted in P4, the collector requires:

```text
signal_id
generation_id parity
opportunity_id parity
plan_hash parity
FAST_PULLBACK strategy-cell parity
valid canonical decision_at
corresponding Strategy Forward outcome row
```

Rows at or before the fixed watermark are excluded before the independent
holdout integrity gate.

This is necessary because six legacy preregister rows from
`AUDIT_V3_OUTCOME_FREE_FREEZE` legitimately have no stored
`opportunity_id`. All six have decision timestamps on 2026-09-24 and are
outside the P4 holdout. No post-watermark opportunity mismatch was observed.

## Predeploy validation

Exact branch dry-run against the current VPS data:

```text
PY_COMPILE                         = PASS
FOCUSED_DIRECT_TESTS               = 11/11 PASS
LIVE_DATA_DRYRUN                   = PASS

schema                             = 1.1.0
source mode                        = STRATEGY_FORWARD_VALIDATION_EXACT_GENERATION
source FAST_PULLBACK registrations = 1,078
pre-watermark excluded             = 920
post-watermark holdout             = 158

source contract failures           = 0
integrity failures                 = 0

H0 registered                      = 158
H0 decisive                        = 1
H0 TP1 / STOP                      = 0 / 1

H1 registered                      = 111
H1 decisive                        = 0

H2 registered                      = 24
H2 decisive                        = 0

new scheduler                      = false
new market request                 = false
legacy R5 dependency               = false
```

The large registration denominator but small decisive count is expected:
Strategy Forward records exact READY identity before a matching Signal Dev PAPER
outcome is necessarily available.

## Binance boundary

Current Binance Spot documentation continues to separate exchange order
execution state from upstream research evidence. PR-F does not create, cancel,
query, or mutate Binance orders and introduces no new Binance market-data
request.

## Safety

```text
CANONICAL READY MUTATION = NO
PAPER MUTATION           = NO
TELEGRAM MUTATION        = NO
BE MUTATION              = NO
LIVE ORDER CHANGE        = NO
ENTRY MUTATION           = NO
TARGET MUTATION          = NO
EXIT MUTATION            = NO
STRATEGY PROMOTION       = NO
PROFILE PROMOTION        = NO
AUTOMATIC PROMOTION      = NO
```

## Deployment gate

After merge, deploy only the exact merged SHA versions of:

```text
screener_v33/spot_v4/p4_fast_pullback_repair_shadow_v1.py
scripts/spot_v4_p4_fast_pullback_repair_shadow_v1.py
scripts/spot_v4_strategy_matrix_shadow_v1.py
```

Then verify:

```text
runtime hash parity
natural existing-cadence cycle
P4 schema 1.1.0
source contract failures = 0
integrity failures = 0
post-watermark denominator > 0
new scheduler = false
new market request = false
R5 dependency = false
```

## Current disposition

```text
P4 research value = KEEP
P4 holdout source = REPAIRED
P4 collection     = INTEGRATE_INTO_EXISTING_UNIFIED_BS_CADENCE
P4 promotion      = BLOCKED_UNTIL_HOLDOUT_GATE

FINAL_STATUS = PASS_PR_F_PREDEPLOY_HOLDOUT_COLLECTION
```


## Runtime deployment closeout

PR #726 merged as exact implementation SHA:

```text
9498abfb5f378ba6179d41bcefef43f59ecf8fd5
```

Controlled source cutover completed at:

```text
2026-10-03T11:21:22Z
```

Deployment acceptance:

```text
RUNTIME_BASE_PARITY = 3/3 PASS
PY_COMPILE          = PASS
RUNTIME_HASH_PARITY = 3/3 PASS
SERVICE_RESTART     = NO
NEW_SCHEDULER       = NO
NEW_MARKET_REQUEST  = NO
```

Runtime hashes:

```text
screener_v33/spot_v4/p4_fast_pullback_repair_shadow_v1.py
169118ef256a9fa00febc91598695d50b349504c00597de9797585764096d690

scripts/spot_v4_p4_fast_pullback_repair_shadow_v1.py
a003348b6fcf2bf3df7499da24d806eff02e1a5d94d4415d05d24091bcf51c88

scripts/spot_v4_strategy_matrix_shadow_v1.py
28a8afc48821b47a7bf7ead9de97b9765581cc56abd09a43441f0396a19a6e39
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_PR_F_FAST_PULLBACK_HOLDOUT-9498abfb-20261003T112122Z/
deploy.receipt.txt
```

### Natural existing-cadence acceptance

No manual evaluator cycle was used for runtime acceptance.

The existing `spot-v4-unified-bs-v1.timer` started a natural Unified BS cycle
after deployment. The runtime process used the deployed Strategy Matrix runner
and completed normally.

P4 was naturally refreshed at:

```text
evaluated_at = 2026-10-03T11:29:54.252926Z
schema       = 1.1.0
status       = PASS_P4_FAST_PULLBACK_HOLDOUT_COLLECTION
```

Natural cohort:

```text
FAST_PULLBACK source registrations = 1,078
pre-watermark excluded             = 920
post-watermark independent         = 158

H0 registered = 158
H0 decisive   = 1
H0 TP1 / STOP = 0 / 1

H1 registered = 111
H1 decisive   = 0

H2 registered = 24
H2 decisive   = 0

source contract failures = 0
integrity failures       = 0
```

Runtime safety contract:

```text
legacy R5 dependency = false
new scheduler        = false
new market request   = false
decision authority   = NONE
execution effect     = NONE
automatic promotion = false

READY mutation       = false
PAPER mutation       = false
Telegram mutation    = false
BE mutation          = false
LIVE order change    = false
Entry mutation       = false
Target mutation      = false
Exit mutation        = false
Strategy mutation    = false
Profile mutation     = false
```

The independent holdout is now collecting automatically through the existing
cadence. It is **not mature** and no P4 hypothesis is promoted.

```text
FINAL_STATUS = PASS_PR_F_RUNTIME_ACCEPTANCE
```
