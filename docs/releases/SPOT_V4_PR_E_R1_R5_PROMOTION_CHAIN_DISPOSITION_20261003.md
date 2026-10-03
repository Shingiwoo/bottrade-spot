# Spot V4 — PR-E R1→R5 Promotion Chain Disposition

Status: **COMPLETE / PROMOTION HYPOTHESIS REJECTED / STANDALONE CHAIN TO BE RETIRED**
Date: **2026-10-03**

## Objective

Adjudicate the active research chain:

```text
SGT3
R1
R2
R3
R4
R4.1
R5
```

using the latest forward evidence and current Unified BS research architecture.

Allowed disposition per component:

```text
KEEP
REPAIR
MERGE_INTO_UNIFIED_BS
RETIRE
```

This PR does not change canonical trading behavior and does not remove cron
entries directly. Scheduler cleanup is deferred to PR-I after the required
research dispositions are complete.

## Canonical baseline

Git main at review start:

```text
8e544c0371d07a46241feba5fe4757f231d9e4ef
```

Runtime:

```text
/home/coin_screener_v4_0_0_rc1_1
```

Canonical authority remains:

```text
Unified BS / Canonical READY
        ↓
immutable BS plan
        ↓
BE execution only
```

The R1→R5 chain has no READY, PAPER, Telegram, BE, or LIVE-order authority.

## Current workload status

The following user-cron jobs are still active at review time:

```text
SGT3   every 5m
R1     every 5m
R2     every 5m
R3     every 5m
R4     every 5m
R4.1   every 15m
R5     every 15m
```

No retirement is executed in PR-E. PR-I owns scheduler cleanup.

## R4 forward evidence

Latest R4:

```text
promotion-eligible registrations = 28
terminal                          = 27
TP1_FIRST                         = 6
STOP_FIRST                        = 21
decisive TP1 rate                 = 22.222222%
ambiguous                         = 0
cycle errors                      = 0
```

This is far below the frozen 65% promotion target.

At 27 decisive, even three consecutive wins to reach 30 decisive would yield:

```text
9 / 30 = 30%
```

Therefore merely waiting for the old 30-sample milestone cannot rescue the
aggregate R4 hypothesis.

## R5 forward evidence

Latest R5:

```text
member_count                      = 28
decisive_count                    = 26
minimum decisive per cell         = 30
minimum TP1-first rate            = 65%
cells passing frozen gate         = []
integrity errors                  = 0
source sync waits                 = 0
automatic promotion              = false
```

Observed cells:

| Cell | Registered | Decisive | TP1 | STOP | TP1-first |
|---|---:|---:|---:|---:|---:|
| FAST_BREAKOUT | 3 | 3 | 2 | 1 | 66.67% |
| FAST_PULLBACK | 22 | 20 | 3 | 17 | 15.00% |
| MEDIUM_BREAKOUT | 1 | 1 | 0 | 1 | 0.00% |
| MEDIUM_PULLBACK | 2 | 2 | 1 | 1 | 50.00% |

The dominant R5 cell is FAST_PULLBACK.

From its current 3/20 state, even if the next ten outcomes were all TP1:

```text
13 / 30 = 43.33%
```

So FAST_PULLBACK cannot pass the frozen 65% gate at the first eligible
30-decisive review point.

To ever climb from 3/20 to >=65% would require at least 29 consecutive future
wins:

```text
32 / 49 = 65.31%
```

That is not a valid reason to keep the old chain running as a promotion
hypothesis.

## Small-N FAST_BREAKOUT is not a rescue case

R5 FAST_BREAKOUT currently looks favorable at:

```text
2 / 3 = 66.67%
```

but the current-system Strategy Forward Validation already provides a much
larger exact-generation sample from immutable Canonical READY research
annotations and Signal Dev PAPER outcomes.

Latest current validator:

```text
registered_count = 1,512
decisive_count   = 479
cells_passing_frozen_gate = []
```

Relevant cells:

