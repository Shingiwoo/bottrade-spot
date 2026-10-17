# SWING Lane-Native Invalidation Forensic — 2026-10-03

Status: **READ-ONLY AUDIT / DESIGN EVIDENCE ONLY**

Repository baseline:

~~~text
main_sha = 239dacac803cbab13dd6df5cd58b601fb591caa6
~~~

Runtime inspected:

~~~text
/home/coin_screener_v4_0_0_rc1_1
~~~

Primary thesis reference: SWING-THESIS.md

Canonical contract reference: docs/canonical/sectors/LANE_STRATEGY.md

This document records forensic evidence only. It does **not** change canonical Lane ownership, READY qualification, PAPER admission, Target/Exit, BE, or live execution.

## 1. Question

The audit tests the main prerequisite described by SWING-THESIS.md:

> SWING must not behave as FAST with a longer target horizon.

The specific question is whether current SWING PAPER invalidation represents execution invalidation or SWING thesis invalidation.

The target architecture requires these to be distinct.

Intended future semantic:

~~~text
FAST execution structure     -> 5M / 15M
MEDIUM thesis authority      -> 1H / 4H
SWING thesis authority       -> 4H / D1
~~~

A 5M execution failure may close an entry attempt without proving that a 4H/D1 SWING thesis has failed.

## 2. Data inspected

Runtime PAPER source:

