# Spot V4 — PR-D Phase10C Blocker Conversion Adjudication

Status: **COMPLETE / NO POLICY RELAXATION / NO CANONICAL MUTATION**
Date: **2026-10-03**

## Objective

Classify the Phase10C conversion blockers as:

```text
PROTECTIVE
OVERBLOCKING
SEMANTIC_DEFECT
DATA_DEFECT
EXPECTED_WAIT
```

with special focus on `STRUCTURAL_RETEST_REQUIRED`.

The review is research-only. It does not bypass any gate and does not mutate
Canonical READY, PAPER, Telegram, BE, or LIVE execution.

## Sources reviewed

Canonical Git baseline:

```text
b5ca80abd6882481a01789707ab6c8d0ccb4e640
```

Runtime evidence:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_research_conversion_evidence_v1/latest.json
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_research_continuation_lane_v1/latest_summary.json
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_signal_dev_paper_v1/signals
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_fast_market_mover_false_negative_v1/latest.json
```

Code reviewed:

```text
screener_v33/spot_v4/blocker_taxonomy_research_v1.py
screener_v33/spot_v4/final_entry_policy_research_v1.py
screener_v33/spot_v4/research_conversion_evidence_v1.py
```

Latest Phase10C snapshot:

```text
evaluated_at                    = 2026-10-03T10:31:06.885762Z
upstream_record_count           = 12,392
eligible_research_cohort_count  = 11,704
converted_ready_count           = 1,063
converted_ready_rate_pct        = 9.082365%
ever_hard_blocked_count         = 232
ever_hard_blocked_rate_pct      = 1.982228%
```

Safety flags remain:

```text
automatic_promotion       = false
canonical_gate_bypassed   = false
decision_authority        = NONE
execution_effect          = NONE
market_fetch              = false
fixed_timeout             = false
symbol_only_join          = false
ready_mutation            = false
paper_mutation            = false
telegram_mutation         = false
be_mutation               = false
live_order_change         = false
```

## Blocker adjudication

| Initial blocker | Cohort | Converted READY | Rate | Median conversion | Classification |
|---|---:|---:|---:|---:|---|
| CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE | 1,622 | 332 | 20.47% | 9.90 min | **EXPECTED_WAIT** |
| MICRO_INVALIDATION_NOT_ACCEPTED_AS_FINAL_ENTRY_STOP | 3,216 | 414 | 12.87% | 46.31 min | **PROTECTIVE** |
| GEOMETRY_NOT_ENTRYABLE | 1,532 | 168 | 10.97% | 106.96 min | **PROTECTIVE** |
| STRUCTURAL_RETEST_REQUIRED | 5,298 | 144 | 2.72% | 182.81 min | **EXPECTED_WAIT** |
| THESIS_15M_INVALIDATED | 18 | 4 | 22.22% | 495.09 min | **PROTECTIVE** |
| PHASE3_GEOMETRY_INCOMPLETE | 14 | 1 | 7.14% | 615.73 min | **EXPECTED_WAIT** |
| PRE_ACTIVATION_GENERATION_NO_RETROACTIVE_ENTRY | 4 | 0 | 0% | n/a | **PROTECTIVE** |

No initial research cohort in this snapshot is classified
`SEMANTIC_DEFECT` or `OVERBLOCKING`.

## 1. CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE — EXPECTED_WAIT

Evidence:

```text
cohort                         = 1,622
converted READY                = 332
conversion rate                = 20.47%
median conversion time         = 9.90 min
blocker-changed records        = 765
reappeared events              = 74
last blocker before READY      = 513
direct transition to READY     = 541
```

This behaves as a synchronization / owner-availability wait rather than a
permanent rejection. The short median conversion time is consistent with an
expected lifecycle wait.

Removing it would risk owner ambiguity without evidence that the wait itself is
harmful.

## 2. MICRO_INVALIDATION_NOT_ACCEPTED_AS_FINAL_ENTRY_STOP — PROTECTIVE

The entry-policy code explicitly rejects using a micro invalidation as the final
entry stop when the Phase3 disposition or micro guard is not acceptable.

Current evidence:

```text
cohort                         = 3,216
converted READY                = 414
conversion rate                = 12.87%
median conversion time         = 46.31 min
last blocker before READY      = 227
direct transition to READY     = 247
```

Exact Phase10C -> Signal Dev joins currently contain 219 PAPER rows from this
initial blocker. Among the economically terminal rows that can be scored:

```text
CLOSED_TP1                     = 55
CLOSED_PRE_TP1_FAILURE         = 96
CLOSED_INVALID                 = 40
economic TP1 rate              = 28.80%
```

The blocker is not preventing eventual conversion. It forces the system to wait
for a defensible structural stop instead of accepting a micro stop as final
risk geometry.

Classification: **PROTECTIVE**.

## 3. GEOMETRY_NOT_ENTRYABLE — PROTECTIVE

Current evidence:

```text
cohort                         = 1,532
converted READY                = 168
conversion rate                = 10.97%
median conversion time         = 106.96 min
blocker-changed records        = 1,146
reappeared events              = 138
```

The transition graph is highly dynamic:

```text
GEOMETRY_NOT_ENTRYABLE
    <-> FRESH_5M_REQUALIFICATION_REQUIRED
    -> STRUCTURAL_RETEST_REQUIRED
    -> OBSERVATION_INACTIVE
    -> CANONICAL_READY
