# Spot V4 — Binance Spot Taker Flow Evidence V1

Status: **SOURCE VALIDATED / RESEARCH ONLY / NO PRODUCTION PROMOTION**

Date: **2026-10-05**

Plan dependencies:

- `docs/plans/SPOT_V4_ASSET_INTELLIGENCE_CONTEXT_V1_20261003.md`
- `docs/plans/SPOT_V4_SECTOR_ROTATION_INTELLIGENCE_V1_20261003.md`
- `docs/plans/SPOT_V4_PRIMARY_OBJECTIVE_RESEARCH_ROADMAP_V1_20261002.md`
- `SOP-ANALISIS-CRYPTO-v2.1.md`

## 1. Purpose

This tranche implements the bounded research contract documented as:

```text
BINANCE_SPOT_TAKER_FLOW_EVIDENCE_V1
```

It standardizes Spot taker-aggression evidence already present in Binance kline
data and existing BS collectors. It does not create a second market-data owner,
scanner, trading engine, or execution path.

Core semantic boundary:

```text
taker aggression / imbalance
!= literal net capital inflow/outflow
!= BUY / SELL authority
```

## 2. Reuse-first source

The implementation consumes existing closed Binance Spot 5m kline fields:

```text
quote_volume
taker_buy_quote
open_time
close_time
```

Derived windows:

```text
5m  = 1 closed 5m bar
15m = 3 closed 5m bars
30m = 6 closed 5m bars
1h  = 12 closed 5m bars
```

No extra 15m/30m/1h network request is required for the standardized evidence.

## 3. Formula contract

```text
taker_sell_quote
= quote_volume - taker_buy_quote

taker_delta_quote
= taker_buy_quote - taker_sell_quote
= 2 * taker_buy_quote - quote_volume

taker_buy_ratio
= taker_buy_quote / quote_volume

taker_imbalance_pct
= 2 * taker_buy_ratio - 1
```

Raw USDT delta is retained for observability. Cross-symbol comparison uses
normalized imbalance/acceleration rather than raw notional.

## 4. Evidence output

Per symbol:

```text
windows:
  5m / 15m / 30m / 1h

acceleration:
  imbalance_5m_vs_15m
  imbalance_15m_vs_30m
  imbalance_30m_vs_1h
  imbalance_slope_last_1h
  delta_quote_slope_last_1h

persistence:
  positive_flow_bars
  negative_flow_bars
  neutral_flow_bars
  flow_sign_changes

transition:
  BUY_AGGRESSION
  SELL_AGGRESSION
  TURNING_BUY_AGGRESSION
  TURNING_SELL_AGGRESSION
  NEUTRAL
  MIXED_UNCALIBRATED
```

Strong-state thresholds remain deliberately uncalibrated.

## 5. Cross-sectional research overlay

The helper also produces:

```text
imbalance_5m_percentile
imbalance_15m_percentile
acceleration_percentile
rotation_rank
```

Initial `rotation_rank` method is explicit and bounded:

```text
IMBALANCE_ACCELERATION_5M_MINUS_15M_DESC_V1
```

This is research telemetry only. No composite BUY score exists.

## 6. SOP Analysis Data Packet integration

`scripts/spot_v4_sop_analysis_data_packet_v2.py` now reuses its already-fetched
`tech_bars["5m"]` to add:

```text
flow_positioning.spot.taker_flow_v1
```

The flow module filters to fully closed bars at/before its causal cutoff.

No additional Binance request is introduced by this integration.

## 7. Safety boundary

```text
decision_authority = NONE
execution_effect = NONE
automatic_promotion = false

changes_admission = false
changes_score = false
changes_lane = false
changes_strategy = false
changes_profile = false
changes_entry = false
changes_qualification = false
changes_target_exit = false

READY mutation = false
PAPER mutation = false
Telegram mutation = false
BE mutation = false
LIVE order change = false

new scheduler = false
new market request = false
runtime deployment = NONE in this source tranche
```

## 8. Source files

```text
screener_v33/spot_v4/binance_spot_taker_flow_evidence_v1.py
scripts/spot_v4_sop_analysis_data_packet_v2.py
tests/test_spot_v4_binance_spot_taker_flow_evidence_v1.py
.github/workflows/spot-taker-flow-evidence-v1.yml
```

## 9. Validation result

Targeted GitHub CI:

```text
workflow = Spot Taker Flow Evidence V1
Python = 3.12
py_compile = PASS
focused pytest = 16 / 16 PASS
test runtime = 0.80s

covered:
- exact taker-flow formula
- 5m/15m/30m/1h same-source derivation
- future/open-bar exclusion
- invalid taker-buy > quote fail-closed
- turning-buy research transition
- normalized cross-sectional rank vs raw notional
- cross-section causal cutoff mismatch fail-closed
- decision-authority mutation rejection
- existing SOP Analysis Data Packet V2 regression
```

Repository gates:

```text
Documentation Sync = PASS
Canonical Governance = PENDING FINAL HEAD RECHECK
runtime production mutation = NONE
```

The source tranche is validated for research use only. It is not promoted to
BS decision authority and is not deployed into the active production runtime.

## 10. Next research gate

After source validation, the next bounded question is whether:

```text
TURNING_BUY_AGGRESSION
+ improving RS
+ valid causal structure
+ RVOL / participation
+ remaining room
+ anti-chase valid
```

separates future move quality from the same BS opportunity baseline.

Evaluation must use exact causal identity and independent forward evidence,
including MFE/MAE, +4/+8/+10, TP1-first/STOP-first and time-to-move.

No same-cohort threshold tuning is allowed.
