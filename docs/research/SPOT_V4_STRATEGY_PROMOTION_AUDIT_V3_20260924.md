# Spot V4 — Strategy Promotion Audit V3

**Status:** COMPLETE / RESEARCH AUDIT / NO STRATEGY PROMOTION  
**Date:** 2026-09-24  
**Evaluated Git main:** `39599a7502367a0305e888e60436026904dc1fbf`

## Purpose

Re-evaluate Strategy promotion using current Spot V4 evidence after canonical Lane activation.

This audit explicitly separates three evidence domains:

1. point-in-time Strategy Matrix detection movement;
2. exact frozen EPLR trade-plan lifecycle;
3. new post-Lane exact-generation Canonical READY identities.

Detection movement is not treated as trading win rate and cannot by itself grant canonical Strategy authority.

## Authority boundary

```text
Lane     = CANONICAL_ACTIVE
Strategy = UNPROMOTED / null
Profile  = UNPROMOTED / null

STRATEGY_MUTATION = NO
PROFILE_MUTATION  = NO
READY_MUTATION    = NO
PAPER_MUTATION    = NO
TELEGRAM_MUTATION = NO
BE_MUTATION       = NO
LIVE_ORDER_CHANGE = NO
```

The V1/V2 Strategy registry frozen on 2026-09-10 is considered stale for a new promotion decision. It remains historical evidence only.

## Binance market-data contract recheck

Official Binance Spot documentation was rechecked before the audit.

The current official Spot API documentation still defines `GET /api/v3/klines`, including 5m/15m/1h/4h intervals, bounded `startTime` / `endTime`, chronological responses, and kline close time in response field [6]. Public market-data-only access also remains available through `data-api.binance.vision`.

This audit does not submit orders and does not alter exchange execution.

## OOS detection cohort

Frozen audit cutoff:

```text
detection_at >= 2026-09-11T00:00:00Z
terminal only
MFE available
unique unit = detection_id
```

Control:

```text
BUY_ALL terminal OOS = 613
+4% hits             = 362
+4% rate             = 59.05%
95% Wilson CI        = 55.12% .. 62.88%
```

The V3 movement triage gate is deliberately research-only:

```text
terminal N >= 60
+4% rate >= 65%
uplift vs BUY_ALL >= +8pp
lower 95% CI > BUY_ALL point rate

PASS => QUALIFIED_RESEARCH
NOT => no promotion authority
```

This gate is an audit triage rule, not an already-independent promotion holdout.

## V3 cell result

| Cell | N | +4% | Uplift | V3 status |
|---|---:|---:|---:|---|
| FAST_BREAKOUT | 76 | 77.63% | +18.58pp | QUALIFIED_RESEARCH |
| FAST_MOMENTUM | 140 | 72.14% | +13.09pp | QUALIFIED_RESEARCH |
| MEDIUM_MOMENTUM | 178 | 70.22% | +11.17pp | QUALIFIED_RESEARCH |
| SWING_MOMENTUM | 191 | 68.06% | +9.01pp | QUALIFIED_RESEARCH |
| MEDIUM_BREAKOUT | 83 | 67.47% | +8.42pp | VALIDATION |
| SWING_BREAKOUT | 83 | 62.65% | +3.60pp | VALIDATION |
| FAST_PULLBACK | 66 | 56.06% | -2.99pp | REJECT_CURRENT_V3 |
| MEDIUM_PULLBACK | 61 | 47.54% | -11.51pp | REJECT_CURRENT_V3 |
| MEDIUM_TREND_FOLLOWING | 157 | 61.78% | +2.73pp | REJECT_CURRENT_V3 |
| SWING_PULLBACK | 36 | 58.33% | -0.72pp | REJECT_CURRENT_V3 |
| SWING_TREND_FOLLOWING | 132 | 61.36% | +2.31pp | REJECT_CURRENT_V3 |
| FAST_REVERSAL_EXHAUSTION | 0 | n/a | n/a | EVIDENCE_MISSING |
| MEDIUM_REVERSAL_EXHAUSTION | 0 | n/a | n/a | EVIDENCE_MISSING |
| SWING_REVERSAL_RECLAIM | 0 | n/a | n/a | EVIDENCE_MISSING |

### Overlap / arbitration warning

The 613 OOS detections are highly overlapping across Matrix cells.

```text
0 matches  = 299
1 match    = 76
2 matches  = 40
3 matches  = 38
4 matches  = 24
5 matches  = 61
6 matches  = 26
7 matches  = 21
8 matches  = 25
9 matches  = 2
11 matches = 1
```

Therefore a high per-cell +4% rate does not prove a unique Strategy owner.

Useful incremental diagnostics:

```text
FAST_BREAKOUT unique outside other V3-qualified cells:
18 rows / 83.33% +4%

FAST_MOMENTUM:
0 unique rows outside other V3-qualified cells

MEDIUM_MOMENTUM:
9 unique rows / 44.44% +4%

SWING_MOMENTUM:
57 unique rows / 59.65% +4%
```

