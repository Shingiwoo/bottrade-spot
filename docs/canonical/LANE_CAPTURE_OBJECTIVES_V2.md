# Spot V4 Lane Capture Objectives V2

**Status:** TARGET_SEMANTIC_FREEZE / DOCUMENTATION-ONLY  
**Date:** 2026-09-29  
**Runtime authority change:** NONE  
**Purpose:** mandatory semantic reference for subsequent Lane, Strategy, Profile, Expected Move, Target, Exit, Sonar, and Market-Mover repairs.

## 1. Scope

This contract defines the intended business meaning of the three Spot LONG lanes for future implementation and calibration.

It **does not** change the currently deployed Lane owner, Target/Exit geometry, Canonical READY, Signal Dev PAPER, BE, or live-order authority.

Historical A1 research remains preserved exactly as collected. The older A1 research objective bands must not be rewritten or retroactively relabelled. For **new design and repair work after 2026-09-29**, this V2 contract supersedes those older objective bands as the intended lane-capture semantics.

## 2. Lane definitions

| Lane | Intended holding horizon | Primary capture objective | Primary role |
|---|---:|---:|---|
| FAST | about 2–12 hours | about +4% to +10% | scalp / short intraday capture of current leadership |
| MEDIUM | about 1–2 days | about +20% to +40% | continuation / expansion capture |
| SWING | up to about 7 days | about +50% to +100%+ | major trend / expansion capture |

These percentages are **business calibration objectives**, not guarantees, not automatic TP prices, and not permission to infer Lane from future realized returns.

Lane must be selected from causal information available at the decision boundary.

## 3. FAST semantics

FAST does not mean “coin has not moved yet.” FAST means:

> capture a still-valid 4–10% segment of an active move within roughly 2–12 hours.

A coin may already have moved materially on 1H/4H and still be a valid FAST candidate when the current location is not a chase and causal evidence still supports enough remaining room.

Preferred analytical roles:

```text
4H  = mover / strength / velocity context
1H  = setup authority
15M = primary entry structure and timing
5M  = execution precision
```

Allowed FAST movement stages may include:

```text
FRESH_IGNITION
BREAKOUT
RETEST / PULLBACK
CONTINUATION
REACCELERATION
SECOND_LEG
```

Disqualifying or wait states remain conceptually distinct:

```text
VERTICAL_CHASE
FAILED_RECLAIM
FLOW_COLLAPSE
STRUCTURE_BROKEN
NO_USABLE_ROOM
MATURE_RESISTANCE_WITHOUT_ACCEPTANCE
```

Past 4H performance alone is neither an entry reason nor a rejection reason.

For future repair/calibration, a FAST opportunity should normally have at least about +4% causal remaining-move capacity from the proposed entry, with +6–10% preferred when structure supports it. This is a target semantic for future implementation; it is not a new runtime hard gate in this documentation-only change.

## 4. MEDIUM semantics

MEDIUM is intended to capture a larger expansion that can remain valid for about 1–2 days.

```text
capture objective = about +20% to +40%
```

Preferred analytical roles:

```text
4H  = setup / trend authority
1H  = structural confirmation
15M = primary entry timing
5M  = optional execution refinement
```

Typical future strategy/profile families may include breakout expansion, pullback expansion, continuation trend, momentum expansion, and reacceleration.

MEDIUM should not be created merely because a setup uses a higher timeframe. It should require causal evidence that the thesis can plausibly persist beyond a short scalp and that remaining move capacity is consistent with the MEDIUM objective.

## 5. SWING semantics

SWING is intended for major moves whose structural thesis can remain valid for up to about one week.

```text
capture objective = about +50% to +100%+
```

Preferred analytical roles:

```text
W1 / D1 = macro/reference context
D1 / 4H = structural thesis
1H      = timing / confirmation
15M     = optional precision
```

Typical future SWING families may include major HTF reclaim, breakout from accumulation/base, major trend continuation, HTF pullback into demand, and reversal ignition.

SWING is not defined by “many TP levels.” A multi-TP ladder is only a milestone representation; the Lane meaning is horizon + structural durability + causal remaining-move capacity.

## 6. BTC regime dependence

The longer the intended holding horizon, the stronger the dependence on BTC regime.

Target policy for future repairs:

| BTC regime | FAST | MEDIUM | SWING |
|---|---|---|---|
| BULLISH | active | active | active |
| BULLISH_PULLBACK / healthy range | active | active/selective | selective |
| MIXED / SIDEWAYS | active with current-strength confirmation | highly selective | rare |
| BEARISH / RISK_OFF | relative-leader/recovery setups only | exceptional only | default disabled |
| SHOCK / EXTREME_DUMP | reclaim/recovery only | disabled | disabled |

### FAST

BTC is primarily a **context and strictness modifier**. FAST may still operate in bearish conditions when the coin demonstrates strong relative leadership, current flow, accepted structure, non-chase location, and sufficient room.

### MEDIUM

BTC bullish support is strongly preferred. In bearish conditions, MEDIUM should be exceptional and require unusually strong independent evidence such as persistent relative strength, a strong catalyst/structural breakout, or a confirmed regime-transition setup.

### SWING

BTC bullish regime is normally required for standard Spot LONG SWING continuation. In bearish/risk-off conditions, normal SWING LONG should be disabled by default.

A bearish market may still produce a **SWING_REVERSAL_CANDIDATE** for observation when BTC and the asset show causal regime-transition evidence. That candidate must wait for confirmation; bearish state alone must not be bypassed.

## 7. Market Mover / Sonar relationship

Market Mover 1H/4H/24H information is useful for finding current leadership, especially for FAST.

For future repairs the intended relationship is:

```text
Market Mover / rank acceleration / current strength
        ↓
FAST candidate priority
        ↓
1H setup
        ↓
15M structure
        ↓
5M execution
        ↓
ENTRY / WAIT / BLOCK
```

A 4H gainer is **not** automatically a FAST entry.

A 4H gainer must also not be discarded merely because it has already moved. The relevant question is whether a valid, non-chase entry still has enough causal remaining move for the FAST capture objective.

This document does **not** promote existing Market Mover telemetry into READY or PAPER authority. Any such authority change requires separate implementation, tests, explicit promotion, exact Git SHA, and runtime verification.

## 8. Causal Lane relation

For future Lane/Expected-Move work, the intended relation is:

```text
market regime
+ current mover / relative-strength context
+ structural horizon
+ expected velocity
+ strategy character
+ movement profile
+ causal expected remaining move
+ entry location / room
        ↓
LANE
```

Future realized return must never be used to retroactively choose the Lane.

## 9. Target / Exit boundary

This semantic freeze does not change the current runtime Target/Exit contract.

Current runtime remains governed by its active canonical policy, including the current TP1 floor / structural risk rule and current exit profile until separately changed.

Future Target/Exit calibration should use this V2 meaning:

```text
FAST   -> optimize capture of roughly +4% to +10% within 2–12h
MEDIUM -> optimize capture of roughly +20% to +40% within 1–2d
SWING  -> optimize capture of roughly +50% to +100%+ within <=7d
```

Profile-specific runner/exit behavior must be validated separately and may not be inferred from this document alone.

## 10. Migration and research integrity

Historical evidence produced under A1 remains historically valid under its original semantics.

Mandatory rules:

```text
HISTORICAL_A1_REWRITE            = NO
RETROACTIVE_LANE_RELABEL         = NO
FUTURE_OUTCOME_TO_LANE_FEEDBACK  = NO
AUTOMATIC_RUNTIME_PROMOTION      = NO
CURRENT_READY_REWRITE            = NO
```

New research after this semantic freeze should record which lane-semantics version it uses.

Recommended provenance:

```text
lane_semantics_id = SPOT_V4_LANE_CAPTURE_OBJECTIVES_V2
lane_semantics_version = 2.0.0
```

## 11. Authority guard

```text
DOCUMENTATION_CHANGE       = YES
RUNTIME_SOURCE_CHANGE      = NO
LANE_DECISION_CHANGE       = NO
STRATEGY_CHANGE            = NO
PROFILE_CHANGE             = NO
ENTRY_CHANGE               = NO
TARGET_EXIT_CHANGE         = NO
READY_CHANGE               = NO
PAPER_CHANGE               = NO
TELEGRAM_CHANGE            = NO
BE_CHANGE                  = NO
LIVE_ORDER_CHANGE          = NO
AUTOMATIC_PROMOTION        = NO
```

Subsequent implementation work must cite this document and separately prove the exact runtime behavior it changes.
