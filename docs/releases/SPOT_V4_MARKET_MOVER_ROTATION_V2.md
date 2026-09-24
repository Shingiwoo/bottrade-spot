# Spot V4 Market Mover Rotation V2

Status: **PASS_PRODUCTION_ACTIVATION**
Date: 2026-09-24

## Scope

V2 extends the existing BS-owned Market Mover telemetry from one 24H board to
independent rolling-window Gainer/Loser boards:

```text
1H  = early mover visibility
4H  = tactical confirmation
24H = broader market leadership context
```

This is discovery observability and Web presentation only.

It does not create a strategy, opportunity, entry, READY plan, paper position,
BE handoff, or exchange order.

## Architecture

```text
BINANCE SPOT PUBLIC DATA
        |
        +-- canonical 24H ticker snapshot ----------+
        |                                           |
        +-- GET /api/v3/ticker windowSize=1h ------+
        |                                           |
        +-- GET /api/v3/ticker windowSize=4h ------+
                                                    v
                                  MARKET MOVER ROTATION V2
                                      1H / 4H / 24H
                                                    |
                     observational annotations only |
                                                    v
                                      FRESH ROTATION
                                                    |
                                      UNIFIED OPPORTUNITY
                                                    |
                                      existing BS pipeline

persisted mover snapshot
        |
        v
Web adapter safety boundary
        |
        v
Gainer / Loser UI panel
```

## Binance source contract

Official Binance Spot documentation reviewed before implementation:

- Rolling-window REST statistics: `GET /api/v3/ticker`;
- at most 100 symbols in one `symbols` request;
- supported rolling windows include `1h` and `4h`;
- Binance all-market WebSocket rolling statistics also documents
  `!ticker_{windowSize}@arr` for `1h`, `4h`, and `1d` with 1000 ms update.

References:

```text
https://developers.binance.com/docs/binance-spot-api-docs/rest-api/market-data-endpoints
https://developers.binance.com/docs/binance-spot-api-docs/web-socket-streams
```

V2 deliberately uses bounded REST batches instead of adding a persistent
WebSocket daemon or a new service.

For approximately 281 eligible symbols:

```text
1H = 3 requests
4H = 3 requests
24H = existing canonical ticker snapshot

additional rolling requests per Fresh Rotation refresh = 6
```

## Unicode symbol compatibility

The Binance Spot universe currently contains symbols with non-ASCII base asset
characters.

Validation proved:

```text
JSON symbols escaped as \uXXXX
-> Binance HTTP 400 / code -1100

UTF-8 symbol literal
-> Binance HTTP 200
```

Therefore batched symbol JSON uses `ensure_ascii=false`.

This behavior has a dedicated regression test.

## Data model

```text
SPOT_V4_MARKET_MOVER_ROTATION_V2
schema_version = 2.0.0
```

For each eligible symbol:

```text
change_1h_pct
change_4h_pct
change_24h_pct

quote_volume_1h
quote_volume_4h
quote_volume_24h

gainer_rank_1h
gainer_rank_4h
gainer_rank_24h

loser_rank_1h
loser_rank_4h
loser_rank_24h

prior_*_rank_<window>
*_rank_delta_<window>
*_state_<window>

window_alignment
```

Rank velocity remains causal:

```text
rank_delta = OLD_RANK - NEW_RANK

positive = strengthened
negative = weakened
```

No history is reconstructed from future observations.

## Backward compatibility

Existing V1 fields remain valid and are mapped to the 24H board:

```text
gainer_rank          -> gainer_rank_24h
loser_rank           -> loser_rank_24h
prior_gainer_rank    -> prior_gainer_rank_24h
prior_loser_rank     -> prior_loser_rank_24h
gainer_rank_delta    -> gainer_rank_delta_24h
loser_rank_delta     -> loser_rank_delta_24h
gainer_state         -> gainer_state_24h
loser_state          -> loser_state_24h
```

Fresh Rotation snapshot schema:

```text
1.4.0 -> 1.5.0
```

The Fresh Rotation model identity stays:

```text
FRESH_ROTATION_TOP10_V1_2
```

## Failure semantics

1H/4H telemetry is fail-open with respect to trading decisions.

```text
rolling-window request failure
-> window complete=false
-> rolling_fetch_errors records the error type
-> 24H mover board continues
-> Fresh Rotation admission/score unchanged
-> Unified BS continues normally
```

The refresh wrapper itself pins exact scanner and Binance client source blobs.
Unexpected source drift fails refresh provenance closed before accepting a new
snapshot.

## Web presentation

The Live Monitor adds:

```text
Market Movers · Gainer / Loser

[1H] [4H] [24H]
```

The default view is 1H to expose early leadership.

Each Gainer/Loser row shows:

