# Spot V4 — P2 V3.2 Owner-Aware Outcome Join + Failure Decomposition V1

Status: **COMPLETE / OUTCOME JOIN FROZEN / NO PROFILE PROMOTION / NO RUNTIME MUTATION**

Date: 2026-09-20

Base Git:

```text
main@e63aa761c227bf84307f86f16267a27add5e8f30
```

Outcome freeze:

```text
2026-09-20T02:45:29Z
```

## 1. Objective

V3.2 joins post-decision outcome evidence to the already-frozen V3.1 causal
feature matrix.

The order is mandatory:

```text
V3.1 frozen causal features
        ↓
exact immutable identity join
        ↓
separate V3.2 outcome dataset
        ↓
within-owner failure decomposition
```

V3.2 does not recompute V3.1 features after seeing outcomes.

## 2. Frozen upstream identity

V3.1 remains immutable:

```text
V3.1 dataset SHA =
21258bccf31bbcf079bec7edd07302f628b67ea24b3f51e8af6e8db7c02770ee

V3.1 compact fixture SHA =
064c3f6b8e0d6292a2392988424eb828401fb5f1a9a693b4440ddc6437f631b8

feature_recomputed = false
```

Independent units remain:

```text
794 detection clusters
163 CONTINUATION_V4 generation clusters
957 total
```

No new natural registration created after the V3.1 freeze changes this
denominator.

## 3. Outcome authority separation

### 3.1 Canonical MSP

```text
join key = exact signal_id
authority = FULL_PLAN_LIFECYCLE
```

372/372 frozen MSP plans have an exact lifecycle join.

Fields used only after the feature freeze include:

```text
fill_at
fill_price
first_hit_at
invalid_at
highest_tp_hit
MFE
MAE
state
```

Lifecycle ordering is derived from exact timestamps:

```text
TP1_FIRST
STOP_FIRST
OPEN
AMBIGUOUS_SAME_TIMESTAMP
UNRESOLVED
```

### 3.2 Strategy Matrix detection movement

```text
join key = exact detection_id
authority = DETECTION_MOVEMENT_24H
```

794/794 frozen detections join successfully.

The Early Entry outcome owner defines:

```text
terminal = age_min >= 1440
```

Current outcome freeze:

```text
complete 24h = 694
wait horizon = 100
```

This source provides movement evidence such as +4/+8/+12/+20, MFE and MAE.
It is not automatically a trade-plan outcome.

### 3.3 Strategy Matrix P3/P4 planners

The 37 P3/P4 planners use `EPLR-*` plan identities.

Existing planner outcome stores use a different `EPL-*` namespace.

Exact V3.2 audit:

```text
P3/P4 planner rows          = 37
exact EPLR plan outcome     = 0
```

Therefore:

```text
detection movement
!=
full-plan planner outcome
```

All 37 planners remain `UNRESOLVED / OUTCOME_SCOPE_LIMITED` even when the
underlying detection moved +4% or more.

This prevents false success attribution when a pending/retest plan may never
have filled.

## 4. P0 post-stop recovery evidence

The existing fixed P0 replay is joined only by exact `signal_id`.

```text
P0 rows       = 99
V3.2 joins    = 99
P0 file SHA   =
49d8a32fa8fd5cf869afb74bc2c1814fad09c5bb9be4b2f9ce8e408a47f7a1ea
```

P0 recovery evidence is discovery evidence only.

It may support an `ENTRY_GEOMETRY_DEFECT` candidate when:

```text
current geometry valid
+ exact lifecycle STOP_FIRST
+ P0 baseline STOP_FIRST
+ old TP1 later reachable
+ P0 integrity PASS
```

It does not authorize a production repair or a profile classifier.

## 5. Classification precedence

V3.2 uses the following conservative precedence.

### TARGET_GEOMETRY_DEFECT

A frozen plan is classified here before outcome interpretation when:

```text
target shape invalid
or
TP1_DISTANCE < max(4%, 2R)
```

A later TP hit does not repair an invalid decision-time target contract.

### INVALIDATION_GEOMETRY_DEFECT

Reserved for invalid/non-LONG structural stop geometry.

Current V3.2 count is zero.

### GOOD

Requires:

```text
full-plan geometry PASS
+ exact plan outcome available
+ TP1_FIRST
```

### ENTRY_GEOMETRY_DEFECT

