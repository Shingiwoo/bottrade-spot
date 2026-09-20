# ZIGZAG_STRUCTURE_FILTER_V1

Status: **QUALIFIED_RESEARCH / SOURCE IMPLEMENTED**
Date: **2026-09-20**

## Change declaration

```text
CHANGE_ID=ZIGZAG_STRUCTURE_FILTER_V1
PLAN=Add a causal alternating-swing filter on top of existing confirmed pivots
SECTOR_OWNER=Entry / causal structural evidence
CHANGE_TYPE=MINOR additive capability
CANONICAL_BEHAVIOR_CHANGE=NO
DIRECTLY_AFFECTED=screener_v33.smc structural evidence output
INDIRECTLY_AFFECTED=future Entry/Qualification research consumers
EXPLICITLY_UNCHANGED=Universe, Discovery, Opportunity, Lane, Strategy, Profile, Qualification authority, Target/Exit, READY, Telegram, BE execution
INPUT_CONTRACT_CHANGE=NO
OUTPUT_CONTRACT_CHANGE=YES additive non-authority fields
SCHEMA_VERSION_BEFORE=SMC 2.0.0
SCHEMA_VERSION_AFTER=SMC 2.0.0 plus additive zigzag evidence fields
REPLACED_RULE=NONE
RETIRED_COMPONENTS=NONE
SERVICE_RESTART=NO
NEW_TIMER=NO
LIVE_TRADING=FALSE
```

## Motivation

The existing BS runtime already has confirmed pivots, swing highs/lows,
HH/HL/LH/LL, CHoCH and BOS. The missing capability was a ZigZag-like
alternating-swing filter that removes inferior consecutive same-side pivots
before HH/HL/LH/LL interpretation.

The supplied PineScript reference uses the same conceptual sequence:
confirmed pivot high/low -> ZigZag-like filtering -> HH/HL/LH/LL. The BS
implementation intentionally does not copy Pine parameters 5/5. It preserves
the existing causal parameters:

- execution/internal: left=2, right=2;
- setup: left=3, right=2.

This avoids the 25-minute 5M and 75-minute 15M confirmation lag that a direct
5/5 port would introduce.

## Implementation

New function:

```text
alternating_swing_chain(frame, left, right)
```

Properties:

1. consumes only `confirmed_pivots()`;
2. sorts by confirmation time;
3. when two consecutive retained pivots have the same side, keeps the more
   extreme HIGH or LOW;
4. classifies retained highs as HH/LH and retained lows as HL/LL;
5. exposes both pivot time and confirmation time;
6. excludes unconfirmed tail pivots;
7. adds evidence only; it does not mutate READY eligibility.

New SMC outputs:

```text
internal_zigzag_structure
setup_zigzag_structure
```

Policy identifier:

```text
CAUSAL_ALTERNATING_CONFIRMED_SWINGS_V1
```

## Historical replay evidence

Replay cohort:

```text
period=2026-08-29 .. 2026-09-19
canonical frozen signals=177
symbols=121
fetch failures=0
```

Noise reduction over the 12-hour pre-READY 5M window:

```text
raw confirmed pivots=5258
retained alternating points=3907
removed=25.69%
```

The broad 12-hour first-HH->HL candidate replay is diagnostic only because it
is intentionally permissive. Median results:

```text
candidate N=176
median lead=625 min
median entry-price improvement=6.90%
+4% before -3%: candidate 134 / actual READY 76
median candidate MFE=11.23%
median actual MFE=4.63%
median candidate MAE=-1.15%
median actual MAE=-4.02%
```

Sensitivity remained positive under a much tighter three-hour window:

```text
3h all:    N=160 lead_med=115m price_med=+2.535% candidate +4-before--3=120 actual=69
3h loose:  N=143 lead_med=110m price_med=+2.511% candidate +4-before--3=105 actual=62
3h strict: N=95  lead_med=75m  price_med=+2.431% candidate +4-before--3=74  actual=45
```

Here `strict` requires supportive 15M state with both retained HH and HL.

These results justify implementing the structural evidence layer, but not
promoting it directly into canonical Entry/Qualification authority. The replay
was evaluated after the rule hypothesis was formed and therefore is not an
untouched independent holdout.

## BANK forensic fixture

For BANK signal 2026-09-14:

```text
actual READY entry=0.0307
causal alternating-swing candidate entry=0.0287
candidate confirmed 280 minutes before READY
entry-price improvement=6.97%
candidate 24h MFE=11.50%
actual 24h MFE=4.23%
candidate +4% before -3%=YES
actual +4% before -3%=NO
15M supportive state=HH + HL
```

For BANK signal 2026-08-29, the filter also found an earlier structure
candidate, but +4% occurred after a >3% adverse excursion. That episode remains
a useful negative fixture and demonstrates why ZigZag evidence must not become
a standalone READY trigger.

## Acceptance

```text
CAUSALITY=PASS
NO_UNCONFIRMED_TAIL=REQUIRED
SAME_SIDE_FILTER=REQUIRED
HH_HL_CLASSIFICATION=REQUIRED
CANONICAL_READY_MUTATION=NO
NEW_SHADOW_OR_TIMER=NO
PROMOTION_STATUS=NOT_YET_CANONICAL
```

Next promotion requirement: natural forward evidence from the existing
runtime path, followed by explicit Entry/Qualification change control if the
filter is to affect READY.


## Deployment evidence — 2026-09-20