```text
rank
coin
1H %
4H %
24H %
selected-window rank delta
selected-window mover state
```

The Web adapter publishes the mover namespace only when the persisted payload
has all safety flags:

```text
decision_authority = NONE
execution_effect   = NONE
changes_admission  = false
changes_score      = false
```

Unsafe mover authority metadata is suppressed from presentation rather than
used.

## Authority boundary

```text
DECISION_AUTHORITY        = NONE
CHANGES_ADMISSION         = false
CHANGES_SCORE             = false

LANE_CHANGE               = NO
STRATEGY_CHANGE           = NO
PROFILE_CHANGE            = NO
ENTRY_CHANGE              = NO
QUALIFICATION_CHANGE      = NO
TARGET_EXIT_CHANGE        = NO
READY_CHANGE              = NO
PAPER_CHANGE              = NO
TELEGRAM_CHANGE           = NO
BE_CHANGE                 = NO
LIVE_ORDER_CHANGE         = NO

NEW_TIMER                 = NO
NEW_SERVICE               = NO
```

## Validation

Deterministic validation:

```text
Python compile             = PASS
JavaScript syntax          = PASS

Rolling client             = 3/3 PASS
Market Mover regression    = 8/8 PASS
Refresh provenance         = 6/6 PASS
Unified Opportunity        = 13/13 PASS
Web mover targeted         = 3/3 PASS

TOTAL targeted assertions  = 33/33 PASS
```

Live Binance smoke, without writing production state:

```text
MODEL                       = SPOT_V4_MARKET_MOVER_ROTATION_V2
ELIGIBLE                    = 281
MULTI_WINDOW_COMPLETE       = true

1H coverage                 = 281/281
4H coverage                 = 281/281
24H coverage                = 281/281

decision_authority          = NONE
changes_admission           = false
changes_score               = false
```

Example from the validation snapshot only:

```text
1H gainers: NOM, BROCCOLI714, XPLUS, BTTC, QNT
4H gainers: XPLUS, FET, ONDO, QNT, BROCCOLI714
24H gainers: BROCCOLI714, NOM, LSK, ONDO, LTC
```

These are validation observations, not trade recommendations.

## Provenance before deployment

```text
BASE_SHA          = f02768fd00be6d01f2bdbebaed30bb4790a96aeb
SCANNER_BLOB      = 7b576b03f6a5a739bfef6c7aa36977a024b0edef
CLIENT_BLOB       = c6759777d92df97503c741c718d8164edb49d32c
REFRESH_BLOB      = c8d17a6744e2154a738241c4ffc09c9584e01f71
OPPORTUNITY_BLOB  = 62b0c7a1291d3c7e140c4be5a4343b6b7cbbb7ab
WEB_ADAPTER_BLOB  = 3301bff37e5384cd22fdf3e3d24dd5b4d700a3d0
WEB_CACHE_VERSION = 10a7
```

## Production activation closeout

Production activation completed from the exact merged Git SHA:

```text
IMPLEMENTATION_PR = 295
DEPLOY_SHA        = 9e51c9036ce8b4a2d681c931794de1212ad3e490
FINAL_STATUS      = PASS_PRODUCTION_ACTIVATION
```

Runtime producer acceptance:

```text
RUNTIME_PARITY              = 4/4 PASS
RUNTIME_COMPILE             = 4/4 PASS
FORCED_FRESH_ROTATION       = PASS
REFRESH_SCHEMA              = 2.1.0
FRESH_ROTATION_SCHEMA       = 1.5.0
MARKET_MOVER_MODEL          = SPOT_V4_MARKET_MOVER_ROTATION_V2
MARKET_MOVER_SCHEMA         = 2.0.0
MULTI_WINDOW_COMPLETE       = true
ROLLING_FETCH_ERRORS        = NONE
PRODUCTION_ELIGIBLE         = 280
1H_COVERAGE                 = 280/280
4H_COVERAGE                 = 280/280
24H_COVERAGE                = 280/280
TOP_N                       = 10
CANDIDATE_POOL_N            = 52
```

Natural Unified Opportunity propagation completed on the first observed
post-refresh natural cycle:

```text
EVALUATED_AT                = 2026-09-24T16:45:11.832678+00:00
FRESH_ROTATION_ROWS         = 10
MARKET_MOVER_V2_ANNOTATIONS = 10/10
WINDOW_ANNOTATIONS          = 10/10
```

Web presentation cutover completed from the same exact merge SHA:

```text
WEB_DEPLOYED_AT             = 2026-09-24T16:45:23Z
WEB_CACHE_VERSION           = 10a7
HTTP_ACCEPTANCE             = PASS
HEALTH_STATUS               = FRESH
UI_MOVER_MODEL              = SPOT_V4_MARKET_MOVER_ROTATION_V2
UI_1H_AVAILABLE             = 280
UI_4H_AVAILABLE             = 280
UI_24H_AVAILABLE            = 280
SERVICE_RESTART             = YES
```

