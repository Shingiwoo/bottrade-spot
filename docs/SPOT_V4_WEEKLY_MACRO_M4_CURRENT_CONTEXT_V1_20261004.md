# Spot V4 Weekly Macro — MACRO-M4 Current Macro Context V1

Status: SOURCE IMPLEMENTED / PREDEPLOY VALIDATION PASS
Date: 2026-10-04
Planning base: merged PR #740
Git base at implementation start: f8c5dd234c10f32c19d8769c932a1ff00ca7df5f

## Scope

Implemented:
- SPOT_V4_CURRENT_MACRO_CONTEXT_V1;
- causal merge of active frozen baseline + latest causal M2/M3 evidence;
- current macro identity and point-in-time as_of;
- next scheduled event context;
- official actual/revision/surprise projection when causally available;
- M3 rates/DXY/oil/BTC reaction/flow projection when available;
- source freshness/completeness/degraded-source reporting;
- additive current_macro_context in Unified Market Context;
- bounded macro_context_ref on every opportunity;
- Unified Market Context schema bump 1.4.0 -> 1.5.0;
- stale/unavailable macro fail-open relative to existing core context.

Not implemented:
- Live UI macro chip/window;
- Alert context;
- Macro revision publisher/reforecast chain;
- accuracy audit;
- READY or execution authority.

## Causal contract

Only event/reaction state with observed_at <= Unified Market Context observed_at
may bind to that cycle. A future macro context is rejected. Earlier BS decisions
are not retroactively enriched by later actuals or reactions.

## Missing-data contract

SOP-ANALISIS-CRYPTO-v2.1 requires unavailable external/macro evidence to remain
UNAVAILABLE / REQUIRES_EXTERNAL_VERIFICATION, not inferred as fact.

M4 therefore does not make macro a required core completeness component. The
existing required components remain BTC, coin closed-bar data, and relative
strength. Macro status can be AVAILABLE, STALE, or UNAVAILABLE without turning
an otherwise complete market context into incomplete.

## Binance source recheck

Binance official developer documentation was rechecked before this change.
M4 adds no new Binance endpoint and preserves the current Binance collector
ownership already used by Unified Market Context / analysis packet.

## Predeploy evidence

PY_COMPILE=PASS
M4_TARGETED_TESTS=19/19 PASS
MACRO_UNAVAILABLE_FAIL_OPEN=PASS
MACRO_STALE_FAIL_OPEN=PASS
FUTURE_MACRO_BACKFILL_REJECTED=PASS
UNIFIED_MARKET_CONTEXT_SCHEMA_1_5_0=PASS

## Controlled deployment closeout

DEPLOY_SHA=da4a436c46863ed7be6851e688c28f8bde6025de
SOURCE_HASH_PARITY=3/3 PASS
PY_COMPILE=PASS
CURRENT_MACRO_UNAVAILABLE_ISOLATED_SMOKE=PASS
UMC_SCHEMA_1_5_0_ISOLATED_SMOKE=PASS
MACRO_UNAVAILABLE_CORE_FAIL_OPEN_SMOKE=PASS
PRODUCTION_UMC_STATE_MUTATION_DURING_SMOKE=NO
PRODUCTION_BASELINE_ACTIVE=NO
LEGACY_MACRO_SHADOW_ACTIVE=NO
NEW_SERVICE=NO
NEW_TIMER=NO
SERVICE_RESTART=NO

Natural scheduler cutover:
NATURAL_CYCLE_CUTOVER=PASS
UMC_SCHEMA=1.5.0
UMC_OBSERVED_AT=2026-10-03T23:50:22.340497Z
MACRO_STATUS=UNAVAILABLE
MACRO_DEGRADED=ACTIVE_BASELINE_MISSING
CONTEXTS=75
CORE_COMPLETE=75
MACRO_REF_ROWS=75
MACRO_CORE_GATE=FALSE
SERVICE_RESULT=success
SERVICE_EXIT=0
HTTP_LIVE_ROOT=200
HTTP_CANDIDATE=200
HTTP_CUSTOM_SIGNAL_FEED=200
DECISION_AUTHORITY=NONE
READY_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
FINAL_STATUS=PASS_MACRO_M4_CONTROLLED_DEPLOY

