# Spot V4 — P2 Target Geometry Correction + Candidate Invalidation V1

Status: **P2 PROFILE CANDIDATE INVALIDATED / P3 NOT AUTHORIZED**

Date: 2026-09-20

Evaluation base: `main@f0125828a8861f9c3332fabf2ed58f76a0c5ca92`.

## Finding

The previous P2 candidate `CONFIRMED_HL_BOS_CONTINUATION` with profile-specific
`POST_PUMP_RETRACE` was scored against the baseline signal TP1 even when
Candidate V4 selected a materially later successor entry.

That is invalid full-plan geometry. The existing Spot contract requires:

```text
successor_tp1_distance_pct = max(4%, 2 * successor_structural_risk_pct)
successor_tp1 = actual_successor_entry * (1 + successor_tp1_distance_pct / 100)
```

A baseline TP must never score a later successor entry.

## Forward cohort opening

The pre-registered 18 September UTC cohort was opened only after its legal gate.

```text
window          = 2026-09-18T00:00:00Z .. 2026-09-19T00:00:00Z
replay_observed = 2026-09-20T00:53:37Z
decisive rows   = 28
STOP_FIRST      = 17
TP1_FIRST       = 11
manifest SHA    = cccb8a826a4cca6f87442a18b6dfa7cbb5336684f2ac42dd271c9099b8fdec8a
```

The window ended before later runtime changes began, so the cohort is not a
mixed-runtime cohort. Frozen P2/replay source hashes also remained unchanged.

## Defect evidence

AERO exposed the defect directly:

```text
baseline TP1    = 0.63908
successor entry = 0.6454
```

The old replay counted `TP1_FIRST` although the inherited target was already
below the new entry.

The same defect existed in prior evidence, for example:

```text
holdout ZEC:
successor entry = 1040.17
old TP1         = 1028.103...
old distance    = -1.16%

development UNI:
successor entry = 7.714
old TP1         = 7.43392
old distance    = -3.63%
```

Other rows had positive target distance but still failed the canonical
`max(4%, 2R)` minimum.

## Repair scope

Research-only scoring components:

```text
research/spot_v4_entry_plan_quality_p0_candidate_v4_manifest_runner_v3.py
research/spot_v4_candidate_v4_frozen_plan_target_rescore_v1.py
```

Frozen hashes:

```text
V3 runner
22a9569cc395e7f806118b8c06b9033d3f121d48366e1d5f9ce3b3970ff4c7a9

frozen-plan rescorer
606a164096a88f2ccfe0ee6233798430fc5406769fcf1b48c10666085140e3cb
```

Contract:

```text
PLANNER_LOGIC_CHANGE      = NO
OUTCOME_SCORING_CHANGE    = YES
TARGET_ANCHOR             = ACTUAL_SUCCESSOR_ENTRY
TP1_DISTANCE              = max(4%, 2R)
HORIZON_ANCHOR_CHANGE     = NO
```

The historical `decision + 24h` horizon is intentionally unchanged so this
audit isolates target geometry.

## Frozen-plan methodology

Old planner selection is not rerun at a later observation time.

For historical correction:

```text
frozen Candidate V4 artifact
→ preserve membership
→ preserve archetype
→ preserve successor entry
→ preserve stop/risk
→ rescore only target/outcome
```

A later planner rerun is not parity evidence unless original
`replay_observed_at` and transitive dependencies are also reproduced.

## Corrected development evidence

Frozen selection remains:

```text
rows                           = 99
CONFIRMED_HL_BOS_CONTINUATION = 12
SWEEP_CHOCH_BOS               = 20
NO_TRADE                      = 67
```

Whole-candidate legacy outcomes:

```text
TP1_FIRST=17  STOP_FIRST=9  HORIZON=6  NO_TRADE=67
```

Corrected whole-candidate outcomes:

```text
TP1_FIRST=8  STOP_FIRST=14  HORIZON=10  NO_TRADE=67
```

After the frozen P2 classifier:

```text
profile routed             = 6
TP1_FIRST                  = 3/6 = 50%
positive controls          = 2
positive controls retained = 1/2 = 50%
entry-geometry repaired    = 2/4 = 50%
```

The former development qualification is superseded.

## Corrected historical holdout

Frozen selection stays `3 CHL / 3 SWEEP / 33 NO_TRADE`.

Legacy executable result:

```text
TP1_FIRST=3
STOP_FIRST=3
```

Corrected executable result:

```text
TP1_FIRST=0
STOP_FIRST=6
```