Production release:

```text
/home/coin_screener_v4_0_0_rc1_1/presentation/releases/
9e51c9036ce8b4a2d681c931794de1212ad3e490
```

Deployment receipts:

```text
Backend:
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/
SPOT_V4_MARKET_MOVER_ROTATION_V2.deploy.receipt.txt

Web:
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_WEB_MARKET_MOVER_V2-9e51c903/deploy.receipt.txt
```

Web rollback:

```text
sudo bash /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_WEB_MARKET_MOVER_V2-9e51c903/rollback.sh
```

Final authority boundary remains unchanged:

```text
decision_authority = NONE
changes_admission  = false
changes_score      = false
READY_CHANGE       = NO
PAPER_CHANGE       = NO
TELEGRAM_CHANGE    = NO
BE_CHANGE          = NO
LIVE_ORDER_CHANGE  = NO
NEW_TIMER          = NO
NEW_SERVICE        = NO
```


## Web layout correction — Market Mover table fit V1

Screenshot review after production activation showed the Gainer/Loser half-width
tables inheriting the global presentation rule:

```text
table { min-width: 1280px; }
```

That rule is appropriate for the wide Rotation and Signal tables but forced
horizontal scrolling inside each half-width Market Mover card.

The mover-specific presentation now overrides only its own table:

```text
.mover-table
  min-width: 0 !important
  table-layout: fixed

desktop:
  7 columns fit inside each Gainer/Loser card
  horizontal scroll = no

very narrow screens <620px:
  min-width = 620px
  horizontal scroll = allowed
```

Desktop column allocation:

```text
#       5%
Coin   22%
1H     11%
4H     11%
24H    11%
Δ Rank 12%
State  28%
TOTAL 100%
```

This is presentation-only. Market Mover data, ranking, admission, score,
Unified Opportunity, READY, Paper, Telegram, BE, and live-order behavior are
unchanged.

Live Monitor cache advances from `10a7` to `10a8`.


## Market Mover table fit V1 — production closeout

The presentation correction was deployed from exact Git SHA:

```text
IMPLEMENTATION_PR               = 297
DEPLOY_SHA                      = fecb31a79a65b3108d0babe5972e0e1bdbba692e
FINAL_STATUS                    = PASS_WEB_MARKET_MOVER_TABLE_FIT_V1
DEPLOYED_AT                     = 2026-09-24T16:56:43Z

PREVIOUS_RELEASE                = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/9e51c9036ce8b4a2d681c931794de1212ad3e490
CURRENT_RELEASE                 = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/fecb31a79a65b3108d0babe5972e0e1bdbba692e

WEB_CACHE_VERSION               = 10a8
DESKTOP_MOVER_MIN_WIDTH         = 0
DESKTOP_MOVER_TABLE_LAYOUT      = FIXED
DESKTOP_COLUMN_WIDTH_TOTAL      = 100%
DESKTOP_HORIZONTAL_SCROLL       = REMOVED_FOR_MOVER_TABLES
MOBILE_LT_620_HORIZONTAL_SCROLL = RETAINED

HTTP_ACCEPTANCE                 = PASS
WEB_HEALTH_STATUS               = FRESH
SERVICE_STATE                   = active/running
SERVICE_RESULT                  = success
SERVICE_RESTART                 = YES
```

Post-cutover API acceptance confirmed that the presentation-only correction did
not alter Market Mover data or authority:

```text
MARKET_MOVER_MODEL              = SPOT_V4_MARKET_MOVER_ROTATION_V2
MARKET_MOVER_SCHEMA             = 2.0.0
MULTI_WINDOW_COMPLETE           = true
1H_AVAILABLE                    = 280
4H_AVAILABLE                    = 280
24H_AVAILABLE                   = 280
CHANGES_ADMISSION               = false
CHANGES_SCORE                   = false
```

Production receipt and rollback:

```text
RECEIPT:
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_WEB_MARKET_MOVER_TABLE_FIT_V1-fecb31a7/deploy.receipt.txt

ROLLBACK:
sudo bash /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_WEB_MARKET_MOVER_TABLE_FIT_V1-fecb31a7/rollback.sh
```

Final scope remains presentation-only:

```text
MARKET_DATA_CHANGE = NO
DISCOVERY_CHANGE   = NO
READY_CHANGE       = NO
PAPER_CHANGE       = NO
TELEGRAM_CHANGE    = NO
BE_CHANGE          = NO
LIVE_ORDER_CHANGE  = NO
```
