# Capital Rotation V2 — E1 Sector Breadth 1H / 4H

**Date:** 2026-10-08
**Scope:** Session 14 / PR E1 from PR #965
**Base main:** 88689fae04ba8d11686eeb884df49896aaa31d6f
**Decision authority:** NONE
**Execution effect:** NONE
**Production runtime mutation:** NO

## Objective

Add:

~~~text
breadth_positive_1h
breadth_positive_4h
sector_median_return_1h
sector_median_return_4h
~~~

Reuse existing taxonomy and existing per-symbol return evidence.

## Source audit

30D Capital Rotation memory has no 1H/4H returns.

Existing live sources observed:

~~~text
Unified Attention Sonar
  96 rows
  83 with change_1h/change_4h

Unified Market Context
  69 live rows at audit time
  causal closed-candle ret_1h/ret_4h
~~~

E1 chooses Unified Market Context because it carries explicit causal-boundary
verification and closed Spot candle semantics.

No full-universe short-horizon snapshot currently exists in the runtime.

## Contract

Accepted rows:

~~~text
causal_boundary_verified = true
future_source_read        = false
~~~

Duplicate symbol rows select the latest observed_at.

Sector aggregation uses only PRIMARY taxonomy members that are active in the
existing Capital Rotation memory snapshot.

~~~text
breadth_positive_horizon
= positive observed returns / observed returns * 100

sector_median_return_horizon
= median of observed causal member returns
~~~

Missing members do not enter the denominator.

Coverage is explicit:

~~~text
observed_member_count_1h
observed_member_count_4h
short_horizon_coverage_1h
short_horizon_coverage_4h
~~~

## Important E1 boundary

~~~text
short_horizon_used_for_sector_strength = false
~~~

E1 is observability only. Existing sector_strength_score remains based on the
pre-E1 30D memory/breadth model.

This is necessary because current short-horizon coverage is partial.

## Frozen same-input VPS evidence

Using the existing frozen Capital Rotation input:

~~~text
sectors                   = 20
sectors with 1H evidence  = 17
sectors with 4H evidence  = 17

observed 1H members       = 70
observed 4H members       = 70

median sector coverage 1H = 0.16
median sector coverage 4H = 0.16
~~~

Examples:

~~~text
STORAGE
  observed 2 / 4
  breadth 1H = 100%
  breadth 4H = 100%
  median return 1H = +2.3228%
  median return 4H = +3.1647%

DEFI
  observed 8 / 31
  breadth 1H = 87.5%
  breadth 4H = 75%
  median return 1H = +0.4759%
  median return 4H = +0.5701%
~~~

These values must not be interpreted as full-sector confidence yet because E5
sector-size normalization / small-N confidence has not been implemented.

## Behavioral parity

Frozen D3 -> E1:

~~~text
STATE_EQUAL      = true
DOWNSTREAM_EQUAL = true
~~~

D1-D3 research state gates are unchanged.

## Binance verification

Official Binance Spot REST market-data documentation was rechecked on
2026-10-08. Kline/Candlestick data remains the canonical Spot market-data
family used upstream by Unified Market Context.

E1 adds no Binance request. It only aggregates existing causal UMC returns.

## Validation

~~~text
broad relevant regression = 186 PASS / 1 SKIP
frozen same-input parity   = PASS
git diff --check           = PASS
~~~

## Schema

~~~text
Capital Rotation Sector Map 1.0.0 -> 1.1.0
Capital Rotation Shadow     1.3.0 -> 1.4.0
~~~

## Safety

~~~text
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
SECTOR_STRENGTH_CHANGE=NO
STATE_CHANGE=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
PRODUCTION_RUNTIME_MUTATION=NO
~~~

**E1 verdict: PASS_SOURCE — ready for review/merge.**

Next bounded session: **E2 — sector breadth 24H / 7D.**