~~~text
research/spot_v4_signal_dev_paper_v1/signals/*.json
~~~

Observed cohorts:

~~~text
SWING total      = 22
TP1-first        = 11
SL-first         = 11

MEDIUM total     = 67
TP1-first        = 23
SL-first         = 42
other/wait       = 2
~~~

The shared historical layer at /mnt/bottrade-data did not contain complete derived 4H/D1 coverage for all eleven SWING losers. Missing historical candles were therefore read directly from Binance Spot public kline data.

The forensic structure reconstruction used closed 4H and D1 candles only. No future candle was used to define a causal swing support at READY time.

## 3. Runtime invalidation identity

Current runtime evidence:

~~~text
SWING invalidation anchor timeframe
5M = 22 / 22 = 100%
~~~

Split by outcome:

~~~text
SWING TP1-success = 11 / 11 anchored to 5M
SWING SL-first    = 11 / 11 anchored to 5M
~~~

Average generation risk:

~~~text
SWING TP1-success avg generation risk ~= 2.17%
SWING SL-first    avg generation risk ~= 1.67%
~~~

Therefore current SWING PAPER INVALID is execution-structure invalidation, not a lane-native 4H/D1 thesis invalidation contract.

## 4. Eleven SWING SL-first cases

| Symbol | Runtime invalid | Invalid vs causal 4H support | Max return <=7d from original entry | HTF observation |
|---|---:|---:|---:|---|
| WIFUSDT | 0.2326 | +4.92% above | +9.99% | no 4H/D1 thesis break confirmed at runtime invalid |
| ACEUSDT | 0.1835 | +4.92% above | +27.92% | no 4H/D1 thesis break confirmed at runtime invalid |
| SAGAUSDT | 0.0360 | +30.77% above | +24.44% | 4H later broke; D1 break not confirmed in window |
| STEEMUSDT | 0.06716 | +8.81% above | +2.16% | no 4H/D1 thesis break confirmed at runtime invalid |
| SPELLUSDT | 0.0001099 | +20.37% above | +3.05% | no 4H/D1 thesis break confirmed at runtime invalid |
| WLDUSDT | 0.5283 | +24.01% above | +10.28% | no 4H/D1 thesis break confirmed at runtime invalid |
| LSKUSDT | 0.3596 | +7.54% above | -6.29% | 4H then D1 later broke |
| STGUSDT | 0.1330 | 2.49% below causal 4H swing | +27.66% | 4H broke but D1 remained intact in observed window |
| ARUSDT | 4.377 | +8.80% above | +3.46% | no 4H/D1 thesis break confirmed at runtime invalid |
| ALICEUSDT | 0.2011 | +25.53% above | +18.46% | no 4H/D1 thesis break confirmed at runtime invalid |
| NOMUSDT | 0.002718 | +30.61% above | +0.32% | no 4H/D1 thesis break confirmed at runtime invalid |

Important limitation: the 4H/D1 checks above are a **forensic structural proxy**, not the full future SWING thesis engine. They do not include all intended inputs such as W1/3D trend stage, narrative, fundamental risk, sector-relative strength, or remaining HTF room.

Even with that limitation, the current runtime stop cannot be interpreted as proof of full SWING thesis failure.

## 5. False-invalidation evidence

Of the eleven SWING records classified as SL-first, six later moved at least +4% from the original entry inside the seven-day SWING horizon:

~~~text
WIF    +9.99%
ACE   +27.92%
SAGA  +24.44%
WLD   +10.28%
STG   +27.66%
ALICE +18.46%
~~~

Therefore:

~~~text
6 / 11 = 54.5%
~~~

Three recovered at least +20%:

~~~text
ACE
SAGA
STG

3 / 11 = 27.3%
~~~

This is **not** evidence that a wider stop should have been used. It is evidence that current SL_FIRST mixes at least two distinct events:

~~~text
execution timing failure
vs
actual SWING thesis failure
~~~

## 6. ALICE as a requalification fixture

First ALICE SWING generation:

~~~text
READY      = 2026-10-01T17:39:28Z
entry_ref  = 0.2031
5M invalid = 0.2011
invalid_at = 2026-10-01T17:41:00Z
~~~

The attempt was invalidated approximately two minutes after READY.

A later independent ALICE SWING generation:

~~~text
READY      = 2026-10-01T18:54:20Z
entry_ref  = 0.2053
highest TP = TP4
MFE        ~= +17.25%
~~~

This supports the future state model:

~~~text
execution attempt INVALID
!=
parent SWING thesis automatically INVALID

if HTF thesis remains valid:
  wait for a new causal generation
  allow a fresh execution attempt
~~~

Generation-identity discipline must remain preserved; this does not authorize stale-generation reuse.

## 7. LSK as the opposite fixture

LSK runtime:

~~~text
READY      = 2026-09-26T20:50:45Z
invalid_at = 2026-09-26T20:58:00Z
~~~

At runtime invalidation, the 5M stop was still approximately 7.54% above the causal 4H swing support proxy.

Initial interpretation:

~~~text
EXECUTION INVALID
THESIS FAILURE NOT YET CONFIRMED
~~~

Later observation:

~~~text
4H structural break -> later
D1 structural break -> later
max <=7d return from original entry ~= -6.29%
~~~

A future lane-native engine could therefore represent:

~~~text
entry attempt failed
-> SWING thesis remains under observation
-> later HTF deterioration
-> SWING thesis INVALID
-> no further supported LONG re-entry
~~~

## 8. Simple 4H pivot state is not sufficient

A simple causal 4H swing-low state did not separate winners and losers.

~~~text
SWING winners:
  4H HL = 7
  4H LL = 4

SWING losers:
  4H HL = 7
  4H LL = 4
~~~

Therefore the repair must **not** become:

~~~text
4H HL -> SWING PASS
4H LL -> SWING FAIL
~~~

The intended SWING thesis needs richer evidence:

~~~text
market regime
+ W1 / 3D / D1 / 4H structure
+ trend stage
+ narrative / catalyst / fundamental risk
+ relative strength / sector leadership
+ liquidity / sustained participation
+ remaining HTF room
+ scenario model
+ lane-native thesis invalidation
~~~

## 9. MEDIUM boundary check

The same structural issue exists in MEDIUM.

~~~text
MEDIUM total = 67
5M invalidation anchor = 67 / 67 = 100%
~~~

For the 42 MEDIUM SL-first records:

~~~text
generation risk min    ~= 0.066%
generation risk median ~= 1.329%
generation risk avg    ~= 1.493%
generation risk max    ~= 2.828%
~~~

For the 23 MEDIUM TP1-success records:

~~~text
generation risk median ~= 1.675%
generation risk avg    ~= 1.693%
~~~

This supports a separate MEDIUM lane-native audit using 1H/4H leg authority. No MEDIUM production change is authorized by this document.

## 10. Design conclusion

Current canonical Lane identity is already promoted, but lane-native thesis durability is not yet implemented.

Current behavior is effectively:

~~~text
SWING lane identity
+ SWING target capacity
+ 5M generation invalidation
~~~

The intended future separation is:

~~~text
EXECUTION_INVALIDATION
  lower-timeframe execution attempt failed
  economic attempt may close
  campaign thesis does not automatically die

THESIS_INVALIDATION
  lane-authority structure failed
  campaign becomes invalid
  parent support is removed
~~~

For SWING:

~~~text
execution refinement = 1H / 15M / optional 5M
thesis authority     = 4H / D1, enriched by W1 / 3D context
~~~

For MEDIUM:

~~~text
execution refinement = 15M / optional 5M
thesis authority     = 1H / 4H
~~~

## 11. What must NOT be done

This audit does **not** support simply widening current SL to nearest 4H or D1 support.

Observed runtime invalids can sit many percentage points above HTF support. Blindly moving economic SL to HTF structure would materially alter risk geometry.

~~~text
WIDEN_CURRENT_SL_TO_4H = NOT AUTHORIZED
WIDEN_CURRENT_SL_TO_D1 = NOT AUTHORIZED
~~~

The repair is state separation, not a mechanical wider stop.

## 12. Proposed next research phase

Proposed name:

~~~text
SWING_LANE_NATIVE_THESIS_V1
~~~

Recommended initial authority:

~~~text
RESEARCH / SHADOW ONLY
~~~

It should record, without mutating Canonical READY or PAPER:

~~~text
swing_thesis_id
generation_id
market_context_id

W1 state
3D state
D1 thesis state
4H active-leg state

execution_invalidation
execution_invalid_at

thesis_invalidation
thesis_invalid_at

thesis_status:
  BUILDING
  CONFIRMED
  WAIT_ENTRY
  ACTIVE
  DEGRADED
  INVALID

reentry_eligible
reentry_reason
~~~

Historical validation should measure at minimum:

~~~text
execution failures
true HTF thesis failures
execution failures followed by valid requalification
MFE / MAE after execution failure
time from execution failure to thesis invalidation
time from execution failure to successful re-entry
+20% / +40% / +50% / +100% path evidence
~~~

Only after shadow evidence is sufficient should any change to PAPER economic behavior or exit policy be proposed.

## 13. Safety boundary

~~~text
RUNTIME_SOURCE_CHANGE = NO
LANE_DECISION_CHANGE  = NO
STRATEGY_CHANGE       = NO
PROFILE_CHANGE        = NO
ENTRY_CHANGE          = NO
TARGET_EXIT_CHANGE    = NO
READY_CHANGE          = NO
PAPER_CHANGE          = NO
TELEGRAM_CHANGE       = NO
BE_CHANGE             = NO
LIVE_ORDER_CHANGE     = NO
SERVICE_RESTART       = NO
~~~

## 14. Audit verdict

~~~text
FINAL_STATUS = EVIDENCE_SUPPORTS_LANE_NATIVE_INVALIDATION_RESEARCH

SWING_CANONICAL_LANE_PROMOTED          = YES
SWING_RUNTIME_INVALIDATION_ANCHOR      = 5M_22_OF_22
SWING_SL_FIRST                         = 11
SWING_SL_FIRST_RECOVERED_GE_4PCT_7D   = 6
SWING_SL_FIRST_RECOVERED_GE_20PCT_7D  = 3
SIMPLE_4H_HL_LL_SEPARATES_OUTCOME     = NO

MEDIUM_RUNTIME_INVALIDATION_ANCHOR     = 5M_67_OF_67

WIDEN_SL_DIRECTLY                      = NO
DUAL_INVALIDATION_RESEARCH_REQUIRED   = YES
MULTI_HORIZON_CAMPAIGN_READY          = NO
~~~

Next recommended work:

~~~text
SWING_LANE_NATIVE_THESIS_V1
-> historical causal replay
-> research/shadow
-> forward PAPER evidence
-> promotion review only after sufficient evidence
~~~
