# Capital Rotation V2 — B2 Structure Adapter Activation

**Date:** 2026-10-08
**Scope:** Session 05 / PR B2 from PR #965
**Base main:** d4cacc1a4c6fc7d2257fed2fa8eabd4fbbca4c2f
**Decision authority:** NONE
**Execution effect:** NONE
**Production runtime mutation:** NO

## Objective

Activate B1 structure evidence inside Capital Rotation research scoring without
creating a second structure engine or changing trading authority.

## Replaced research path

Before B2, Capital Rotation derived structure_trigger_score from a local
heuristic based on Unified Sonar BREAKOUT_HOLD / IGNITION_ACTIVE, Major-Mover
state, and Major-Mover trigger proximity.

B2 makes the B1 adapter the sole structure-trigger evidence owner for the
production research runner.

## Activated flow

~~~text
SPOT_V4_SONAR_FAST_QUALIFICATION_V1
+
SPOT_V4_UNIFIED_ATTENTION_SONAR_V1
        ↓
SPOT_V4_CAPITAL_ROTATION_STRUCTURE_ADAPTER_V1
        ↓
SPOT_V4_CAPITAL_ROTATION_LIVE_CONTEXT_V1
        ↓
SPOT_V4_CAPITAL_ROTATION_SCORING_V1
~~~

The shadow runner now writes structure_adapter.json, live_context.json, and
latest.json.

## Score semantics

No weight or state threshold is changed. The existing IGNITION weight remains
15 percent for structure_trigger_score.

~~~text
trigger_accepted = true
→ structure_trigger_score = 100

failed_breakout = true
or failed_reclaim = true
→ structure_trigger_score = 0
→ explicit matching penalty

adapter available but not accepted
→ structure_trigger_score = null

adapter evidence missing / future / stale
→ structure_trigger_score = null
→ trigger_accepted = null
~~~

There are no intermediate 55/65/70/85 structure scores from the old local
heuristic.

## Freshness

B2 reuses the existing Capital Rotation stale-live boundary:

~~~text
STRUCTURE_SOURCE_MAX_AGE_SECONDS = 900
~~~

No new freshness threshold is introduced.

## Tri-state trigger contract

Before B2 the scored snapshot converted missing trigger evidence to false.
B2 preserves true / false / null through scoring. Null cannot satisfy the
IGNITION_READY condition.

## Failure semantics

FAILED_BREAKOUT and FAILED_RECLAIM are emitted only from the structure adapter
evidence. The generic Sonar penalty path no longer independently re-reads
FAILED_BREAKOUT, avoiding duplicate structure logic.

The classifier reports the actual failure type in penalty_override.

## Current VPS bounded dry-run

Dry-run used current runtime inputs and wrote only to:

~~~text
/mnt/spot/ext/tmp/capital_rotation_b2_structure_activation_20261008
~~~

Result:

~~~text
CANDIDATES=390
TAXONOMY_COVERAGE_PCT=100.0

Structure adapter symbols = 6
AVAILABLE                 = 6
structure score non-null  = 3

trigger accepted:
true  = 2
false = 2
null  = 2

failed structure penalties = 1
~~~

State comparison:

~~~text
BEFORE
HYPER_ARMED       12
LAGGARD_WEAK      188
PRE_HYPER_WATCH   64
ROTATION_WATCH    111
SECOND_LEG_WATCH  15
IGNITION_READY     0

B2 DRY-RUN
HYPER_ARMED       12
IGNITION_READY     1
LAGGARD_WEAK      188
PRE_HYPER_WATCH   61
ROTATION_WATCH    113
SECOND_LEG_WATCH  15
~~~

Downstream action counts were exactly unchanged:

~~~text
NO_DECISION    385
WAIT_PULLBACK    1
WAIT_RECLAIM     1
WAIT_RETEST      3
~~~

The single research IGNITION_READY was WUSDT. Structure evidence was accepted
on 1H + 15M + 5M with no explicit breakout/reclaim failure, but downstream
remained WAIT_RETEST and actionable_entry_shadow=false.

This confirms Capital Rotation research state does not become entry authority.

## SOP alignment

The analysis SOP requires structure evidence to remain a technical gate rather
than be inferred from rank/popularity alone. B2 follows the established Spot
hierarchy:

~~~text
1H setup
→ 15M acceptance / BOS / reclaim
→ 5M execution
~~~

and keeps final entry authority downstream.

## Binance verification

Official Binance Spot API documentation was rechecked on 2026-10-08.

~~~text
GET /api/v3/klines
IP weight = 2
limit max = 1000
5m / 15m / 1h / 4h supported
kline identity = open time
~~~

B2 adds no Binance market-data request.

## Validation

Targeted B2 suite:

~~~text
30 PASS
~~~

Broad Capital Rotation + Fast Qualification + Unified Market Context suite:

~~~text
132 PASS
1 SKIP
~~~

Existing NumPy/Pandas generic-timedelta warnings remain pre-existing test
fixture debt.

## Schema changes

~~~text
Capital Rotation Live Context 1.2.0 -> 1.3.0
Capital Rotation Scoring      1.0.0 -> 1.1.0
Structure Adapter             1.0.0 unchanged
~~~

## Safety

~~~text
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
PRODUCTION_RUNTIME_MUTATION=NO
~~~

## Acceptance

- [x] B1 adapter is the structure evidence owner.
- [x] No parallel structure fallback in production research runner.
- [x] Accepted breakout/reclaim is deterministic.
- [x] Failed breakout/reclaim is deterministic.
- [x] Missing/stale/future remains null.
- [x] Source lineage is visible.
- [x] No weight change.
- [x] No state-threshold change.
- [x] No new Binance fetch.
- [x] Downstream action counts unchanged in dry-run.
- [x] READY/PAPER/Telegram/BE/live-order authority unchanged.
- [x] Documentation updated.

**B2 verdict: PASS_SOURCE — ready for review/merge.**

Next bounded session: **B3 — reuse Spot room / resistance authority.**