```

This is evidence of requalification, not a frozen blacklist.

Exact converted PAPER rows with terminal economic outcomes show:

```text
TP1                             = 22
PRE_TP1_FAILURE                 = 34
INVALID                         = 21
economic TP1 rate               = 28.57%
```

A missing/invalid entry geometry should remain a blocker until a new causal
setup produces acceptable geometry.

Classification: **PROTECTIVE**.

## 4. STRUCTURAL_RETEST_REQUIRED — EXPECTED_WAIT, NOT PROVEN OVERBLOCKING

This is the main PR-D focus.

Current evidence:

```text
cohort                         = 5,298
converted READY                = 144
conversion rate                = 2.718%
median conversion time         = 182.81 min
blocker-changed records        = 1,609
reappeared events              = 270
ever hard-blocked              = 51
direct transition to READY     = 40
last blocker before READY      = 34
```

Major transitions include:

```text
STRUCTURAL_RETEST_REQUIRED -> OBSERVATION_INACTIVE
STRUCTURAL_RETEST_REQUIRED -> FRESH_5M_REQUALIFICATION_REQUIRED
STRUCTURAL_RETEST_REQUIRED -> GEOMETRY_NOT_ENTRYABLE
STRUCTURAL_RETEST_REQUIRED -> MICRO_INVALIDATION_NOT_ACCEPTED_AS_FINAL_ENTRY_STOP
STRUCTURAL_RETEST_REQUIRED -> CANONICAL_READY
```

This means the blocker does not create a dead-end state. Opportunities either:

1. disappear from the current set;
2. move into a fresh requalification state;
3. move into another geometry/risk state;
4. or eventually become READY.

### Downstream quality after successful requalification

106 Signal Dev PAPER rows currently join exactly to opportunities whose initial
Phase10C blocker was `STRUCTURAL_RETEST_REQUIRED`.

Economically scorable subset:

```text
CLOSED_TP1                     = 29
CLOSED_PRE_TP1_FAILURE         = 33
CLOSED_INVALID                 = 30
economic terminal denominator  = 92
economic TP1 rate              = 31.52%
```

The converted subset is therefore not obviously degraded relative to the
broader Signal Dev baseline.

### Critical limitation

Phase10C conversion evidence records whether a blocked opportunity later
becomes READY. It does **not** record forward market MFE/MAE for every
opportunity that never becomes READY.

The current FAST market-mover false-negative tracker cannot fill that gap for
this question: in the exact opportunity-ID intersection reviewed here, all 28
`STRUCTURAL_RETEST_REQUIRED` rows present in that tracker were already
converted READY rows. It provides no never-READY control for this blocker.

Therefore:

```text
low conversion rate != proof of overblocking
high missed-mover rate = NOT AVAILABLE for never-READY Phase10C cohort
semantic defect         = NOT OBSERVED
dead lifecycle           = NOT OBSERVED
```

Current classification: **EXPECTED_WAIT**.

A future claim of `OVERBLOCKING` requires exact-ID forward outcome tracking for
the never-READY blocked cohort, not conversion rate alone.

## 5. THESIS_15M_INVALIDATED — PROTECTIVE

```text
cohort                         = 18
converted READY                = 4
conversion rate                = 22.22%
median conversion time         = 495.09 min
```

The code treats the invalidated 15M thesis as a wait-for-reset state rather than
a permanent symbol blacklist.

The long median conversion delay is consistent with the need for a new
structural thesis. Four rows eventually reconverted, showing that reset is
possible.

Classification: **PROTECTIVE**.

## 6. PHASE3_GEOMETRY_INCOMPLETE — EXPECTED_WAIT

```text
cohort                         = 14
converted READY                = 1
conversion rate                = 7.14%
median conversion time         = 615.73 min
```

The state is explicitly generated when `phase3_geometry_complete` is false.
This is not evidence that data is corrupt; it means the required geometry has
not completed.

Sample size is small. No threshold change is justified.

Classification: **EXPECTED_WAIT** with low confidence due small N.

## 7. PRE_ACTIVATION_GENERATION_NO_RETROACTIVE_ENTRY — PROTECTIVE

```text
cohort                         = 4
converted READY                = 0
```

This exists to preserve causal provenance: a generation created before the
activation watermark must not be retroactively turned into a new entry.

Zero conversion is expected behavior, not a failure.

Classification: **PROTECTIVE**.

## Hard-block interpretation

Two hard-block classes are relevant in the continuation history.

### ACTIVE_CANONICAL_SYMBOL_OWNER_EXISTS

Current continuation snapshot has one active hard-blocked opportunity with this
root reason.

This preserves the one-owner-per-symbol arbitration invariant.

Classification: **PROTECTIVE**.

### CANONICAL_LANE_EVIDENCE_IGNORED_UNVERIFIED

The blocker taxonomy marks this as `FIX_REQUIRED`. It denotes failed integrity
verification of canonical lane evidence, not a market-quality wait.

Classification when present: **DATA_DEFECT**.

It must be repaired at provenance/integrity level, never bypassed as an entry
shortcut.

## Why no blocker is classified OVERBLOCKING today

To call a blocker excessive, the system must show something like:

```text
blocked at time T
+
never reached READY
+
causal market path after T
+
high clean +4/+8 capture potential
+
acceptable MAE / structural risk
+
enough independent samples
```

The current Phase10C dataset has the first two elements but not the complete
forward market path for the never-READY cohort.

The correct decision is therefore to preserve current gates rather than infer
overblocking from a low conversion rate.

## Binance execution boundary check

Current Binance Spot documentation continues to distinguish exchange order
state and executed quantity from strategy-side research state. PR-D does not
change any exchange order, execution status, quantity, or BE contract.

This review remains entirely upstream of execution.

## Final disposition

```text
CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE = EXPECTED_WAIT
MICRO_INVALIDATION_NOT_ACCEPTED_AS_FINAL_ENTRY_STOP = PROTECTIVE
GEOMETRY_NOT_ENTRYABLE = PROTECTIVE
STRUCTURAL_RETEST_REQUIRED = EXPECTED_WAIT
THESIS_15M_INVALIDATED = PROTECTIVE
PHASE3_GEOMETRY_INCOMPLETE = EXPECTED_WAIT
PRE_ACTIVATION_GENERATION_NO_RETROACTIVE_ENTRY = PROTECTIVE

ACTIVE_CANONICAL_SYMBOL_OWNER_EXISTS = PROTECTIVE
CANONICAL_LANE_EVIDENCE_IGNORED_UNVERIFIED = DATA_DEFECT

CONFIRMED_OVERBLOCKING = NONE
CONFIRMED_SEMANTIC_DEFECT = NONE
GLOBAL_THRESHOLD_RELAXATION = NO
READY_MUTATION = NO
PAPER_MUTATION = NO
BE_MUTATION = NO
LIVE_MUTATION = NO

FINAL_STATUS = PASS_PR_D_PHASE10C_BLOCKER_CLASSIFICATION_NO_POLICY_CHANGE
```
