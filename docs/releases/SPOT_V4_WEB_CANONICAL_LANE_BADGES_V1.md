# Spot V4 Web Canonical Lane Badges V1

Status: **IMPLEMENTATION CANDIDATE**
Date: 2026-09-24

## Purpose

Expose the already-canonical BS Lane directly in the production web
presentation.

The UI must not infer Lane from Strategy, target count, timeframe, symbol, or
historical fallback.

Canonical values:

```text
FAST
MEDIUM
SWING
```

Historical signals whose persisted Lane is null remain displayed as `—`.

## Presentation changes

Live Monitor / Signal Dev Active:

- add a Lane column beside Coin;
- render FAST / MEDIUM / SWING as distinct presentation badges;
- include Lane in Copy Active output;
- preserve pinned/terminal behavior and Trigger xN.

Signal Performance:

- add a Lane column to canonical history;
- add a read-only Lane filter: Semua / FAST / MEDIUM / SWING / Historical;
- retain the existing Lane / Strategy / Profile plan detail.

The API adapter already projects the persisted `signal.lane` field and is not
changed by this release.

## Production evidence before implementation

The production `/api/latest` projection at review time exposed:

```text
active rows     = 37
active Lane     = FAST 23, null/historical 14

history rows    = 196
history Lane    = FAST 48, MEDIUM 3, SWING 2, null/historical 143
```

This confirms that the missing element is presentation, not Lane generation or
API transport.

## Safety boundary

```text
BS decision change          = NO
Canonical READY change      = NO
Signal Dev lifecycle change = NO
BE mutation                 = NO
LIVE order change           = NO
market fetch                = NO
frontend Lane inference     = FORBIDDEN
```

The Binance Spot exchange contract is unchanged. Latest Binance Spot
documentation was checked before implementation; this release does not
introduce or alter any exchange request, order, price, quantity, filter, or
account operation.

## Validation plan

- JavaScript syntax check for Live Monitor and Performance scripts;
- Python compile for the web adapter/app;
- static presentation assertions for Lane columns, badges, filters, and cache
  version;
- exact merged-SHA deployment into a new immutable presentation release;
- HTTP acceptance against production `/api/latest`;
- runtime parity check;
- documentation closeout after deployment.
