# Spot V4 — Timing Advisor V4 Parent Repair Transition — Result

Status: **RESEARCH-ONLY / IMPLEMENTATION PASS / PARENT-REPAIR HYPOTHESIS NOT EVALUATED / NOT PROMOTABLE**
Date: **2026-10-04**

## Frozen provenance

- Pre-outcome SHA: `9f543f4b60a009e916a122d56d9c515dcbc5c727`
- Raw replay SHA256: `e8d718ecc0fded4c9a08dcbb4458bcbd12b2f2d99d1747372592ca0eb6f98d67`
- Semantic result SHA256: `63710e31dfb64fa8ad9534d7ad1ef59e3c25198e13d850f2fad52625da8d29c7`
- Fetch failures: 0
- Holdout: 12 fresh deterministic symbols
- Previously outcome-seen research symbols excluded: 54

No V4 rule, holdout, parent-repair definition, or authority was changed after outcome became available.

## V4 hypothesis

V4 preserved the V2 stable-plan/frozen-geometry boundary and V3 independent MTF trendline stack.

The only new macro-adverse early path was preregistered as:

```text
12H adverse
+ 4H formally repaired
  = lower break confirmed
  + lower reclaim confirmed
  + close above lower trendline
+ 1H supportive/non-adverse
+ 15M supportive/non-adverse
+ 5M supportive/non-adverse
= EARLY_PARENT_REPAIR
```

A merely supportive/bullish 4H state was explicitly insufficient.

If 4H itself remained adverse, V4 stayed in `WAIT_4H_ADVERSE`.

## Fresh holdout result

```text
candidate recall             = 100%
stable plan found            = 4/12 = 33.33%
earlier advisory             = 1/12
EARLY_PARENT_REPAIR          = 0
EARLY_LTF_LEADING            = 0
IDEAL                        = 1
fallback canonical           = 11/12
TP1->SL regressions          = 0
```

Aggregate baseline vs V4:

| Metric | Frozen baseline | V4 |
|---|---:|---:|
| TP1-first | 16.67% | 16.67% |
| SL-first | 66.67% | 66.67% |
| +4% hit | 50.00% | 58.33% |
| +10% hit | 25.00% | 25.00% |
| Median MFE24 | +3.9798% | +4.0423% |
| Median MAE24 | -1.6206% | -1.6206% |

The one advisory case was **THEUSDT**, via the normal `IDEAL` path rather than the new parent-repair path:

- lead: 550.476 minutes earlier;
- entry-price improvement: +3.5340%;
- baseline first event: SL;
- advisory first event: SL;
- baseline MFE24: 0.0%;
- advisory MFE24: +4.0576%;
- baseline MAE24: -9.2288%;
- advisory MAE24: -2.0942%.

This materially improved the excursion path and +4% capture, but did not convert the frozen TP1-first outcome.

## Stable-plan blocker diagnosis

Four symbols formed a stable plan:

- **THEUSDT** -> `IDEAL` -> earlier advice
- **BABABUSDT** -> `WAIT_4H_ADVERSE`
- **LSKUSDT** -> `WAIT_4H_ADVERSE` / `LTF_LEADING_4H_ADVERSE`
- **XECUSDT** -> `WAIT_MACRO_ADVERSE` / `MACRO_ADVERSE_4H_REPAIRED_LTF_INCOMPLETE`

XEC is the most relevant parent-repair observation:

```text
12H adverse
+ 4H formally repaired
+ downstream alignment incomplete
= WAIT_MACRO_ADVERSE
```

Therefore the preregistered guardrail worked as designed: formal 4H repair alone did not unlock early advice.

## Interpretation

V4 validates the state-machine implementation, but **does not evaluate the new parent-repair hypothesis**, because the fresh holdout produced zero `EARLY_PARENT_REPAIR` exposures.

The one observed benefit came through the already-supported normal `IDEAL` path.

This result must not be used to loosen the 1H/15M/5M alignment requirement on XEC or any other symbol in this holdout.

## Frozen verdict

```text
STATE_MACHINE_IMPLEMENTATION       = PASS
PLAN_BOUNDARY                      = PRESERVED
CANDIDATE_RECALL                   = PASS_100_PERCENT
TP1_TO_SL_GUARDRAIL                = PASS_ZERO_REGRESSIONS
PARENT_REPAIR_TRANSITION_EXPOSURE  = ZERO
NORMAL_IDEAL_EXPOSURE              = ONE
PARENT_REPAIR_HYPOTHESIS           = NOT_EVALUATED
TIMING_ADVISOR_V4                  = NOT_PROMOTABLE
CANONICAL_PROMOTION                = NO
RUNTIME_DEPLOYMENT                 = NO
```

## Guardrail for continuation

Do not modify V4 using this holdout.

If this research continues, the next step should not be another threshold relaxation. It should be an **exposure-design audit**:

- quantify how often stable plans ever produce formal 4H repair before baseline;
- quantify whether downstream 1H/15M/5M alignment arrives before, at, or after the canonical decision;
- use those counts to decide whether the parent-repair state is too rare to be operationally useful;
- keep all outcome labels hidden during that exposure audit.

Only after an outcome-blind exposure audit should another fresh holdout be preregistered.

## External contract verification

The current official Binance Spot API documentation was rechecked before V4.

`GET /api/v3/klines` remains weight 2 and supports `5m`, `15m`, `1h`, `4h`, `12h`, and `1d`.

No exchange-order or BE behavior was changed.
