# Spot V4 — Plan Identity Continuity Diagnostic V1 — Final Result

Status: **COMPLETE / OUTCOME-BLIND / NO REVISED IDENTITY PROMOTION**
Date: **2026-10-05**

## Frozen provenance

- Preregistration SHA: `f9ac1d1ef8a11b244e35f6db263026f9d853931f`
- Pre-result execution SHA: `76c8c1298ee11d6b096bf5ba77109564b7e8f0b9`
- Raw result SHA256: `d8428021a9c8bdbb6b58a9356aca3316b6188f609b2db504be851091cd322687`
- Semantic result SHA256: `367876a540b579250461e72bb9adb2481e83b93fc13aede287ea89f10b93cfc3`
- Fresh diagnostic cohort: 24 symbols
- Outcome inspected: NO

## Final continuity result

Stable full fingerprint found:

    17 / 24

Survival from stabilization to canonical baseline:

    FULL        = 0 / 17
    NO_ZONE     = 0 / 17
    SOURCE_CORE = 0 / 17
    OWNER_ONLY  = 0 / 17

Median time from stabilization to break:

    FULL        = 10 minutes
    NO_ZONE     = 10 minutes
    SOURCE_CORE = 10 minutes
    OWNER_ONLY  = 25 minutes

The preregistered FULL-vs-OWNER instability signal required:

    FULL survival <25%
    AND
    OWNER_ONLY survival >=50%

Observed:

    FULL survival       = 0%
    OWNER_ONLY survival = 0%

Therefore:

    FULL_VS_OWNER_INSTABILITY_SIGNAL = FAIL

This means the evidence does not support solving the problem merely by dropping fingerprint metadata fields.

## First full-break classification

Full fingerprint breaks:

    total full breaks                 = 17
    snapshot became invalid           = 11
    valid snapshot + component change = 6

Therefore 11/17 first breaks were not fingerprint-component churn at all. The entire canonical snapshot ceased to be valid at that cutoff.

Among the 6 valid component-change breaks:

    zone_id        changed 6 / 6
    invalid_source changed 5 / 6
    support_tier   changed 1 / 6
    target_source  changed 1 / 6

Preregistered dominant-churn threshold was >=50% of valid full breaks.

Dominant valid-break components:

    zone_id
    invalid_source

## Geometry at valid full breaks

For the six valid component-change breaks:

Entry-zone midpoint drift:

    median = 0.425087%
    <=0.10% = 0/6
    <=0.25% = 1/6
    <=0.50% = 3/6
    <=1.00% = 5/6

Structural invalidation drift:

    median = 0.894732%
    <=0.10% = 0/6
    <=0.25% = 1/6
    <=0.50% = 1/6
    <=1.00% = 3/6

TP1 drift:

    median = 0%
    <=0.10% = 4/6
    <=0.25% = 4/6
    <=0.50% = 4/6
    <=1.00% = 4/6

Entry-zone overlap:

    median overlap = 0.195615
    overlap >=0.50 = 1/6
    overlap >=0.80 = 0/6

Current causal entry remained inside the frozen entry zone in only:

    3 / 6

These are descriptive metrics only. No geometry tolerance was used to declare two plans equivalent.

## Interpretation

The failed predictive Stage 0 was not caused only by `zone_id` churn.

The new fresh diagnostic shows two distinct failure modes:

1. Canonical snapshot invalidity dominates first breaks:
   - 11/17 full breaks were `SNAPSHOT_INVALID`.

2. When the snapshot remains valid, fingerprint churn is usually accompanied by meaningful plan-source / geometry movement:
   - `zone_id` changed 6/6;
   - `invalid_source` changed 5/6;
   - entry-zone overlap was usually low;
   - invalidation moved materially more often than TP1.

Therefore:

    DROP_ZONE_ID_ONLY = NOT SUFFICIENT
    OWNER_ONLY IDENTITY = NOT VALIDATED
    SOURCE_CORE IDENTITY = NOT VALIDATED

No diagnostic mask survived to baseline in this cohort.

## Latest canonical identity contract

Latest canonical Git documentation already defines a stronger source identity model than the research surrogate fingerprint.

Canonical generation-instance semantics require:

    generation_instance_id =
      hash(opportunity_id + generation_id + generation_started_at)

The canonical contract explicitly states that `generation_id` alone is insufficient because deterministic IDs may reappear across lifecycle resets.

Current Unified BS entry identity also explicitly aliases:

    entry_plan_id = native entry_policy_id

Immutable READY plans carry identity/provenance such as:

    signal_id
    opportunity_id
    generation_id
    plan_hash

Therefore a future Timing Advisor identity study should prefer exact canonical lineage rather than trying to infer persistent identity from S/R-derived snapshot fields.

## Frozen dataset limitation

The 24-symbol diagnostic freeze does not contain the canonical lineage fields required for that validation.

Observed field availability:

    opportunity_id             = 0/24
    generation_id              = 0/24
    generation_started_at      = 0/24
    generation_instance_id     = 0/24
    entry_plan_id/policy_id    = 0/24
    plan_hash                  = 0/24
    signal_id                  = 24/24

Therefore the current historical freeze cannot test exact canonical generation-instance continuity.

Using a weaker surrogate after seeing these results would be post-hoc identity tuning.

## Decision

    DIAGNOSTIC_COMPLETE                 = PASS_24_OF_24
    OUTCOME_BLIND                       = PASS
    FULL_FINGERPRINT_SURVIVAL           = 0_OF_17
    OWNER_ONLY_SURVIVAL                 = 0_OF_17
    DOMINANT_VALID_BREAK_COMPONENTS     = zone_id + invalid_source
    SNAPSHOT_INVALID_FIRST_BREAK        = 11_OF_17
    DROP_ZONE_ID_ONLY                   = NOT_SUFFICIENT
    REVISED_MASK_FROM_THIS_COHORT       = NO
    OUTCOME_REPLAY                      = PROHIBITED
    CANONICAL_PROMOTION                 = NO
    RUNTIME_DEPLOYMENT                  = NO

## Required next evidence

Do not run another outcome study from this historical freeze.

The next valid evidence source is a fresh forward dataset that preserves exact canonical lineage for each causal plan observation:

- symbol
- opportunity_id
- generation_id
- generation_started_at
- generation_instance_id
- entry_policy_id / entry_plan_id
- plan_hash
- signal_id when present
- decision / observation timestamp
- canonical plan validity
- frozen entry geometry
- 1H/15M/5M timing state

Only after exact lineage continuity is available should Timing Advisor compare execution timing inside one proven canonical generation instance.

No current canonical runtime behavior is changed by this diagnostic.
