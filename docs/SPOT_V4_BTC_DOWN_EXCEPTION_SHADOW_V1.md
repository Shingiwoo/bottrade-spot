# Spot V4 Counter-BTC Expansion Profile Shadow V1

Status: RESEARCH / SHADOW ONLY

## Objective

The objective is not merely to make Spot LONG safer while BTC falls. The objective is to preserve a second source of opportunity: detect coins that can expand independently while BTC is down.

`BTC 15m < 0 AND BTC 1h < 0` therefore routes candidates into a dedicated market/rise profile rather than globally blocking Spot LONG.

This profile is not a new strategy family. It is context/rise-profile evidence that can later route into the existing Strategy Matrix after independent validation.

## Current evidence snapshot — 2026-09-10

Read-only runtime replay currently has 37 eligible terminal episodes with readable outcome. Thirteen are strict BTC-down; five reached MFE >=4% (38.46% baseline).

A descriptive ignition+room hypothesis selected six of the 13 and five reached >=4% (83.33%). This is hypothesis-generation evidence only, not a validated WR. The same coarse rule across all 37 terminal episodes was materially weaker, supporting regime-specific treatment rather than a universal entry rule.

Observed strict-BTC-down >=4% examples include META, AMD, GMT, ORCL and GME. SQQQ is a key false-positive example: strong relative strength and room, but detection occurred after roughly +2% checkpoint extension while BTC was WEAK and USDT.D was rising.

## Profile model

`COUNTER_BTC_EXPANSION` contains two prospective subtypes.

### ACTIVE_COUNTER_BTC_LEADER

Independent leadership while BTC is down. Evidence uses current coin 1h strength, RS vs BTC on 15m/1h, structural room, and 15m checkpoint ignition. A late-extension state under explicit BTC weakness + rising USDT.D is retained for requalification instead of chased.

### BTC_PULLBACK_CONTINUATION

BTC is temporarily down but macro is not strongly risk-off; the coin has positive 1h context, clean 15m ignition and structural room even when RS1h is not strong enough for ACTIVE_COUNTER_BTC_LEADER. AMD is the current motivating forensic example.

## Negative / wait states

- `ROOM_CONSTRAINED`: insufficient room below previous 1h high.
- `WEAK_IGNITION`: checkpoint ignition not active.
- `MICRO_SPIKE`: 15m impulse without 1h confirmation.
- `DECAYING_LEADER`: old 4h leadership whose current edge has collapsed.
- `LATE_COUNTER_BTC_EXTENSION`: apparent leader detected late under risk-off macro context.
- `BORDERLINE_LEADER`: positive multi-TF relative strength retained for review.

## Causal fields

Selection may use only point-in-time fields available at detection:

- BTC return 15m / 1h and BTC stress state
- USDT.D 1h delta when available
- coin return 1h
- RS vs BTC 15m / 1h / 4h
- move from checkpoint
- distance to previous 1h high

Outcome/MFE is audit-only and forbidden from selection.

## Intended routing

```text
MARKET
├─ BTC NORMAL / BULLISH
│  └─ normal Strategy Matrix opportunity path
└─ BTC STRICT DOWN
   └─ COUNTER_BTC_EXPANSION profile
      ├─ ACTIVE_COUNTER_BTC_LEADER
      ├─ BTC_PULLBACK_CONTINUATION
      └─ WAIT/BLOCK states
```

15m remains the intended primary timing layer. 1h is confirmation/context, not a requirement to wait for a late 1h entry.

## Validation requirements

1. Freeze the classifier before prospective outcome is known.
2. Replay all eligible episodes with causal timestamps; separate strict BTC-down from normal regimes.
3. Keep the original forensic cohort separate from later/independent observations.
4. Report subtype coverage, >=4%, >=8%, >=12%, >=20%, false positives, false negatives, MFE/MAE and time-to-target when available.
5. Prospectively accumulate new BTC-down episodes; do not claim 75–80% WR from the current small cohort.
6. Only after independent evidence may the profile be considered for Strategy Matrix routing and profile-specific exit research.

## Safety invariants

- `CANONICAL_READY_MUTATION=NO`
- `EXECUTION_EFFECT=NONE`
- `LIVE_ORDER_CHANGE=NO`
- `PAPER_EXECUTION_CHANGE=NO`
- `STRATEGY_CHANGE=NO`
- `ROOM_MINIMUM_CHANGE=NO`
- `ANTI_CHASE_CHANGE=NO`
- `OUTCOME_USED_FOR_SELECTION=NO`
