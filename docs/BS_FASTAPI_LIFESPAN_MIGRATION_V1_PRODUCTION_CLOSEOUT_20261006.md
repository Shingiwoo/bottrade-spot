# BS Web — FastAPI Lifespan Migration V1 Production Closeout

Date: 2026-10-06
Production deploy SHA: `11938a12ccb51c7bf0016b6d041530f945fd418e`
Deployment receipt:
`/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_FASTAPI_LIFESPAN_V1-11938a12-20261006T120635Z/deploy.receipt.txt`

## Final status

~~~text
FINAL_STATUS=PASS_FASTAPI_LIFESPAN_V1_EXACT_SHA_CUTOVER
FINAL_PREDEPLOY_REGRESSION=PASS
STAGE_PARITY=52/52 PASS
FASTAPI_LIFESPAN_IMPORT_WITH_DEPRECATION_ERROR_FILTER=PASS
FASTAPI_ON_EVENT_DECORATORS=0
FASTAPI_LIFESPAN_PREFLIGHT=PASS
RELEASE_PARITY=52/52 PASS
FRESH_ROTATION_WEB_RESTART=PASS
FOCUSED_OBSERVER_POST_LIFESPAN_CYCLE=PASS
WOF4_DEMAND_POST_LIFESPAN=PASS
FASTAPI_LIFESPAN_HTTP_ACCEPTANCE=PASS
FASTAPI_ON_EVENT_DEPRECATION_WARNING=0
RUNTIME_SOURCE_PARITY=52/52 PASS
CURRENT_RELEASE=/home/coin_screener_v4_0_0_rc1_1/presentation/releases/11938a12ccb51c7bf0016b6d041530f945fd418e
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

Post-cutover verification confirmed:

- presentation/current resolves exactly to deploy SHA 11938a12ccb51c7bf0016b6d041530f945fd418e;
- fresh-rotation-web.service is active with Result=success;
- Unified BS timer remains active/enabled;
- Canonical Signal Dev/Paper timer remains active/enabled;
- Custom Signal timer remains active/enabled;
- market-intelligence-live-provider.service remains inactive/disabled;
- BE timers remain disabled;
- /health reports status FRESH with decision_authority=NONE;
- Focused Positions reports intelligence_snapshot_status=FRESH;
- Focused Position authority remains MANUAL_ADVISORY with execution_effect=NONE.

SentinelX user permissions do not allow reading the historical system journal directly, but the root deployment receipt itself passed the explicit post-restart warning gate:

~~~text
FASTAPI_ON_EVENT_DEPRECATION_WARNING=0
~~~

## Resolved maintenance debt

The previous deprecated FastAPI lifecycle wiring:

~~~python
@app.on_event("startup")
@app.on_event("shutdown")
~~~

has been removed from production.

Production now uses:

~~~text
@asynccontextmanager
_app_lifespan(...)
    start Focused observer
    yield
    stop Focused observer

FastAPI(..., lifespan=_app_lifespan)
~~~

The migration did not alter the Focused observer algorithm or the WOF-4/WOF-5/WOF-6 trading authority boundaries.

## Lifecycle acceptance

The deployed lifecycle passed:

- import under DeprecationWarning-as-error;
- zero legacy on_event decorators;
- natural post-restart Focused observer cycle;
- WOF-4 demand continuity;
- HTTP health acceptance;
- exact runtime-source parity;
- automatic rollback availability.

Source validation before deployment also passed:

~~~text
lifespan unit regression           = 4/4 PASS
cutover contract regression        = 5/5 PASS
Focused/WOF6/lifespan regression   = 172/172 PASS
Uvicorn startup/shutdown           = PASS
FastAPI on_event warning           = 0
~~~

The root cutover itself reran the bounded production suite and recorded 167 passed.

## Production contract

~~~text
BS decision logic change          = NO
WOF-4 demand logic change         = NO
WOF-5 event/UI semantics change   = NO
WOF-6 authority change            = NO
READY mutation                    = NO
PAPER mutation                    = NO
canonical Telegram mutation       = NO
BE mutation                       = NO
LIVE order change                 = NO
new scheduler                     = NO
new market collector              = NO
new Python dependency             = NO
~~~

## Operational state

FASTAPI_LIFESPAN_MIGRATION_V1 is **PRODUCTION_ACTIVE_VERIFIED** at exact deploy SHA:

`11938a12ccb51c7bf0016b6d041530f945fd418e`

The prior FastAPI on_event deprecation warning is closed as resolved.
