# Spot V4 — ZigZag Full-Plan Replay V1

Status: **QUALIFIED_RESEARCH / NO CANONICAL PROMOTION**

Date: 2026-09-20

Base Git:

```text
main@4a58292bd90bf471a687448506d5995e8a3ceca4
```

## 1. Objective

Test whether the already-deployed causal alternating-swing evidence can improve
entry timing without scoring a new entry against stale plan geometry.

The replay uses one coherent candidate plan:

```text
entry
→ structural invalidation
→ structural risk
→ TP1 derived from that entry/risk
→ 24h lifecycle
```

No READY, Strategy, Telegram, paper-execution, BE, or live-order behavior is
changed.

## 2. Candidate contract

All evidence is closed-candle / confirmed-candle only:

```text
5M causal ZigZag HH
→ 5M causal ZigZag HL
→ 15M retained HH + HL supportive
→ first later closed 5M candle with close > prior HH
→ next 5M open = candidate entry
```

Candidate must occur within three hours before the compared READY/anchor.

The break above prior HH is deliberate. The replay does not enter merely
because an HL becomes known.

## 3. Full-plan geometry

For candidate entry E and confirmed 5M HL H:

```text
structural invalidation = H * (1 - buffer)
risk_pct = (E - invalidation) / E * 100

TP1_DISTANCE_PCT = max(4%, 2 * risk_pct)
TP1 = E * (1 + TP1_DISTANCE_PCT / 100)
```

Buffers tested:

```text
0.00%
0.10%
0.25%
```

Risk-cap sensitivities:

```text
none
<=3.5%
<=3.0%
<=2.5%
```

Lifecycle states over 24h:

```text
TP1_FIRST
STOP_FIRST
AMBIGUOUS
OPEN
```

## 4. Cohorts

```text
non-BANK frozen READY signals = 177
forward-eligible complete never-READY opportunities = 324
Binance candle fetch failures = 0

break/reclaim full-plan candidates = 190
  READY-derived = 76
  never-READY-derived = 114
```

BANK is excluded so the motivating fixture does not drive this result.

## 5. Full-plan results

### 5.1 No stop buffer

```text
ALL
  n=190
  decisive=186
  TP1_FIRST=96
  STOP_FIRST=90
  OPEN=4
  TP1 rate decisive=51.61%

READY-derived
  n=76
  decisive=74
  TP1_FIRST=45
  STOP_FIRST=29
  OPEN=2
  TP1 rate decisive=60.81%

never-READY-derived
  n=114
  decisive=112
  TP1_FIRST=51
  STOP_FIRST=61
  OPEN=2
  TP1 rate decisive=45.54%
```

With structural risk <=3%:

```text
ALL          75 TP1 / 63 STOP = 54.35%
READY        35 TP1 / 26 STOP = 57.38%
never-READY  40 TP1 / 37 STOP = 51.95%
```

### 5.2 0.10% stop buffer

```text
ALL
  n=190
  decisive=185
  TP1_FIRST=101
  STOP_FIRST=84
  OPEN=5
  TP1 rate decisive=54.59%

READY-derived
  n=76
  decisive=73
  TP1_FIRST=47
  STOP_FIRST=26
  OPEN=3
  TP1 rate decisive=64.38%

never-READY-derived
  n=114
  decisive=112
  TP1_FIRST=54
  STOP_FIRST=58
  OPEN=2
  TP1 rate decisive=48.21%
```

With structural risk <=3%:

```text
ALL
  n=136
  decisive=135
  TP1_FIRST=79
  STOP_FIRST=56
  OPEN=1
  TP1 rate decisive=58.52%

READY-derived
  n=61
  decisive=60
  TP1_FIRST=37
  STOP_FIRST=23
  OPEN=1
  TP1 rate decisive=61.67%

never-READY-derived
  n=75
  decisive=75
  TP1_FIRST=42
  STOP_FIRST=33
  TP1 rate decisive=56.00%
```

Median geometry for the <=3% all-cohort case:

```text
lead before compared anchor = 55 minutes
entry-price improvement = 1.506%
structural risk = 1.784%
TP1 distance = 4.00%
```

### 5.3 0.25% stop buffer

```text
ALL
  n=190
  decisive=184
  TP1_FIRST=101
  STOP_FIRST=83
  OPEN=6
  TP1 rate decisive=54.89%

READY-derived
  n=76
  decisive=72
  TP1_FIRST=48
  STOP_FIRST=24
  OPEN=4
  TP1 rate decisive=66.67%

never-READY-derived
  n=114
  decisive=112
  TP1_FIRST=53
  STOP_FIRST=59
  OPEN=2
  TP1 rate decisive=47.32%
```

