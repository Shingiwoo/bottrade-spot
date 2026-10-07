# Spot V4 — Canonical Lane / Unpromoted Profile Decoupling V1

**Date:** 2026-10-07  
**Status:** IMPLEMENTATION CANDIDATE / NOT DEPLOYED  
**Base main:** `15bd66f4d062e22f4a40eb935a4441a68feb6698`  
**Parent forensic:** PR #951  
**Scope:** Phase-6 Final Qualification Evidence only  
**LIVE order:** unchanged / disabled

## Problem

PR #266 promoted exact-generation Unified BS Lane to canonical authority while
Strategy and Profile remain unpromoted research annotations.

The current evidence producer still had one stale dependency:

```text
Arbitrator V2 resolves canonical Lane
-> Profile classifier returns NO_EDGE_UNCLASSIFIED
-> PROFILE_NOT_REVIEWABLE
-> WAIT_STRATEGY_PROFILE
-> causal_identity_verified=false
-> Final Qualification WAIT_LANE_EVIDENCE
```

This allows an unpromoted Profile result to erase an otherwise resolved
canonical Lane.

The repair does **not** redefine Lane selection. A missing/unresolved Lane owner
continues to fail closed.

## Repair

`SPOT_V4_FINAL_QUALIFICATION_EVIDENCE_V1` advances from schema 1.5.0 to 1.6.0.

New boundary:

```text
Arbitrator V2 cannot resolve Lane
-> WAIT_STRATEGY_PROFILE / downstream WAIT_LANE_EVIDENCE
-> unchanged fail-closed behavior

Arbitrator V2 resolves FAST|MEDIUM|SWING
+ lane-native structure compatibility passes
+ exact identity is valid
+ Profile is unresolved / NO_EDGE_UNCLASSIFIED
-> preserve canonical Lane evidence
-> evidence_status = IDENTITY_EVIDENCE_VERIFIED
-> strategy_profile_status = UNRESOLVED_RESEARCH
-> Profile remains non-authoritative
```

Resolved research profiles are labeled:

```text
strategy_profile_status = RESOLVED_RESEARCH
```

The annotation status is frozen together with the existing exact-generation
identity snapshot.

## Explicitly unchanged

- Strategy Matrix cell definitions;
- Arbitrator V2 static Lane priority;
- FAST Strength ingress isolation;
- exact opportunity/generation/market-context identity;
- future/stale evidence rejection;
- MEDIUM/SWING native HTF compatibility;
- support-safe invalidation;
- active-resistance gate;
- 15M/5M execution readiness;
- momentum/flow gate;
- anti-chase;
- room/TP semantics;
- Parent Thesis and Lane Timing;
- Target/Exit policy;
- READY owner;
- PAPER / Telegram / BE;
- LIVE exchange execution.

Strategy and Profile are **not promoted**.

## Regression controls added

Positive controls:

```text
natural MEDIUM_BREAKOUT
+ resolved MEDIUM Lane
+ NO_EDGE_UNCLASSIFIED Profile
-> IDENTITY_EVIDENCE_VERIFIED

resolved FAST / MEDIUM / SWING Lane
+ forced unresolved Profile
-> Lane retained

Final Qualification
+ valid FAST Lane
+ strategy_id = null
+ profile_id = null
-> core qualification remains eligible
```

Negative controls retained:

```text
NO_REVIEWABLE_MATCH
-> no Lane guessed

missing Lane evidence
-> WAIT_LANE_EVIDENCE

stale Lane evidence
-> WAIT_LANE_EVIDENCE

future Lane evidence
-> WAIT_LANE_EVIDENCE

generation mismatch
-> no symbol-only fallback
```

## Validation

Python compile:

```text
PASS
```

Focused evidence + qualification regression:

```text
69 passed
0 failed
```

Broader Phase-5 through Phase-8 / MEDIUM-SWING regression on candidate:

```text
191 passed
3 failed
```

Exact baseline `main@15bd66f4` with the same suite:

```text
186 passed
3 failed
```

The three failures are identical baseline failures in
`tests/test_spot_v4_final_target_exit_plan_v1.py`:

- `test_research_structural_targets_are_annotation_only`
- `test_research_structural_target_spacing_does_not_change_plan`
- `test_stale_or_mismatched_evidence_is_ignored_not_symbol_joined`

They are the same pre-existing target-count failures already recorded by PR
#916 S6. Differential novel failures:

```text
0
```

The candidate has five additional passing tests relative to baseline.

## Binance documentation verification

Rechecked 2026-10-07:

- https://developers.binance.com/en/docs/products/spot/filters
- https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market

`PRICE_FILTER.tickSize` and Spot kline/market-data contracts are unchanged for
this repair. No exchange filter, order normalization, candle-boundary or
execution behavior is modified.

## Deployment state

```text
RUNTIME_DEPLOYED=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```

Next step after review is Session 4 exact identity / stale-handoff audit before
any canonical PAPER cutover.
