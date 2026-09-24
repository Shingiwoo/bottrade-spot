# Spot V4 Web Global Gutter / Density V1

Date: 2026-09-25

Status: **IMPLEMENTATION CANDIDATE**

## Purpose

The shared Web shell was using:

```css
width: min(1680px, 99vw);
```

On common 1366px desktop viewports this leaves only about 7px on each side,
making Live Monitor appear visually pressed against the browser edges.

The supplied UI screenshots show this clearly. This release changes only the
shared presentation layout.

## Global shell contract

Desktop:

```css
.shell {
  width: min(1680px, calc(100vw - 80px));
  margin: 0 auto;
}
```

Expected examples:

```text
1366px viewport -> 1286px shell -> 40px gutter each side
1440px viewport -> 1360px shell -> 40px gutter each side
1920px viewport -> 1680px max shell -> 120px gutter each side
```

Responsive fallback:

```text
<=1100px -> 16px gutter each side
<=900px  -> 10px gutter each side
```

Wide tables continue scrolling inside their existing `.table-wrap`; the page
body is not widened to fit every table column.

## Compact desktop density

To preserve table readability after adding desktop gutters, only the
1101px-1500px range receives a small density reduction:

```css
table = 8.9px
table header = 7.5px
button = 9.5px
```

Larger desktop viewports keep the existing typography. Mobile typography is
unchanged.

## Scope

The stylesheet is shared by all active Web pages, therefore the same outer
gutter applies to:

```text
/             Live Monitor
/observation  Observation Monitor
/performance  Signal Performance
```

All three pages are cache-pinned to:

```text
app.css?v=10a11
```

## Validation

Pre-merge branch validation:

```text
JavaScript syntax       = PASS
Python compile          = PASS
global layout static    = PASS
production data replay  = PASS
API status              = FRESH
```

Calculated desktop layout:

```text
1366 -> 40px side gutters
1440 -> 40px side gutters
1920 -> 120px side gutters
```

The current runtime contains exactly one Observation Monitoring link panel.
No duplicate Observation panel exists in the deployed HTML; the duplicate
visible in one supplied screenshot is not present in current runtime source.

## Binance / trading boundary

Latest official Binance Spot developer documentation was checked before this
change. The release adds no Binance endpoint, request, market fetch, account
operation, or order operation.

```text
CHANGE_TYPE                 = PRESENTATION_ONLY
BS_DECISION_CHANGE          = NO
CANONICAL_READY_CHANGE      = NO
SIGNAL_DEV_LIFECYCLE_CHANGE = NO
PAPER_EXECUTION_CHANGE      = NO
BE_MUTATION                 = NO
LIVE_ORDER_CHANGE           = NO
NEW_BINANCE_REQUEST         = NO
```

Deployment must use exact merged SHA, runtime blob parity, HTTP acceptance on
all three pages, receipt/rollback, and a post-deploy Git documentation closeout.
