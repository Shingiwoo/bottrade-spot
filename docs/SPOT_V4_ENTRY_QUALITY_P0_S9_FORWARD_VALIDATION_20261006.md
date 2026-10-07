# Spot V4 P0 Entry Quality — S9 Merged Forward-Validation Preflight

**Date:** 2026-10-06  
**Merged exact SHA:** `9969c237326b4827dd7ad9bba9e00f576632f59c`  
**Previous runtime source SHA:** `851e6ed825f59e2dd470e81956a220a84fe9269d`

## Status

```text
PR #865                  = MERGED
MERGED EXACT SHA         = 9969c237326b4827dd7ad9bba9e00f576632f59c
FORWARD VALIDATION       = ACTIVE_COLLECTING
RUNTIME CUTOVER          = BLOCKED
LIVE ORDER CHANGE        = NO
```

S9 starts the required post-merge forward-validation phase. It does **not** deploy the merged code to the canonical runtime.

The merged implementation was executed once against the current live production input snapshot using public market data and current production prior-state only as read-only migration context. All generated state was written to an isolated temporary root:

```text
/mnt/spot/ext/tmp/pr865_s9_forward_9969c237
```

No Canonical READY, PAPER, Telegram, BE, scheduler, or live-order production state was mutated.

## Source / contract checks

Before the preflight:

- PR #865 head was still the reviewed `f87770a4...` and CI remained green.
- GitHub merged PR #865 with expected-head protection.
- Main now contains merge commit `9969c237...`.
- Binance current developer documentation still exposes public `GET /api/v3/klines` and `GET /api/v3/exchangeInfo`; rate-limit backoff remains required for 429 responses.
- Current exchange/symbol filters remain exchange-boundary concerns; S9 does not move those constraints into BS authority.
- SOP-ANALISIS-CRYPTO-v2.1 still requires forward validation to measure precision/false-positive/miss/chase/failed-ignition behavior and explicitly warns against excessive confirmation stacking.

## Exact-merge regression

The S8 compatibility gate was rerun from the **merged exact SHA**.

```text
pytest PASS                      = 329
known exact-main baseline debt   = 13 deselected
PR-unique failures               = 0
Signal Dev self-runner           = 24 / 24 PASS
Phase9C consumer self-runner     = 4 / 4 PASS
```

The only initially re-seen Phase9D failure was the already-known missing-FastAPI test-environment dependency. Exact current main fails the same test. The clean rerun excludes that baseline dependency explicitly.

## Isolated natural-snapshot preflight

Current production upstream snapshot contained:

```text
Unified Opportunity union        = 73
Phase5 entryable candidates      = 4
Qualification evidence rows      = 4
```

The merged code was evaluated with:

- current Unified Opportunity input;
- current macro / USDT.D telemetry;
- public Binance Spot market data;
- current production prior-state as read-only migration context;
- current qualification evidence;
- current PAPER owner state;
- current READY authority state.

Output was isolated outside the runtime state tree.

### Old vs merged Phase-6 qualification

Old runtime:

```text
QUALIFIED_RESEARCH_CANDIDATE = 4
```

Merged preflight:

```text
QUALIFIED_RESEARCH_CANDIDATE = 1
WAIT_ACTIVE_RESISTANCE       = 3
WAIT_ENTRY_POLICY            = 69
```

The Phase-5 entryable count remained **4**, so the merged policy did not collapse the upstream entry planner.

## Natural controls

### ADXUSDT — healthy MEDIUM control PASS

ADX is the first natural post-merge healthy control.

```text
Lane                         = MEDIUM
Invalidation TF              = 15M
S4                           = SHALLOW_BREAKOUT_HOLD_ACCEPTED
S5                           = EXECUTION_READY_SHALLOW_ACCEPTANCE
S6                           = MOMENTUM_FLOW_HEALTHY
Qualification                = QUALIFIED_RESEARCH_CANDIDATE
```

Important evidence:

- lane-aware invalidation selected the frozen 15M thesis anchor;
- 15M structure remained HH/HL;
- 5M structure had HL plus micro-high reclaim;
- 15M EMA13 hold = 5 closed bars;
- 15M and 5M MACD histograms were positive;
- RS 15M/1H slopes were positive;
- spot taker-buy ratio was buyer-dominant;
- no causal/global error occurred.

This confirms the P0 repair can still progress a healthy MEDIUM setup.

### MEMEUSDT — WAIT is attributable

```text
Lane      = MEDIUM
S4 state  = WAIT_INSIDE_ACTIVE_RESISTANCE
room      = 0%
```

The candidate was inside a mature active 5M resistance zone. The WAIT is attributable to S4 location, not identity or schema failure.

### SCRUSDT — FAST WAIT is attributable

```text
Lane      = FAST
S4 state  = WAIT_INSIDE_ACTIVE_RESISTANCE
reason    = ROLE_REVERSAL_RESISTANCE
room      = 0%
```

The active resistance is explicitly role-reversed from prior support. S5/S6 are intentionally not evaluated after S4 fails.

### WINUSDT — FAST WAIT is attributable

```text
Lane      = FAST
S4 state  = WAIT_INSIDE_ACTIVE_RESISTANCE
room      = 0%
```

WIN sits inside mature 15M resistance. The WAIT is causal and location-driven.

## Forward gate decision

The preflight proves:

- no all-WAIT collapse;
- no identity drift detected;
- no pipeline-global error;
- a healthy MEDIUM candidate still progresses;
- the three new WAIT decisions are attributable to active resistance;
- production state remains untouched.

However, **forward validation is not yet promotable**.

The current natural snapshot does not contain a FAST entryable candidate that is structurally healthy and outside active resistance. Both current FAST entryables are legitimate S4 WAIT cases.

Therefore S9 cannot honestly satisfy:

```text
confirm healthy FAST/MEDIUM controls continue to progress
```

Only the MEDIUM side is naturally demonstrated so far.

## Promotion decision

```text
FORWARD_VALIDATION_STATUS = ACTIVE_COLLECTING
CUTOVER_GATE_PASS         = NO
RUNTIME_CUTOVER           = BLOCKED
```

Primary remaining evidence requirement:

```text
Observe at least one natural healthy FAST entryable candidate
that is not in active/role-reversal resistance,
then verify S2-S6 can progress it without identity/causal drift.
```

This is an evidence requirement, not a reason to weaken the resistance gate.

No new threshold is invented in S9.

## Next controlled step

Continue natural non-live observation from the merged exact SHA. On the next eligible cohort:

1. re-run the isolated merged pipeline;
2. preserve exact opportunity/generation identity;
3. record FAST/MEDIUM lane outcomes;
4. review NOM-style later revalidation waits for false-negative concentration;
5. confirm SWING still fails closed when 1H/4H structural invalidation evidence is absent;
6. record any READY/WAIT delta with causal blocker;
7. only after forward evidence is sufficient issue an explicit cutover promotion decision.

Until that happens:

- do not alter S4/S5/S6 thresholds merely to create more READY;
- do not deploy canonical runtime;
- do not mutate Telegram/PAPER/BE;
- keep `BLOCK_LIVE_ORDER=true`.

## S9 conclusion

The merged implementation remains technically healthy and produced one natural MEDIUM positive control. Forward validation is **ACTIVE_COLLECTING**, not failed, but the promotion gate is still incomplete because no healthy FAST control was naturally available in this snapshot.

No runtime cutover was performed.
