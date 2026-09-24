# Spot V4 — Unified Lane Promotion V1

**Status:** IMPLEMENTATION CANDIDATE  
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
