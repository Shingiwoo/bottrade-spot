# v3.3.19 Accounting Consistency Fix

## Cohort verdict

Confirmed failure has precedence over pending maturity.

For:

- structural pass: 2
- target-first pass: 2
- confirmed fail: 4
- pending: 2

the correct output is:

- PASS_MINIMUM_HISTORICAL_READY_ACCEPTANCE
- PASS_MINIMUM_TARGET_FIRST_ACCEPTANCE
- FAIL_FULL_COHORT_ACCEPTANCE
- PENDING_WINDOW_MATURITY_COUNT=2
- PENDING_WINDOW_MATURITY_REMAINS

It must not output only
`PENDING_FULL_COHORT_WINDOW_MATURITY`.

## Main result accounting

Exact categories:

- sendable;
- risk;
- blocked_trade_plan;
- blocked_rr.

`BLOCKED_TRADE_PLAN` is not a risk record.

Output artifacts:

- hasil_screener_risk_v3_3;
- hasil_screener_blocked_trade_plan_v3_3;
- hasil_screener_blocked_rr_v3_3;
- hasil_screener_blocked_v3_3 (legacy combined).

## Scope

No change to screening, scoring, trigger, entry, invalidation, target,
anti-chase, or historical outcome calculations.
