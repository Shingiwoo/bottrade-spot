# SPOT V4 — PR #560 Session 4 Causal A/B/C/D Replay

Date: 2026-10-03
Authority: RESEARCH_ONLY
Runtime deployment: NONE

## 1. Scope

Session 4 replays the research layers from PR #560 on a bounded causal cohort using the same opportunity identity and causal cutoff discipline.

Variants:

A = existing frozen owner plan
B = A analytical stack + TV HH/HL 5/5 parent-child early inference
C = B + Trendline20 Close Body geometry
D = C + Swing HiLo20 reference/comparison

No variant changes canonical READY, PAPER, Telegram, BE, service, timer, or live-order authority.

## 2. Source and cohort freeze

Cohort source:

research/fixtures/spot_v4_p2_v3_1_point_in_time_full_plan_dataset_v1.json

Requested symbols:

- OPNUSDT
- INITUSDT
- DIAUSDT
- NOMUSDT
- SCRUSDT
- ENSOUSDT

Selection rule is frozen before outcome scoring:

EARLIEST_PLAN_BEARING_ROW_PER_SYMBOL_BY_OWNER_PLAN_DECISION_AT_TIE_CLUSTER_ID

The selection process reads only the point-in-time plan dataset and does not read any outcome dataset.

For each selected row:

scan_start = decision_anchor_at
scan_end = frozen owner plan decision_at
scan_clock = fully closed 5M bars

## 3. Screenshot parity boundary

The repository contains exact causal records for all six requested symbols. Those records are valid for bounded replay.

They are NOT automatically claimed to be the exact timestamp/window of the screenshots discussed with the user.

Therefore:

fixture_parity = NOT_CLAIMED_SCREENSHOT_PARITY

No screenshot timestamp is reconstructed from appearance or qualitative price annotations.

## 4. Causal data source

Preferred-source contract from the PR plan is preserved:

1. frozen Spot replay/provenance records for cohort identity;
2. Binance Spot public klines for missing raw historical candle windows;
3. no screenshot-only reconstruction.

Fetched raw timeframes:

- 5M
- 15M
- 1H
- 4H
- 1D

Every pivot/structure/trendline decision uses only fully closed bars <= the evaluated cutoff.

## 5. Variant freeze before outcome scoring

### A — baseline

Uses the frozen existing owner-plan geometry:

- decision_at
- entry_price
- invalidation_price
- TP1

### B — parent-child early inference

An early candidate is executable in the replay only when all are true:

- parent timeframe = 1H;
- candidate type = HL;
- state ends in 1H_HL_EARLY_VALIDATED;
- child = 15M;
- micro = 5M;
- current causal BS support/resistance is recomputed at that cutoff;
- current causal structural trade plan is complete;
- canonical BS room gate passes;
- no plan blocker exists;
- anti-chase does not classify CHASE.

The causal plan at the early cutoff is rebuilt from data available at that cutoff.

It does not borrow the later baseline SL/TP1.

### C — B + Trendline20

C requires all B conditions plus trendline health.

Trendline health is frozen as:

- no unresolved lower Trendline20 break on 15M or 5M; and
- at least one positive line-evidence state on 15M or 5M:
  - above lower trendline; or
  - upper break confirmed; or
  - upper retest hold.

No later candle may retroactively validate the entry cutoff.

### D — C + Swing HiLo20 reference

D requires C plus the 15M Swing HiLo20 reference being causally available.

D intentionally adds NO new numerical price threshold.

Reason:

TradingView Swing HiLo20 is still a structural roadmap comparator.
Canonical BS ATR-zones remain the safety, maturity, risk and invalidation owner.

This prevents tuning a new SnR threshold after seeing outcomes.

## 6. Causal plan geometry for B/C/D

For every early cutoff:

- entry = latest fully closed 5M close;
- canonical BS S/R is recomputed point-in-time;
- structural_trade_reference is executed at the same cutoff;
- CONTINUATION_V4 maps to CONTINUATION_RECLAIM;
- other selected baseline strategies use the existing PULLBACK structural mode for this bounded comparator;
- SL/invalidation and TP1 must be generated at the cutoff;
- plan.complete must be true.

Thus RR, TP1-first and SL-first for B/C/D are not based on future baseline geometry.

## 7. Anti-chase replay contract

The bounded replay mirrors the current Sonar FAST EMA13 anti-chase core:

- 15M EMA13 extension;
- 4 of last 6 closed 15M candles holding above EMA13;
- rising EMA13;
- 5M EMA13 reclaim;
- CHASE if extension >=4% without acceptance override/reclaim.

EMA13 acceptance remains an anti-chase input, not a standalone BUY rule.

## 8. Metrics

Per variant and opportunity:

- entry_timestamp
- entry_lead_minutes_vs_baseline
- entry_price
- entry_price_improvement_pct
- distance_from_eventual_parent_swing_low_pct
- structural_risk_pct
- RR_at_entry
- nearest_resistance_room_pct
- inside_active_resistance
- anti_chase_state
- MFE 1H / 4H / 8H / 24H
- MAE 1H / 4H / 8H / 24H
- TP1_first
- SL_first
- time_to_TP1
- time_to_SL
- +4 / +8 / +10 / +20
- false_early_validation
- invalidated_before_parent_confirmation
- chase
- direct_SL
- READY_conversion
- missed +10 mover flag

5M bars that touch both TP1 and SL in the same candle are classified:

AMBIGUOUS_SAME_5M_BAR

They are not silently assigned to TP1 or SL.

## 9. Segmentation

Each replay row retains:

- symbol
- cluster_id
- lane
- strategy_family
- regime
- parent_state
- parent_timeframe = 1H
- child_timeframe = 15M
- micro_timeframe = 5M

## 10. SOP v2.1 alignment

The replay preserves the project analytical authority:

- 1H = setup authority
- 15M = entry structure
- 5M = precision execution

The lower timeframe does not become an independent directional voter.

## 11. Implementation

research/mtf_structure_entry_abcd_replay_v1.py

tests/test_spot_v4_mtf_structure_entry_abcd_replay_v1.py

Raw result target:

/mnt/spot/ext/replay/mtf_parent_structure_v1/abcd_session4_20261003.json

## 12. Pre-outcome verification

Before forward replay scoring:

- replay unit tests: PASS
- parent/Trendline/SnR combined targeted suite: 20/20 PASS
- py_compile: PASS
- git diff check: PASS

## 13. Result

PENDING_REPLAY_JOB_COMPLETION

## 14. Safety

ENTRY_AUTHORITY_CHANGE = NO
READY_MUTATION = NO
STRATEGY_MUTATION = NO
LANE_MUTATION = NO
RISK_MUTATION = NO
SL_MUTATION = NO
TARGET_MUTATION = NO
EXIT_MUTATION = NO
SNR_CANONICAL_REPLACEMENT = NO
TELEGRAM_MUTATION = NO
PAPER_POSITION_MUTATION = NO
BE_MUTATION = NO
BINANCE_ORDER_CHANGE = NO
LIVE_ORDER_CHANGE = NO
SERVICE_CHANGE = NO
TIMER_CHANGE = NO
RUNTIME_DEPLOY = NO
