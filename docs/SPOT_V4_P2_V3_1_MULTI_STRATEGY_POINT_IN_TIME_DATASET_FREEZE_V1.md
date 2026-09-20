# Spot V4 — P2 V3.1 Multi-Strategy Point-in-Time Full-Plan Dataset Freeze V1

Status: **COMPLETE / DATASET FROZEN / OUTCOME NOT JOINED / P3 NOT AUTHORIZED**

Date: 2026-09-20

Base Git:

```text
main@dc05931c3cc99fe0ab411018d03534c4e8ce24ad
```

Freeze timestamp:

```text
2026-09-20T02:29:26Z
```

## 1. Objective

P2 V3.1 freezes one owner-aware, cross-layer-deduplicated, point-in-time dataset
before any new outcome-driven profile discovery.

This closes the scope error where profile research could be interpreted as
`CONTINUATION_V4`-only.

The freeze covers:

```text
CANONICAL MSP
├─ CONTINUATION_V4
└─ MACRO_SCALP_V1

STRATEGY MATRIX
├─ Early Entry point-in-time detections
├─ exact detection-id Macro Context
├─ 14-cell matrix reconstruction
├─ frozen owner registration
├─ native owner structure provenance
├─ P3/P4 route + planner when available
└─ Final Signal Contract V2 link when available
```

No outcome/lifecycle field is joined in V3.1.

## 2. Verification before implementation

Before the freeze:

```text
origin/main   = dc05931c3cc99fe0ab411018d03534c4e8ce24ad
control/main  = dc05931c3cc99fe0ab411018d03534c4e8ce24ad
control dirty = 0
```

Runtime hash parity remained PASS for the sampled canonical owner sources:

```text
screener_v33/smc.py
screener_v33/spot_v4/multi_strategy_paper.py
screener_v33/client.py
```

Official Binance documentation was re-checked before the freeze. Public
`GET /api/v3/klines` remains part of the Spot/public market-data contract and
closed-candle reconstruction continues to rely on explicit request time bounds
and kline close-time semantics.

## 3. Strategy Matrix source-provenance restoration

During V3.1, the active Strategy Matrix classifier and runner were found in the
runtime and prior staging tree but absent from Git `main`.

No code was reconstructed from memory.

The existing runtime/staging bytes were identical:

```text
screener_v33/spot_v4/strategy_matrix_shadow.py
SHA256 =
f1f261e15b4b7326bd3c2164d6e124145302f0089a73429e0ecef9c47c3e8e2c

scripts/spot_v4_strategy_matrix_shadow_v1.py
SHA256 =
afc295da4d29c0ce4f1a08e83765bf27f8781470fa41fdd4ac0b295acf1f7105
```

Those exact bytes are restored to Git by this change.

This is source-provenance restoration only:

```text
RUNTIME_FILE_MUTATION = NO
SERVICE_RESTART       = NO
STRATEGY_BEHAVIOR     = NO CHANGE
```

The V3.1 dataset builder also pins the runtime classifier SHA and refuses to
freeze if that SHA differs.

## 4. Unit of independence

Cross-layer rows are not independent merely because they are emitted by
different observers.

V3.1 therefore freezes:

```text
DETECTION:<detection_id>
  = one Strategy Matrix / Early Entry independence cluster

GENERATION:<generation_id>
  = one CONTINUATION_V4 independence cluster
```

Macro Scalp signals, Strategy Matrix owner signals, P3/P4 plans, and final
contracts are linked into the detection cluster instead of being counted as new
independent opportunities.

Frozen count:

```text
detection clusters               = 794
continuation generation clusters = 163
--------------------------------------
independence units                = 957
```

Cluster IDs are unique: `957/957`.

## 5. Source manifests

The exact input set is frozen by manifest/file hashes.

