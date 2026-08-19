# Spot V4 Promotion Bottleneck Forensic V3 R1

Status: **RESEARCH / FORENSIC ONLY / NO STRATEGY CHANGE**

R1 exists because the first V3 VPS replay exposed an episode-integrity defect in the forensic harness, not a production-strategy defect. V3's former `tracker_anchors()` independently took the earliest discovery/watch/armed/ready/+4 timestamps and the maximum forward return across all overlapping observations for a symbol. That could assemble fields from different `observation_id` rows and create a non-existent “franken episode”.

Observed symptom from the invalid V3 aggregate included TUT changing from the frozen approximately `+11.10%` episode to `+354.55%`, RED from approximately `+28.36%` to `+4.42%`, and XAI from approximately `+6.01%` to `+41.44%`. Those all-horizon aggregates must not be used to change strategy policy.

## R1 contract

Every analysed symbol is attached to exactly one complete tracker observation. No episode field may be merged from another row.

Primary false-negative cohort identity remains frozen as:

```text
TUTUSDT  observation_id=TUTUSDT:20260805T2200Z  historical max ~11.10%  expected pre-4 generations 5
REDUSDT  historical max ~28.36%                                  expected pre-4 generations 5
LAUSDT   historical max ~18.16%                                  expected pre-4 generations 12
XAIUSDT  historical max ~6.01%                                   expected pre-4 generations 9
```

For TUT, the immutable historical `observation_id` is preferred even if the mutable tracker outcome field later grows beyond the value captured when the cohort was frozen. For the remaining primary rows where an immutable historical observation id has not yet been recovered, the historical max-move value is used only as an identity fingerprint. It is not a model feature, score, threshold, gate, or executable input.

An exact `--episode-id SYMBOL=observation_id` override takes precedence and is accepted as primary identity without requiring outcome-fingerprint equality. This allows an immutable row id recovered from an older artifact to replace the fallback historical-outcome fingerprint without changing H1/H2 logic.

Controls `ACE/EDEN/GPS/ONG/OPN` use one intact coherent observation. Unless an exact observation id is supplied, they are explicitly labelled as supporting, non-frozen controls and must not be treated as primary causal evidence.

## Causal boundary

For a primary mover, causal attribution is limited to evidence that existed no later than that observation's `first_4pct_at`.

R1 therefore:

- removes generations with `trigger_at > first_4pct_at`;
- excludes CURRENT or DYNAMIC acceptance whose earliest `accepted_at > first_4pct_at`;
- recomputes all acceptance/READY/trigger-component counts only from the remaining pre-4 evidence;
- keeps later candles only for ordered outcome replay of a candidate that was already valid before the boundary.

Required output includes:

```text
GENERATION_BEFORE_4_COUNT
CURRENT_ACCEPTANCE_BEFORE_4_COUNT
DYNAMIC_HL_ACCEPTANCE_BEFORE_4_COUNT
DYNAMIC_HL_ACCEPTANCE_RESCUE_BEFORE_4_COUNT
CURRENT_READY_BEFORE_4_COUNT
DYNAMIC_HL_READY_BEFORE_4_COUNT
PURE_TRIGGER_GENERATION_BEFORE_4_COUNT
VOLUME_FAIL_BEFORE_4_COUNT
CHASE_FAIL_BEFORE_4_COUNT
HL_FAIL_BEFORE_4_COUNT
```

## Fail-closed integrity

For `TUT/RED/LA/XAI`, R1 must fail closed unless all of the following hold:

1. one coherent `observation_id` is selected;
2. `first_4pct_at` exists;
3. episode identity is proven either by exact immutable `observation_id` or by the frozen historical fingerprint within tolerance;
4. the number of detected generations at/before +4 matches the frozen cohort count.

If a fallback fingerprint has drifted outside tolerance, R1 may still retain the nearest coherent row in the report for diagnosis, but `identity_match=false` and the overall primary integrity gate remains failed. That diagnostic row must not be interpreted causally.

If any primary check fails, the script writes the diagnostic report but exits non-zero with:

```text
FORENSIC_FAIL_CLOSED=PRIMARY_COHORT_INTEGRITY_FAILED
```

No causal interpretation is allowed until this gate passes.

## Strategy invariants

R1 changes no production behavior:

```text
EXECUTION_EFFECT       = NONE
PRODUCTION_GATE_CHANGE = NO
THRESHOLD_CHANGE       = NO
COHORT_RESET           = NO
ROOM_MINIMUM_CHANGE    = NO
RISK_POLICY_CHANGE     = NO
SMC_POLICY_CHANGE      = NO
ANTI_CHASE_CHANGE      = NO
LIVE_ORDER_CHANGE      = NO
```

The previous H1 dynamic-higher-low and H2 exact final-trigger attribution logic are reused unchanged. R1 repairs only episode identity and causal timing scope.
