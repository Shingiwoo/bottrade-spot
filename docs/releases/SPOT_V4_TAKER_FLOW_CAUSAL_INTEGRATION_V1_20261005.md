# Spot V4 — Taker Flow Causal Integration V1

Status: **SOURCE VALIDATED / RESEARCH ONLY / NO PRODUCTION PROMOTION**

Date: **2026-10-05**

Base capability:

- `BINANCE_SPOT_TAKER_FLOW_EVIDENCE_V1@1.0.0`
- `SPOT_V4_CAUSAL_FEATURE_SNAPSHOT_V1@1.1.0`
- `SOP_ANALYSIS_DATA_PACKET_V2@2.2.0`

## 1. Purpose

This tranche binds the validated Binance Spot taker-flow evidence into the
existing causal feature snapshot used for research.

The objective is to make future outcome evaluation possible with the same exact
decision identity and cutoff already used by the BS causal research chain.

It does **not** create a new market-data collector, signal, gate, score or
trading owner.

## 2. New causal evidence path

```text
existing historical coin_bars["5M"]
        |
        v
closed_bars_at(decision_at)
        |
        v
BINANCE_SPOT_TAKER_FLOW_EVIDENCE_V1
        |
        v
SPOT_V4_CAUSAL_FEATURE_SNAPSHOT_V1@1.1.0
spot_taker_flow_evidence
        |
        v
future research evaluator / independent holdout
```

No current-market replacement is allowed for a historical decision.

## 3. Exact identity

The flow evidence is embedded inside the same causal snapshot identity:

```text
signal_id
opportunity_id
generation_id
plan_hash
symbol
decision_at
```

The flow evidence itself carries:

```text
source_snapshot_id
source_bar_close
decision_at
observed_at
closed_bar_only = true
future_data_read = false
```

For this integration:

```text
flow.provenance.decision_at
= feature_snapshot.decision.decision_at

flow.provenance.observed_at
= feature_snapshot.decision.decision_at
```

Any symbol, authority or cutoff drift fails validation.

## 4. Schema change

Causal Feature Snapshot:

```text
before = 1.0.0
after  = 1.1.0
```

Added:

```text
spot_taker_flow_evidence:
  model = BINANCE_SPOT_TAKER_FLOW_EVIDENCE_V1
  windows:
    5m
    15m
    30m
    1h
  acceleration
  persistence
  transition
  provenance
```

SOP compatibility pointer is updated from:

```text
SOP_ANALYSIS_DATA_PACKET_V2@2.1.0
```

to:

```text
SOP_ANALYSIS_DATA_PACKET_V2@2.2.0
```

and maps:

```text
flow_positioning.spot.taker_flow_v1
-> spot_taker_flow_evidence
```

## 5. Fail-closed rules

Validation rejects:

```text
flow evidence missing
flow symbol != causal snapshot symbol
flow decision cutoff != causal decision_at
flow observed_at != causal decision_at
flow decision_authority != NONE
flow new_market_request != false
future/open 5m bar usage
```

## 6. Research interpretation

The purpose of this change is **measurement**, not promotion.

External microstructure research supports treating order-flow imbalance as a
short-horizon price-impact variable, while recent crypto evidence also shows
that apparent predictability may weaken or reverse as samples expand.
Therefore this project must test incremental value instead of assuming
predictive edge.

The next research hypothesis remains:

```text
TURNING_BUY_AGGRESSION
+ improving RS
+ valid causal structure
+ participation / RVOL
+ remaining room
+ anti-chase valid
```

versus the same BS opportunity baseline.

## 7. Safety contract

```text
decision_authority = NONE
execution_effect = NONE
automatic_promotion = false

new market request = false
new scheduler = false

Discovery mutation = NO
Opportunity mutation = NO
Lane mutation = NO
Strategy/Profile mutation = NO
Entry mutation = NO
Qualification mutation = NO
Target/Exit mutation = NO
READY mutation = NO
PAPER mutation = NO
Telegram mutation = NO
BE mutation = NO
LIVE mutation = NO
```

## 8. Files

```text
screener_v33/spot_v4/causal_feature_snapshot_v1.py
tests/test_spot_v4_causal_feature_snapshot_v1.py
.github/workflows/spot-taker-flow-evidence-v1.yml
```

## 9. Validation result

Final targeted CI on the causal-integration head:

```text
py_compile = PASS

focused pytest = 22 / 22 PASS
covered:
- Binance Spot taker-flow evidence
- Causal Feature Snapshot V1.1
- SOP Analysis Data Packet V2 regression

Canonical Governance = PASS
Documentation Sync = PASS
```

Additional causal acceptance:

```text
closed 5m only = PASS
future/open 5m exclusion = PASS
flow symbol identity binding = PASS
flow decision_at binding = PASS
flow observed_at binding = PASS
decision_authority NONE = PASS
new_market_request false = PASS
```

Production runtime deployment remains outside this tranche.

## 10. Next bounded engineering task

After this causal integration is validated, implement:

```text
SPOT_V4_TAKER_FLOW_FORWARD_EVALUATOR_V1
```

The evaluator must consume frozen causal snapshot + exact outcome infrastructure
and report, without threshold tuning:

```text
cohort count
flow-state count
TURNING_BUY vs control
MFE 2h / 6h / 12h
MAE 2h / 6h / 12h
+4 / +8 / +10 hit rate
TP1_FIRST / STOP_FIRST
time-to-+4
RS/structure interaction
liquidity / lane / strategy decomposition
```

No promotion review before an independent forward cohort reaches its declared
gate.
