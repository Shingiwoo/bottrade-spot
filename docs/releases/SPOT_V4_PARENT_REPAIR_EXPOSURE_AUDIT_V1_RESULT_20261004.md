# Spot V4 — Parent Repair Exposure Audit V1 — Final Result

Status: COMPLETE / OUTCOME-BLIND / NO CANONICAL PROMOTION
Date: 2026-10-04

## Frozen provenance

- Audit definition SHA: e8a4b81122dd8197a14512d0e701f6d0cde0165f
- Trendline/frame cache SHA: 9ed5315ae208f666903e15843c6baa9f092c927f
- Canonical S/R snapshot cache SHA: 3bd440b209ea7666e4b6da2a096486b0a0dcd23f
- Per-symbol checkpoint/resume SHA: 31c300ddc850e556d7551d126814c2e47f5d3d36
- Outcome-blind finalization guard fix SHA: f59bcab9f6be9a7978a06ebbc7d8d41d7a65926c
- Raw result SHA256: f57c17ca5dce0e7dde76c491e55b7eda8c0af65af90eda49e919dff577ccded2
- Semantic result SHA256: 1c6595622dde867ca24a497a76c0a03f6c7376f4a4eca27002649f63a9888c85
- Final checkpoint state: 48/48 HIT
- Fetch failures: 0
- Outcome data read: NO

## Population

Frozen point-in-time dataset:

    plan-bearing symbols                  = 209
    pre-decision window <10m              = 107
    eligible >=10m                        = 102
    deterministic stratified audit sample = 48

The 107 symbols with less than 10 minutes cannot satisfy the frozen two-consecutive-5M stable-plan requirement by construction.

The 48-symbol cohort is stratified and is not a simple-random population sample. Raw percentages below describe the frozen audit sample unless stated otherwise.

## Final exposure summary

    stable plan found                     = 33/48 = 68.75%
    12H adverse after stability           = 11/33 = 33.33%
    4H formal repair under 12H adverse    = 2/33 = 6.06%
    full parent-repair PRE decision       = 1/33 = 3.03%
    actionable parent-repair PRE decision = 1/33 = 3.03%
    full parent-repair POST +24h          = 2 cases
    post rate among stable without pre    = 6.25%
    median post arrival                   = +93.125 minutes

The single pre-decision full/actionable parent-repair exposure occurred in the 6–12h pre-decision stratum.

No full pre-decision parent-repair exposure occurred in the 10–60m, 60m–6h, or >12h strata within this frozen sample.

## State cases

### VANAUSDT — only actionable pre-decision parent repair

    stratum                                = 6–12h
    pre-decision window                    = 450.041m
    stable plan                            = YES
    12H                                    = adverse
    4H                                     = formally repaired
    4H repair -> full downstream alignment = 25m
    full actionable parent-repair state    = YES
    full state vs canonical baseline       = -419.394m
    latest pre maturity                    = EARLY_PARENT_REPAIR

This is the only sampled case satisfying the complete V4 parent-repair path before the canonical decision.

### AIGENSYNUSDT — formal repair but incomplete downstream stack

    stable plan              = YES
    12H                      = adverse
    4H                       = formally repaired
    1H/15M/5M full alignment = NOT COMPLETE
    latest maturity          = WAIT_MACRO_ADVERSE

This validates the V4 guardrail that 4H repair alone is insufficient.

### LSKUSDT — full repair arrived after canonical decision

    latest pre maturity           = WAIT_4H_ADVERSE
    full parent-repair state pre  = NO
    full parent-repair state post = YES
    arrival after baseline        = +184.605m

### PUNDIXUSDT — full repair arrived almost at/after canonical decision

    latest pre maturity           = WAIT_4H_ADVERSE
    full parent-repair state pre  = NO
    full parent-repair state post = YES
    arrival after baseline        = +1.645m

## Interpretation

The audit answers the operational question without using trading outcomes.

Stable-plan formation itself is not the main rarity bottleneck in the sampled eligible cohort.

The rarity emerges later:

    stable plan
    33 cases
    -> 12H adverse
    11 cases
    -> 4H formal repair
    2 cases
    -> full 1H/15M/5M alignment before baseline
    1 case
    -> actionable inside frozen plan geometry
    1 case

Therefore the complete EARLY_PARENT_REPAIR state is operationally rare under the frozen V4 definition.

Two additional full states appeared only after the canonical decision, showing that parent repair can occur too late to function as an early-entry mechanism.

## Decision

    AUDIT_COMPLETE                      = PASS_48_OF_48
    OUTCOME_BLIND                       = PASS
    STABLE_PLAN_EXPOSURE                = SUFFICIENT_FOR_STATE_AUDIT
    PARENT_REPAIR_PRE_EXPOSURE          = RARE
    ACTIONABLE_PARENT_REPAIR_PRE        = 1_OF_48_SAMPLE / 1_OF_33_STABLE
    DEDICATED_PREDICTIVE_HOLDOUT        = NOT_JUSTIFIED_UNDER_CURRENT_V4_DEFINITION
    PARENT_REPAIR_ROLE                  = KEEP_AS_RARE_TELEMETRY_SUBTYPE
    THRESHOLD_RELAXATION                = NO
    CANONICAL_PROMOTION                 = NO
    RUNTIME_DEPLOYMENT                  = NO

The result does not justify weakening the 12H/4H/1H/15M/5M hierarchy to manufacture more exposures.

Parent Repair should remain a rare execution-context subtype, not the primary Timing Advisor path.

## Recommended research direction

Do not spend another dedicated holdout on the same EARLY_PARENT_REPAIR definition.

The higher-value next research target is the more common execution-maturity path that does not require macro-adverse repair, particularly normal IDEAL / aligned parent-LTF timing, while preserving:

- canonical BS trade ownership;
- stable frozen plan geometry;
- 1H setup authority;
- 15M primary entry timing;
- 5M execution precision;
- parent-child Trendline stack as context, not a mandatory trade filter.

## Finalization guard note

After all 48 rows completed, final assembly exposed a guard implementation bug: the guard searched forbidden metric strings anywhere in serialized JSON, so the policy metadata list forbidden_outcome_metrics triggered itself.

The fix changed the guard to recursively reject forbidden dictionary keys while allowing those names as policy metadata values.

No outcome-bearing key existed in the checkpoint rows. Regression tests were added and the fix was committed before final result aggregation.

## External contract check

Current Binance developer documentation was rechecked during finalization. The public API continues to expose GET /api/v3/klines, and current Binance interval definitions continue to include the 5m/15m/1h/4h/12h/1d families used by this research.

No exchange-order or BE behavior is changed by this audit.
