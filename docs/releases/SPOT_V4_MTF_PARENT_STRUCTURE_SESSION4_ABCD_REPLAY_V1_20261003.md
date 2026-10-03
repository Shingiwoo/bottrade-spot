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

- cohort SHA256: 1b02b0bcf0056984fea975d8092d4dab5185771aa8a4007e63cd7f899543adbd
- preregister/result-rule final pre-outcome Git SHA: 85ddaa9d448e076fc931cbe3af34cc38cb0e6a29
- replay unit tests: 9/9 PASS after timing/recall completeness fixes
- parent/Trendline/SnR combined targeted suite previously: 20/20 PASS
- py_compile: PASS
- git diff check: PASS

The preregister and replay rule commits were pushed to PR #560 before the final forward replay process was started.

## 13. Final bounded replay result

Final replay process:

- status: PASS
- process RC: 0
- raw artifact: /mnt/spot/ext/replay/mtf_parent_structure_v1/abcd_session4_20261003.json
- raw file SHA256: 757b0fce2a1825d62149c2e797f23c557afc4de4cdc9d22b30f1be40c57d8170
- internal result SHA256: 38d54b09f17f7a5abd8f2f1bfc6b3c6b9dec573402c9d8e61b5d6f8932454ac8
- cohort SHA256: 1b02b0bcf0056984fea975d8092d4dab5185771aa8a4007e63cd7f899543adbd
- compact Git score artifact: research/fixtures/spot_v4_mtf_structure_entry_abcd_replay_v1_score.json
- compact score SHA256: 24ae02298b9968c10f37987f09c6720f5b8224e7735cf25ad160ee87b99fb735

### Aggregate A/B/C/D

| Metric | A baseline | B parent-child | C + Trendline20 | D + Swing HiLo20 |
|---|---:|---:|---:|---:|
| Entry count | 6 | 1 | 0 | 0 |
| Conversion | 100% | 16.67% | 0% | 0% |
| Median lead vs baseline | 0 min | +2.43 min | N/A | N/A |
| Median price improvement | 0% | 0% | N/A | N/A |
| Median RR at entry | 2.2107 | 6.0407 | N/A | N/A |
| Median MFE 24H | +2.5065% | +2.9817% | N/A | N/A |
| Median MAE 24H | -3.0340% | -2.9817% | N/A | N/A |
| TP1-first rate | 16.67% | 0% | N/A | N/A |
| Direct-SL rate | 83.33% | 100% | N/A | N/A |
| +4% hit rate | 33.33% | 0% | N/A | N/A |
| +8% hit rate | 16.67% | 0% | N/A | N/A |
| +10% hit rate | 16.67% | 0% | N/A | N/A |
| +20% hit rate | 16.67% | 0% | N/A | N/A |
| Chase rate | 0% | 0% | N/A | N/A |
| False early validation | N/A | 0% on n=1 | N/A | N/A |
| +10 mover recall | N/A | 0% | 0% | 0% |

### The only B entry

OPNUSDT was the only opportunity that passed the frozen B rule:

- baseline A entry: 2026-09-16T11:22:25.805981Z at 0.0436
- B entry: 2026-09-16T11:19:59.999Z at 0.0436
- lead: 2.43 minutes
- entry price improvement: 0.0%
- parent state: 1H_HL_EARLY_VALIDATED
- canonical active-resistance block: false
- anti-chase: CLEAR
- B RR: 6.040709
- MFE 24H: +2.981651%
- MAE 24H: -2.981651%
- first event: SL
- time to SL: 175 minutes
- TP1 was not hit within 24H
- false early validation flag: false

So the one earlier B entry was structurally valid by the frozen rule, but it did not improve the realized entry price and did not improve first-event outcome.

### Missed +10 mover

NOMUSDT was the only cohort member classified as a +10% mover from the frozen decision anchor over the next 24H.

B/C/D did not produce an early entry for NOMUSDT.

Therefore bounded +10 mover recall for B/C/D is 0%.

This is an important negative result: the early-parent rule as frozen was selective enough to miss the only +10% mover in this six-symbol cohort.

### Baseline context

The baseline itself was weak on this bounded cohort:

- 6 frozen owner plans
- only DIAUSDT reached TP1 before SL
- TP1-first = 1/6
- direct-SL-first = 5/6
- NOMUSDT later reached large upside (+32.10% MFE 24H) but its frozen baseline stop was hit first.

This means Session 4 should not be interpreted as evidence that baseline A is good. It only shows that B/C/D, under the preregistered rules, did not demonstrate an improvement on this bounded sample.

### Interpretation boundary

The bounded sample is too small for a production promotion conclusion.

What is supported:

- B can produce an earlier causal 1H-HL validation before baseline decision;
- in this sample the measured lead was only 2.43 minutes;
- measured entry price was unchanged;
- its one trade was SL-first;
- C/D were too restrictive to generate any entry;
- B/C/D missed the one +10% mover in the bounded cohort.

What is not supported:

- that parent-child inference improves expectancy;
- that Trendline20 should become a canonical entry gate;
- that Swing HiLo20 should replace or hard-gate canonical BS S/R;
- that screenshot fixtures have been parity-replayed.

No promotion threshold or rule is changed from these results.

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


## 15. Post-outcome regression verification

After freezing the score artifact and documenting the observed result:

- parent / HHHL / Trendline / SnR / replay tests plus canonical S/R-room compatibility: 56/56 PASS
- py_compile: PASS
- git diff check: PASS
- warnings: 7 NumPy generic-timedelta deprecation warnings; no assertion or runtime failure

The warnings do not change the replay result and are not repaired inside this outcome commit to avoid post-outcome semantic drift.

Session 4 verdict:

SESSION_4_REPLAY_EXECUTION = PASS
BOUNDED_EVIDENCE_IMPROVEMENT = NOT_DEMONSTRATED
SCREENSHOT_PARITY = NOT_CLAIMED
CANONICAL_PROMOTION = NOT_AUTHORIZED
NEXT_STAGE = SESSION_5_EVIDENCE_REVIEW_ONLY


## 16. Final research disposition — user decision

Final disposition date: 2026-10-03

The user explicitly decided not to continue this research path because the bounded performance test did not demonstrate improvement.

Final status:

RESEARCH_STATUS = REJECTED
RESEARCH_LIFECYCLE = CLOSED
SESSION_5 = CANCELLED
FURTHER_TUNING = NOT_AUTHORIZED
CANONICAL_PROMOTION = NO
PRODUCTION_DEPLOYMENT = NO
RUNTIME_MUTATION = NO

Reason:

- B produced only 1/6 early entries;
- the only B entry improved timing by only 2.43 minutes;
- entry price improvement was 0%;
- the B entry was SL-first;
- C and D produced zero entries;
- B/C/D missed NOMUSDT, the only >=10% mover from the frozen decision anchor;
- therefore the tested B/C/D approach did not demonstrate the intended practical entry advantage.

The negative result is retained as evidence. It must not be retuned, promoted, or silently resumed in a later chat without a new explicit user decision and a new research hypothesis.

PR #560 is to be closed without merge. Existing production/canonical Spot behavior remains unchanged.
