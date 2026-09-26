# Spot V4 SGT-1 Historical Strategy Ground Truth V1

Date: 2026-09-26

Status: **PASS_DIAGNOSTIC_ROOT_CAUSE_IDENTIFIED**

## Purpose

SGT-1 separates Strategy detection quality from Discovery, Admission, Entry,
Arbitration, Target and Exit.

It replays the current Strategy Matrix on every hourly historical Phase-A
altcoin snapshot before Fresh Rotation admission and before single-owner
arbitration.

Scope:

- 2024-01-01 through 2026-09-24.
- Phase-A altcoins: ETH, SOL, XRP, BNB, DOGE, PEPE, ADA, TRX, AVAX.
- BTC is the benchmark/reference asset.
- Under-specified reversal cells are excluded.

## Current Matrix is not benchmark-neutral

Every reviewable current Strategy Matrix cell requires positive relative
strength versus BTC.

Examples:

- FAST_BREAKOUT requires rs_1h_vs_btc >= 2.
- FAST_MOMENTUM requires rs_1h_vs_btc >= 3 and rs_4h_vs_btc >= 3.
- MEDIUM_BREAKOUT requires rs_4h_vs_btc >= 3.
- MEDIUM_MOMENTUM requires rs_1h_vs_btc >= 2 and rs_4h_vs_btc >= 3.
- MEDIUM_TREND_FOLLOWING requires rs_4h_vs_btc >= 3.
- SWING_MOMENTUM requires rs_4h_vs_btc >= 4.
- SWING_TREND_FOLLOWING requires rs_4h_vs_btc >= 3.

BTC relative strength against itself is zero. Therefore BTC cannot match any
of the 11 reviewable cells even under an ideal synthetic structural state.

Conclusion:

CURRENT_MATRIX_IS_ALTCOIN_RELATIVE_TO_BTC

BTC_CANNOT_BE_AN_UNMODIFIED_POSITIVE_CONTROL

The current code therefore combines a technical setup hypothesis with an
altcoin-relative-strength qualifier. It is narrower than generic
Breakout/Momentum/Trend-Following semantics.

## Method

For each Phase-A altcoin and each historical hourly snapshot:

1. use only 5m/15m closed candles at or before t;
2. reproduce the current Matrix facts;
3. run the unchanged current Strategy Matrix as MULTI-LABEL;
4. collapse a continuous MATCH into one MATCH_START event;
5. measure future MFE from the current 1h close using FAST=6h, MEDIUM=48h and SWING=168h;
6. require the complete lane horizon before assigning an outcome;
7. record H3 historical Fresh Rotation eligibility at MATCH_START.

These are detection-potential outcomes, not actual trade PnL and not production
promotion evidence.

## 2024-2026 pre-admission findings

Across all three years:

- pre-admission multi-label MATCH_START events = 18,090;
- post-admission H6 frozen anchors = 323.

H6 single-owner Strategy distribution:

- PULLBACK = 301;
- BREAKOUT = 21;
- MOMENTUM = 1;
- TREND_FOLLOWING = 0.

This distribution is not representative of the pre-admission Matrix behavior.

Aggregate SGT-1 event outcomes:

| Cell | Full-horizon N | +4% | +10% | Fresh Rotation eligible at event start | +4 events starting before Fresh Rotation |
|---|---:|---:|---:|---:|---:|
| FAST_BREAKOUT | 1,647 | 31.27% | 6.38% | 26.11% | 80.39% |
| FAST_MOMENTUM | 546 | 37.91% | 11.72% | 20.33% | 87.44% |
| MEDIUM_BREAKOUT | 1,667 | 61.01% | 27.53% | 32.18% | 72.07% |
| MEDIUM_MOMENTUM | 1,028 | 66.73% | 36.09% | 24.98% | 78.72% |
| MEDIUM_TREND_FOLLOWING | 1,478 | 60.83% | 27.20% | 33.04% | 71.41% |
| SWING_BREAKOUT | 1,429 | 74.46% | 44.44% | 32.96% | 68.61% |
| SWING_MOMENTUM | 968 | 78.20% | 50.10% | 27.68% | 74.37% |
| SWING_TREND_FOLLOWING | 1,321 | 74.03% | 45.04% | 32.83% | 68.51% |
| FAST_PULLBACK | 3,670 | 16.38% | 2.07% | 30.78% | 73.21% |
| MEDIUM_PULLBACK | 3,053 | 53.49% | 20.93% | 38.10% | 65.95% |
| SWING_PULLBACK | 1,213 | 74.53% | 44.11% | 33.55% | 67.15% |

Medium/Swing Breakout, Momentum and Trend-Following clearly produce substantial
pre-admission signal in all three years. Therefore "301 Pullback / 1 Momentum /
0 Trend" is not evidence that the Strategy Matrix never sees expansion
strategies.

## Year stability

Selected +4% event hit rates:

- MEDIUM_MOMENTUM: 73.41% / 58.95% / 55.37% for 2024 / 2025 / 2026.
- SWING_MOMENTUM: 83.33% / 72.12% / 68.37%.
- MEDIUM_BREAKOUT: 67.17% / 54.99% / 52.36%.
- SWING_BREAKOUT: 79.09% / 70.17% / 66.88%.
- MEDIUM_TREND_FOLLOWING: 65.35% / 55.95% / 56.18%.
- SWING_TREND_FOLLOWING: 79.77% / 68.52% / 66.01%.

