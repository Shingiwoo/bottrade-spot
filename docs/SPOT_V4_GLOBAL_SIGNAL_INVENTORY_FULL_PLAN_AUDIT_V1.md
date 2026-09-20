# Spot V4 — Global Signal Inventory + Full-Plan Integrity Audit V1

Status: **COMPLETE / RESEARCH BASELINE FROZEN / NO RUNTIME MUTATION**

Date: 2026-09-20

Baseline:

```text
main@b1ff47bd36901ecf49deeac6f6f1052e8c1cccae
```

## 1. Purpose

P2 Profile Discovery V3 must not be scoped only to `CONTINUATION_V4`.

The current BS has distinct signal/evidence layers:

```text
CANONICAL MSP SIGNAL LEDGER
├─ CONTINUATION_V4
└─ MACRO_SCALP_V1

STRATEGY MATRIX RESEARCH
├─ FAST / MEDIUM / SWING cells
├─ Promotion Arbitrator
├─ P3/P4 causal owner + planner
├─ P12 Final Qualification
└─ Final Signal Contract V2
```

These layers are related but are not interchangeable denominators.

The same detection may exist in Strategy Matrix → P3/P4 → P12 → final
contract. Cross-layer counts must therefore not be summed as independent
opportunities.

## 2. External and runtime verification

Before this audit:

- Git `origin/main` and control repo were both
  `b1ff47bd36901ecf49deeac6f6f1052e8c1cccae` and clean.
- Runtime hashes for `screener_v33/smc.py`,
  `screener_v33/spot_v4/multi_strategy_paper.py`, and
  `screener_v33/client.py` matched Git main.
- Official Binance Spot REST documentation was re-checked. `GET /api/v3/klines`
  continues to expose independent `startTime` / `endTime` request bounds and a
  kline close-time field. Existing replay closed-candle integrity rules remain
  valid.
- No service restart or runtime mutation was performed.

## 3. Audit contract

Full-plan audit for LONG Spot research uses:

```text
entry > 0
stop > 0
stop < actual plan entry
targets exist
target ladder strictly increasing
TP1 > actual plan entry

current research target contract:
TP1_DISTANCE_PCT >= max(4%, 2 * structural_risk_pct)
```

Two classes are deliberately separated:

```text
CORE GEOMETRY
entry / stop / target shape

CURRENT RESEARCH TARGET CONTRACT
TP1 edge and 2R minimum
```

A row that fails this audit is not automatically a bad strategy. It becomes
plan-integrity failure-decomposition input.

## 4. Ownership namespaces

### 4.1 CANONICAL_MSP_SIGNAL

Source:

```text
research/spot_v4_multi_strategy_paper_v1/signals/
```

Current inventory:

```text
TOTAL = 370

CONTINUATION_V4 = 161
MACRO_SCALP_V1  = 209
```

Macro versions:

```text
1.1.0-paper = 43
1.2.0-paper = 166
```

### 4.2 STRATEGY_MATRIX_CELL

Source:

```text
research/spot_v4_strategy_matrix_shadow_v1/latest_summary.json
```

The summary currently covers:

```text
BUY_ALL registrations = 791
matrix cells           = 14
```

Cell hit rates are detection-to-movement research evidence. They are not
trading win rate and they are not full-plan outcome evidence.

### 4.3 STRATEGY_MATRIX_P3P4_ROUTE

Source:

```text
research/spot_v4_p3_p4_shadow_intake_v1/latest.json
```

This layer provides causal owner routes and row-level planner artifacts when
the route has matured far enough.

### 4.4 STRATEGY_MATRIX_FINAL_CONTRACT

Source:

```text
research/spot_v4_final_signal_contract_v2/latest.json
```

This is the current Strategy Matrix PAPER READY full-plan contract layer.

## 5. Canonical MSP full-plan result

```text
signals                  = 370
full-plan PASS           = 167
full-plan FAIL           = 203
PASS rate                = 45.14%

core geometry PASS       = 357
core geometry FAIL       = 13

TP1 contract PASS        = 177
TP1 contract FAIL        = 193
```

Primary failure counts:

```text
TP1_BELOW_CURRENT_RESEARCH_CONTRACT = 193
STOP_NOT_BELOW_ENTRY                = 12
TP1_NOT_ABOVE_ENTRY                 = 1
```

### 5.1 CONTINUATION_V4

```text
total                     = 161
core geometry PASS        = 161
full-plan PASS            = 102
full-plan FAIL            = 59
full-plan PASS rate       = 63.35%

TP1 contract shortfall    = 59
```

