# Spot V4 — Timing Advisor V3 MTF Trendline Stack — Result

Status: **RESEARCH-ONLY / IMPLEMENTATION PASS / TIMING EDGE NOT EVALUABLE / NOT PROMOTABLE**
Date: **2026-10-04**

## Frozen provenance

- Pre-outcome SHA: `3eafba0adc21b4b95180ddaf3ef193356b3ee9dd`
- Raw replay SHA256: `484c66f1ef4bd9efbebb0ee688e8dfb2d2800ef7259564f70ee0abb4c16ced58`
- Semantic result SHA256: `4fca03a1fc6813f9c85896ac6994a489d03dcdebb87bb46964d2f95a11341e44`
- Fetch failures: 0
- Holdout: 12 fresh deterministic symbols
- Previously outcome-seen research symbols excluded: 42

No V3 rule, hierarchy, maturity definition, holdout, or authority was changed after outcome became available.

## What V3 implemented

V3 preserves the V2 stable-plan boundary:

```text
canonical plan fingerprint stable on 2 consecutive 5M cutoffs
-> freeze entry zone / invalidation / TP1
-> later plan generation verifies identity only
-> Timing Advisor cannot replace geometry
```

Execution-window maturity then uses independent Trendline20 Close Body instances:

```text
12H -> macro/intermediate parent boundary
4H  -> structural parent trend
1H  -> setup transition
15M -> entry acceptance
5M  -> execution
```

Trendlines are **not merged geometrically** and are **not reduced to a flat score**.

Raw slopes are normalized to percent/hour for cross-timeframe telemetry. Slope does not have gate authority in V3.

## Fresh holdout result

```text
candidate recall       = 100%
stable plan found      = 4/12 = 33.33%
EARLY advice           = 0
IDEAL advice           = 0
earlier advisory       = 0/12
fallback canonical     = 12/12
TP1->SL regressions    = 0
```

Because V3 issued no early advisory, baseline and advisory outcome metrics are identical:

| Metric | Baseline | V3 |
|---|---:|---:|
| TP1-first | 25.00% | 25.00% |
| SL-first | 58.33% | 58.33% |
| +4% hit | 41.67% | 41.67% |
| +10% hit | 8.33% | 8.33% |
| Median MFE24 | +3.3955% | +3.3955% |
| Median MAE24 | -1.6311% | -1.6311% |

Therefore V3 does **not** demonstrate a timing edge; it had zero timing exposure.

## Why no advice appeared

Eight symbols never formed a stable canonical-valid plan identity before their frozen baseline decision.

The four symbols that did form a stable plan all ended in:

```text
WAIT_HTF_ADVERSE
```

Breakdown:

- ENJUSDT -> LTF_LEADING_HTF_ADVERSE
- PROVEUSDT -> LTF_LEADING_HTF_ADVERSE
- CELRUSDT -> HTF_ADVERSE
- APEUSDT -> LTF_LEADING_HTF_ADVERSE

This confirms that the stack is distinguishing an important state rather than simply returning no signal:

```text
15M/5M can look bullish
while 12H/4H parent trend remains unrepaired.
```

That state is explicitly preserved as `LTF_LEADING_HTF_ADVERSE`, rather than being flattened into a bullish score.

## Outcome context for the four stable cases

Frozen baseline outcomes were:

- ENJUSDT: SL
- PROVEUSDT: SL
- CELRUSDT: TP1
- APEUSDT: NONE within the 24H first-touch contract

This mixed result is important.

The parent-adverse state appears useful for preventing premature early advice in ENJ/PROVE, but CELR demonstrates that an adverse parent state does **not** mean the canonical BS trade itself is invalid.

Therefore the V3 authority boundary is correct:

```text
HTF adverse
-> block EARLY timing advice only
-> do NOT reject canonical BS candidate
-> fallback canonical plan remains authoritative
```

## Interpretation

V3 passes the implementation/architecture objective:

- hierarchical 12H->4H->1H->15M->5M relationship is represented explicitly;
- parent/child conflicts are visible;
- no synthetic trendline is created;
- no flat score is used;
- no canonical candidate is lost;
- no plan geometry is mutated.

However V3 is **not promotable** because the fresh holdout produced zero EARLY/IDEAL execution windows.

This result must not be "fixed" by relaxing the 12H/4H rule on the same holdout.

## Frozen verdict

```text
MTF_TRENDLINE_STACK     = PASS_IMPLEMENTATION
PLAN_BOUNDARY           = PRESERVED
CANDIDATE_RECALL        = PASS_100_PERCENT
TP1_TO_SL_GUARDRAIL     = PASS_ZERO_REGRESSIONS
EARLY_ADVISORY_EXPOSURE = ZERO
TIMING_EDGE             = NOT_EVALUABLE
TIMING_ADVISOR_V3       = NOT_PROMOTABLE
CANONICAL_PROMOTION     = NO
RUNTIME_DEPLOYMENT      = NO
```

## Guardrail for any next iteration

Do not reinterpret this result as permission to merge 12H/4H trendlines or convert them into a score.

The next research question, if explicitly authorized, should be narrowly stated as:

> When a stable canonical plan exists and LTF execution is ready, can a preregistered **parent-repair transition** distinguish "too early" from "safe early" better than the V3 binary parent-adverse rule?

Any such iteration must:

- use a new preregistered holdout;
- preserve the V2 frozen-plan boundary;
- preserve canonical fallback;
- retain independent trendline identity per timeframe;
- not use the V3 holdout for tuning.


## External data-contract verification

Before V3 implementation, the current official Binance Spot API documentation was rechecked.

`GET /api/v3/klines` remains request weight 2 and supports the intervals used by this research, including `5m`, `15m`, `1h`, `4h`, `12h`, and `1d`.

Reference:

- https://github.com/binance/binance-spot-api-docs/blob/master/rest-api.md#klinecandlestick-data

V3 adds 12H only as research context for the MTF trendline stack. No exchange-order or BE behavior is changed.
