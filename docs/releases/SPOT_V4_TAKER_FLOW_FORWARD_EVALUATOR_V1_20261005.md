# Spot V4 — Taker Flow Forward Evaluator V1

Status: **SOURCE VALIDATED / RESEARCH ONLY / NO PRODUCTION PROMOTION**

Date: **2026-10-05**

Dependencies:

- `BINANCE_SPOT_TAKER_FLOW_EVIDENCE_V1@1.0.0`
- `SPOT_V4_CAUSAL_FEATURE_SNAPSHOT_V1@1.1.0`
- `SPOT_V4_MULTI_HORIZON_OUTCOME_DATASET_V1@1.0.0`
- optional `SPOT_V4_R4_EXACT_FORWARD_OUTCOME_ADJUDICATOR_V1@1.0.0`

## 1. Purpose

This evaluator tests whether frozen taker-flow state adds measurable information
to future outcome quality after exact BS identity and decision cutoff are held
constant.

It does not create a BUY/SELL score and does not mutate canonical BS behavior.

## 2. Exact evidence chain

```text
Canonical READY
    ↓
Causal Feature Snapshot V1.1
    ↓
spot_taker_flow_evidence
    +
A2 exact multi-horizon outcome
    +
optional R4 TP1_FIRST / STOP_FIRST
    ↓
SPOT_V4_TAKER_FLOW_FORWARD_EVALUATOR_V1
```

Exact join key:

```text
signal_id
+ opportunity_id
+ generation_id
+ plan_hash
+ symbol
+ decision_at
```

No symbol-only join is allowed.

## 3. Runtime source audit before implementation

Current VPS evidence audit:

```text
Canonical READY rows = 2,229
A2 multi-horizon rows = 2,023
exact READY↔A2 identity overlap = 2,023 / 2,023
decision_at / ready_at mismatch = 0

A2 unique symbols = 299

R4 exact registrations = 29
R4 terminal = 28
TP1_FIRST = 7
STOP_FIRST = 21
R4 decisive rate sample = 28
R4 TP1_FIRST rate = 25.0%
```

The evaluator therefore reuses existing outcome owners.

## 4. Horizon correction

The earlier conceptual plan mentioned 2H.

The actual A2 contract does not currently contain 2H. Available existing
horizons are:

```text
1H
3H
6H
12H
24H
48H
72H
5D
7D
```

Evaluator V1 uses:

```text
1H / 3H / 6H / 12H
```

It does **not** add a new 2H Binance fetch or a competing outcome owner.

## 5. Metrics

For each flow state and comparison arm:

```text
row count

1H / 3H / 6H / 12H:
  mature-complete count
  median MFE
  median MAE
  +4% hit count / rate
  +8% hit count / rate
  +10% hit count / rate

+4%:
  hit count
  median time-to-hit

R4 if exact row exists:
  TP1_FIRST
  STOP_FIRST
  AMBIGUOUS
  WAIT_MATURITY
  decisive count
  TP1_FIRST rate
```

## 6. Flow comparison

Primary comparison:

```text
TURNING_BUY_AGGRESSION
vs
NON_TURNING_BUY_CONTROL
```

The evaluator also reports every observed flow state separately.

No state threshold is tuned by this evaluator.

## 7. Interaction diagnostics

Descriptive causal inputs are preserved:

```text
RS 15M > 0
RS 1H > 0
15M BOS-up input
15M EMA13 acceptance 4-to-6
canonical decision spread
room to 24H high
```

These are diagnostics only.

No optimized interaction threshold is generated.

## 8. Decomposition

Research summaries are emitted by:

```text
flow state
lane
strategy
lane::strategy
```

Small-N subgroup results remain descriptive.

## 9. Preregistered review gate

Frozen before a new evaluator forward cohort is activated:

```text
primary review horizon = 6H

TURNING_BUY_AGGRESSION:
  >= 30 mature-complete 6H rows

NON_TURNING_BUY_CONTROL:
  >= 30 mature-complete 6H rows
```

If both arms reach the gate:

```text
READY_FOR_RESEARCH_REVIEW
```

not:

```text
PROMOTED
BUY_GATE_ENABLED
READY_AUTHORITY_CHANGED
```

Promotion is always a separate governed decision.

## 10. Forward-only contract

The runner requires an explicit:

```text
activation_at
```

Rows with:

```text
decision_at <= activation_at
```

are excluded as:

```text
PRE_ACTIVATION
```

This prevents historical rows from being silently counted as new forward
evidence.

## 11. Safety

```text
decision_authority = NONE
execution_effect = NONE
automatic_promotion = false
same_cohort_threshold_tuning = false

new scheduler = false
new market request = false

Discovery mutation = NO
Opportunity mutation = NO
Lane mutation = NO
Strategy mutation = NO
Profile mutation = NO
Entry mutation = NO
Qualification mutation = NO
Target/Exit mutation = NO
READY mutation = NO
PAPER mutation = NO
Telegram mutation = NO
BE mutation = NO
LIVE mutation = NO
```

## 12. Source files

```text
screener_v33/spot_v4/taker_flow_forward_evaluator_v1.py
scripts/spot_v4_taker_flow_forward_evaluator_v1.py
tests/test_spot_v4_taker_flow_forward_evaluator_v1.py
.github/workflows/spot-taker-flow-evidence-v1.yml
```

## 13. Validation result

Final source validation:

```text
py_compile = PASS
focused regression = 29 / 29 PASS

covered:
- Binance Spot taker-flow evidence
- Causal Feature Snapshot V1.1
- Taker Flow Forward Evaluator V1
- SOP Analysis Data Packet V2

Canonical Governance = PASS
Documentation Sync = PASS
```

## 14. Next operational step after source validation

Do not immediately promote flow.

The next bounded operational tranche is:

```text
exact-SHA research deployment
-> deploy Causal Snapshot V1.1 + evaluator runner
-> freeze activation_at
-> first causal snapshot cycle
-> first evaluator cycle
-> verify no scheduler / no READY mutation
-> collect forward cohort
```

No promotion review is allowed before the declared forward gate.


## 15. Runtime activation closeout — 2026-10-05

```text
DEPLOY_SHA = f756c15818df9d7a3aa53eea55951fd52dd7edf0
runtime source parity = 5/5 PASS
runtime py_compile = PASS

activation_at = 2026-10-05T13:16:30.476482790Z

Causal Snapshot V1.1 first bounded run:
processed = 1
schema = 1.1.0
errors = 0

first evaluator:
status = KEEP_COLLECTING_FORWARD_EVIDENCE
joined_row_count = 0
PRE_ACTIVATION = 1

historical backfill counted as forward = NO
new scheduler = NO
new service = NO
READY/PAPER/Telegram/BE/LIVE mutation = NO
```

Runtime receipt:
`/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_taker_flow_forward_cohort_v1/activation.receipt.json`

Git closeout:
`docs/releases/SPOT_V4_TAKER_FLOW_FORWARD_COHORT_ACTIVATION_V1_20261005.md`

The next evidence milestone is the first genuinely post-watermark exact row.
