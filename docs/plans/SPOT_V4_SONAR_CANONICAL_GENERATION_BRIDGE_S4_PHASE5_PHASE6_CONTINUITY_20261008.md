# SPOT V4 Sonar Canonical Generation Bridge — Session 4 Phase-5/6 Continuity

**Date:** 2026-10-08  
**PR:** #942  
**Scope:** Session 4 only  
**Runtime deployment:** NO

## Objective

Prove that a Sonar-derived fresh Phase-4 generation enters the same Phase-5/6
pipeline as every other generation, while preserving exact Sonar lineage only
for later admission/audit.

Sonar remains non-authoritative at Entry Policy and Final Qualification.

## Reconciliation before S4

PR #942 was reconciled onto the then-current `main` before Session 4 work.
The previous 160-commit divergence was removed rather than building new logic
on the stale branch.

Only the existing request-only S2 integration and S3 Phase-4 consumer were
carried forward. Newer main changes, including READY-starvation and Capital
Rotation work, were preserved.

## Phase 5

Model:

`SPOT_V4_FINAL_ENTRY_POLICY_RESEARCH_V1`

Schema:

`1.5.0 -> 1.6.0`

The Phase-5 row now carries, from the exact active generation:

- `generation_source`
- `sonar_request_id`
- `sonar_decision_id`
- `fast_strength_episode_id`
- `sonar_action`
- `sonar_decision_at`
- `sonar_evaluated_at`

Authority marker:

`sonar_lineage_decision_authority = NONE`

No Entry rule was relaxed. Existing frozen generation geometry, WAIT_RETEST,
anti-chase and activation-watermark behavior remains unchanged.

## Phase 6

Model:

`SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1`

Schema:

`1.10.0 -> 1.11.0`

Phase 6 preserves the same lineage fields from Phase 5 and explicitly sets:

```text
sonar_lineage_decision_authority = NONE
sonar_lineage_used_for_qualification = false
```

Therefore Sonar lineage cannot itself produce `qualification_pass=true`.

The pre-existing qualification order remains authoritative, including:

- exact current market-context identity;
- exact Lane evidence binding;
- anti-chase;
- lane-aware structural invalidation;
- support-safe invalidation;
- active resistance;
- 15M/5M execution readiness;
- momentum/flow;
- structural risk;
- active symbol owner conflict;
- Spot market executability.

## Required S4 controls

Observed by selected regression:

- healthy exact-identity candidate can still qualify;
- role-reversal resistance remains WAIT;
- wick rejection remains WAIT until reclaim;
- accepted breakout/retest is not over-filtered;
- missing execution-readiness remains WAIT;
- missing momentum/flow remains WAIT;
- Phase-5 micro invalidation still requires retest;
- frozen generation geometry still drives Phase-5 candidate geometry.

## Validation

No package installation was performed.

The host system does not provide the project test dependency stack globally.
Validation therefore used:

1. Python compile of changed Phase-5/6 source and affected test files;
2. isolated module loading that bypasses unrelated package-root dependencies;
3. selected existing regression functions executed directly.

Result:

```text
S4_SELECTED_REGRESSION=PASS
S4_SELECTED_TEST_COUNT=9
```

No new test failure was observed in this selected S4 scope.

## Safety

```text
Sonar direct Qualification authority = NO
Sonar direct READY authority         = NO
Sonar direct PAPER authority         = NO
Telegram mutation                    = NO
BE mutation                          = NO
LIVE-order change                    = NO
MEDIUM/SWING authority change        = NO
```

## Stop point

S4 source work is complete as a predeploy candidate.

Not done in this session:

- S5 Signal Dev exact-lineage PAPER admission;
- S6 causal replay;
- S7 broad regression/governance;
- S8 merge/cutover;
- runtime deployment.

Before S5, re-check current `main` and PR mergeability because the repository
is actively changing.