V3.2 only promotes a research candidate, never canonical policy.

Required:

```text
full-plan geometry PASS
+ exact STOP_FIRST
+ exact P0 STOP_FIRST
+ old TP1 later reached
```

Confidence:

```text
CANDIDATE_POST_STOP_RECOVERY
```

### MANAGEMENT_PROFILE

No primary management profile is promoted.

A secondary candidate requires stronger evidence than the original P1 rule:

```text
TP1_FIRST
+ highest_tp_hit = 1
+ later invalidation after TP1
```

### PROFILE_BLOCKER

```text
promoted = 0
```

A losing row is not automatically a blocker.

### UNRESOLVED

This remains a valid research result for:

- decisive failures without a validated repair;
- plans without exact owner-plan outcome;
- geometry-valid plans still waiting for outcome.

## 6. Global owner-plan result

Frozen denominator:

```text
owner plans = 409
```

Decomposition:

```text
GOOD                         = 39
TARGET_GEOMETRY_DEFECT       = 230
INVALIDATION_GEOMETRY_DEFECT = 0
ENTRY_GEOMETRY_DEFECT        = 7
ALT_PROFILE                  = 0
MANAGEMENT_PROFILE primary   = 0
PROFILE_BLOCKER              = 0
UNRESOLVED                   = 133
```

Secondary management candidates:

```text
13
```

Unresolved confidence split:

```text
DECISIVE_FAILURE_UNDECOMPOSED = 94
OUTCOME_SCOPE_LIMITED          = 37
WAIT_HORIZON                   = 2
```

## 7. CONTINUATION_V4

```text
total = 163

GOOD                   = 38
TARGET_GEOMETRY_DEFECT = 24
ENTRY_GEOMETRY_DEFECT  = 7
UNRESOLVED             = 94
```

Raw lifecycle before geometry precedence:

```text
TP1_FIRST  = 45
STOP_FIRST = 115
OPEN       = 3
```

This is why lifecycle win/loss counts must not be used directly as profile
labels: some rows have an invalid current target contract.

### 7.1 Seven entry-geometry candidates

The V3.2 post-stop-recovery candidates are:

```text
ILVUSDT
UNIUSDT
MINAUSDT
GUSDT
ARBUSDT
NEARUSDT
COTIUSDT
```

All seven are candidates only.

Some have a successful old successor replay; others only establish that the
old TP1 remained reachable after stop. V3.3 must not treat the seven as one
homogeneous causal profile without point-in-time feature evidence.

### 7.2 Management candidates

Thirteen geometry-valid Continuation rows satisfy:

```text
TP1_FIRST
→ no TP2+
→ later invalidation
```

They are:

```text
MET
SPK
DASH
STRK
AR
DGB
SOXL
NIGHT
DIA
SUSHI
MUBARAK
DOT
ATOM
```

This is exit-profile discovery evidence only.

## 8. MACRO_SCALP_V1

```text
total = 209

TARGET_GEOMETRY_DEFECT = 206
GOOD                   = 1
UNRESOLVED             = 2
```

Version split:

```text
1.1.0-paper
  total                  = 43
  TARGET_GEOMETRY_DEFECT = 43

1.2.0-paper
  total                  = 166
  TARGET_GEOMETRY_DEFECT = 163
  GOOD                   = 1
  UNRESOLVED             = 2
```

This is not a verdict that Macro Scalp has no market edge.

It means its current decision-time full-plan target semantics are largely
incompatible with the frozen Spot research contract:

```text
TP1 >= max(4%, 2R)
```

Therefore Macro Scalp must not be pooled with geometry-valid plans during
character-profile discovery until the target contract is reconciled.

The next repair must not fake compliance by moving entry or lowering risk after
the fact.

## 9. Strategy Matrix P3/P4 plans

Current planner rows:

```text
FAST_MOMENTUM          = 19
MEDIUM_MOMENTUM        = 6
MEDIUM_TREND_FOLLOWING = 8
SWING_MOMENTUM         = 4
total                  = 37
```

V3.1 geometry:

```text
37 / 37 PASS
```

V3.2 exact plan outcome:

```text
0 / 37 available
```

Therefore:

```text
37 / 37 = UNRESOLVED / OUTCOME_SCOPE_LIMITED
```

No Matrix planner is promoted from detection movement alone.