The 59 rows are not automatically rejected as continuation opportunities.
They cannot serve as valid full-plan positive controls under the current
entry/SL/TP contract until plan geometry is corrected or explicitly classified
as legacy evidence.

### 5.2 MACRO_SCALP_V1

```text
total                     = 209
core geometry PASS        = 196
core geometry FAIL        = 13
full-plan PASS            = 65
full-plan FAIL            = 144
full-plan PASS rate       = 31.10%

TP1 contract shortfall    = 134
STOP_NOT_BELOW_ENTRY      = 12
TP1_NOT_ABOVE_ENTRY       = 1
```

Version split:

```text
MACRO_SCALP_V1@1.1.0-paper
  total              = 43
  full-plan PASS     = 0
  full-plan FAIL     = 43

MACRO_SCALP_V1@1.2.0-paper
  total              = 166
  full-plan PASS     = 65
  full-plan FAIL     = 101
  PASS rate          = 39.16%
```

The old 1.1 cohort is legacy evidence and must not be mixed with 1.2 positive
controls as if both had the same plan contract.

## 6. Strategy Matrix global inventory

| Cell | Registry | Qualified | +4% movement | P3/P4 routes | Full-plan pass | Reviewable | Final contracts |
|---|---|---:|---:|---:|---:|---:|---:|
| FAST_BREAKOUT | WAIT_SAMPLE | 60 | 75.00% | 0 | 0 | 0 | 0 |
| FAST_MOMENTUM | PROMOTION_CANDIDATE | 148 | 62.16% | 76 | 19 | 4 | 4 |
| FAST_PULLBACK | VALIDATION | 102 | 42.16% | 0 | 0 | 0 | 0 |
| FAST_REVERSAL_EXHAUSTION | EVIDENCE_MISSING | 0 | — | 0 | 0 | 0 | 0 |
| MEDIUM_BREAKOUT | WAIT_SAMPLE | 64 | 62.50% | 0 | 0 | 0 | 0 |
| MEDIUM_MOMENTUM | PROMOTION_CANDIDATE | 200 | 58.50% | 21 | 6 | 1 | 1 |
| MEDIUM_PULLBACK | VALIDATION | 110 | 39.09% | 0 | 0 | 0 | 0 |
| MEDIUM_REVERSAL_EXHAUSTION | EVIDENCE_MISSING | 0 | — | 0 | 0 | 0 | 0 |
| MEDIUM_TREND_FOLLOWING | PROMOTION_CANDIDATE | 167 | 52.10% | 30 | 8 | 5 | 0 |
| SWING_BREAKOUT | WAIT_SAMPLE | 66 | 53.03% | 0 | 0 | 0 | 0 |
| SWING_MOMENTUM | PROMOTION_CANDIDATE | 182 | 60.44% | 15 | 4 | 0 | 0 |
| SWING_PULLBACK | VALIDATION | 61 | 45.90% | 0 | 0 | 0 | 0 |
| SWING_REVERSAL_RECLAIM | EVIDENCE_MISSING | 0 | — | 0 | 0 | 0 | 0 |
| SWING_TREND_FOLLOWING | VALIDATION | 140 | 52.14% | 0 | 0 | 0 | 0 |

Important:

```text
+4% movement hit rate
!=
full-plan trade win rate
```

For cells without row-level planner artifacts, the matrix summary is useful for
hypothesis discovery but cannot yet validate entry/SL/TP coherence.

## 7. P3/P4 planner integrity

Current P3/P4 route inventory:

```text
routes                         = 144
UPSTREAM_BLOCKED               = 107
WAIT_PLANNER_EVIDENCE          = 23
WAIT_SWING_TIMING_EVIDENCE     = 4
REVIEWABLE                     = 10
```

Planner availability:

```text
planner artifact available     = 37
no full-plan evidence yet      = 107

available planner full-plan:
PASS                           = 37
FAIL                           = 0
```

Reviewable subset:

```text
reviewable                     = 10
reviewable with planner        = 10
reviewable full-plan PASS      = 10
```

By cell, full-plan PASS planner artifacts:

```text
FAST_MOMENTUM           = 19
MEDIUM_MOMENTUM         = 6
MEDIUM_TREND_FOLLOWING  = 8
SWING_MOMENTUM          = 4
```

The 107 rows with no planner are `NO_FULL_PLAN_EVIDENCE_YET`, not failed
trades.

## 8. Final Signal Contract V2 integrity

Current final Strategy Matrix PAPER contracts:

```text
canonical READY PAPER contracts = 5
full-plan PASS                  = 5
full-plan FAIL                  = 0
```

Ownership:

