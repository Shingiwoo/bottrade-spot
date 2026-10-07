# BS Web — FastAPI Lifespan Migration V1

Date: 2026-10-06
Status: PRODUCTION ACTIVE / VERIFIED / CLOSEOUT COMPLETE
Runtime baseline before maintenance: f6e56065bfb8d35ff87b3a2492cb9cc547f27202
FastAPI runtime version: 0.141.1

## Purpose

Remove the FastAPI deprecation warning produced by:

~~~python
@app.on_event("startup")
@app.on_event("shutdown")
~~~

without changing the Focused observer behavior, WOF-4 demand continuity, WOF-5 WATCH_ONLY semantics, WOF-6 authority boundaries, or any trading/execution path.

## Official FastAPI basis

Current FastAPI documentation marks `on_event` as deprecated and recommends application lifespan handlers through the `lifespan` parameter.

FastAPI also states that lifespan and legacy startup/shutdown event handlers must not be mixed: when a lifespan handler is supplied, the old event handlers are not called.

Testing guidance recommends exercising the lifespan startup and cleanup boundaries explicitly.

## Implementation

The existing observer lifecycle functions are retained:

~~~text
_start_focused_position_observer()
_stop_focused_position_observer()
~~~

Only their FastAPI wiring changes.

Before:

~~~text
@app.on_event("startup")
-> _start_focused_position_observer()

@app.on_event("shutdown")
-> _stop_focused_position_observer()
~~~

After:

~~~text
@asynccontextmanager
_app_lifespan(app)
    -> start focused observer
    -> yield
    -> finally stop focused observer

FastAPI(..., lifespan=_app_lifespan)
~~~

The observer loop, evidence adapter, event projection, demand writer, timing interval, error handling, and thread implementation are not changed.

## Lifecycle invariants

Regression coverage requires:

1. app router uses `_app_lifespan`;
2. no `@app.on_event("startup")` remains;
3. no `@app.on_event("shutdown")` remains;
4. startup invokes the observer start exactly once;
5. shutdown invokes observer stop exactly once;
6. cleanup executes even when the lifespan body exits by exception;
7. duplicate start calls do not create duplicate observer threads;
8. shutdown still sets the stop event and joins the observer thread with the existing timeout.

## Process-level acceptance

A separate Uvicorn acceptance was executed from the source worktree using an isolated Focused state directory.

Result:

~~~text
UVICORN_HEALTH=PASS
UVICORN_TERM_RC=143
FASTAPI_LIFESPAN_UVICORN_STARTUP_SHUTDOWN=PASS
FASTAPI_ON_EVENT_DEPRECATION_WARNING=0
~~~

The Uvicorn log contained both:

~~~text
Application startup complete.
Application shutdown complete.
~~~

and contained neither the prior `on_event is deprecated` message nor `DeprecationWarning`.

## Test dependency boundary

The installed Starlette TestClient currently requests an optional `httpx2` package that is not installed in the production UI virtualenv.

No dependency was added for this maintenance.

The lifecycle regression therefore tests the async lifespan context manager directly and separately performs a real Uvicorn startup/health/shutdown process acceptance.

This keeps the production dependency surface unchanged.

## Regression

Source validation:

~~~text
FASTAPI_LIFESPAN_UNIT_REGRESSION      = 4/4 PASS
CUTOVER_CONTRACT_REGRESSION           = 5/5 PASS
FOCUSED_WOF6_LIFESPAN_REGRESSION      = 172/172 PASS
DEPRECATION_WARNING_FILTER            = PASS
PY_COMPILE                            = PASS
BASH_SYNTAX                           = PASS
GIT_DIFF_CHECK                        = PASS
~~~

The previous Focused regression emitted four FastAPI `on_event` warnings. After migration, the same relevant regression completes without those warnings.

## Exact-SHA deployment

Deployment helper:

~~~text
deploy/fastapi_lifespan_v1/cutover.sh
~~~

The helper requires:

- root;
- exact merged Git SHA;
- clean exact-SHA worktree;
- Git provenance parity;
- predeploy Focused/WOF-6/lifespan regression;
- exact `spot_v4_web` stage/release parity;
- zero legacy `@app.on_event` decorators;
- import under `-W error::DeprecationWarning`;
- atomic presentation cutover;
- natural post-restart Focused observer cycle;
- WOF-4 demand continuity after lifecycle startup;
- HTTP health acceptance;
- no FastAPI deprecation warning in the post-restart service log;
- final source parity and trading safety checks.

Automatic rollback restores the previous presentation release and restarts the web service if any post-cutover gate fails.

## Authority boundary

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

## Completion criterion

This maintenance is complete only after a merged exact SHA is deployed and the receipt ends with:

~~~text
FASTAPI_ON_EVENT_DECORATORS=0
FASTAPI_LIFESPAN_PREFLIGHT=PASS
FOCUSED_OBSERVER_POST_LIFESPAN_CYCLE=PASS
WOF4_DEMAND_POST_LIFESPAN=PASS
FASTAPI_LIFESPAN_HTTP_ACCEPTANCE=PASS
FASTAPI_ON_EVENT_DEPRECATION_WARNING=0
RUNTIME_SOURCE_PARITY=... PASS
FINAL_STATUS=PASS_FASTAPI_LIFESPAN_V1_EXACT_SHA_CUTOVER
~~~