Runtime receipt:
research/frix_ops/deployments/SPOT_V4_WEEKLY_MACRO_M4-da4a436c46863ed7be6851e688c28f8bde6025de-20261003T234846Z/deploy.receipt.txt

The UNAVAILABLE macro status is expected because no real production weekly
baseline has been published yet. This state is explicit degraded telemetry,
not a hidden inference and not a core market-context failure.

## 2026-10-25 — S8 real weekly Macro baseline integration repair: PRODUCTION PASS

This section supersedes only the old October 3 "UNAVAILABLE expected" production snapshot status above: after M1 W43 publication, Unified BS Phase-2 still pointed to a missing **S8-private** `research/spot_v4_weekly_macro_context_v1` directory. Original M1/M2/M3/M7 source-of-truth remained valid under `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_weekly_macro_context_v1`.

- **Source patch:** PR #1629 merged as `b4f0305104b93149bba590d48839b3ffd36db9a0`, changing the existing S8 Phase-2 `--macro-state-root` input to `/var/lib/bottrade-spot-s8/bs/research/spot_v4_weekly_macro_context_v1_official_ro`. Existing M9A mutable writer keeps its separate `.../spot_v4_weekly_macro_context_v1` namespace; no M1/M2/M3/M7 producer or canonical JSON is modified.
- **Production mount:** existing `spot-v4-unified-bs-v1.service` drop-in `zzzzzzzzzz-macro-m4-ro-b4f03051.conf` uses `BindReadOnlyPaths` from original weekly Macro source directory to the S8-local `*_official_ro` directory. Live process mountinfo confirmed `ro`. `ProtectHome=yes` and the effective original `PrivateNetwork=no` were preserved; no new network route, G1B dependency, unit, timer, or owner.
- **QA:** source/compiled exact SHA verified; 72 focused tests PASS and 23 subtests PASS on the immutable staged release; canonical governance and documentation sync PASS; real M4 parser and read-only namespace/UID979 probe returned AVAILABLE with W43 identity and no authority.
- **R2 backup / rollback:** before cutover, affected S8 market context, canonical plan, and stage receipts were checkpointed coherently after writer drain; 17 MB earlier + fresh snapshot under root-only `/opt/bottrade-spot/rollback/m4-weekly-bind-b4f03051-20261025/precutover-20261025T004420Z`; isolated restore/diff PASS. Existing unit configuration backed up under that rollback root. Rollback means stop existing S8 timer, finish the active cycle, remove only the named M4 drop-in, `daemon-reload`, return to prior root-owned immutable release `a17aa759be3bd48733fe149a91f225ef84281d39`, then reactivate timer. Do not rewind mutable ledgers or overwrite current state indiscriminately.
- **Controlled production cycle:** `spot-v4-unified-bs-v1.service` used the exact new release from 2026-10-25T00:44:33Z to 00:46:07Z, `Result=success`. Unified Market Context Phase-2 receipt `PASS`, `source_release` matches the new SHA and `execution_effect=NONE`.
- **Natural scheduler verification:** existing `spot-v4-unified-bs-v1.timer` restored `active/enabled` at 2026-10-25T00:46:30Z and triggered the next production cycle. New UMC `observed_at=2026-10-25T00:46:34.212973Z`: `current_macro_context.status=AVAILABLE`, `baseline_id=MW-2026-W43-PRE_RELEASE-OPERATOR-v2`, `week_id=2026-10-19/2026-10-25`. All 67/67 emitted `contexts[].macro_context_ref` rows were AVAILABLE and linked to the exact W43 baseline; no misaligned refs. M4 decision/READY/execution effects all remain `NONE`; stage receipt PAPER/BE/LIVE mutations all false.
- **Truthful limitations:** `source_complete=false`, `degraded_sources=[MACRO_CALENDAR_PARTIAL,REACTION_PENDING_FOR_EVENT]`; this repair fixes source binding only, not missing official consensus, reaction data, Macro Daily source, W44 baseline automation, or independent BS cadence optimization. Macro does not become entry/READY authority.

**Closeout:** `M4_WEEKLY_MACRO_BINDING=PRODUCTION_PASS`, `EXISTING_TIMER=ACTIVE_ENABLED`, `PAPER_BE_LIVE_UNCHANGED`. Further Macro source-quality or cadence problems require their own existing-only repair scope.