```text
FAST_MOMENTUM   = 4
MEDIUM_MOMENTUM = 1
```

All five satisfy the audited entry/stop/target geometry and current
`max(4%,2R)` TP1 contract.

This is the cleanest current row-level full-plan evidence from Strategy Matrix,
but N=5 is not enough to infer a universal Momentum profile.

## 9. Implications for P2 Profile Discovery V3

The next profile-discovery dataset must be multi-source and ownership-aware.

### 9.1 Positive-control pool

A row may be treated as a **full-plan positive-control candidate** only when:

```text
full-plan integrity = PASS
entry / stop / target belong to the same plan
point-in-time provenance is available
strategy/lane ownership is preserved
```

Immediate sources:

```text
MSP canonical full-plan PASS             = 167
P3/P4 planner full-plan PASS              = 37
Strategy Matrix final contracts PASS      = 5
```

These numbers are not summed into 209 independent trades because downstream
Strategy Matrix layers overlap.

### 9.2 Defect pool

```text
MSP plan-integrity defect pool = 203
```

This pool is valid for failure decomposition:

```text
ENTRY_GEOMETRY_DEFECT
TARGET_GEOMETRY_DEFECT
INVALIDATION_GEOMETRY_DEFECT
ALT_PROFILE
MANAGEMENT_PROFILE
PROFILE_BLOCKER
UNRESOLVED
```

It must not become a global strategy blacklist.

### 9.3 Strategy Matrix discovery

All 14 cells remain part of the global inventory.

However:

- cells with aggregate-only evidence cannot yet be evaluated as complete trade
  plans;
- P3/P4 row-level evidence currently exists only for promotion-candidate
  continuation families;
- reversal cells still have explicit evidence gaps;
- breakout/pullback cells may have useful movement evidence but need a
  row-level causal full-plan bridge before profile promotion.

## 10. Dataset architecture for the next step

P2 V3 should create a row-level feature matrix with a namespace key:

```text
evidence_namespace
owner_identity
strategy_id / strategy_family
strategy_version
lane
matrix_cell
detection_id / generation_id / signal_id
decision_at
```

Then causal point-in-time features:

```text
15M thesis structure
5M execution structure
alternating ZigZag HH/HL/LH/LL
market context
generation age / delay
anti-chase
actual entry
structural invalidation
risk
TP1 = max(4%,2R)
target ladder
resistance/liquidity context
impulse phase
```

Outcome must be joined only after the feature snapshot is frozen.

## 11. What this audit does not conclude

This audit does not say:

- `MACRO_SCALP_V1` is bad because only 65/209 historical rows satisfy today's
  full-plan research contract;
- `FAST_BREAKOUT` is superior because its aggregate +4% movement rate is 75%;
- all 167 MSP PASS rows are independent positive controls;
- the five final Momentum contracts prove a Momentum production profile;
- the 203 defects should be blocked.

Those would exceed the evidence.

## 12. Frozen evidence

Research implementation:

```text
research/spot_v4_global_signal_inventory_full_plan_audit_v1.py
```

Machine-readable snapshot:

```text
research/fixtures/spot_v4_global_signal_inventory_full_plan_audit_v1.json

semantic snapshot SHA256:
ac3ac5d237ae5bddac09ed860f16148b8f8b333da61e37024c50182757965ea7

file SHA256:
f56a2d4d03d33444b6f399300734398d651155cd281ca5fb7eb0cec1ae11a3a4
```

Script SHA256 before closeout:

```text
83766575323bbdcceca7cc6cb7e6064212267341e855884f5f1e0011a96b3426
```

## 13. Next gate

The immediate next stage is:

```text
P2 V3.1
MULTI-STRATEGY POINT-IN-TIME FULL-PLAN DATASET FREEZE
```

Priority is not to create a new classifier yet.

First:

1. normalize ownership and identity across MSP and Strategy Matrix;
2. select only same-plan entry/SL/TP rows for full-plan controls;
3. retain plan-defect rows separately for failure decomposition;
4. reconstruct causal point-in-time features;
5. freeze the matrix before outcome-driven profile discovery.

## 14. Safety

```text
AUTHORITY                = RESEARCH_ONLY
RUNTIME_MUTATION         = NO
STRATEGY_MUTATION        = NO
READY_MUTATION           = NO
TELEGRAM_MUTATION        = NO
PAPER_EXECUTION_MUTATION = NO
LIVE_ORDER_CHANGE        = NO
BE_AUTHORITY_CHANGE      = NO
SERVICE_RESTART          = NO
RUNTIME_DEPLOY           = NO

P3_IMPLEMENTATION_ALLOWED = NO
```