```text
Early Entry registrations
count = 794
manifest SHA =
70546f1b22358f60b12628a203b63011b4c4a82ac7b7f84bd4b93a89bd124ed6

Macro Context registrations
count = 767
manifest SHA =
649e24d5754423e3890106fb8588f8cbb0b2ff3a13d9299b3cb690ce2194e578

Canonical MSP signals
count = 372
manifest SHA =
c1c879812f384102b10ddc40442c3d9d1c61f8ce663e77680916dc2d5390ee77

Strategy owner registrations
count = 165
manifest SHA =
8716b658642ae04db00e1b0f8b9dd0bcae2e67920b234b5e168d67d0603ac1ce

Strategy owner signals
count = 85
manifest SHA =
c333c144d2586705eaecc9a7b2db43c362f9064c099ca3c7ae07aff6d29299f8

P3/P4 latest
routes = 144
file SHA =
797fe9f3fbd40a14b5369964d78dc5f809696be0d793cd6198133f776bcd5a71

Final Signal Contract V2 latest
signals = 5
file SHA =
f333f3868141e77efcda183191670cb656191646e1c051955b586648d5394c41
```

## 6. Point-in-time feature coverage

### 6.1 Strategy Matrix detection clusters

```text
detection rows            = 794
exact Macro Context join  = 767
missing exact Macro join  = 27

owner registration        = 165
native owner structure    = 85
P3/P4 route               = 144
P3/P4 planner             = 37
final contract            = 5
```

All `794/794` detection rows passed the available temporal checks:

```text
Early closed-bar cutoff <= detection timestamp
coin Macro cutoff       <= detection timestamp
BTC Macro cutoff        <= detection timestamp
USDT.D sample timestamp <= detection timestamp
```

Unknown/missing fields remain missing. They are not replaced by later market
data.

### 6.2 Continuation generations

```text
CONTINUATION_V4 generations = 163
native structure provenance = 116
structure unavailable        = 47
```

All 116 available native structure-provenance rows passed the event/pivot
timestamp checks against their decision timestamp.

The remaining 47 are:

```text
NOT_AVAILABLE
```

not temporal failures.

## 7. Continuation market-context rule

The current historical Continuation generations do not have an exact causal
BTC/USDT.D join available for retrospective reconstruction.

V3.1 therefore freezes:

```text
macro_context = null
reason        = NOT_AVAILABLE_EXACT_JOIN_NO_RETROSPECTIVE_FALLBACK
```

This follows the A5.2 source-neutral context contract. Current/future BTC or
USDT.D values are not substituted into historical decisions.

## 8. Strategy Matrix coverage

The point-in-time Matrix rules are reconstructed from Early Entry + exact
Macro Context only.

Frozen matched-cell counts:

| Cell | Matched detections |
|---|---:|
| FAST_BREAKOUT | 62 |
| FAST_PULLBACK | 103 |
| FAST_MOMENTUM | 149 |
| FAST_REVERSAL_EXHAUSTION | 0 / evidence missing |
| MEDIUM_BREAKOUT | 64 |
| MEDIUM_PULLBACK | 110 |
| MEDIUM_MOMENTUM | 202 |
| MEDIUM_TREND_FOLLOWING | 168 |
| MEDIUM_REVERSAL_EXHAUSTION | 0 / evidence missing |
| SWING_BREAKOUT | 66 |
| SWING_PULLBACK | 61 |
| SWING_MOMENTUM | 183 |
| SWING_TREND_FOLLOWING | 140 |
| SWING_REVERSAL_RECLAIM | 0 / evidence missing |

These counts overlap by detection. They must not be summed as independent
opportunities.

Reversal cells remain under-specified exactly as in the current Matrix
contract; V3.1 does not synthesize missing reversal events.

## 9. Decision-time entry versus paper fill

This is a critical causal distinction found during V3.1.

Supporting audit over the frozen 372 MSP signals showed:

```text
fill_at > decision_at                 = 372 / 372
targets_frozen_at <= decision_at      = 372 / 372
entry_reference != fill_price         = 273 / 372
```

Therefore:

```text
V3.1 causal feature
= entry_reference at decision time

NOT
= later paper fill_price
```

`fill_price` is intentionally absent from the frozen V3.1 dataset.

It may be joined later as execution/outcome evidence, but it may not be used to
construct a point-in-time profile classifier.

