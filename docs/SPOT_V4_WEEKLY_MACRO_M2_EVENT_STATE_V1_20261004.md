# Spot V4 Weekly Macro — MACRO-M2 Event State V1

Status: SOURCE IMPLEMENTED / PREDEPLOY VALIDATION PASS
Date: 2026-10-04
Planning base: merged PR #740
Git base at implementation start: 135e2ea204e55dd700756112bb29ebab38ebb2ef

## Scope

Implemented:
- stable event identity;
- event-cluster contract and membership validation;
- source schedule UTC/WIB instant parity;
- America/New_York DST-safe normalization helper;
- consensus source + as-of preservation;
- SCHEDULED / WAIT_OFFICIAL / OFFICIAL_ACTUAL lifecycle;
- official source authority validation;
- previous-original / previous-revised evidence preservation;
- numeric surprise versus consensus;
- optional indicator-specific BTC-friendly surprise semantics;
- immutable event-state publication + latest pointers.

Not implemented here:
- rates/DXY/oil transmission;
- pre-pricing checkpoints;
- BTC market reaction snapshots;
- reaction timing or catalyst acceptance;
- Unified Market Context consumption;
- Live UI / Alert context;
- new scheduler/timer.

Those remain M3+.

## Source-policy recheck

Official documentation was rechecked before implementation.

BLS Public Data API v2 remains available for published labor-series data.
BEA continues to expose its registered-user Data API for published statistics.
Federal Reserve DDP is in transition: the Board announced removal of the
Build-Your-Package feature during the week of 2026-11-09 and directs users
toward FRED or release XML/download alternatives. Therefore M2 does not hardwire
a Federal Reserve BYP dependency.

Binance Spot documentation was also rechecked. M2 itself does not make Binance
market-data calls; Binance collectors remain M3 transmission/reaction scope.

## Important authority boundary

M2 validates official-source provenance. It does not pretend every macro release
shares one generic API or one numeric interpretation. Event-specific retrieval
and transformations must remain explicit and source-aware.

Economic-calendar providers may provide schedule/consensus but are rejected as
official-actual authority.

decision_authority=NONE
ready_effect=NONE
execution_effect=NONE

## Predeploy evidence

PY_COMPILE=PASS
M2_TARGETED_TESTS=14/14 PASS
DST_FIXTURE=PASS
WAIT_OFFICIAL=PASS
CALENDAR_AS_ACTUAL_REJECTED=PASS
REVISION_PRESERVATION=PASS

## Controlled deployment closeout

DEPLOY_SHA=627d81fe9817931c9c6d96e5a1857b26b9663f1f
SOURCE_HASH_PARITY=2/2 PASS
PY_COMPILE=PASS
WAIT_OFFICIAL_ISOLATED_SMOKE=PASS
OFFICIAL_ACTUAL_ISOLATED_SMOKE=PASS
SURPRISE_CLASS_ISOLATED_SMOKE=PASS
PRODUCTION_EVENT_STATE_MUTATION=NO
PRODUCTION_BASELINE_ACTIVE=NO
PRESENTATION_SYMLINK_UNCHANGED=YES
CUSTOM_SIGNAL_SYMLINK_UNCHANGED=YES
UNIFIED_BS_TIMER=ACTIVE_ENABLED
CUSTOM_SIGNAL_TIMER=ACTIVE_ENABLED
HTTP_LIVE_ROOT=200
HTTP_CANDIDATE=200
HTTP_CUSTOM_SIGNAL_FEED=200
NEW_SERVICE=NO
NEW_TIMER=NO
SERVICE_RESTART=NO
DECISION_AUTHORITY=NONE
READY_EFFECT=NONE
EXECUTION_EFFECT=NONE
FINAL_STATUS=PASS_MACRO_M2_CONTROLLED_DEPLOY

Runtime receipt:
research/frix_ops/deployments/SPOT_V4_WEEKLY_MACRO_M2-627d81fe9817931c9c6d96e5a1857b26b9663f1f-20261003T230709Z/deploy.receipt.txt

No real event state was activated during deployment. M2 was tested only against
an isolated temporary baseline/state root.

## Reconciliation-only omitted-event recovery — 2026-10-05

M2 now supports a narrow recovery path for an official event discovered after a
frozen M1 baseline omitted it.

The recovery builder:
- requires exact active baseline validation;
- only accepts events absent from the frozen baseline;
- requires reconciliation_reason=OMITTED_WEEKEND_INVENTORY;
- requires an official-source actual with actual_verified=true;
- uses first_official_observed_at as the effective event timestamp instead of
  inventing/backdating an unknown historical release time;
- rejects look-ahead when first-observed or source-retrieval time is after the
  requested observation;
- publishes the ordinary immutable M2 event-state schema with
  reconciliation_only=true;
- never edits/backfills M1;
- keeps decision/READY/execution authority NONE.

This exists so M3/M4/M7 can causally reconcile a missed weekend catalyst
without violating the frozen-baseline contract.
