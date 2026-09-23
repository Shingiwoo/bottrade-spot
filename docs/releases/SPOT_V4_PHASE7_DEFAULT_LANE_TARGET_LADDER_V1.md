# Spot V4 — Phase 7 Default Lane Target Ladder V1

**Status:** IMPLEMENTATION CANDIDATE  
**Date:** 2026-09-23

## Objective

Restore a complete multi-target BS plan for new generations even while
Lane/Strategy/Profile canonical sectors remain unpromoted/null.

The release does not change entry qualification, TP1, exit allocation, runner,
Telegram authority, BE, or live-order behavior.

## Target capacity

```text
lane = null / unknown -> effective FAST -> TP1..TP3
FAST                  -> TP1..TP3
MEDIUM                -> TP1..TP5
SWING                 -> TP1..TP10
```

The fallback does not mutate the canonical Lane field.

## Geometry

TP1 remains:

```text
TP1 = max(4%, 2R)
```

Default later targets generalize the existing Spot TP2/TP3 rule:

```text
TPn = max(previous_target * 1.04, entry + (n+1)R)
```

Targets are normalized upward to Binance `PRICE_FILTER.tickSize` and must
remain strictly ascending.

No room-to-resistance threshold, ranking score, Strategy label, Profile label,
future outcome, or post-fill observation participates in this default ladder.

## Exit management

Target depth and exit allocation remain separate.

```text
exit_policy_id = FULL_TP1_V1
allocation     = 100% TP1
runner_allowed = false
trailing       = false
stop widening  = forbidden
```

TP2+ are plan milestones/monitoring targets only in this release.

## Non-retroactive safety

Already-emitted Canonical READY plans remain immutable. Phase 8 returns the
frozen prior READY plan before reading a newly recomputed Phase-7 target plan
for the same exact `opportunity_id + generation_id`.

## Predeploy validation

```text
PYTHON_COMPILE                  = PASS
PHASE7_TARGET_TESTS             = 9/9 PASS
SIGNAL_DEV_MULTI_TARGET         = PASS

NULL_LANE_TARGET_COUNT          = 3
FAST_TARGET_COUNT               = 3
MEDIUM_TARGET_COUNT             = 5
SWING_TARGET_COUNT              = 10

E2E_CURRENT_QUALIFIED_ROWS      = 4
E2E_CURRENT_TARGET_COUNTS       = 3,3,3,3
READY_REGISTRY_PRODUCTION       = 23
READY_REGISTRY_REPLAY           = 23
READY_HASH_PARITY               = 23/23
READY_HASH_DRIFT                = 0
```

Current-state replay examples:

```text
2ZUSDT    0.05653 -> 0.05880 -> 0.06116
HOLOUSDT  0.07230 -> 0.07520 -> 0.07830
XPLUSDT   0.10036 -> 0.10438 -> 0.10856
ZAMAUSDT  0.10362 -> 0.10777 -> 0.11209
```

## Safety

```text
ENTRY_CHANGE                    = NO
INVALIDATION_CHANGE             = NO
RISK_THRESHOLD_CHANGE           = NO
ANTI_CHASE_CHANGE               = NO
QUALIFICATION_CHANGE            = NO
TP1_CHANGE                      = NO
ROOM_POLICY_CHANGE              = NO
EXIT_ALLOCATION_CHANGE          = NO
RUNNER_CHANGE                   = NO
TRAILING_CHANGE                 = NO
EXISTING_READY_REWRITE          = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
```

Official Binance Spot documentation was checked before implementation. This
release uses public symbol metadata only for `PRICE_FILTER.tickSize` and does
not place exchange orders.


## Production activation — 2026-09-23

Implementation PR #256 was squash-merged and deployed at exact SHA:

```text
DEPLOY_SHA                      = 20a155baf7708399387f78f7b92e49395834628d
PHASE7_MODULE_BLOB              = accb961d73e32a44c699a48bc1583ed1b34fc21d
PHASE7_RUNNER_BLOB              = 2da7eaee98878a4897bd1ba15fafd26be2d0bf3d
RUNTIME_BLOB_PARITY             = 2/2 PASS
NATURAL_UNIFIED_BS_CYCLE        = PASS
UNIFIED_BS_EXIT                 = 0
```

Natural Phase-7 production state:

```text
PHASE7_SCHEMA                   = 1.2.0
COMPLETE_TARGET_PLANS           = 4
TARGET_COUNT_DISTRIBUTION       = 3:4
NULL_LANE_EFFECTIVE_FAST        = 4/4
EXIT_POLICY                     = FULL_TP1_V1
EXIT_ALLOCATION                 = 100% TP1
RUNNER_ALLOWED                  = FALSE
TRAILING_ALLOWED                = FALSE
```

Observed target ladders:

```text
BBUSDT    0.01068 -> 0.01111 -> 0.01156
BONKUSDT  0.00000415 -> 0.00000432 -> 0.00000450
PROMUSDT  5.347 -> 5.561 -> 5.784
SYNUSDT   0.21979 -> 0.22859 -> 0.23774
```

Existing Canonical READY plans remained frozen with their original target
lists. This is expected and required: Phase-8 does not rewrite a published plan
for the same exact generation.

At activation there was no post-cutover newly emitted generation, therefore:

```text
FORWARD_NEW_READY_MULTI_TARGET_EVIDENCE = WAIT_NATURAL_NEW_GENERATION
```

This does not block production activation of the Phase-7 policy. Signal Dev
multi-target compatibility was independently validated before deployment.

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_PHASE7_DEFAULT_LANE_TARGET_LADDER-20a155ba/deploy.receipt.txt
```

Final release status:

```text
FINAL_STATUS = PASS_PHASE7_DEFAULT_LANE_TARGET_LADDER_PRODUCTION
```
