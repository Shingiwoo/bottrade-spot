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


## Production runtime closeout — 2026-09-24

Deployment completed successfully from exact merged Git SHA:

```text
DEPLOY_SHA=4d4884047fd381739479ad12c43e714a8dcc9dea
FINAL_STATUS=PASS_WEB_CANONICAL_LANE_UI
```

Presentation release:

```text
/home/coin_screener_v4_0_0_rc1_1/presentation/releases/
4d4884047fd381739479ad12c43e714a8dcc9dea
```

Runtime acceptance:

```text
fresh-rotation-web.service = active/running
Result                     = success
ExecMainStatus             = 0
RUNTIME_PARITY             = PASS
HTTP_ACCEPTANCE            = PASS
API_STATUS                 = FRESH
CACHE_VERSION              = 10a5
```

Production HTTP confirms:

- Live Monitor contains the `Lane` column;
- Live Monitor loads `app.js?v=10a5` and `app.css?v=10a5`;
- Signal Performance contains the `Lane` column;
- Signal Performance exposes the `laneFilter` control;
- Signal Performance loads `performance.js?v=10a5`;
- FAST / MEDIUM / SWING badge styles are present in the active static asset.

Post-deploy API cohort at closeout:

```text
ACTIVE_ROWS=43
ACTIVE_LANES:
  FAST = 31
  historical/null = 12

HISTORY_ROWS=210
HISTORY_LANES:
  FAST   = 62
  MEDIUM = 3
  SWING  = 2
  historical/null = 143
```

Historical null Lane remains displayed as `—`. No frontend inference or
backfill is used.

Safety boundary remained unchanged:

```text
BS_DECISION_CHANGE=NO
CANONICAL_READY_CHANGE=NO
SIGNAL_DEV_LIFECYCLE_CHANGE=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_WEB_CANONICAL_LANE_UI-4d488404-20260924T154528Z/deploy.receipt.txt
```

Rollback:

```text
sudo bash /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_WEB_CANONICAL_LANE_UI-4d488404-20260924T154528Z/rollback.sh
```
