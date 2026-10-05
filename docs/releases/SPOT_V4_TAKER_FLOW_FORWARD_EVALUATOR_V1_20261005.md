# Spot V4 — Taker Flow Forward Evaluator V1

Status: **SOURCE READY / RESEARCH ONLY / VALIDATION PENDING**

Date: **2026-10-05**

## 1. Purpose

This tranche implements:

```text
SPOT_V4_TAKER_FLOW_FORWARD_EVALUATOR_V1
```

The evaluator measures whether decision-time Binance Spot taker-flow evidence
adds useful separation to future market-path quality.

It does not change BS selection, Entry, Qualification, READY or execution.

## 2. Research sources rechecked

### Causal feature source

Required source:

```text
SPOT_V4_CAUSAL_FEATURE_SNAPSHOT_V1@1.1.0
```

The snapshot must carry:

```text
BINANCE_SPOT_TAKER_FLOW_EVIDENCE_V1@1.0.0
```

with the same exact decision identity:

```text
signal_id
opportunity_id
generation_id
plan_hash
symbol
decision_at
```

### A2 raw market-path outcome

Primary MFE / MAE source:

```text
SPOT_V4_MULTI_HORIZON_OUTCOME_DATASET_V1@1.0.0
```

A2 is preferred for raw market-path evaluation because it is:

```text
closed Binance Spot 1m
exit-policy independent
PAPER fill independent
PAPER lifecycle independent
anchored to immutable Canonical READY identity
```

Runtime audit on 2026-10-05 observed:

```text
A2 rows = 2,023
FAST = 1,906
MEDIUM = 92
SWING = 25

mature complete:
1h  = 2,014
3h  = 1,988
6h  = 1,940
12h = 1,893
24h = 1,781

+4% historical-path HIT rows = 1,350
+10% historical-path HIT rows = 712
```

These counts describe the existing A2 dataset only. They are not the taker-flow
forward cohort.

### R4 exact terminal outcome

Optional exact TP1/STOP source:

```text
SPOT_V4_R4_EXACT_FORWARD_OUTCOME_ADJUDICATOR_V1@1.0.0
```

Runtime audit observed:

```text
terminal exact outcomes = 28
TP1_FIRST = 7
STOP_FIRST = 21
AMBIGUOUS = 0
WAIT_MATURITY current = 1
```

R4 is used only when exact identity and decision cutoff match.

## 3. Important runtime dependency

The current production causal snapshot artifact is still the older frozen
dataset:

```text
schema_version = 1.0.0
generated_at = 2026-09-25T08:41:56Z
snapshot rows = 153
```

Therefore it does **not** contain the new taker-flow evidence.

The evaluator explicitly refuses to relabel those historical snapshots as
forward flow evidence.

Required sequence:

```text
activate Causal Feature Snapshot V1.1
freeze activation watermark
collect fresh exact snapshots
join only post-watermark snapshots to A2/R4
evaluate
```

## 4. Activation-watermark contract

`--activation-at` is mandatory.

Any snapshot with:

```text
decision_at < activation_at
```

is excluded as:

```text
PRE_ACTIVATION_SNAPSHOT
```

Old schema 1.0 snapshots are excluded as:

```text
FLOW_EVAL_SNAPSHOT_SCHEMA_NOT_1_1
```

There is no historical backfill path that can call old observations new
forward evidence.

## 5. Exact joins

### Snapshot -> A2

Required exact key:

```text
signal_id
+ opportunity_id
+ generation_id
+ plan_hash
+ symbol
```

The A2 `ready_at` must equal the causal snapshot `decision_at`.

Duplicate A2 exact identity fails closed.

### Snapshot -> R4

Required exact key:

```text
signal_id
+ opportunity_id
+ generation_id
+ plan_hash
```

R4 `decision_at` must equal the causal snapshot `decision_at`.

A same-signal R4 row with different exact identity is not used.

## 6. Evaluation contract

Primary flow state:

```text
TURNING_BUY_AGGRESSION
```

Control:

```text
all exact post-watermark rows
whose flow_state != TURNING_BUY_AGGRESSION
```

No outcome-derived threshold search is performed.

Requested horizons:

```text
2h
6h
12h
```

Evaluation endpoints:

```text
median MFE
median MAE
+4% hit rate
+8% hit rate
+10% hit rate
time-to-+4
TP1_FIRST
STOP_FIRST
RS descriptives
room descriptives
Lane decomposition
Strategy decomposition
```

## 7. 2H source gap

A2 currently stores:

```text
1h
3h
6h
12h
24h
48h
72h
5d
7d
```

It does not store 2h MFE/MAE.

The evaluator therefore returns:

```text
2h.status = SOURCE_HORIZON_UNAVAILABLE
note = NO_SUBSTITUTION_WITH_NEAREST_HORIZON
```

It does **not** silently substitute 3h for 2h.

Adding an exact 2h A2 horizon is a separate future change if 2h MFE/MAE is
required.

## 8. Review gate

Preregistered descriptive review gate:

```text
TURNING_BUY_AGGRESSION exact rows >= 30
AND
NON_TURNING_BUY_CONTROL exact rows >= 30
```

This is a **review gate**, not a production-promotion gate.

Even after the gate is reached:

```text
promotion_decision = NOT_AUTHORIZED
automatic_promotion = false
same_cohort_threshold_tuning = false
```

Any canonical use requires a separate independent holdout/promotion review.

## 9. Output

Per exact joined row:

```text
identity
decision_at
activation_at

flow_state
flow 5m/15m/30m/1h imbalance
flow acceleration
flow persistence

RS 15m / 1h
room
structure inputs

A2 horizons
A2 thresholds

optional R4 exact outcome
```

Summary:

```text
ALL_FLOW_STATES
flow-state groups
TURNING_BUY vs NON_TURNING control
Lane/Strategy decomposition
requested source gaps
review readiness
```

## 10. Safety

```text
research_only = true
decision_authority = NONE
execution_effect = NONE

threshold_tuning = false
outcome_feedback_to_bs = false
automatic_promotion = false

new market request = false
new scheduler = false

READY mutation = false
PAPER mutation = false
Telegram mutation = false
BE mutation = false
LIVE order change = false
```

## 11. Files

```text
research/spot_v4_taker_flow_forward_evaluator_v1.py
tests/test_spot_v4_taker_flow_forward_evaluator_v1.py
.github/workflows/spot-taker-flow-evidence-v1.yml
```

## 12. Validation gate

Required before merge:

```text
py_compile = PASS
existing taker-flow tests = PASS
causal snapshot tests = PASS
SOP packet regression = PASS
forward evaluator tests = PASS
Canonical Governance = PASS
Documentation Sync = PASS
```

No production runtime deployment is included in this tranche.

## 13. Next task after source validation

The next bounded task is:

```text
TAKER_FLOW_FORWARD_COHORT_ACTIVATION_V1
```

That task must:

```text
deploy exact merged Causal Snapshot V1.1 source
verify runtime hash parity
freeze activation watermark
generate first natural V1.1 causal snapshot
verify taker-flow field population
run evaluator in WAIT/collect mode
write deployment/activation receipt
update Git documentation
```

It must not change BS canonical authority.
