# SPOT V4 — F1 A3.0 Causal Feature Snapshot V1

Date: 2026-09-25

Status: **DEPLOYED_RESEARCH_ONLY / RUNTIME_PARITY_PASS / POSTDEPLOY_SMOKE_PASS**

Parent contracts:

```text
A1 = SPOT_V4_ANALYTICAL_HORIZON_CONTRACT
A2 = SPOT_V4_MULTI_HORIZON_OUTCOME_DATASET_V1
SOP compatibility = SOP_ANALYSIS_DATA_PACKET_V2@2.1.0
```

## Purpose

F1 freezes the evidence that was actually knowable at a Canonical READY
`decision_at` before A3 Expected Move is allowed to inspect A2 outcomes.

F1 is not an Expected Move model and has no trading authority.

```text
decision_at
  -> feature_cutoff_at
  -> CAUSAL FEATURE SNAPSHOT
```

## Causal boundary

Every fetched market bar must satisfy:

```text
bar.close_time <= decision_at
```

Every carried canonical observation with its own timestamp must satisfy:

```text
source_observed_at <= decision_at
```

A violation fails closed. F1 does not read A2 outcomes, PAPER lifecycle,
Telegram state, or a current-market replacement for missing historical
evidence.

## Feature coverage

F1 records mechanical evidence, not final reasoning:

- W1 / D1 / 12H / 8H / 6H / 4H / 1H / 15M / 5M closed-bar features;
- EMA13 / EMA21 / EMA50, RSI14, ATR14;
- HH/HL/LH/LL inputs and BOS/reclaim inputs;
- EMA13 acceptance inputs;
- range / volatility and rVol / taker inputs;
- BTC-relative returns at 15m / 1h / 4h / 24h;
- 24h / 7d / 30d structural room;
- frozen Canonical READY market context and point-in-time liquidity;
- Fresh Rotation source provenance when present;
- contract-version provenance.

Final CHoCH/BOS interpretation, candidate stage, magnitude, target, strategy,
profile, and Expected Move remain unset.

Historical order-book state and historical broad-market breadth are explicit
`UNAVAILABLE` unless a causal source exists. They are not reconstructed from
the current market.

## Identity

Each snapshot preserves:

```text
signal_id
opportunity_id
generation_id
plan_hash
symbol
decision_at
feature_cutoff_at
feature_snapshot_sha256
```

## SOP V2 compatibility

F1 is designed so its mechanical fields can later populate or supplement the
causal sections of `SOP_ANALYSIS_DATA_PACKET_V2`:

```text
candidate_stage_inputs
technical_smc
relative_strength_vs_btc
magnitude/room inputs
target structural inputs
```

This does not transfer reasoning authority to F1.

## Verification

Source branch:

```text
research/f1-causal-feature-snapshot-v1-20260925
base = 9ee9db83d2f8d3287a7db58216e8d8c1e77383ab
```

Targeted equivalent tests on VPS:

```text
python compile = PASS
4 / 4 causal invariant tests = PASS
```

The VPS image does not currently contain the `pytest` package, so the same
four dependency-free test functions were imported and executed directly.
This is an environment limitation, not a source failure.

Real Binance Spot smoke against the current Canonical READY feed:

```text
source READY signals = 307
lane-valid eligible anchors = 153
historical lane=null excluded = 154
bounded smoke processed = 3
snapshot rows = 3
unique symbols = 3
errors = 0
future_data_read = false
outcome_source_read = false
decision_authority = NONE
```

The first smoke row also verified:

```text
feature_cutoff_at < decision_at
all requested timeframes available
strategy = null
profile = null
```

as required by current Unified BS authority.

## Safety

```text
DECISION_AUTHORITY  = NONE
AUTOMATIC_PROMOTION = NO
READY_MUTATION       = NO
PAPER_MUTATION       = NO
TELEGRAM_MUTATION    = NO
BE_MUTATION          = NO
LIVE_ORDER_CHANGE    = NO
NEW_TIMER            = NO
SERVICE_RESTART      = NO
```

## Promotion boundary

F1 may become an input to A3.1 only after exact Git/runtime provenance is
recorded. A3.1 must not use A2 outcome labels as input features. Outcome labels
remain evaluation/calibration data joined only after the F1 snapshot is frozen.


## Post-deploy closeout — 2026-09-25

Exact merged/deployed Git SHA:

```text
b21f686828be340b07cef5be2275fd3bd7a7da48
```

Runtime paths:

```text
/home/coin_screener_v4_0_0_rc1_1/app/screener_v33/spot_v4/causal_feature_snapshot_v1.py
/home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_causal_feature_snapshot_v1.py
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_causal_feature_snapshot_v1/deploy.receipt.txt
```

Runtime parity:

```text
model SHA256  = e3d8424166bedbea590ebfc7173f743858421e76cfcb1302b291812ba01a3cab
runner SHA256 = 05e54b209252fd2fe449d47d55737a107510f0adec8cb913be5f8389e6eee0bd
RUNTIME_HASH_PARITY = PASS
```

Post-deploy bounded collection:

```text
source READY signals = 307
eligible lane-valid anchors = 153
historical lane=null excluded = 154
processed = 3
snapshots = 3
unique symbols = 3
errors = 0
future_data_read = false
outcome_source_read = false
decision_authority = NONE
```

Operational effects remain zero:

```text
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
SERVICE_RESTART=NO
NEW_TIMER=NO
```

F1 is now available as a deployed research input for F2/A3.1. No automatic
full-cohort refresh or A3 Expected Move prediction is activated by this deploy.
