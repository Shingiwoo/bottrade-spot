# Spot V4 BTC-Down Exception Shadow V1

Status: RESEARCH / SHADOW ONLY

## Purpose

Test whether Spot LONG candidates can be separated causally while BTC is strictly down (`BTC 15m < 0` and `BTC 1h < 0`) without globally blocking genuine relative-strength leaders.

The initial settled forensic cohort contains 10 strict-BTC-down terminal episodes: 4 reached MFE >=4%, 6 did not. This is too small for production thresholds. V1 therefore freezes the hypothesis for prospective/replay validation instead of changing READY policy.

## Frozen causal hypothesis

The candidate state is derived only from point-in-time fields available at detection:

- BTC return 15m / 1h
- coin return 1h
- relative strength vs BTC 15m / 1h / 4h
- move from checkpoint
- distance to previous 1h high

States:

- `ACTIVE_COUNTER_BTC_LEADER`: persistent current leadership; shadow allow.
- `BORDERLINE_LEADER`: positive multi-TF relative strength; review only.
- `DECAYING_LEADER`: old 4h leadership but current 15m/1h edge has collapsed.
- `MICRO_SPIKE`: short impulse without 1h confirmation.
- `ROOM_CONSTRAINED`: too close to prior 1h structural ceiling under the V1 hypothesis.
- `WEAK_IGNITION`: insufficient move from checkpoint.

## Forensic observations that motivated V1

Winner medians vs loser medians in the 10 settled strict-BTC-down episodes:

- coin return 1h: +0.8714% vs +0.1653%
- RS vs BTC 1h: +1.2690 pp vs +0.3662 pp
- RS vs BTC 15m: +0.7996 pp vs +0.3644 pp
- move from checkpoint: +0.8137% vs +0.4738%
- distance previous 1h high: -1.3803% vs -1.0755%

Observed failure modes included weak ignition (BAR/AAPL/QNT), room-constrained AVGO, decaying META, and ATM micro-spike. These labels are hypotheses, not production truth.

## Validation requirements

1. Replay against all eligible Spot episodes with causal timestamps and complete contemporaneous fields.
2. Keep outcome strictly audit-only (`outcome_used_for_selection=false`).
3. Report coverage, >=4% hit rate, failure rate, and state confusion by independent episode.
4. Run prospectively after replay; do not tune thresholds on the same 10 episodes and claim validation.
5. Any future promotion requires independent forward evidence and separate review.

## Safety invariants

- `CANONICAL_READY_MUTATION=NO`
- `EXECUTION_EFFECT=NONE`
- `LIVE_ORDER_CHANGE=NO`
- `PAPER_EXECUTION_CHANGE=NO`
- `STRATEGY_CHANGE=NO`
- `ROOM_MINIMUM_CHANGE=NO`
- `ANTI_CHASE_CHANGE=NO`
- `OUTCOME_USED_FOR_SELECTION=NO`
