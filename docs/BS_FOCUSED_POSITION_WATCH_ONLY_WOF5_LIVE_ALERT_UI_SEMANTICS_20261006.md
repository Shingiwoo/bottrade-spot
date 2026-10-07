# BS Focused Position — WATCH_ONLY WOF-5 Live Alert + UI Semantics

Date: 2026-10-06
Status: SOURCE VALIDATED / NO RUNTIME CUTOVER
Base main: ff67e1a00c6a9d09b37c96a032e85317628df027
Runtime cutover: deferred to WOF-6

## Canonical change manifest

~~~text
CHANGE_ID: SPOT_V4_FOCUSED_WATCH_ONLY_WOF5_ALERT_UI_V1
PLAN: BS_FOCUSED_POSITION_INTELLIGENCE_V1 / WOF-5
CHANGE_TYPE: PRESENTATION_EVENT_SEMANTICS
CANONICAL_BEHAVIOR_CHANGE: NO
DIRECTLY_AFFECTED: WATCH_ONLY compact projection, focused material-event projector, Live Alert presentation, Focused Positions UI
EXPLICITLY_UNCHANGED: WOF-3 causal state logic, WOF-4 demand routing, Unified BS, READY, PAPER, canonical Telegram, BE, LIVE order
RUNTIME_CUTOVER: NO
DOCUMENTATION_UPDATED: YES
~~~

## Problem confirmed

Before WOF-5, WATCH_ONLY still inherited two holder-oriented presentation
behaviors:

1. compact observer always projected ui_state_shadow = WATCH and
   intelligence_summary = WATCH ONLY;
2. FPI-8 stale-snapshot synthesis could manufacture the holder event
   FOCUSED_DATA_STALE for every compact row, including WATCH_ONLY.

This could produce misleading presentation such as DATA STALE · WATCH ONLY
even though WATCH_ONLY has its own WOF-3 evidence state and WOF-1 material
event vocabulary.

## WATCH_ONLY UI state semantics

~~~text
WATCHING         -> WATCH
SETUP_BUILDING   -> BUILDING
IGNITION_READY   -> IGNITION READY
IGNITION_ACTIVE  -> IGNITION ACTIVE
SETUP_DEGRADED   -> DEGRADED
DATA_STALE       -> DATA STALE
~~~

Summary text:

~~~text
WATCHING         -> WATCHING
SETUP_BUILDING   -> SETUP BUILDING
IGNITION_READY   -> IGNITION READY
IGNITION_ACTIVE  -> IGNITION ACTIVE
SETUP_DEGRADED   -> SETUP DEGRADED
DATA_STALE       -> WATCH DATA STALE
~~~

No holder HOLD / PROTECT / EXIT label is used for WATCH_ONLY.

The Focused Positions table also shows current price for WATCH_ONLY when WOF-2
backend price evidence is fresh, while P/L remains non-applicable.

## Material WATCH event taxonomy

The holder FPI-8 taxonomy remains unchanged.

WATCH_ONLY uses only the WOF-1 frozen material events:

~~~text
IGNITION_READY
-> FOCUSED_WATCH_IGNITION_READY
-> IGNITION READY

IGNITION_ACTIVE
-> FOCUSED_WATCH_IGNITION_ACTIVE
-> IGNITION ACTIVE

SETUP_DEGRADED
-> FOCUSED_WATCH_SETUP_DEGRADED
-> SETUP DEGRADED

DATA_STALE
-> FOCUSED_WATCH_DATA_STALE
-> WATCH DATA STALE
~~~

WATCHING and SETUP_BUILDING are not Live Alert material events.

Repeated cycles in the same event family remain deduplicated. First observation
remains baseline-only.

## False stale prevention

A stale compact observer transport is still exposed at feed/status level, but:

~~~text
WATCH_ONLY + stale compact transport
!= synthetic FOCUSED_DATA_STALE event
~~~

WATCH_ONLY receives FOCUSED_WATCH_DATA_STALE only when its WOF-3 state itself
becomes DATA_STALE.

The existing synthetic stale behavior for ACTIVE_MANUAL_POSITION is retained.

In the Focused Positions root table, stale transport for WATCH_ONLY is rendered:

~~~text
WATCH ONLY · OBSERVER STALE
~~~

rather than SHADOW · DATA STALE. This separates observer transport health from
WATCH evidence state.

## Authority boundary

All WATCH events remain SHADOW/UI-only:

~~~text
automatic_promotion               = false
decision_authority                = NONE_CANONICAL
execution_effect                  = NONE
canonical_signal                  = false
signal_dev_signal                 = false
telegram delivery                 = disabled
READY mutation                    = false
PAPER mutation                    = false
canonical Telegram mutation       = false
BE mutation                       = false
LIVE order change                 = false
browser Binance connections       = 0
~~~

## Binance boundary

Official Binance Developer documentation was rechecked on 2026-10-06.
Public Spot market data continues to expose the existing /api/v3/klines and
/api/v3/ticker/price families.

WOF-5 adds no Binance endpoint, client, WebSocket, scheduler, market collector,
authentication path, or order path.

## Validation

~~~text
TARGETED WOF5 REGRESSION          = 47/47 PASS
FULL FOCUSED REGRESSION           = 152/152 PASS
PY_COMPILE                        = PASS
JS_SYNTAX                         = PASS
GIT_DIFF_CHECK                    = PASS
WATCH HOLDER EVENT SEPARATION     = PASS
FALSE WATCH SYNTHETIC STALE       = BLOCKED
HOLDER SYNTHETIC STALE            = PRESERVED
WATCH PNL/MFE/MAE                 = NOT_APPLICABLE
ASSET CACHE BUSTER                = wof5v1
RUNTIME CUTOVER                   = NO
~~~

Next scope: WOF-6 — final regression, exact-SHA deployment, runtime verification, documentation closeout.
