# Spot V4 — Entry Plan Quality Audit V1

Status: **IMPLEMENTATION CANDIDATE / SHADOW-ONLY / NO ENTRY AUTHORITY**.

## Purpose

Measure, without changing trade behavior, whether an already accepted P3/P4 route contains a causal entry-quality sequence that the pinned Planner V1/V1.1 does not express in its coarse cell-to-entry-type mapping.

The immediate observed case is `FAST_MOMENTUM`, which the pinned planner maps to `CURRENT_PRICE`. V1 audits whether the exact same causal route already contains:

```text
15M BOS
→ BOS-level retest before the frozen 5M trigger
→ confirmed 5M structure
→ exact existing 5M BOS trigger
```

This is evidence for successor planner design. It is **not** permission to replace current price with a historical retest fill.

## Mandatory ownership audit

The final structure audit completed before this implementation established:

```text
Generation / Rearm owner      existing Spot V4 generation owners; unchanged
15M/5M structure primitives   existing screener_v33/smc.py; reused
P3 provenance                 existing native structure provenance; reused
Pinned Planner V1             runtime SHA256 13a3b6d857a6833d76980c5720656d7bd98c97464aedb4c5c17f70806a4b8643
Pinned Planner V1.1           runtime SHA256 7d7c59b4fc83fe22a035a7c8853585fc09ceec65ada9fce0ae3ab80354e84c99
Planner Refresh V1.2          baseline comparison / immutable plan attempts
P4                            route + exact timing identity; unchanged
Market guard                  existing market_guard.py; unchanged
P8 Rise Profile V3            downstream research; no P14 authority
P14 Profile Specific Exit     NOT_CANONICAL
BS → BE boundary              unchanged; BE gets no strategy authority
```

The pinned planners are deliberately **not edited**. V1 is an additive measurement plane.

## Causal contract

For each `p4_intake_accepted=true` pure-crypto route, the observer:

1. exact-joins the existing P4 route, native signal, and immutable Planner Refresh V1.2 attempt;
2. uses only the native signal `decision_at` as market-data cutoff;
3. fetches closed `5m` and `15m` Spot candles at or before that cutoff;
4. reuses existing `smc.confirmed_pivots()` and `smc.structure_events()`;
5. checks BOS-level retest evidence before the already-frozen 5M trigger;
6. records 5M confirmed-HL context, BOS→retest→trigger latency, continuous BOS-body/ATR and stop/ATR metrics;
7. preserves the current planner decision.

V1 intentionally does **not** freeze fib thresholds, displacement thresholds, score weights, or a replacement entry price.

## Critical no-backdating rule

A retest that happened before the existing 5M confirmation is context, not an executable fill:

```text
retest at t1
5M confirmation at t2
signal decision at t3

V1 may describe t1
V1 may not create an entry at t1
```

The output therefore always has:

```text
proposed_entry_price = null
entry_backdating_allowed = false
archetype_is_authoritative = false
```

## Resistance/rearm semantics

`INSIDE_ACTIVE_RESISTANCE` remains a hard block for the current generation. A completed BOS→retest→5M-confirmation sequence may only produce a research hint that a **future fresh generation** should be reevaluated with breakout-retest evidence after causal clearance. It cannot revive the blocked generation.

## Forward cohort

Deployment must create an immutable `forward_not_before.txt` watermark. Rows whose **signal decision time** precedes that timestamp are `PRE_CUTOVER_REFERENCE`; only rows at/after it are `FORWARD_SAMPLE`.

Reference rows are retained for forensic comparison but never count toward forward acceptance.

## Natural pre-deploy probe

Current pure-crypto P4 intake provided two usable routes:

```text
AUDIOUSDT FAST_MOMENTUM
baseline entry type  = CURRENT_PRICE
sequence             = BOS_RETEST_5M_CONFIRMATION
accepted retests     = 7
confirmed 5M HL      = true
5M BOS trigger       = true
BOS→trigger          = 95m
baseline blocker     = INSIDE_ACTIVE_RESISTANCE
same-generation      = BLOCK_CURRENT_GENERATION

SYNUSDT FAST_MOMENTUM
baseline entry type  = CURRENT_PRICE
sequence             = BOS_RETEST_5M_CONFIRMATION
accepted retests     = 1
confirmed 5M HL      = true
5M BOS trigger       = true
BOS→trigger          = 25m
baseline blocker     = INSIDE_ACTIVE_RESISTANCE
same-generation      = BLOCK_CURRENT_GENERATION
```

This is architectural evidence only (`N=2`), not a threshold or edge claim.

## Tests

Initial source validation:

```text
focused Entry Plan Quality V1    7 passed
related planner/P3/P4 regression 23 passed
live staging probe integrity     PASS
live staging audited routes      2
live staging forward routes      0 (watermark intentionally after references)
```

