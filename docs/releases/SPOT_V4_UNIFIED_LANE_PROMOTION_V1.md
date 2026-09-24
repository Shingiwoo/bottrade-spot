# Spot V4 — Unified Lane Promotion V1

**Status:** PASS_PRODUCTION_ACTIVATION  
**Date:** 2026-09-24  
**Scope:** Unified BS Lane only

## Objective

Promote `FAST|MEDIUM|SWING` from exact-generation causal evidence into the
canonical Unified BS plan while keeping Strategy and Profile research-only.

## Authority boundary

```text
Lane     = CANONICAL_ACTIVE
Strategy = UNPROMOTED / null
Profile  = UNPROMOTED / null
```

Lane source:

```text
Phase 5 exact generation
→ Phase 6 qualification evidence
→ closed-candle Strategy Matrix recompute
→ frozen Arbitrator V2 ownership policy
→ exact lane
→ Final Qualification
→ Phase 7 Target/Exit
→ Canonical READY
```

No symbol-only join, future outcome, MFE/MAE, or Telegram-derived value may fill
the canonical Lane field.

## Fail-closed behavior

A new generation cannot qualify without current exact Lane evidence.

```text
missing / stale / future / unverified / invalid lane
→ WAIT_LANE_EVIDENCE
```

The existing Arbitrator V2 overlap policy is unchanged. This release promotes
its resolved Lane; it does not invent a new arbitration rule.

## Target interaction

This release does **not** change TP1.

```text
TP1 remains max(4%, 2R)
```

Phase 7 now receives the canonical Lane for qualified generations:

```text
FAST   -> TP1..TP3
MEDIUM -> TP1..TP5
SWING  -> TP1..TP10
```

The null/unknown→FAST fallback remains only a defensive compatibility path and
must not be the normal path for new Canonical READY generations.

## Predeploy evidence

```text
CORE_TARGETED_TESTS                 = 74/74 PASS
RUNNER_INTEGRATION                  = 78 PASS + 1 BASELINE-PREEXISTING FAILURE
DIFFERENTIAL_NOVEL_FAILURES         = 0

READ_ONLY_RUNTIME_PROBE:
entryable_candidates                = 15
identity_evidence_verified          = 5
qualified_with_canonical_lane       = 4
wait_lane_evidence                  = 10
owner_conflict                      = 1

PHASE7_READ_ONLY_PROBE:
RAYUSDT  lane=FAST  fallback=false  targets=3
TKOUSDT  lane=FAST  fallback=false  targets=3
TSTUSDT  lane=FAST  fallback=false  targets=3
UNIUSDT  lane=FAST  fallback=false  targets=3
```

The one runner failure is reproducible against the unchanged active source:
the historical runner-test fixture omits the already-required
`consumer_state` argument. It is not introduced by this change.

## Safety

```text
STRATEGY_PROMOTION       = NO
PROFILE_PROMOTION        = NO
ENTRY_CHANGE             = NO
TP1_CHANGE               = NO
EXIT_POLICY_CHANGE       = NO
READY_OWNER_CHANGE       = NO
EXISTING_READY_REWRITE   = NO
BE_MUTATION              = NO
LIVE_ORDER_CHANGE        = NO
```

Existing READY plans remain immutable.

## Production activation — 2026-09-24

Implementation PR #266 was squash-merged and deployed at exact SHA:

```text
DEPLOY_SHA                         = 1be607f14f3b8088e6199ad4aafc5bfeebd53bbe
RUNTIME_BLOB_PARITY                = 4/4 PASS
PYTHON_COMPILE                     = PASS
NATURAL_UNIFIED_BS_CYCLE           = PASS
UNIFIED_BS_EXIT                    = 0
```

Post-deploy schemas:

```text
LANE_EVIDENCE_SCHEMA               = 1.2.0
FINAL_QUALIFICATION_SCHEMA         = 1.2.0
CANONICAL_READY_SCHEMA             = 2.1.0
```

Natural-cycle evidence:

```text
ENTRYABLE_CANDIDATES               = 24
LANE_EVIDENCE_VERIFIED             = 14
FAST_LANE_EVIDENCE                 = 13
MEDIUM_LANE_EVIDENCE               = 1
QUALIFIED_WITH_CANONICAL_LANE      = 10
WAIT_LANE_EVIDENCE                 = 10
WAIT_OWNER_CONFLICT                = 4

PHASE7_COMPLETE_PLANS              = 10
PHASE7_FALLBACK_FALSE              = 10/10
PHASE7_NULL_FAST_FALLBACK_USED     = 0/10
```

Historical immutable READY acceptance:

```text
READY_PREDEPLOY                     = 154
READY_POSTDEPLOY_FIRST_CYCLE        = 154
READY_POSTDEPLOY_SECOND_CYCLE       = 155
EXISTING_READY_HASH_DRIFT           = 0
EXISTING_READY_MISSING              = 0
NEW_READY_POST_CUTOVER              = 1
FORWARD_NEW_READY_CANONICAL_LANE    = PASS
FORWARD_READY_SIGNAL_ID             = BSP-b2b2fdb279e48df83c0ab069
FORWARD_READY_SYMBOL                = PLUMEUSDT
FORWARD_READY_LANE                  = FAST
FORWARD_READY_LANE_AUTHORITY        = CANONICAL_ACTIVE
FORWARD_READY_STRATEGY              = null
FORWARD_READY_PROFILE               = null
FORWARD_READY_TARGET_COUNT          = 3
```

The first natural cycle produced no new READY and was recorded without
synthetic evidence. The second natural Unified BS cycle then emitted
`BSP-b2b2fdb279e48df83c0ab069` for `PLUMEUSDT` with immutable canonical
`lane=FAST`, Lane authority `CANONICAL_ACTIVE`, Strategy/Profile still
`null`, and three targets. Signal Dev consumed the same plan as READY with
`lane=FAST`.

All 154 READY plans that existed before Lane activation retained their exact
plan hashes. Historical `lane=null` therefore remains intentionally
non-retroactive.

Consumer/safety acceptance:

```text
PAPER_CONSUMER_CONNECTED           = YES
TELEGRAM_CONSUMER_CONNECTED        = YES
BE_CONSUMER_CONNECTED              = NO
BE_ENABLED_TIMER_MATCHES           = 0
LIVE_ORDER_CHANGE                  = NO
SERVICE_RESTART                    = NO
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_UNIFIED_LANE_PROMOTION-1be607f1/deploy.receipt.txt
```

Final production verdict:

```text
FINAL_STATUS = PASS_PRODUCTION_ACTIVATION
```

## Forward READY acceptance — second natural cycle

```text
SECOND_NATURAL_UNIFIED_BS_CYCLE     = PASS
SECOND_UNIFIED_BS_EXIT              = 0
PHASE7_COMPLETE_PLANS               = 10
PHASE7_FALLBACK_FALSE               = 10/10
READY_REGISTRY                      = 155
NEW_FORWARD_READY                   = 1
EXISTING_READY_HASH_DRIFT           = 0

SIGNAL_ID                            = BSP-b2b2fdb279e48df83c0ab069
SYMBOL                               = PLUMEUSDT
CANONICAL_LANE                       = FAST
LANE_AUTHORITY                       = CANONICAL_ACTIVE
STRATEGY                             = null
PROFILE                              = null
TARGET_COUNT                         = 3
SIGNAL_DEV_CONSUMPTION               = PASS
SIGNAL_DEV_STATE                     = READY
SIGNAL_DEV_LANE                      = FAST
```

This closes the forward proof required by the Lane promotion.
