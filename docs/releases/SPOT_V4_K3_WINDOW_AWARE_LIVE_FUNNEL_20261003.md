# Spot V4 — K3 Window-Aware Live Funnel

Status: **PRODUCTION RUNTIME CUTOVER PASS**  
Date: **2026-10-03**

## Scope

K3 refines the existing Live Monitor in place. It does not create another page,
scanner, market fetcher, score, or authority.

The Live page now adds:

- frozen historical WIB session-prior context;
- expandable current market context using already-present Live-root data;
- Quick Lens controls;
- Four Priority candidate cards driven directly by K2;
- Watch / Reentry / Captured / Not Now reconciliation strip;
- exact `opportunity_id` handoff to Candidate Workspace.

## Historical session prior

The existing audited prior is presented as operator context:

```text
WINDOW A = 06:00–08:59 WIB
WINDOW B = 12:00–14:59 WIB
WINDOW C = 18:00–20:59 WIB
WINDOW D = 21:00–23:59 WIB
```

The UI explicitly preserves:

```text
inside A-D  != automatic trade
outside A-D != automatic no-trade
```

The displayed frozen evidence is the current plan evidence:

```text
A-D conditional >=10% continuation = 33.4%
other-hours conditional >=10%      = 27.9%
```

No new shadow is created solely to re-prove clock windows.

## Current context

K3 reuses fields already present in `/api/v3/live-root`:

- BTC context and 1H return;
- USDT.D 1H trend/change;
- current Rotation Candidate status counts;
- current Rotation Candidate STRONG-flow count;
- BTC 1H volatility.

No canonical breadth or macro field currently exists in Live-root, therefore K3
shows those fields as unavailable rather than synthesizing them.

## Quick Lens

Implemented presentation lenses:

```text
BEST NOW
NEAR ENTRY
ONE BLOCKER
MULTI-SOURCE
NON-CHASE
EXTERNAL LEAD
```

Multiple lenses may be combined. Primary-4 remains visible and non-matching
cards are dimmed rather than removed, preserving the four-slot contract.
Secondary reconciliation rows are filtered by the selected lenses.

## Candidate grouping

Every non-Primary protected row is surfaced under one presentation group:

```text
REENTRY
WATCH
CAPTURED
NOT NOW
```

K2 exclusion reasons remain visible. This does not override canonical BS state.

## Safety

```text
NEW_MARKET_FETCH=NO
NEW_SHADOW=NO
NEW_SCORE=NO
NEW_DECISION_AUTHORITY=NO
CANONICAL_READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```

K4 remains responsible for normalized human-readable WHY / BLOCKER / NEXT.
K5 remains responsible for one-click server alert arming.

## Production runtime acceptance

```text
DEPLOY_SHA=cc3b7fe6d9deb4ee0d201eb1d3726a68e2ba9836
OLD_PRESENTATION=b2b6eb9714166df3809d5002ea6c92cc4b434c16
CURRENT_PRESENTATION=cc3b7fe6d9deb4ee0d201eb1d3726a68e2ba9836
RELEASE_HASH_PARITY=40/40_PASS
K3_STATIC_PREFLIGHT=PASS
HTTP_INDEX=200
HTTP_K3_APP_JS=200
K3_STATIC_RUNTIME=PASS
HTTP_LIVE_ROOT=200
POSTDEPLOY_ROWS=84
POSTDEPLOY_SELECTED=4
POSTDEPLOY_EMPTY_SLOTS=0
POSTDEPLOY_OMITTED_WITHOUT_REASON=0
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
SERVICE_ACTIVE=PASS
FINAL_STATUS=PASS_K3_LIVE_FUNNEL_RUNTIME_CUTOVER
```

Deployment receipt: `/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_K3_LIVE_FUNNEL-cc3b7fe6-20261003T123654Z/deploy.receipt.txt`.

A post-cutover verification confirmed the exact presentation release remained active,
the K3 HTML/JS markers were served, Primary-4 remained active, and the omission
guard remained zero. Candidate counts remain dynamic with live discovery.
