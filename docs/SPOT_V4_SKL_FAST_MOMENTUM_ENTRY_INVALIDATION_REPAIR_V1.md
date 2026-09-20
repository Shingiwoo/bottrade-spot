# Spot V4 — SKL FAST_MOMENTUM Entry + Invalidation Repair V1

Status: **COMPLETE DIAGNOSTIC / REPAIR DIRECTION SUPPORTED / NO PRODUCTION PROMOTION**

Date: 2026-09-20

Base Git:

```text
56dcf6c787362a63bc7450af6cd1ffe9ed5d345d
```

Preregistration commit:

```text
96907e5e080fd020cefe9c055b437eb25fbe1e3f
```

## Why this study exists

Track D classified one exact planner-admissible case as:

```text
SKLUSDT / FAST_MOMENTUM
Track C state = STOP_FIRST
classification = REPAIR_LATE_OR_TIGHT_EXECUTION
original frozen EPLR TP1 recovered after stop = YES
```

The subsequent origin-observability patch established that SKL's late planner
entry was materially farther from the original checkpoint than the legacy
`local_chase_pct` suggested:

```text
source checkpoint                    = 0.00352
source detection fill                = 0.00374
source detection move                = +6.250000%
late EPLR entry                      = 0.00403
planner-entry chase from checkpoint  = +14.488636%
planner-entry drift from detection   = +7.754011%
```

This study asks whether the failure is better explained by:

1. late materialization of an already-causal FAST geometry;
2. late-entry invalidation geometry;
3. or a wrong directional thesis.

It does **not** create a production rule.

## Selection boundary

SKL was selected because Track D already identified it as the single current
`REPAIR_LATE_OR_TIGHT_EXECUTION` case. Selection is therefore outcome-informed.

To avoid a second layer of leakage, the repair candidates themselves are frozen
only from artifacts whose market cutoff predates the scored outcome. The
candidate-geometry selection does not inspect post-repair market bars.

This makes the result diagnostic, not independent validation.

## Frozen causal sources

```text
Track D closeout
SHA256 = 4011db322b4fa6b9e5c536a590e1610703be6ff615c13218de3d60a7b761cf8c

Early Entry registration
SHA256 = 41d16bb1abababd831d2fb1c6d009b970f483371f8e9b8359169d43c94af032d

Causal geometry snapshot
SHA256 = 5e3cc408cb7236274439989b673865208932e0b7a99df2da656a4293c5d025ea

Early FAST plan
SHA256 = a1637fafdfe15c434111997b739b0df47d93253d72635432a11a8ec6f669f797

Late EPLR plan
SHA256 = 3c08cf821914a9606679ffea6113fe4db5a9bf217180753c5e7943a89f47cb72

Native provenance signal
SHA256 = a642040eb77280beca8f998902895e4bf9140f7a60c81ba304bfba30ac0f8939

Entry-quality evidence
SHA256 = 9580495663e78096fd7e57dea495f0a0456abf156673adf3f05dae6d5b055bfd
```

## Candidate A — early causal geometry materialization

The existing causal geometry for FAST_MOMENTUM was bounded to:

```text
market cutoff = 2026-09-17T22:32:38.470000Z
```

but it was materialized later:

```text
geometry observed = 2026-09-17T22:45:05.609199Z
FAST plan created = 2026-09-17T22:45:20.986451Z
materialization delay from causal cutoff = 12.708608 minutes
```

The frozen FAST geometry itself is unchanged:

```text
entry = 0.00370
SL    = 0.00361689
TP1   = 0.00390

risk  = 2.246216%
RR    = 2.406449
```

The counterfactual changes only one dimension:

```text
PLAN MATERIALIZATION TIME
```

It assumes the same geometry was available at the causal detection timestamp.
No future candle is used to alter entry, stop or target.

### Scored result

Using Binance Spot closed 5M bars and excluding the fill bar from terminal
TP/SL evidence:

```text
first entry touch = 2026-09-17T22:35:00Z
TP1_FIRST         = 2026-09-18T14:35:00Z
```

So the same causal geometry would have produced a filled, TP1-first plan if it
had been materialized before the first post-detection entry touch.

## Control — exact late EPLR

Frozen exact EPLR:

```text
signal decision = 2026-09-19T03:06:01.761809Z
entry           = 0.00403
SL              = 0.00399594
TP1             = 0.00424
risk            = 0.845161%
RR              = 6.16559
```

The signal arrived:

```text
1713.388197 minutes
```

after the original detection.

Closed 5M settlement:

```text
fill       = 2026-09-19T03:10:00Z
STOP_FIRST = 2026-09-19T03:45:00Z
```

The original TP1 was reached later, which is why Track D classified this case as
execution-geometry repair rather than direction failure.

## Negative control — widen the late stop

Combining the late entry with the old structural stop gives:

```text
entry = 0.00403
SL    = 0.00361689
risk  = 10.250868%
```

The research risk cap is 3%. This candidate is rejected **before** market
outcome scoring.

Therefore the repair is not:

```text
"keep the late entry and simply widen SL"
```

## Interpretation

The current evidence supports this narrower diagnosis:

```text
causal geometry existed from detection-time data
+ materialized after the first usable pullback touch
+ much later provenance/EPLR entry chased substantially farther
+ late invalidation then stopped before the directional thesis recovered
```

The repair direction is therefore:

```text
EARLIER MATERIALIZATION / PRESERVATION OF CAUSAL ENTRY GEOMETRY
```

not unconditional stop widening and not a universal "must wait for retest"
rule.

That distinction matters because other FAST_MOMENTUM winner controls such as
TLMUSDT and UNIUSDT also lacked an accepted retest / confirmed post-BOS 5M HL
before their trigger. A global retest mandate would therefore remove known
winners.

## Frozen evidence

```text
Preregister fixture SHA256
d30bf4f61f92bb69bd8644f13003fece78ab0dc5b77f4faefdfb3c086211986d

Binance 5M fixture SHA256
68c7298d38dc2788e2208f0ac6018d0e10fd5000ad983006151bbc76ea3b01a1

Score fixture SHA256
2f6cc3a321064531e9ee57a9f58420f325a556f0c149c4cebb02ba098e274264

Score dataset SHA256
9c968eabd0b8230f50cfd0a0d5bd63ee5a591045ed803906b5d00d39759918e1
```

## Promotion boundary

```text
PRODUCTION_PROMOTION                  = NO
ENTRY_POLICY_CHANGE                   = NO
INVALIDATION_POLICY_CHANGE            = NO
READY_MUTATION                        = NO
TELEGRAM_MUTATION                     = NO
BE_MUTATION                           = NO
LIVE_ORDER_CHANGE                     = NO
NEW_SHADOW                            = NO
EARLY_SETUP_V1_1_HISTORICAL_BACKFILL = NO
```

Reason:

```text
SINGLE_OUTCOME_SELECTED_REPAIR_CASE_RETROSPECTIVE_COUNTERFACTUAL
```

The next valid step is forward validation of materialization latency and
early-causal geometry on new post-cutover episodes, reusing existing research
paths rather than adding another permanent shadow.
