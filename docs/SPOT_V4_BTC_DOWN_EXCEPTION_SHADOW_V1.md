# Spot V4 Counter-BTC Expansion Overlay Shadow V1

Status: **ACTIVE SHADOW / RESEARCH CANDIDATE — NOT DEPLOYED**

## Objective

Preserve a second Spot LONG opportunity source while BTC is down by detecting coins that exhibit independent expansion characteristics. This is not merely a defensive BTC filter.

Strict research scope begins when:

```text
BTC 15m return < 0
AND
BTC 1h return < 0
```

## Architecture ownership

`COUNTER_BTC_EXPANSION` is a **market/regime overlay**, not a replacement Rise Profile and not a new Strategy Matrix family.

Existing owners remain authoritative:

```text
Early Detection
  -> exact Macro Context
  -> Strategy Matrix               # thesis / strategy family owner
  -> Rise Profile V1/V2/V3         # movement shape + persistence owner
  -> COUNTER_BTC_EXPANSION overlay # market-regime context only
  -> Entry Planner                 # entry policy + causal geometry owner
  -> RESEARCH SIGNAL               # SIMULATE only
```

The overlay must preserve the source `primary_profile`. Valid existing profiles such as `FAST_EXPLOSIVE`, `PULLBACK_EXPANSION`, `CONTINUATION_TREND`, `SWING_EXPANSION`, `MAJOR_MOVER_CANDIDATE`, `REVERSAL_IGNITION`, `DELAYED_IGNITION`, and `EARLY_BASE_IGNITION` are not replaced by this overlay.

The overlay also does not create a strategy cell. Existing Strategy Matrix classification remains unchanged.

## Prospective overlay subtypes

### `ACTIVE_COUNTER_BTC_LEADER`

Coin demonstrates current independent leadership while BTC is down. Research evidence uses current coin 1h strength, RS-vs-BTC on 15m/1h, structural room and checkpoint ignition. A late-extension state under explicit BTC weakness plus rising USDT.D is retained for requalification rather than chased.

### `BTC_PULLBACK_CONTINUATION`

BTC is temporarily down while broader context is not strongly risk-off; the coin retains positive 1h context, 15m ignition and structural room even when RS1h is below the active-leader threshold.

These labels describe **market context**. They do not select `CURRENT_PRICE`, `PENDING_PULLBACK`, `PENDING_RETEST`, `RECLAIM`, SL or targets. Those remain Entry Planner / canonical geometry concerns.

## Negative / wait states

- `ROOM_CONSTRAINED`
- `WEAK_IGNITION`
- `MICRO_SPIKE`
- `DECAYING_LEADER`
- `LATE_COUNTER_BTC_EXTENSION`
- `BORDERLINE_LEADER`
- `UNCONFIRMED`
- `INCOMPLETE`

The shadow room threshold used by this forensic classifier is descriptive and must not replace the active canonical `MIN_ROOM_PCT=4.0` safety invariant.

## Causality contract

Selection may use only point-in-time facts available for the detection:

- BTC return 15m / 1h and BTC stress state;
- USDT.D 1h delta when present;
- coin return 1h;
- RS vs BTC 15m / 1h / 4h;
- detection fill move from checkpoint;
- point-in-time distance to previous 1h high.

Runtime field mapping for the existing frozen Early Entry evidence is:

```text
detection_fill_move_from_checkpoint_pct
    -> move_from_checkpoint_pct

features_at_detection.cp_vs_prev1h_high_pct
    -> distance_prev_1h_high_pct
```

Exact Macro Context is joined by `detection_id`. Outcome/MFE/MAE is forbidden from selection and may be attached only during evaluation.

## Correct eligible denominator

The Early Entry file is eligible only when:

```text
lanes.FILTERED_EARLY_ENTRY.eligible == true
```

The mere presence of the `FILTERED_EARLY_ENTRY` object is not sufficient.

A 2026-09-10 read-only causal replay using this exact denominator found:

```text
TOTAL ELIGIBLE      = 37
STRICT BTC-DOWN     = 13
STRICT TERMINAL     = 10
BASELINE MFE >=4%   = 4/10
```

On this same forensic/in-sample terminal cohort, the current overlay hypothesis selected four rows and all four reached MFE >=4%:

- GMT — `ACTIVE_COUNTER_BTC_LEADER` — MFE about +6.64%
- META — `ACTIVE_COUNTER_BTC_LEADER` — MFE about +5.59%
- ORCL — `ACTIVE_COUNTER_BTC_LEADER` — MFE about +5.16%
- AMD — `BTC_PULLBACK_CONTINUATION` — MFE about +5.80%

There were no selected <4% rows and no missed >=4% rows among those ten terminal records. **This is not forward WR and must not be described as 100% WR.** The classifier hypothesis was informed by the same forensic cohort.

No selected terminal example in this replay reached >=8%, so the current evidence supports only an early `MOVE_4_8` research hypothesis. It does not yet justify a runner/large-mover assumption.

## Signal-plane contract

Any future artifact from this overlay must remain on the existing research plane:

```text
signal_plane=RESEARCH
signal_eligibility=RESEARCH
execution_mode_eligibility=[SIMULATE]
execution_effect=NONE
canonical_execution_eligible=false
```

It must not be written to canonical `ready_feed.json` or authorize Demo/Testnet/Live execution.

## Entry timing relationship

The intended architecture keeps 15m as the primary timing layer and 1h as secondary context, but this overlay itself does not manufacture a 15m CHoCH/BOS/reclaim event. Entry Planner must consume causal structure/geometry according to its existing strategy-cell contract. Missing structure remains missing.

## Forward validation

1. Freeze the reviewed overlay classifier at an exact Git SHA.
2. Create a new activation watermark; do not backfill historical rows into forward registrations.
3. Register only new eligible detections after activation.
4. Use exact `detection_id` joins and event-time-safe Macro Context.
5. Preserve the source Rise Profile and Strategy Matrix outputs in each registration.
6. Keep forward registration immutable and outcome-free.
7. Join MFE/MAE/outcomes only in aggregate evaluation.
8. Report subtype coverage, +4/+8/+12/+20, MFE, MAE, false positives and false negatives.
9. Require independent forward evidence before any connection to canonical paper signal production or profile-specific exits.

## Safety invariants

```text
DOC_IMPACT=MATERIAL
EXECUTION_EFFECT=NONE
SIGNAL_PLANE=RESEARCH
CANONICAL_READY_MUTATION=NO
CANONICAL_EXECUTION_ELIGIBLE=false
PRIMARY_PROFILE_MUTATION=NO
STRATEGY_MUTATION=NO
PAPER_EXECUTION_CHANGE=NO
TELEGRAM_MUTATION=NO
ROOM_MINIMUM_CHANGE=NO
ANTI_CHASE_CHANGE=NO
OUTCOME_USED_FOR_SELECTION=NO
HISTORICAL_BACKFILL=NO
LIVE_ORDER_CHANGE=NO
```