| Cell | Registered | Decisive | TP1 | STOP | TP1-first | Gate |
|---|---:|---:|---:|---:|---:|---|
| FAST_BREAKOUT | 340 | 85 | 46 | 39 | 54.12% | FAIL |
| FAST_PULLBACK | 1,077 | 310 | 135 | 175 | 43.55% | not promotion-review cell |
| MEDIUM_BREAKOUT | 11 | 9 | 6 | 3 | 66.67% | sample FAIL |
| MEDIUM_PULLBACK | 58 | 51 | 16 | 35 | 31.37% | not promotion-review cell |
| MEDIUM_TREND_FOLLOWING | 1 | 1 | 0 | 1 | 0% | FAIL |
| FAST_MOMENTUM | 2 | 0 | 0 | 0 | n/a | sample FAIL |
| MEDIUM_MOMENTUM | 2 | 2 | 1 | 1 | 50% | FAIL |
| SWING_MOMENTUM | 21 | 21 | 11 | 10 | 52.38% | sample/rate FAIL |

The mature FAST_BREAKOUT result invalidates the temptation to continue R5 based
on the 2/3 small-N observation.

## Current replacement architecture

The active Strategy Forward Validation is already called as a sidecar from the
existing Strategy Matrix cadence:

```text
spot_v4_strategy_matrix_shadow_v1.py
    ↓
_run_strategy_forward_validation_sidecar(...)
    ↓
SPOT_V4_STRATEGY_FORWARD_VALIDATION_V1
```

Its safety contract explicitly states:

```text
new_timer = false
new_shadow = false
automatic_promotion = false
decision_authority = NONE
execution_effect = NONE
```

It freezes strategy identity from immutable Canonical READY research
annotations and requires:

```text
signal_id
generation_id
opportunity_id
plan_hash
canonical lane parity
exact research strategy identity
```

It then joins Signal Dev PAPER lifecycle and resolves TP1-first vs stop-first
without creating an independent Binance market-data fetch.

The current Final Qualification evidence producer also recomputes Strategy
Matrix point-in-time from exact opportunity/generation/market-context data and
resolves a reviewable owner before freezing research identity.

Therefore the useful semantics from R2/R3/R4 are already represented in the
current Unified BS research path.

## Coverage problem in the old R3/R5 chain

R3 current owner distribution:

```text
FAST_BREAKOUT   = 188
FAST_PULLBACK   = 1,497
MEDIUM_BREAKOUT = 91
MEDIUM_PULLBACK = 352
SWING_BREAKOUT  = 12

MOMENTUM owner  = 0
```

The old chain therefore resolves only BREAKOUT/PULLBACK families in its forward
owner path.

It does not provide complete coverage for the intended 14-cell architecture:

```text
MOMENTUM
TREND_FOLLOWING
REVERSAL / EXHAUSTION
REVERSAL / RECLAIM
```

The promotion chain cannot be treated as a valid multi-strategy promotion test
for the full architecture.

## Component disposition

### SGT3 — RETIRE

Reason:

- pre-admission Strategy Matrix shadow;
- no decision authority;
- duplicates Strategy Matrix evaluation also performed by R1/current pipeline;
- does not provide a unique promotion decision after current exact-generation
  Strategy validation exists.

```text
DISPOSITION = RETIRE
```

Historical SGT3 evidence remains archived.

### R1 — RETIRE

Reason:

- preserves multi-label origin strategy before admission;
- current Final Qualification now recomputes Strategy Matrix from exact causal
  market context and freezes research identity at the generation/READY path;
- R1's pre-admission origin preservation is no longer required as a standalone
  promotion workload.

```text
DISPOSITION = RETIRE
```

### R2 — MERGE_INTO_UNIFIED_BS

Useful semantic:

```text
exact opportunity
+ exact generation instance
+ exact plan identity
+ no symbol-only join
```

These provenance principles remain required.

Current Canonical READY + current Strategy Forward Validation already bind
strategy evaluation to exact signal/generation/opportunity/plan identity.

```text
DISPOSITION = MERGE_INTO_UNIFIED_BS
IMPLEMENTATION_STATE = ALREADY_SUBSUMED_BY_CURRENT_EXACT_IDENTITY_PATH
STANDALONE_SCHEDULER_FUTURE = RETIRE_IN_PR_I
```

### R3 — MERGE_INTO_UNIFIED_BS

Useful semantic:

```text
deterministic strategy owner
point-in-time matched cells
outcome-free owner resolution
```

Current Final Qualification already performs exact point-in-time Strategy Matrix
recompute and resolves a reviewable owner through the frozen owner policy before
identity is stored as research annotation.

```text
DISPOSITION = MERGE_INTO_UNIFIED_BS
IMPLEMENTATION_STATE = ALREADY_SUBSUMED_BY_FINAL_QUALIFICATION_EVIDENCE
STANDALONE_SCHEDULER_FUTURE = RETIRE_IN_PR_I
```

The old R3 implementation itself is not promoted because its forward owner
coverage is incomplete.

### R4 — MERGE_INTO_UNIFIED_BS

Useful semantic:

```text
causal TP1-first vs STOP-first
same-bar ambiguity non-decisive
no outcome feedback into strategy
```

Current Strategy Forward Validation already settles TP1-first/STOP-first from
Signal Dev PAPER `first_hit_at.TP1` and `invalid_at`, preserves same-bar
ambiguity as non-decisive, and validates exact plan identity.

This avoids R4's separate Binance 1m HTTP fetch loop.

```text
DISPOSITION = MERGE_INTO_UNIFIED_BS
IMPLEMENTATION_STATE = ALREADY_SUBSUMED_BY_STRATEGY_FORWARD_VALIDATION
STANDALONE_SCHEDULER_FUTURE = RETIRE_IN_PR_I
```

### R4.1 — RETIRE

R4.1 adds target-depth/profile telemetry to the rejected chain.

Current snapshot:

```text
evaluation rows       = 29
profile eligible      = 27
target leader NONE    = 23
target leader TP1     = 3
target leader TP3     = 3
7d complete           = 0
```

No canonical strategy/profile promotion is justified by this cohort. Generic
target-depth research should use shared outcome datasets rather than preserve a
dedicated legacy promotion-chain scheduler.

```text
DISPOSITION = RETIRE
```

### R5 — RETIRE

R5 exists to test the promotion gate.

The frozen promotion hypothesis has failed:

```text
cells passing gate = []
dominant cell FAST_PULLBACK = 3/20 = 15%
current-system FAST_BREAKOUT = 46/85 = 54.12% < 65%
```

Continuing R5 only to satisfy a numerical sample milestone would not be a valid
research reason.

```text
DISPOSITION = RETIRE
PROMOTION_HYPOTHESIS = REJECTED
```

## Scheduler implication

PR-E does **not** remove cron entries.

The future PR-I cleanup should retire the standalone jobs according to this
frozen disposition:

```text
RETIRE JOB:
SGT3
R1
R2 standalone
R3 standalone
R4 standalone
R4.1
R5
```

For R2/R3/R4, only the standalone workloads retire; their proven semantics are
preserved by the current Unified BS / Strategy Forward Validation path.

Before PR-I cleanup, PR-F and PR-G still need their own dispositions as defined
by the backlog dependency graph.

## Binance boundary

The latest Binance Spot account/order contract still treats exchange order
status, executed quantity and timestamps as execution/account facts. This PR
does not change those fields or any BE behavior.

## Safety

```text
CANONICAL READY MUTATION = NO
PAPER MUTATION           = NO
TELEGRAM MUTATION        = NO
BE MUTATION              = NO
LIVE ORDER CHANGE        = NO
STRATEGY PROMOTION       = NO
PROFILE PROMOTION        = NO
CRON MUTATION IN PR-E    = NO
```

## Final status

```text
SGT3 = RETIRE
R1   = RETIRE
R2   = MERGE_INTO_UNIFIED_BS
R3   = MERGE_INTO_UNIFIED_BS
R4   = MERGE_INTO_UNIFIED_BS
R4.1 = RETIRE
R5   = RETIRE

PROMOTION_HYPOTHESIS = REJECTED
CURRENT_REPLACEMENT  = SPOT_V4_STRATEGY_FORWARD_VALIDATION_V1
CURRENT_REPLACEMENT_DECISIVE = 479
CURRENT_REPLACEMENT_PASSING_CELLS = 0

FINAL_STATUS = PASS_PR_E_PROMOTION_CHAIN_DISPOSITION
```
