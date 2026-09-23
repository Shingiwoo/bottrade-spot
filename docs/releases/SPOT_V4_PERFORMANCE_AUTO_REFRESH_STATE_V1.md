# Spot V4 — Signal Performance Auto-Refresh State Preservation V1

**Status:** IMPLEMENTATION CANDIDATE  
**Date:** 2026-09-23

## Defect

Signal Performance fetched canonical data every 30 seconds, then rebuilt the
history table and unconditionally reset the selected detail panel.

From the user's perspective this behaved like a page refresh:

- selected Detail disappeared;
- the table was cleared and rebuilt progressively;
- reading position could move;
- the user had to reopen the same signal after each automatic refresh.

The browser page itself was not reloaded, but UI state was not preserved.

## Fix

Auto-refresh remains every 30 seconds, but it is now a data refresh only.

Persisted client state:

```text
selectedSignalKey
period filter
status filter
scroll position
```

Behavior:

```text
auto fetch
  -> build new rows off-DOM
  -> atomic tbody swap
  -> resolve selected signal against fresh canonical payload
  -> refresh selected detail in place
  -> restore scroll position
```

The detail panel is cleared only when the selected signal no longer exists in
canonical history.

Only an explicit user Detail click may invoke `scrollIntoView()`; automatic
refresh never does.

Overlapping refresh requests are suppressed with `refreshInFlight`.

## Browser cache

`performance.js` cache key advances to:

```text
/static/performance.js?v=10a4
```

## Predeploy validation

```text
JAVASCRIPT_SYNTAX              = PASS
REFRESH_STATE_TESTS            = 7/7 PASS
STAGED_HTTP_ACCEPTANCE         = PASS
PERFORMANCE_JS_BLOB            = 9b4dafdec6e60e2f5edc67d1b7b6c7f0e380adfe
PERFORMANCE_HTML_BLOB          = 99b85581e150217e8718ac5942759a8de5ac2615
```

Verified invariants:

- selected detail survives automatic refresh;
- scroll position is restored;
- Period and Status controls are not reset;
- history rows are built in a DocumentFragment and swapped atomically;
- auto refresh never scrolls the detail panel into view;
- concurrent refresh calls do not overlap.

## Safety

```text
API_CHANGE                     = NO
SIGNAL_DEV_SCHEMA_CHANGE       = NO
BS_DECISION_CHANGE             = NO
READY_CHANGE                   = NO
PAPER_LIFECYCLE_CHANGE         = NO
TARGET_CHANGE                  = NO
BE_MUTATION                    = NO
LIVE_ORDER_CHANGE              = NO
```
