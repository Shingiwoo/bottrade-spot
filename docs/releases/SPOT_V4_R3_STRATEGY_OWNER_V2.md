# Spot V4 R3 Strategy Owner V2

Date: 2026-09-28

Status: **ACTIVE_FORWARD_SHADOW_NATURAL_CYCLE_PASS**

## Purpose

R3 converts R1 preserved multi-label Strategy origin evidence into one deterministic causal research owner after R2 proves exact lineage. It does not grant canonical Strategy authority.

## Accepted implementation

```text
implementation PR #458
runtime import-path hotfix PR #459
deploy SHA = dd9b77969efcac6ebd3642c54c63dada6d0fac3e
script SHA256 = 62eebdd08ea9589d2d858ccf35a893b55229b9486ffb25d4996c5dd534f1df75
runtime hash parity = PASS
```

Runtime:

```text
/home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_r3_strategy_owner_v2.py
```

State:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_r3_strategy_owner_v2
```

Receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_r3_strategy_owner_v2/R3_DEPLOYMENT_RECEIPT.txt
```

## Owner policy

R3 requires the exact canonical lane. It does not fall back to a different lane merely to force an owner.

Within the exact lane, candidates must preserve complete R1 origin evidence:

```text
full_match = true
pattern_match = true
selection_overlay_pass = true
```

The deterministic causal ordering is:

```text
1. exact canonical-lane compatibility
2. semantic completeness guard
3. meaningful pattern completeness
4. earliest origin first_seen timestamp
5. technical rule-count specificity
6. stable Strategy Matrix order as final tie-break only
```

No future or outcome fields participate.

## Momentum policy

The accepted Phase-B rule remains:

```text
MOMENTUM = UNDER_SPECIFIED_AFTER_RS_SPLIT
```

A Momentum candidate may still be emitted as a research owner if it is the only viable exact-lane origin, but `promotion_semantics_eligible=false`. When a complete technical family is available, incomplete Momentum semantics cannot suppress it.

This is not a removal of Momentum from the Strategy Matrix.

## Phase-B 2,140 replay

```text
anchors = 2,140
resolved = 2,140
unresolved = 0
multi-candidate = 638
owner differs from later entry-state Strategy = 191
```

Owner cells:

```text
FAST_BREAKOUT   188
FAST_PULLBACK   1,497
MEDIUM_BREAKOUT 91
MEDIUM_PULLBACK 352
SWING_BREAKOUT  12
```

Family totals:

```text
BREAKOUT = 291
PULLBACK = 1,849
MOMENTUM = 0
TREND_FOLLOWING = 0
```

No target distribution was imposed. Zero Momentum/Trend owner rows are an observed result of this frozen causal owner policy, not a rule deleting those families. Momentum is semantically blocked as above; Trend remains available but did not beat the same-lane chronology/specificity owner ordering in the frozen replay.

Historical rows remain design/replay evidence and do not count as forward promotion wins.

## Leakage audit

The Phase-B source contains `future_mfe_pct`, so R3 explicitly verifies that it cannot influence ownership.

Audit:

```text
replace every future_mfe_pct with alternating extreme positive/negative values
replay all 2,140 anchors
compare (signal_id, owner_cell, owner_first_seen_at)
```

Result:

```text
PASS
owner tuple SHA256 = f21bac86201298462b33cf402892ca6dd217e1bcfa28fa45b73aa6f9f8d26d56
future_mfe_used = false
outcome_used = false
```

## Forward exact owner

At R3 closeout, R2 had produced one exact post-origin READY lineage. R3 resolved it without symbol-only or outcome joins:

```text
symbol = ACMUSDT
signal_id = BSP-763f4dfd54688048ab485ede
origin_event_id = 174d0d489ffb81a1b3086305
opportunity_id = UO-9805835114df08d94dab
generation_id = UG-2d2e77dff89142123dd5
generation_instance_id = GI-e698e4ef532f4abfc6a36afb
canonical lane = FAST
owner = FAST_PULLBACK
origin_primary_strategy = PULLBACK
status = OWNER_RESOLVED_RESEARCH_ONLY
```

## Runtime-path hotfix

Pre-activation cron-path smoke detected that the initial R3 script depended on an interactive `PYTHONPATH` and failed to import `screener_v33` when invoked exactly as cron would run it.

PR #459 made the script self-contained by placing the repository root on `sys.path`. The exact cron-path smoke then passed, followed by 23/23 targeted R3/R2/R1 tests.

## Scheduler load policy

The full 2,140 replay is intentionally not repeated every five minutes.

```text
deploy/review: full replay + forward
scheduler: --forward-only
cron: every 5 minutes with flock
forward-only smoke: ~580 ms
natural scheduler: PASS_FORWARD_ONLY
natural observed_at: 2026-09-28T02:30:02.208703Z
```

## Binance compatibility check

Official Binance Spot API documentation was checked before this repair. R3 introduces no Binance endpoint or market-data fetch and does not alter the closed-bar boundary. The official kline contract continues to expose open-time identity and explicit close time. R3 consumes already-persisted BS research artifacts only.

## Safety

```text
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
OUTCOME_USED=false
FUTURE_MFE_USED=false
TARGET_DISTRIBUTION_IMPOSED=false
HISTORICAL_ROWS_COUNT_AS_FORWARD_PROMOTION_EVIDENCE=false
PRODUCTION_MUTATION=false
STRATEGY_MUTATION=false
PROFILE_MUTATION=false
READY_MUTATION=false
PAPER_MUTATION=false
TELEGRAM_MUTATION=false
BE_MUTATION=false
LIVE_ORDER_CHANGE=false
SERVICE_RESTART=false
```

## Next exact task

```text
R4_EXACT_FORWARD_OUTCOME_ADJUDICATOR_V1
IMPLEMENT_R4_EXACT_FORWARD_OUTCOME_ADJUDICATOR_V1_NO_PRODUCTION_MUTATION
```

R4 must settle immutable exact plans using the preregistered schema:

```text
TP1_FIRST
STOP_FIRST
AMBIGUOUS
WAIT_MATURITY
```

A candle touching TP1 and SL without provable intrabar order remains `AMBIGUOUS`. Existing legacy `INVALID` is not equivalent to `STOP_FIRST`.