The earlier Global Full-Plan Audit V1 remains useful as an execution/full-plan
audit. Its fill-based geometry must not be reused as causal classifier input.

## 10. Decision-time full-plan geometry

V3.1 audits plan geometry using only the plan entry known at decision time.

Current research target contract remains:

```text
TP1_DISTANCE_PCT >= max(4%, 2 * structural_risk_pct)
```

Frozen plan rows:

```text
CANONICAL_MSP_CONTINUATION
total = 163
PASS  = 139
FAIL  = 24
failure = TP1_BELOW_CURRENT_RESEARCH_CONTRACT

CANONICAL_MSP_MACRO_SCALP
total = 209
PASS  = 3
FAIL  = 206
failure = TP1_BELOW_CURRENT_RESEARCH_CONTRACT

STRATEGY_MATRIX_P3P4_PLANNER
total = 37
PASS  = 37
FAIL  = 0
```

Combined owner-plan rows:

```text
total = 409
PASS  = 179
FAIL  = 230
```

These are **plan-coherence labels, not trading outcomes and not win rates**.

The Macro Scalp result is a failure-decomposition input for the next stage. It
does not authorize changing or blocking Macro Scalp in V3.1.

## 11. Outcome isolation

The dataset builder structurally rejects outcome keys such as:

```text
mfe_pct
mae_pct
current_return_pct
highest_tp_hit
invalid_at
first_hit_at
terminal
TP1/SL outcome labels
```

Frozen contract:

```text
OUTCOME_SOURCE_READ    = NO
SELECTION_USES_OUTCOME = NO
OUTCOME_JOINED         = NO
```

The current Early Entry `current/` outcome directory is not an input to this
builder.

## 12. Frozen artifact

Implementation:

```text
research/spot_v4_p2_v3_1_point_in_time_full_plan_dataset_v1.py
```

Git fixture:

```text
research/fixtures/spot_v4_p2_v3_1_point_in_time_full_plan_dataset_v1.json
```

Dataset semantic SHA:

```text
21258bccf31bbcf079bec7edd07302f628b67ea24b3f51e8af6e8db7c02770ee
```

Compact Git fixture SHA:

```text
064c3f6b8e0d6292a2392988424eb828401fb5f1a9a693b4440ddc6437f631b8
```

Research builder SHA before closeout:

```text
fe9b79385ff7ce4e2926d90e88d2d7b34c7c5bf1ac905e48587179ef37b6c8a5
```

## 13. Validation

Pre-closeout targeted tests:

```text
10 / 10 PASS
```

They cover:

- target geometry;
- temporal guards;
- recursive outcome-field rejection;
- 957 unique independence clusters;
- frozen dataset counts;
- no `fill_price` in causal output;
- runtime Matrix policy SHA pin;
- restored Git Matrix source SHA;
- full 794-row Strategy Matrix matched-cell parity.

## 14. Next gate

V3.1 is complete.

The next stage is:

```text
P2 V3.2
OWNER-AWARE OUTCOME JOIN
+
WITHIN-OWNER FAILURE DECOMPOSITION
```

Required order:

```text
FROZEN V3.1 FEATURES
        ↓
immutable identity join
        ↓
outcome / execution facts added to a separate derived dataset
        ↓
failure decomposition per owner / lane / strategy
        ↓
character-profile discovery
```

No feature from V3.1 may be recomputed using future outcome.

Cross-cell observations from the same `detection_id` remain one independence
cluster for statistical accounting.

## 15. Safety boundary

```text
AUTHORITY                 = RESEARCH_ONLY
RUNTIME_MUTATION          = NO
STRATEGY_MUTATION         = NO
READY_MUTATION            = NO
TELEGRAM_MUTATION         = NO
PAPER_EXECUTION_MUTATION  = NO
LIVE_ORDER_CHANGE         = NO
BE_AUTHORITY_CHANGE       = NO
SERVICE_RESTART           = NO
RUNTIME_DEPLOY            = NO

OUTCOME_JOIN              = NO
PROFILE_CLASSIFIER        = NOT CREATED
P3_IMPLEMENTATION_ALLOWED = NO
```