With structural risk <=3%:

```text
ALL
  n=127
  decisive=125
  TP1_FIRST=75
  STOP_FIRST=50
  OPEN=2
  TP1 rate decisive=60.00%

READY-derived
  n=56
  decisive=54
  TP1_FIRST=36
  STOP_FIRST=18
  OPEN=2
  TP1 rate decisive=66.67%

never-READY-derived
  n=71
  decisive=71
  TP1_FIRST=39
  STOP_FIRST=32
  TP1 rate decisive=54.93%
```

The wider structural buffer improves READY-derived lifecycle robustness, but
does not create enough separation from never-READY candidates to authorize a
standalone ZigZag promotion.

## 6. Paired READY transition audit

For buffer=0.10% and structural risk <=3%, 61 READY-derived candidates also had
an evaluable frozen factual plan:

```text
candidate OPEN       → factual TP1_FIRST   = 1
candidate STOP_FIRST → factual OPEN        = 2
candidate STOP_FIRST → factual STOP_FIRST  = 21
candidate TP1_FIRST  → factual OPEN        = 2
candidate TP1_FIRST  → factual STOP_FIRST  = 20
candidate TP1_FIRST  → factual TP1_FIRST   = 15
```

The 20 `candidate TP1_FIRST → factual STOP_FIRST` cases are material timing /
entry-geometry evidence.

Representative examples include:

```text
MUBARAK
XTZ
AR
NEAR
ENA
UNI
EIGEN
JUP
SYRUP
COMP
CATI
ETHFI
TUT
```

This does not establish a universal replacement win rate because factual plans
can have different target semantics. It establishes that earlier causal
structure can repair a subset of later-entry failures.

## 7. Additional ex-ante qualifier findings

Historical PQR evidence was inspected without outcome fields.

Exact generation-id joins before the early ZigZag candidate were sparse because
the structural candidate frequently appeared before the eventual generation
was created. A same-symbol prior snapshot within 60 minutes was therefore
examined only as contextual evidence, never as owner-plan identity.

Directionally useful differences:

```text
support_mature:
  winners 86.8%
  failures 63.2%

within_mode_risk_cap:
  winners 86.8%
  failures 63.2%

trigger_valid:
  winners 37.7%
  failures 21.1%
```

The exploratory combination:

```text
break/reclaim
+ support_mature
+ structural risk <=3%
+ prior contextual trigger_valid
```

was 11/13 on the available contextual sample. N=13 is too small and the join is
contextual, not exact-plan identity, so this is not promotion evidence.

A stale prior-snapshot `room_pct` did not discriminate reliably and must not
be treated as candidate-time room authority.

## 8. Interpretation

```text
CAUSAL_ZIGZAG_STRUCTURE_VALUE = STRONG
BREAK_RECLAIM_ENTRY_VALUE     = POSITIVE
STANDALONE_READY_SAFETY       = INSUFFICIENT
```

The candidate path remains:

```text
confirmed pivots
→ causal alternating swing chain
→ 5M HH
→ 5M HL
→ 15M HH+HL supportive
→ break/reclaim close over prior HH
→ structural-risk check
→ exact candidate-time context/room/support/trigger qualification
→ only then potential READY
```

## 9. Rejected shortcuts

The evidence does not support:

- HH/HL alone → READY;
- ZigZag + break alone → READY;
- stale room from an older candidate snapshot as current room authority;
- assuming a higher existing SMC score is automatically more selective;
- scoring a new entry against an old TP/SL;
- direct historical-to-canonical promotion from this tuned cohort.

## 10. Promotion boundary

```text
AUTHORITY=RESEARCH_ONLY
READY_MUTATION=NO
STRATEGY_MUTATION=NO
TARGET_AUTHORITY_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
SERVICE_RESTART=NO
NEW_TIMER=NO
NEW_SHADOW=NO
LIVE_ORDER_CHANGE=NO
```

The next valid evidence step is an exact candidate-time feature snapshot that
freezes the full causal plan before any outcome is observed:

```text
zigzag structure
break/reclaim
candidate entry
structural invalidation
risk
fresh resistance room
support maturity
anti-chase
market context
relative strength
trigger validity
derived TP ladder
```

Only independent holdout / natural forward validation may move this into an
Entry/Qualification promotion candidate.
