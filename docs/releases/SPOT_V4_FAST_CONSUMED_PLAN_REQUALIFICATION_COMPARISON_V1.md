# Spot V4 — Consumed-Plan Requalification Comparison V1

Date: 2026-10-02

Status: **IMPLEMENTED / PREDEPLOY**

## Purpose

Separate the quality of the first fresh requalification from later retries tied
to the same immutable suppressed baseline plan.

The comparison is research-only. It does not change admission, READY, execution,
or any trading threshold.

## Comparison unit

One baseline unit is:

```text
signal_id + generation_id + baseline plan_hash
```

For each immutable baseline plan:

```text
earliest frozen fresh shadow = PRIMARY_REQUALIFICATION
later frozen shadow plans    = REPEAT_REQUALIFICATION
```

Raw source rows are preserved. No historical row is deleted or rewritten.

The suppressed baseline remains provenance only:

```text
baseline disposition = SUPPRESSED_CONSUMED_PLAN
scored_as_trade       = false
```

Therefore V1 does **not** invent counterfactual baseline trade PnL.

## Current forensic evidence

Read-only dry-run against the live consumed-plan snapshot:

```text
source frozen shadow plans       = 42
unique immutable baseline plans  = 24
missing baseline identity        = 0
baseline scored as trade         = 0
baseline TP1 consumed at freeze  = 42 / 42

all raw frozen:
  decisive                      = 30
  TP1_FIRST                     = 10
  STOP_FIRST                    = 20
  TP1 rate                      = 33.3333%

PRIMARY_REQUALIFICATION:
  frozen                        = 24
  open                          = 7
  decisive                      = 17
  TP1_FIRST                     = 8
  STOP_FIRST                    = 9
  TP1 rate                      = 47.0588%
  median MFE decisive           = +6.701031%
  median MAE decisive           = -3.349344%
  median entry markup           = +8.495444%
  median age from baseline      = 16.299816h

REPEAT_REQUALIFICATION:
  frozen                        = 18
  open                          = 5
  decisive                      = 13
  TP1_FIRST                     = 2
  STOP_FIRST                    = 11
  TP1 rate                      = 15.3846%
  median MFE decisive           = +4.397835%
  median MAE decisive           = -5.741349%
  median entry markup           = +17.128080%
  median age from baseline      = 19.031244h

PRIMARY - REPEAT TP1 rate       = +31.6742 pp
```

This is descriptive evidence. It is not a promotion or gate decision.

## Output contract

Runtime artifact:

```text
research/spot_v4_fast_consumed_plan_requalification_comparison_v1/latest.json
```

Each row carries:

- baseline identity and disposition;
- primary/repeat classification and ordinal;
- baseline entry and TP1;
- fresh entry and freeze time;
- entry markup from baseline;
- old TP1 distance from fresh entry;
- whether old TP1 was already consumed at fresh freeze;
- hours since baseline decision;
- current decision action / qualification;
- structural risk / target edge / resistance room;
- EMA13 extension / drawdown / recovery lane;
- BTC verdict / RS slopes / flow fields;
- forward state, MFE, MAE and existing 2h/6h/12h snapshots.

The producer is derived only from the existing consumed-plan snapshot. It adds:

```text
new market request = false
new scheduler      = false
```

It runs fail-open inside the existing Signal Dev PAPER cycle after the consumed
shadow snapshot has been persisted.

## Safety boundary

```text
DECISION_AUTHORITY          = NONE
EXECUTION_EFFECT            = NONE
AUTOMATIC_PROMOTION         = false
OUTCOME_FEEDBACK_SELECTION  = false
ADMISSION_CHANGE            = false
QUALITY_THRESHOLD_CHANGE    = false
READY_MUTATION              = false
PAPER_MUTATION              = false
TELEGRAM_MUTATION           = false
BE_MUTATION                 = false
LIVE_ORDER_CHANGE           = false
NEW_SCHEDULER               = false
NEW_MARKET_REQUEST          = false
```

## Validation

```text
comparison tests             = 6/6 PASS
existing consumed-plan tests = 10/10 PASS
combined targeted tests      = 16/16 PASS
comparison module py_compile = PASS
Signal Dev runner py_compile = PASS
live comparison dry-run      = PASS
git diff --check             = PASS
```

The runner cannot be imported directly from the worktree before deployment
because it intentionally prepends the production app root to `sys.path`; that
predeploy import would not contain the new module yet. Syntax compilation and
isolated module tests are used before exact-SHA runtime cutover.

## Binance compatibility

Official Binance Spot API changelog was rechecked on 2026-10-02 and still shows
Last Updated 2026-07-27.

This comparison adds no Binance request and changes no endpoint, kline,
request-weight, signing, order, or execution semantics.

## Deployment acceptance

Require after exact-SHA cutover:

1. module + Signal Dev runner runtime hash parity;
2. no scheduler/service/timer restart;
3. first natural Signal Dev cycle remains successful;
4. consumed-plan shadow remains PASS;
5. comparison sidecar = PASS;
6. runtime artifact reproduces current baseline grouping without identity loss;
7. no READY/PAPER/Telegram/BE/LIVE mutation;
8. Git closeout documentation records natural-cycle evidence.

## Decision rule after this phase

V1 authorizes only a cleaner comparison denominator.

It does **not** yet authorize:

- blocking repeat requalification in canonical logic;
- promoting primary requalification;
- changing RS/flow/anti-chase/resistance/risk thresholds.

Those decisions require forward evidence using the primary-vs-repeat split.