This is diagnostic MFE potential at each lane horizon, not a trade win rate.

## Root cause 1: Strategy classification occurs too late

Current order is effectively:

Phase 5 ENTRYABLE_RESEARCH_CANDIDATE
-> Final Qualification Evidence
-> recompute Strategy Matrix
-> freeze Strategy/Profile identity.

A move that begins as Breakout/Momentum/Trend can therefore be classified only
after a retest, when the current state looks like Pullback.

This conflates origin strategy with entry state and conflicts with the intended
analytical sequence:

Market Regime -> Lane -> Strategy -> Setup -> Entry Plan.

## Root cause 2: historical Discovery can delay the setup

For +4% events, the share beginning while H3 historical Fresh Rotation is still
false is:

- MEDIUM_BREAKOUT 72.07%;
- MEDIUM_MOMENTUM 78.72%;
- MEDIUM_TREND_FOLLOWING 71.41%;
- SWING_BREAKOUT 68.61%;
- SWING_MOMENTUM 74.37%;
- SWING_TREND_FOLLOWING 68.51%.

This explains how early expansion Strategy evidence can disappear before the
H4 opportunity is admitted.

Important limitation: H3 Fresh Rotation is
CLOSED_BAR_PHASE_A_APPROXIMATION_V1 and full_market_parity=false. These
percentages diagnose the H4 historical replay path; they do not prove that the
current live Fresh Rotation scanner has exactly the same miss rate.

## Concrete PEPE case: 2024-04-19

At 06:59 UTC PEPE had:

- 1h return +5.86%;
- 4h return +10.55%;
- relative strength 4h +5.23 percentage points versus BTC;
- 1h gainer rank #1;
- 4h gainer rank #1.

SGT-1 matched:

- MEDIUM_BREAKOUT;
- MEDIUM_TREND_FOLLOWING;
- SWING_BREAKOUT;
- SWING_MOMENTUM;
- SWING_TREND_FOLLOWING.

The SWING cells subsequently had about +56.30% MFE over the 7d diagnostic
horizon.

But H3 Fresh Rotation at 06:59 was FLOW_REJECT.

Reconstructed flow observations were approximately:

- 1h volume acceleration 2.01: pass;
- 4h volume acceleration 0.906: fail;
- 1h taker-buy ratio 0.509: fail;
- 4h-frame 24h relative strength: fail.

At 12:59 UTC Fresh Rotation became LOW_PRIORITY / eligible and the Matrix state
was FAST_PULLBACK only.

H6 then froze:

- lane FAST;
- strategy PULLBACK;
- profile PULLBACK_EXPANSION.

The same H6 anchor later recorded +58.72% 7d MFE.

This is a direct example of:

early expansion Strategy match
-> historical Discovery not yet admitted
-> later retest admitted
-> Strategy identity freezes as Pullback.

## Pullback-anchor lineage diagnostic

Among 301 H6 Pullback anchors, a non-Pullback expansion-family SGT-1 event on
the same symbol occurred beforehand in:

- within 6h: 32 / 301 = 10.6%;
- within 24h: 65 / 301 = 21.6%;
- within 72h: 104 / 301 = 34.6%;
- within 7d: 168 / 301 = 55.8%.

This is not one-to-one causality proof because SGT-1 is multi-label and
event-rich, but it strongly supports Strategy-lineage loss as a material
diagnostic hypothesis.

## Required correction before Strategy promotion

Recommended next phase: SGT-2.

1. Split pure Strategy pattern from RS-vs-BTC selection overlay.
2. Detect and freeze multi-label origin Strategy before Discovery/Admission loss.
3. Preserve origin Strategy lineage through retest and entry.
4. Record entry-state Strategy separately.
5. Never replace origin Strategy with a later entry-state label.
6. Rerun Phase-A.
7. Extend to Phase-B 40 and later point-in-time liquid market.

Proposed research semantics:

- origin_strategy_matches[];
- origin_strategy_primary;
- selection_overlays.relative_strength_vs_btc;
- selection_overlays.market_regime;
- selection_overlays.liquidity;
- selection_overlays.flow;
- entry_state.pullback/retest/breakout-continuation.

Relative strength can remain an important selection filter, but it should not be
inseparable from the semantic definition of Breakout/Momentum/Trend when those
strategies are being validated independently.

## Safety

DECISION_AUTHORITY=NONE

EXECUTION_EFFECT=NONE

PRODUCTION_MUTATION=false

STRATEGY_MUTATION=false

READY_MUTATION=false

PAPER_MUTATION=false

TELEGRAM_MUTATION=false

BE_MUTATION=false

LIVE_ORDER_CHANGE=false

No runtime deploy or service restart is performed.

## Provenance

Implementation Git SHA:
6b2a25cacb2c7c4be7afb4934b6659f7d9e0d140

Script SHA256:
6b279606abaf50e87e88ec5ad6268a1229df0b210f28b6c33c9bebe3f07bcc80

2024 summary SHA256:
533b08d62a490ff10056ed3342e7c7604f299f5f4c25da43b8d63e20ca2d26ab

2025 summary SHA256:
f95462a574da738ebd9d731058797660bf7b86ef7013a8e452fd0a3e298b3695

2026 summary SHA256:
4f2926ee2a2bfb1b9e0d9d3077997e2ee094e0d8eb64cfc2fcb1b12b67e77b3a