This is why V3 does not create a new static priority from the same outcome-inspected cohort.

## Exact frozen-plan veto

The previously frozen 37 EPLR plans were matured using the same preregistered 24h lifecycle policy; no target, entry, stop, or selection rule was changed.

```text
exact EPLR identity      = 37 / 37
24h horizon complete     = 37 / 37
market fetch errors      = 0

planner-admissible       = 10
decisive                 = 9
TP1_FIRST                = 4
STOP_FIRST               = 5
AMBIGUOUS                = 1
TP1_FIRST / decisive     = 44.44%
```

Planner-admissible exact-plan breakdown:

```text
FAST_MOMENTUM
  2 TP1 / 2 STOP = 50.00%

MEDIUM_MOMENTUM
  0 TP1 / 1 STOP = 0.00%

MEDIUM_TREND_FOLLOWING
  2 TP1 / 2 STOP + 1 ambiguous = 50.00%
```

There is no planner-admissible exact EPLR cohort for FAST_BREAKOUT or SWING_MOMENTUM in the old frozen set.

Result:

```text
EXACT_PLAN_EDGE_ESTABLISHED = NO
PROMOTION_AUTHORIZED        = NO
```

## Post-Lane forward freeze

The audit also freezes the first current exact-generation Strategy annotations attached to Canonical READY plans whose Lane authority is already CANONICAL_ACTIVE.

At freeze time:

```text
post-Lane exact-generation READY rows = 9
outcome joined                        = NO
strategy authority                    = UNPROMOTED
```

The frozen rows include current research identities for FAST_PULLBACK, MEDIUM_PULLBACK, FAST_BREAKOUT and SWING_MOMENTUM. Rows that are not V3 promotion candidates are intentionally retained as unbiased controls and must not be removed after outcomes are known.

Machine-readable identities and plan hashes are stored in:

`research/fixtures/spot_v4_strategy_promotion_audit_v3_20260924.json`

## Forward validation preregistration

Before joining outcome to the post-Lane cohort, V3 freezes the next review gate:

```text
historical backfill                         = NO
exact generation identity                   = REQUIRED
canonical Lane must match frozen identity   = REQUIRED
immutable Canonical READY plan_hash         = REQUIRED
outcome feedback into Strategy identity     = FORBIDDEN
same-bar ambiguity                          = non-decisive, reported
automatic promotion                         = NO

promotion-review cells:
  FAST_BREAKOUT
  FAST_MOMENTUM
  MEDIUM_MOMENTUM
  SWING_MOMENTUM

minimum decisive exact-plan outcomes/cell   = 30
minimum TP1_FIRST rate                      = 65%
```

Passing this gate still does not auto-promote Strategy. A separate canonical change-control review is required.

## Current registry

```text
QUALIFIED_RESEARCH
  FAST_BREAKOUT
  FAST_MOMENTUM
  MEDIUM_MOMENTUM
  SWING_MOMENTUM

VALIDATION
  MEDIUM_BREAKOUT
  SWING_BREAKOUT

REJECT_CURRENT_V3
  FAST_PULLBACK
  MEDIUM_PULLBACK
  MEDIUM_TREND_FOLLOWING
  SWING_PULLBACK
  SWING_TREND_FOLLOWING

EVIDENCE_MISSING
  FAST_REVERSAL_EXHAUSTION
  MEDIUM_REVERSAL_EXHAUSTION
  SWING_REVERSAL_RECLAIM
```

`REJECT_CURRENT_V3` means rejected from the current promotion path, not permanently forbidden as a research hypothesis.

## Evidence identity

VPS full audit receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/audits/
strategy-promotion-audit-v3-20260924/strategy_promotion_audit_v3.json

SHA256 =
d524754e7bfa4eae2eeb450bd10b2afd5ec28ea3e3d2b59ce49241898ce03f76
```

Frozen EPLR maturity artifact:

```text
SHA256 =
148a9e500358b9537fde216abcf9a6e5d4897a42a6d4a5076698a1f4f6b9c575
```

Source hashes at audit time:

```text
Strategy Matrix latest summary =
c0d453c1061ba2384bb3d5eaaf79789a3b750436791a04b4252461ae063f9056

Final Qualification inputs latest =
14dc53fa8bce7bc6777f29d3572ffa5e9ea3a6681cfde111f08b697df9f6226f

Canonical READY feed =
7e6791d043d4d7567c6f55f06ae22cc177b23197509c37bb48cb3f4761060e3
```

## Final verdict

```text
FINAL_STATUS              = COMPLETE_STRATEGY_PROMOTION_AUDIT_V3
STRATEGY_PROMOTION        = NO
CANONICAL_STRATEGY        = null / UNPROMOTED
PROFILE_PROMOTION         = NO
RUNTIME_DEPLOY            = NO
SERVICE_RESTART           = NO
NEW_TIMER                 = NO
NEW_SHADOW                = NO

NEXT_GATE =
INDEPENDENT_EXACT_GENERATION_FORWARD_PLAN_OUTCOME
BY_FROZEN_V3_STRATEGY_IDENTITY
```