Frozen profile rows:

```text
ZEC  → STOP_FIRST
NEAR → STOP_FIRST
AR   → STOP_FIRST
```

Profile metrics:

```text
routed                  = 3
TP1_FIRST               = 0/3 = 0%
positive controls       = 2
positive controls kept  = 0/2 = 0%
```

The old reported holdout `3/3` is invalidated and retained only as historical
evidence of the scoring defect.

## Corrected forward validation

```text
profile routed             = 5
TP1_FIRST                  = 2/5 = 40%
positive controls          = 3
positive controls retained = 2/3 = 66.67%
blocker hits               = 0
```

Rows:

| Symbol | Phase | Baseline | Corrected successor | TP1 distance |
| --- | --- | --- | --- | ---: |
| AEROUSDT | ACTIVE_CONTINUATION | TP1_FIRST | TP1_FIRST | 4.000% |
| BANDUSDT | NO_RECENT_IMPULSE | STOP_FIRST | HORIZON | 4.000% |
| ZKUSDT | ACTIVE_CONTINUATION | TP1_FIRST | TP1_FIRST | 4.000% |
| UMAUSDT | NO_RECENT_IMPULSE | STOP_FIRST | STOP_FIRST | 4.000% |
| ONDOUSDT | ACTIVE_CONTINUATION | TP1_FIRST | HORIZON | 5.293% |

## Final independent acceptance

Corrected holdout + forward:

```text
routed                       = 8
TP1_FIRST                    = 2/8 = 25%
positive controls            = 5
positive controls retained   = 2/5 = 40%
```

Frozen gates:

```text
sample N >= 5              → PASS
successor TP1 >= 80%       → FAIL
control retention >= 80%   → FAIL
```

Machine-readable evidence:

```text
research/fixtures/spot_v4_p2_target_geometry_corrected_acceptance_v1.json
snapshot = 906a2408bc95bf9ac7527395865e7c791bece3f4c30f120532001bcf1551da02
```

## Failure decomposition

Corrected independent rows:

```text
GOOD       = 2
UNRESOLVED = 6
```

No independent evidence currently supports promotion of:

```text
ALT_PROFILE        = 0
MANAGEMENT_PROFILE = 0
PROFILE_BLOCKER    = 0
```

The six failures remain `UNRESOLVED` rather than being forced into a blocker.

Machine-readable evidence:

```text
research/fixtures/spot_v4_p2_target_geometry_corrected_failure_decomposition_v1.json
snapshot = 05da9fe463fb14ef6c365dba8c1333bc8b31312f78e594f130f02b0feb5c9fb2
```

## Interpretation

`POST_PUMP_RETRACE` cannot rescue the profile. All three corrected historical
holdout failures were `ACTIVE_CONTINUATION`, while forward failures span both
`ACTIVE_CONTINUATION` and `NO_RECENT_IMPULSE`.

Adding a new phase blocker from this small failure set would be overfitting.

The correct conclusion is that the profile identity/full-plan construction is
not sufficiently discriminative.

The newer `CAUSAL_ALTERNATING_CONFIRMED_SWINGS_V1` ZigZag layer remains useful
as causal research evidence, but its own validation says it is insufficient as
a standalone READY trigger.

## Next stage

```text
P2 PROFILE DISCOVERY V3 — FULL-PLAN CHARACTERIZATION
```

Point-in-time inputs should include:

```text
lane / strategy
15M thesis structure
5M execution structure
alternating ZigZag HH/HL/LH/LL
market context
generation age / entry delay
anti-chase
actual successor entry
structural invalidation
risk
successor target = max(4%, 2R)
resistance/liquidity context
impulse phase
```

Outcome may be used only after those features are frozen for failure mining.

Do not lower the target to recover old winners, inherit baseline TP into a new
entry, promote a blocker from the six failures, promote ZigZag alone, or begin
P3.

## Final status

```text
P2_PROFILE_CANDIDATE      = INVALIDATED
P2_FORWARD_VALIDATION     = FAIL
P3_IMPLEMENTATION_ALLOWED = NO
PRODUCTION_PROMOTION      = NO

RUNTIME_MUTATION          = NO
STRATEGY_MUTATION         = NO
READY_MUTATION            = NO
TELEGRAM_MUTATION         = NO
PAPER_EXECUTION_MUTATION  = NO
LIVE_ORDER_CHANGE         = NO
BE_AUTHORITY_CHANGE       = NO
SERVICE_RESTART           = NO
RUNTIME_DEPLOY            = NO
```
