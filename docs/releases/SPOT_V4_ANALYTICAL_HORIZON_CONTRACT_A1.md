# SPOT V4 — A1 Analytical Horizon Contract

Date: 2026-09-25

Status: **CONTRACT_FROZEN / DOCS_ONLY**

Base Git SHA:

```text
f80e6a8cf2f475b6fa601777a32affc0e833b627
```

## Purpose

Freeze the analytical meaning required before A2–A4 so Bottrade-Spot no longer
treats FAST/MEDIUM/SWING as shorthand for a small fixed target ladder.

A1 deliberately performs **no runtime trading-policy cutover**.

## Frozen definitions

| Lane | Capture horizon | Research objective band |
|---|---:|---:|
| FAST | 0–6h | ~+20% to +50% |
| MEDIUM | ~1–2d | ~+80% to +150% |
| SWING | <=7d | ~+300% to +500% |

The objective bands are calibration ranges, not guarantees, fixed TPs, or hard
entry/qualification requirements.

```text
LANE        = capture horizon / tempo
EXPECTED MOVE = plausible causal move capacity
TARGET      = structural/liquidity milestone map
EXIT        = completion/invalidation/exhaustion/horizon policy
```

## TP1 semantic freeze

```text
TP1 >= max(4%, 2R)
```

means minimum first tradable edge / first milestone.

It does **not** mean:

```text
FAST = +4% trade
TP1 exists -> expected move is complete
TP1 hit -> analytical thesis necessarily ends
```

Current `FULL_TP1_V1` remains the production/PAPER baseline until a separate
evidence-backed Target/Exit promotion.

## Causality

Lane and expected-move prediction must be frozen before future outcome
inspection. Realized MFE, realized target hits, or future velocity may label
outcomes for research, but may not be features used to create the original
prediction.

## Required A2 follow-up

A2 should measure, from frozen causal anchors:

```text
MFE/MAE at 1h, 3h, 6h,
12h, 24h, 48h,
72h, 5d, 7d

time-to +4%, +10%, +20%, +30%, +50%,
        +80%, +100%, +150%, +300%, +500%
```

Outcome labels must remain independent of the current exit policy.

## Required A3 follow-up

Expected Move V1 research should emit:

```text
minimum_edge
base_case
primary_case
stretch_case
expected_window
confidence/evidence provenance
decision_authority = NONE
```

## Required A4 follow-up

Strategy/Profile integration must preserve:

```text
Strategy = how the move is forming
Profile  = character/path of the move
Lane     = capture horizon
```

Strategy/Profile remain UNPROMOTED in Unified BS until separate validation and
explicit promotion.

## Non-effects / safety

```text
RUNTIME_CODE_CHANGE       = NO
LANE_DECISION_CHANGE      = NO
STRATEGY_CHANGE           = NO
PROFILE_CHANGE            = NO
ENTRY_CHANGE              = NO
TARGET_EXIT_RUNTIME_CHANGE= NO
READY_CHANGE              = NO
PAPER_CHANGE              = NO
BE_CHANGE                 = NO
LIVE_ORDER_CHANGE         = NO
SERVICE_RESTART           = NO
NEW_TIMER                  = NO
```

This document is the A1 closeout. A2 must consume these definitions rather than
redefining the horizons or return bands.
