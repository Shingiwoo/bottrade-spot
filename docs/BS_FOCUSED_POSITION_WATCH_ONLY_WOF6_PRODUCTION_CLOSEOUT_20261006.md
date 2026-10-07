# BS Focused Position WATCH_ONLY — WOF-6 Production Closeout

Date: 2026-10-06
Production deploy SHA: `f6e56065bfb8d35ff87b3a2492cb9cc547f27202`
Deployment receipt:
`/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_WOF6_FOCUSED_WATCH_ONLY-f6e56065-20261006T114146Z/deploy.receipt.txt`

## Final status

~~~text
FINAL_STATUS=PASS_WOF6_FOCUSED_WATCH_ONLY_EXACT_SHA_CUTOVER
FINAL_PREDEPLOY_REGRESSION=PASS
STAGE_PARITY=52/52 PASS
WOF6_WATCH_CONTRACT_PREFLIGHT=PASS
WOF6_STATIC_AND_COMPILE=PASS
RELEASE_PARITY=52/52 PASS
FRESH_ROTATION_WEB_STOPPED=PASS
LEGACY_FALSE_WATCH_EVENTS_REMOVED=4
FOCUSED_OBSERVER_NATURAL_CYCLE=PASS
WOF4_DEMAND_RUNTIME_CONTRACT=PASS
WOF4_DEMAND_SYMBOL_COUNT=0
WOF5_EVENT_STORE_RUNTIME_CONTRACT=PASS
WOF5_EVENT_COUNT=16
WOF6_HTTP_UI_ACCEPTANCE=PASS
RUNTIME_SOURCE_PARITY=52/52 PASS
CURRENT_RELEASE=/home/coin_screener_v4_0_0_rc1_1/presentation/releases/f6e56065bfb8d35ff87b3a2492cb9cc547f27202
FRESH_ROTATION_WEB_RESTART=YES
UNIFIED_BS_RESTART=NO
SIGNAL_DEV_RESTART=NO
CUSTOM_SIGNAL_RESTART=NO
MI_RUNTIME_CHANGE=NO
MI_ACTIVE_AFTER=inactive
MI_ENABLED_AFTER=disabled
BE_TIMERS_ENABLED=0
READY_MUTATION=NO
PAPER_MUTATION=NO
CANONICAL_TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
~~~

## Independent runtime verification

Post-cutover SentinelX verification independently confirmed:

- `presentation/current` resolves to exact deploy SHA `f6e56065bfb8d35ff87b3a2492cb9cc547f27202`;
- `fresh-rotation-web.service` is active;
- Unified BS, canonical Signal Dev/Paper, and Custom Signal timers remain active/enabled;
- `market-intelligence-live-provider.service` remains inactive/disabled;
- BE timers remain disabled;
- Focused Positions API is healthy with `intelligence_snapshot_status=FRESH`;
- current active focused count is 0, so WOF-4 demand symbol count 0 is expected;
- Focused Position authority remains `MANUAL_ADVISORY` with execution effect `NONE`;
- the deployment receipt contains all WOF-6 acceptance gates and the final PASS status.

## WOF-4 production activation

WOF-4 producer wiring is now active in the presentation runtime.

The natural Focused observer cycle successfully produced the demand contract:

~~~text
model              = SPOT_V4_FOCUSED_POSITION_DEMAND_V1
source_name        = SPOT_FOCUSED_POSITIONS
priority_class     = CURRENT_MONITORED
priority_hint      = 20
decision_authority = NONE
execution_effect   = NONE
~~~

The runtime currently has no active focused symbols, so:

~~~text
WOF4_DEMAND_SYMBOL_COUNT=0
~~~

is a valid empty-state result rather than a continuity failure.

The standalone legacy MI service remains intentionally inactive/disabled.

## WOF-5 production activation

WOF-5 event/UI semantics are active.

The cutover removed exactly four legacy false WATCH stale rows matching the strict pre-WOF signature. The event-store runtime contract passed after migration.

WATCH_ONLY material events remain isolated from holder semantics:

- FOCUSED_WATCH_IGNITION_READY
- FOCUSED_WATCH_IGNITION_ACTIVE
- FOCUSED_WATCH_SETUP_DEGRADED
- FOCUSED_WATCH_DATA_STALE

WATCH_ONLY P/L, MFE, MAE and giveback remain non-applicable.

Observer transport staleness and WATCH evidence DATA_STALE remain separate semantics.

## Failed attempt retained for audit

The first root attempt at SHA:

`720c9c0e261ad1d99fe4214f9fa9fc7dc4e0cc14`

passed provenance, regression, stage parity, preflight and release parity, but failed at Step 7 before migration output due to the service-stop state gate.

Automatic rollback restored:

`d51134543f40412f78ae17d17d005283f91a7573`

The retry hotfix replaced the one-shot service-state assertion with bounded `ActiveState` polling and explicit diagnostics. The retry path validated 11/11 cutover tests and 163/163 Focused + WOF-6 regression before the successful deploy SHA above.

## FastAPI deprecation warning

The WOF-6 regression still reports four warnings because the application uses:

~~~python
@app.on_event("startup")
@app.on_event("shutdown")
~~~

for the Focused observer thread lifecycle.

This does not invalidate WOF-6. FastAPI currently marks `on_event` as deprecated and recommends the application `lifespan` parameter instead.

The lifecycle migration is intentionally not bundled into WOF-6 production closeout. It should be handled as a separate maintenance change with dedicated startup/shutdown lifecycle tests and a separate exact-SHA presentation cutover.

## Production contract

WOF-1 through WOF-6 are now production-active for Focused Position WATCH_ONLY.

~~~text
BS_DECISION_AUTHORITY_CHANGE       = NO
READY_CHANGE                       = NO
PAPER_CHANGE                       = NO
CANONICAL_TELEGRAM_CHANGE          = NO
BE_CHANGE                          = NO
LIVE_ORDER_CHANGE                  = NO
AUTOMATIC_PROMOTION                = FALSE
FOCUSED_EXECUTION_EFFECT           = NONE
~~~

## Operational state

WOF-6 is **PRODUCTION_ACTIVE_VERIFIED** at deploy SHA:

`f6e56065bfb8d35ff87b3a2492cb9cc547f27202`

Later documentation-only or research merges must not be interpreted as new runtime deploy SHAs.