```text
SOURCE_PR=#144
MERGED_SOURCE_SHA=907dc860baf83791fd2c3ace09f1f3a50d9c13b3
SOURCE_BLOB_SHA=8f5e021f55ea9b18c327c6d772e67f74936aa56d
RUNTIME_PATH=/home/coin_screener_v4_0_0_rc1_1/app/screener_v33/smc.py
RUNTIME_SHA256=7751ab575ec05981426c5b42c37bd2df95d5d8905625733474479046df85fa34
GIT_CONTENT_SHA256=7751ab575ec05981426c5b42c37bd2df95d5d8905625733474479046df85fa34
RUNTIME_HASH_PARITY=PASS
PY_COMPILE=PASS
RUNTIME_SMOKE=PASS
NEW_UNIT_TESTS=3/3_PASS
EXISTING_SMC_REGRESSION=14/15_PASS
BASELINE_IDENTICAL_FAILURE=test_trade_plan_blocks_near_resistance_room
SERVICE_RESTART=NO
NEW_TIMER=NO
READY_MUTATION=NO
STRATEGY_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_TRADING=FALSE
BACKUP=/home/coin_screener_v4_0_0_rc1_1/app/screener_v33/smc.py.bak.20260920-015309-298458
SECONDARY_BACKUP=/mnt/spot/ext/tmp/smc.py.pre-zigzag-907dc860
```

The existing SMC regression failure was reproduced on the pre-change runtime with
the same assertion before deployment, so it is not attributed to this change.

Deployment scope is deliberately evidence-only. The new fields are live in
runtime SMC output, but no consumer is permitted to convert them into READY
authority until explicit Entry/Qualification promotion.


## Non-BANK replication and never-READY control — 2026-09-20

### A. Non-BANK frozen READY cohort

The BANK fixture was excluded completely.

```text
period=2026-08-29 .. 2026-09-19
total frozen signals=179
BANK excluded=2
non-BANK signals=177
non-BANK symbols=121
strict 3h candidates=94
fetch failures=0
```

Strict candidate rule:

```text
5M first causal HH -> HL
AND
15M retained HH + HL supportive
AND
candidate confirmed within 3h before actual READY
```

Outcome benchmark is diagnostic `+4% before -3%` from each compared entry,
not the canonical TP1/SL contract.

```text
candidate wins=73/94 = 77.66%
actual READY wins=45/94 = 47.87%

BOTH_WIN=44
CANDIDATE_ONLY_WIN=29
ACTUAL_ONLY_WIN=1
BOTH_FAIL=20

strict coverage=94/177 = 53.11%

median lead=77.5 minutes
median entry-price improvement=2.445%

median candidate MFE=8.27%
median actual MFE=4.98%

median candidate MAE=-2.70%
median actual MAE=-5.28%
```

The single ACTUAL_ONLY_WIN case was WINUSDT on 2026-09-16. Its ZigZag
candidate was slightly worse-priced (-0.30% relative improvement) and reached
3.72% MFE while actual READY reached 4.03%. This is retained as an explicit
counterexample: earlier is not automatically better.

Representative candidate-only improvements include STRKUSDT, XTZUSDT,
ENAUSDT, SUSHIUSDT, PHAUSDT and MUBARAKUSDT.

### B. Never-READY negative-control cohort

The existing `SPOT_V4_NEVER_READY_FORWARD_OUTCOME_TRACKER_V1` was used as a
separate blocked-opportunity control. Only forward-eligible opportunities with
a complete 24h horizon were included. The same strict ZigZag state had to be
causally known within three hours before the recorded anchor.

```text
eligible never-READY opportunities=324
symbols=98
strict ZigZag candidates=152
fetch failures=0

+4% before -3% wins=79
fails=73
win rate=51.97%

median lead before anchor=30 minutes
median MFE=7.09%
median MAE=-5.70%
```

This control materially changes the interpretation. ZigZag structure is highly
useful for improving timing inside opportunities that eventually become READY,
but the structure alone is not sufficiently selective across blocked
opportunities. Large failure examples include BICOUSDT, BMTUSDT, ENAUSDT,
MOVRUSDT and TRUMPUSDT.

The never-READY tracker's own terminal-state counts are not directly comparable
to the `+4% before -3%` benchmark because its TP1 and invalidation geometry are
different.

### Replication conclusion

```text
STRUCTURAL_TIMING_VALUE=STRONG
STANDALONE_READY_SAFETY=INSUFFICIENT
PROMOTE_ZIGZAG_AS_SOLE_TRIGGER=NO
KEEP_AS_CAUSAL_ENTRY_EVIDENCE=YES
NEXT_TEST=ZIGZAG + MARKET_CONTEXT + ROOM + ANTI_CHASE + RISK_GEOMETRY
```

No runtime behavior was changed by this replication. No new service, timer,
shadow, READY authority, strategy authority, Telegram behavior or BE behavior
was introduced.


## Full-plan replay follow-up — 2026-09-20

The next-stage replay is frozen in:

```text
docs/SPOT_V4_ZIGZAG_FULL_PLAN_REPLAY_V1.md
research/fixtures/spot_v4_zigzag_full_plan_replay_v1.json
```

It evaluates the ZigZag candidate as a complete plan:

```text
5M HH -> HL
+ 15M HH+HL
+ 5M break/reclaim above prior HH
+ structural invalidation below HL
+ TP1 = max(4%, 2R)
```

Key result:

```text
READY-derived, 0.25% HL buffer:
TP1_FIRST 48 / STOP_FIRST 24 / OPEN 4
decisive TP1 rate = 66.67%

never-READY-derived, same geometry:
TP1_FIRST 53 / STOP_FIRST 59 / OPEN 2
decisive TP1 rate = 47.32%
```

With structural risk <=3%, READY-derived remains 66.67%, while never-READY
is 54.93%. This confirms positive entry-geometry value but insufficient
standalone discrimination.

No canonical promotion is authorized. Exact candidate-time context/room/support
must be frozen before an independent holdout / forward-validation stage.