## Binance market-data verification

Rechecked 2026-09-17 against the official `binance/binance-spot-api-docs` repository. The official Spot REST specification still documents `GET /api/v3/exchangeInfo` and `GET /api/v3/klines`; `5m` and `15m` remain supported kline intervals and the public market-data FAQ lists both endpoints as unauthenticated market-data endpoints.

V1 does not add order endpoints, private account access, or execution semantics.

## Runtime integration target

`spot_v4_p3_p4_shadow_intake_run_v1_6.sh` appends the observer after:

```text
Planner Refresh V1.2
→ Timing Refresh
→ P4 intake
→ Planner Causal Geometry Audit
→ Fresh Generation Clearance Observer
→ Entry Plan Quality Audit V1
```

All prior owners remain authoritative.

## Safety

```text
EXECUTION_EFFECT=NONE
READY_ALLOWED=false
CANONICAL_READY_ELIGIBLE=false
STRATEGY_MUTATION=false
READY_MUTATION=false
PAPER_EXECUTION_MUTATION=false
TELEGRAM_MUTATION=false
LIVE_ORDER_CHANGE=false
BE_AUTHORITY=NO_CHANGE
SELECTION_USES_OUTCOME=false
HISTORICAL_BACKFILL=false
ENTRY_BACKDATING_ALLOWED=false
```

## Next gate

Do not implement `PROFILE_SPECIFIC_EXIT` from this observer. First collect forward entry-quality evidence and evaluate whether a successor entry archetype can be defined causally across enough independent symbols/cells without weakening planner/risk gates.

## Deployment closeout — 2026-09-17

Source PR `#111` was squash-merged as:

```text
67282fcb260c67412c0fbd6dc94421a174910b71
```

Runtime cutover completed without service/VPS restart. Scheduler tag `SPOT_V4_P3_P4_SHADOW_INTAKE_V1` now points to `run_v1_6.sh`.

Immutable forward watermark:

```text
2026-09-17T03:29:12Z
mode=0444
```

Controlled acceptance:

```text
integrity=PASS
audited_route_count=2
forward_route_count=0
AUDIOUSDT=PRE_CUTOVER_REFERENCE
SYNUSDT=PRE_CUTOVER_REFERENCE
READY_ALLOWED=false
LIVE_ORDER_CHANGE=false
BE_AUTHORITY=NO_CHANGE
```

Autonomous acceptance later produced the first official forward sample:

```text
observed_at=2026-09-17T04:51:47.802532Z
integrity=PASS
forward_route_count=1
forward_unique_symbol_count=1
forward_symbol=OPGUSDT
matrix_cell=MEDIUM_MOMENTUM
baseline_entry_type=PENDING_RETEST
entry_archetype_evidence=BREAKOUT_RETEST_CONFIRMATION
same_generation_action=BLOCK_CURRENT_GENERATION
blocker=TARGET_RISK_OWNER_BLOCKED:INSIDE_ACTIVE_RESISTANCE
proposed_entry_price=null
```

The first forward sample therefore confirms the measurement plane can observe the causal sequence without bypassing the current-generation resistance blocker.

Post-cutover downstream proof:

```text
P12 integrity=PASS
P12 status=WAIT_OR_SOFT_BLOCK
P12 canonical_ready_paper_count=0
P12 live_execution=HARD_BLOCKED

P13 integrity=PASS
P13 status=WAIT_SAMPLE
P13 canonical_ready_paper_count=0
P13 live_execution=HARD_BLOCKED
P13 be_authority=NO_CHANGE
```

Immutable runtime receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_entry_plan_quality_audit_v1/deploy.receipt.latest.txt
SHA256=1d39dbe1f501d079db300a60b8389990ea996d150261f9d645b65c93ed73b56e
FINAL_RUNTIME_STATUS=DEPLOYED_AUTONOMOUS_PASS_FORWARD_SAMPLE_1_FAIL_CLOSED
```

The initial cron cutover attempt failed on a `sed` delimiter parsing error before any cron mutation. The successful cutover used an exact Python line replacement. This operational detail is recorded in the immutable receipt.

Forward progress after deployment:

```text
entry-quality complete forward samples = 1
sanity checkpoint                       = 1 / 5
descriptive checkpoint                  = 1 / 10
unique forward symbols                  = 1
```

No quality threshold is frozen from `N=1`.
## 2026-09-17 TLM legacy provenance compatibility

TLM exposed an equal-timestamp serialization tie between 15M setup BOS and 5M execution BOS. Entry Plan Quality V1 resolves only exact frozen legacy ties (timestamp + level + confirmation price parity) for observation. It does not rewrite the signal, propose an entry, or alter READY authority. See `SPOT_V4_TLM_PROVENANCE_EQUAL_TIME_TIE_FIX_V1.md`.
