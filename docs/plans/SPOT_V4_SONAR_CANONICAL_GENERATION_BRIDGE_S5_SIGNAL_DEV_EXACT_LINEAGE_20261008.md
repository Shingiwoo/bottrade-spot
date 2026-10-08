# SPOT V4 Sonar Canonical Generation Bridge — Session 5 Exact-Lineage PAPER Admission

**Date:** 2026-10-08  
**PR:** #942  
**Scope:** Session 5 only  
**Runtime deployment:** NO

## Objective

Make a fresh Sonar-derived Canonical READY consumable by the existing FAST
Strength-First Signal Dev PAPER admission **only when current evidence still
belongs to the exact causal episode**.

Signal Dev remains the only PAPER writer.

## Source checks before S5

Reviewed before mutation:

- current PR #942 plan and S1-S4 closeouts;
- current Git `main` and PR mergeability;
- active Signal Dev FAST Strength-First implementation;
- Phase-7 Target/Exit and Phase-8 Canonical READY owners;
- canonical System/Data contracts;
- official Binance Spot API documentation and changelog.

Binance's current Spot REST trading documentation still defines order placement
as a signed `POST /api/v3/order` operation, while symbol execution validity is
governed by exchange filters such as `PRICE_FILTER`, `LOT_SIZE`,
`MIN_NOTIONAL`, and `NOTIONAL`. S5 changes none of those exchange-facing
execution rules and does not enable LIVE order submission.

## Implemented lineage flow

~~~text
Sonar Generation (S3)
-> Phase 5 lineage (S4)
-> Phase 6 lineage (S4)
-> Phase 7 Target/Exit lineage
-> Canonical READY immutable sonar_lineage
-> FAST Strength-First current-state validation
-> Signal Dev PAPER only if all existing gates still pass
~~~

## Schema changes

~~~text
SPOT_V4_FINAL_TARGET_EXIT_PLAN_RESEARCH_V1
1.4.0 -> 1.5.0

SPOT_V4_CANONICAL_BS_PLAN_READY_V1
2.6.0 -> 2.7.0

SPOT_V4_FAST_STRENGTH_FIRST_ADMISSION_V1
1.3.0 -> 1.4.0
~~~

## Immutable READY lineage

Only generations whose source is:

`SONAR_ACTIONABLE_CANONICAL_BRIDGE`

receive the new Canonical READY `sonar_lineage` block.

Frozen fields:

~~~text
generation_source
opportunity_id
generation_id
sonar_request_id
sonar_decision_id
fast_strength_episode_id
sonar_action
sonar_decision_at
sonar_evaluated_at
decision_authority = NONE
used_for_ready_decision = false
~~~

The lineage records provenance. It does not create READY and it does not alter
the already-qualified geometry.

## Signal Dev admission semantics

For Sonar-derived FAST READY:

### Exact current decision

~~~text
frozen episode == current FAST Strength episode
AND frozen Sonar decision == current Sonar decision
-> lineage_match_mode = EXACT_DECISION
~~~

Normal FAST admission still requires all existing current conditions.

### Superseding decision in same episode

A newer Sonar decision id may be accepted only if:

~~~text
current decision is actionable
AND current decision episode == frozen READY episode
AND current FAST Strength episode == frozen READY episode
~~~

Result:

`SAME_EPISODE_SUPERSEDING_DECISION`

This is current-state revalidation, not historical READY rebinding.

### Current WAIT/non-actionable

~~~text
SONAR_CURRENTLY_NOT_ACTIONABLE
-> PAPER suppressed
~~~

WAIT_RECLAIM / WAIT_RETEST / WAIT_PULLBACK / CHASE / INVALID remain blocked by
the existing gate semantics.

### Stale decision

~~~text
SONAR_DECISION_STALE
-> PAPER suppressed
~~~

### Episode transition

~~~text
frozen READY episode != current FAST Strength episode
-> SONAR_EPISODE_MISMATCH
-> FAST_PLAN_REQUIRES_FRESH_GENERATION
-> PAPER suppressed
~~~

An old READY cannot bind to the new episode.

### Missing exact lineage

~~~text
SONAR_LINEAGE_MISSING
-> PAPER suppressed
~~~

There is no symbol-only fallback for a Sonar-derived READY.

## Admission provenance retained by Signal Dev

The existing Signal Dev writer persists the FAST gate object on an admitted
PAPER signal. S5 extends that object with:

~~~text
opportunity_id
source_generation_id
canonical_ready_signal_id
canonical_plan_hash
admission_evaluated_at
decision_id
fast_strength_episode_id
lineage_source_decision_id
lineage_fast_strength_episode_id
lineage_match_mode
decision_lookup_mode
exact_lineage_binding
~~~

This satisfies the S5 audit requirement without introducing a second PAPER
writer.

## Compatibility

Legacy/non-Sonar FAST READY keeps the pre-existing V2 binding policy.

MEDIUM/SWING remains outside FAST Strength-First gating.

No change to:

~~~text
Entry geometry
Invalidation
Target/Exit calculations
#865 resistance gate
#865 execution-readiness gate
#865 momentum/flow gate
Canonical READY owner
Telegram ownership
BE ownership
LIVE order block
~~~

## Validation

No dependency installation was performed.

Validation on SentinelX:

~~~text
Python compile = PASS
S5_SELECTED_REGRESSION = PASS
S5_SELECTED_TEST_COUNT = 13
SIGNAL_DEV_STORES_FAST_GATE = PASS
RUNTIME_DEPLOYMENT = NO
~~~

Selected controls include:

- exact Sonar lineage positive;
- same-episode superseding actionable decision;
- current WAIT_RECLAIM remains blocked;
- stale decision remains blocked;
- later strength episode requires fresh generation;
- missing Sonar lineage fails closed;
- missing current strength does not falsely claim a proven episode transition;
- old READY/new episode #829 control remains blocked;
- legacy FAST remains compatible;
- MEDIUM/SWING unchanged;
- Phase-7 lineage continuity;
- Canonical READY immutable lineage freeze.

One compatibility issue was found and repaired during the session:
the first S5 candidate changed the admission policy label from V2 to V3 for
legacy FAST fixtures. The implementation was corrected so V3 applies only to
Sonar-lineage READY; legacy FAST remains V2.

## Stop point

S5 is complete as a predeploy candidate.

Not done in this session:

- S6 causal replay / conversion fixtures;
- S7 broad regression;
- S8 merge/deploy/natural PAPER acceptance.

No runtime files were deployed or restarted.