## 10. Matrix 24h movement evidence

These statistics are descriptive and cells overlap by `detection_id`.

Examples from complete-24h rows:

| Cell | Complete 24h | +4% | +8% | Median MFE | Median MAE |
|---|---:|---:|---:|---:|---:|
| FAST_BREAKOUT | 39 | 79.49% | 51.28% | 8.68% | -3.01% |
| FAST_MOMENTUM | 112 | 63.39% | 43.75% | 6.55% | -4.33% |
| FAST_PULLBACK | 88 | 42.05% | 17.05% | 3.16% | -2.78% |
| MEDIUM_BREAKOUT | 45 | 66.67% | 44.44% | 6.30% | -3.01% |
| MEDIUM_MOMENTUM | 156 | 58.97% | 40.38% | 5.54% | -3.69% |
| MEDIUM_PULLBACK | 99 | 39.39% | 19.19% | 3.31% | -3.20% |
| MEDIUM_TREND_FOLLOWING | 133 | 52.63% | 36.09% | 4.71% | -3.44% |
| SWING_BREAKOUT | 48 | 56.25% | 35.42% | 5.01% | -3.48% |
| SWING_MOMENTUM | 132 | 62.88% | 44.70% | 5.56% | -3.55% |
| SWING_PULLBACK | 52 | 44.23% | 25.00% | 3.59% | -3.42% |
| SWING_TREND_FOLLOWING | 114 | 51.75% | 34.21% | 4.58% | -3.43% |

These numbers are not trading win rates.

They are suitable for V3.3 character/profile discovery only when the
`detection_id` independence rule remains enforced.

## 11. Frozen source manifests

Selected Early Entry outcomes:

```text
files = 794
manifest SHA =
157ac44df53b8cb60c238620e73156537ce685cbb5fcd2cee60f5f4585016064
missing frozen ids = 0
```

Selected MSP lifecycle files:

```text
files = 372
manifest SHA =
d2b8949ba7a423bdb7316c9dc78fc12878c0918e2c407666ca6622870df3e100
missing signal ids = 0
```

## 12. Frozen artifact

Implementation:

```text
research/spot_v4_p2_v3_2_owner_aware_outcome_failure_decomposition_v1.py
```

Fixture:

```text
research/fixtures/spot_v4_p2_v3_2_owner_aware_outcome_failure_decomposition_v1.json
```

Dataset semantic SHA:

```text
853aa7f5da68a73b8af93684268b0e346d4f33a0c268238b23baf5130ee0039e
```

Compact fixture SHA:

```text
03dd79a4f2b516bd32412a82400d8b6496953b3efbdb88beb93e55ce0da05cc3
```

Research script SHA before closeout:

```text
303d467d04f3d14220e4893d084d96851c803737ab0f24bf234dbcbec1d4c298
```

## 13. Next work boundary

P2 V3.2 is complete.

The next work is deliberately split instead of forcing one global profile:

```text
TRACK A
MACRO TARGET-GEOMETRY RECONCILIATION
→ research-only full-plan correction
→ no fake entry / no stale TP
→ historical replay

TRACK B
CONTINUATION CHARACTER PROFILE DISCOVERY V3
→ only geometry-valid rows
→ frozen V3.1 causal features
→ V3.2 outcomes
→ chronological validation

TRACK C
STRATEGY MATRIX PLAN-OUTCOME BRIDGE
→ exact EPLR identity
→ fill/no-fill/TP/SL semantics
→ only then full-plan planner scoring
```

Matrix detection-movement profile research may proceed in parallel as
movement-character research, but it must not be presented as planner trade
performance.

## 14. Safety boundary

```text
AUTHORITY                         = RESEARCH_ONLY
FEATURE_RECOMPUTED_AFTER_OUTCOME  = NO
STRATEGY_MUTATION                 = NO
READY_MUTATION                    = NO
TELEGRAM_MUTATION                 = NO
PAPER_EXECUTION_MUTATION          = NO
LIVE_ORDER_CHANGE                 = NO
BE_AUTHORITY_CHANGE               = NO
SERVICE_RESTART                   = NO
RUNTIME_DEPLOY                    = NO

PROFILE_BLOCKER_PROMOTED          = 0
PROFILE_CLASSIFIER_CREATED        = NO
P3_IMPLEMENTATION_ALLOWED         = NO
```
