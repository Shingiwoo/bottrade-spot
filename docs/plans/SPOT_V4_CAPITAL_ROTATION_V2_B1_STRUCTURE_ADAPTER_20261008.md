# Capital Rotation V2 — B1 Fast Qualification Structure Adapter

**Date:** 2026-10-08  
**Scope:** Session 04 / PR B1 from PR #965  
**Base main:** a558b01c591f2714dc7a34d3f95ebfae9accc71f  
**Decision authority:** NONE  
**Execution effect:** NONE  
**Production runtime mutation:** NO

## 1. Objective

Map existing Spot structure evidence into the Capital Rotation structure
contract without creating another structure engine.

B1 is contract/adapter work only. It does not activate the adapter in Capital
Rotation scoring or state classification.

## 2. Source audit

Primary existing source:

~~~text
SPOT_V4_SONAR_FAST_QUALIFICATION_V1@1.5.0
~~~

Existing evidence includes:

~~~text
setup_1h.pass
structure_15m.pass
structure_15m.accepted
execution_5m.pass
execution_5m.breakout
execution_5m.reclaim

decision_snapshot.breakout_1h
decision_snapshot.breakout_15m
decision_snapshot.breakout_5m
decision_snapshot.reclaim_5m
decision_snapshot.current_reclaim_failure

support_resistance.fast_resistance_authority
support_resistance.fast_resistance_gate_pass
nearest support/resistance accepted_retest
~~~

Existing explicit failed-breakout evidence is owned by Unified Sonar:

~~~text
SPOT_V4_UNIFIED_ATTENTION_SONAR_V1
decay_flags = FAILED_BREAKOUT
~~~

Therefore B1 reuses both existing sources rather than inferring a failed
breakout from generic weakness.

## 3. Contract

New research adapter:

~~~text
SPOT_V4_CAPITAL_ROTATION_STRUCTURE_ADAPTER_V1
schema = 1.0.0
~~~

Output:

~~~text
trigger_type
trigger_price
trigger_distance_pct

breakout_detected
breakout_close_accepted

reclaim_detected
retest_detected
retest_held

failed_breakout
failed_reclaim

trigger_accepted
~~~

The adapter also carries underlying 1H/15M/5M booleans, resistance authority
state, source schema/model/evaluated-at, qualification status, and candidate
stage.

## 4. Trigger price discipline

Fast Qualification currently exposes price_at_decision, but that is not an
exact breakout/reclaim trigger level.

Hard rule:

~~~text
price_at_decision != trigger_price
~~~

The adapter uses only explicit upstream trigger fields when present:

~~~text
trigger.trigger_price
trigger.price
trigger.level
trigger.distance_pct
~~~

Otherwise exact trigger price/distance remain null.

## 5. Structure acceptance semantics

B1 does not treat a lower-timeframe breakout as accepted when the higher
timeframe setup is not valid.

~~~text
1H setup pass
AND 15M accepted
AND 5M execution pass
AND (breakout OR reclaim)
AND failed_breakout = false
AND failed_reclaim = false
→ trigger_accepted = true
~~~

If the Unified Sonar row needed to verify explicit failed breakout is missing:

~~~text
failed_breakout = null
trigger_accepted = null
~~~

This prevents missing negative evidence from being silently interpreted as
safe.

## 6. Retest semantics

Existing S/R accepted_retest means the zone has at least the configured touch
evidence. B1 projects:

~~~text
retest_detected = accepted_retest exists on nearest active S/R zone
retest_held     = accepted_retest + zone ACTIVE + not mitigated
~~~

This is S/R zone retest evidence. It is not relabeled as a dedicated
breakout-retest detector.

## 7. Current VPS dry-run

Read-only against the current runtime snapshots before SentinelX disconnected:

~~~text
Fast Qualification rows = 6

breakout detected       = true 3 / false 3
breakout close accepted = true 3 / false 3
reclaim detected        = true 1 / false 5
retest detected         = true 6
retest held             = true 6

failed breakout         = false 4 / null 2
failed reclaim          = false 6

trigger accepted        = true 0 / false 4 / null 2

trigger price non-null  = 0 / 6
trigger distance        = 0 / 6
~~~

The important result is that B1 does not over-promote the lower-TF breakout
observations because their 1H setup did not pass.

## 8. Binance verification

Official Binance Spot documentation was rechecked before B1.

The current market-data contract remains:

~~~text
GET /api/v3/klines
IP weight = 2
limit <= 1000
5m / 15m / 1h / 4h supported
klines identified by open time
~~~

B1 adds no Binance request and no collector.

## 9. Validation

Completed on the VPS worktree before SentinelX disconnected:

~~~text
113 passed
1 skipped
~~~

Covered behavior includes:

- breakout mapping from existing Fast Qualification fields;
- explicit failed-breakout source only;
- failed-reclaim precedence;
- no fabricated trigger price;
- exact upstream trigger preservation;
- missing Sonar failure evidence stays null;
- lower-TF breakout cannot pass when 1H setup fails;
- no trading authority.

## 10. Safety

~~~text
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
CAPITAL_ROTATION_SCORING_WIRING=NO
CAPITAL_ROTATION_STATE_WIRING=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
PRODUCTION_RUNTIME_MUTATION=NO
~~~

## 11. Acceptance

- [x] Existing Fast Qualification structure evidence reused.
- [x] No parallel structure engine.
- [x] Failed breakout uses explicit existing evidence.
- [x] Failed reclaim uses explicit existing evidence.
- [x] Trigger level is not fabricated.
- [x] Missing evidence remains null.
- [x] 1H/15M/5M acceptance is deterministic and fail-closed.
- [x] Source lineage is visible.
- [x] Regression passes.
- [x] Documentation updated.
- [x] No Capital Rotation scoring/state activation in B1.

**B1 verdict: PASS_SOURCE — ready for review/merge.**

Next bounded session: **B2 — Capital Rotation structure adapter activation.**
