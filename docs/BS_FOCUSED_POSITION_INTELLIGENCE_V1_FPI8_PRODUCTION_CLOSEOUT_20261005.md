# BS Focused Position Intelligence V1 — FPI-8 Production Closeout

Date: 2026-10-05  
Production deploy SHA: `44369fef12d52da51b5fa26046e91b3d6cf751cb`  
Deployment receipt: `/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_FPI8_FOCUSED_EVENTS_LIVE_ALERT-44369fef-20261005T152911Z/deploy.receipt.txt`

## Final status

```text
FINAL_STATUS=PASS_FPI8_FOCUSED_EVENTS_LIVE_ALERT_EXACT_SHA_CUTOVER
RUNTIME_SOURCE_PARITY=47/47 PASS
CURRENT_RELEASE=/home/coin_screener_v4_0_0_rc1_1/presentation/releases/44369fef12d52da51b5fa26046e91b3d6cf751cb
FRESH_ROTATION_WEB_RESTART=YES
UNIFIED_BS_RESTART=NO
SIGNAL_DEV_RESTART=NO
CUSTOM_SIGNAL_RESTART=NO
MI_RESTART=NO
BE_TIMERS_ENABLED=0
BROWSER_BINANCE_CONNECTIONS=0
DEEP_FPI_INITIAL_LOAD=NO
FOCUSED_EVENT_PROJECTION=SHADOW_UI_ONLY
FOCUSED_EVENT_BADGE=FOCUSED POSITION · MANUAL
FOCUSED_EVENT_TELEGRAM_DELIVERY=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
CANONICAL_TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```

## Cutover acceptance

The successful exact-SHA cutover completed all FPI-8 gates:

```text
STAGE_PARITY=47/47 PASS
READ_ONLY_FPI8_PREFLIGHT=PASS
FPI8_ROOT_LAYOUT_CONTRACT=PASS
FPI8_EVENT_TRANSITION_PREFLIGHT=PASS
FPI8_STATIC_AND_COMPILE=PASS
RELEASE_PARITY=47/47 PASS
PREEXISTING_FPI8_EVENT_RESIDUE_CLEANED=YES
FOCUSED_COMPACT_OBSERVER_FIRST_CYCLE=PASS
FPI8_EVENT_STORE_FIRST_CYCLE_READY=PASS
FPI8_EVENT_STORE_BASELINE=PASS
FPI8_EVENT_COUNT=0
FPI8_LAZY_DETAIL_HTTP=PASS
HTTP_FPI8_ACCEPTANCE=PASS
FOCUSED_ACTIVE_COUNT=2
OPEN_PAPER_BEFORE=0
OPEN_PAPER_AFTER=0
LIVE_ALERT_SCHEMA=1.2.0
```

The first valid FPI-8 event projection contained zero material events. This is expected and confirms that deployment did not manufacture alerts for states that were already active before FPI-8 activation.

## Independent runtime verification

A separate post-cutover SentinelX inspection verified:

- `presentation/current` resolves exactly to deploy SHA `44369fef12d52da51b5fa26046e91b3d6cf751cb`;
- `fresh-rotation-web.service` is active with result `success`;
- Focused Positions snapshot status is `FRESH`, active count is 2, all compact rows are `SHADOW_FRESH`;
- focused list remains manual advisory only: `shadow_only=true`, `automatic_promotion=false`, `execution_effect=NONE`;
- Custom Signal / Live Alert feed remains model `SPOT_V4_CUSTOM_SIGNAL_FEED_V1`, schema `1.2.0`, `decision_authority=NONE`, `execution_effect=NONE`, and `signal_dev_mixed=false`;
- the feed advertises FPI presentation union with `focused_events_included=true`, badge `FOCUSED POSITION · MANUAL`, Telegram delivery disabled, FPI event authority `NONE_CANONICAL`, and execution effect `NONE`;
- no Focused Position event row was active at verification time, consistent with the zero-event first-cycle baseline;
- browser/static assets use `fpi8e1`, include `FOCUSED_POSITION_EVENT`, `FOCUSED POSITION · MANUAL`, and `UI ONLY`;
- browser static assets and `app.py` contain no direct `stream.binance.com` endpoint;
- the existing backend `market_stream.py` still references Binance WebSocket as a server-side market collector. This is pre-existing backend infrastructure and is not a new FPI-8 browser connection;
- BE timers remain disabled;
- deployment receipt exists and the generated rollback script is present.

The root-owned event-store file is intentionally not made world-readable. Its model/authority contract was already validated inside the root cutover acceptance before production was declared PASS.

## Failed attempts retained for audit

Three pre-success attempts are intentionally retained in deployment receipts:

1. `2ff6930417013314c9a0cbc787e4a415b9ee6d19` — blocked before cutover by strict current-main provenance.
2. `c9fa4b224c8fd52da2a0dcc645d54afa3710afd9` — blocked before cutover by the same strict provenance rule.
3. `7316f845df4e050b011a876c62bd57a639f37d51` — passed atomic presentation cutover but hit the event-store first-cycle race and automatically rolled back to FPI-7.

The provenance guard V2 and event-store race repair were both merged and validated before the final successful deploy.

## Production contract

FPI-8 remains presentation/advisory only.

```text
BS_DECISION_AUTHORITY_CHANGE       = NO
READY_CHANGE                       = NO
PAPER_CHANGE                       = NO
CANONICAL_TELEGRAM_CHANGE          = NO
BE_CHANGE                          = NO
LIVE_ORDER_CHANGE                  = NO
FOCUSED_POSITION_TELEGRAM          = DISABLED
AUTOMATIC_PROMOTION                = FALSE
FOCUSED_EVENT_EXECUTION_EFFECT     = NONE
```

FPI-8 therefore adds visibility for material Focused Position transitions in Web Live Alert, but does not decide trade eligibility, mutate canonical trading plans, or execute orders.

## Operational state

FPI-8 is **PRODUCTION_ACTIVE_VERIFIED** at deploy SHA `44369fef12d52da51b5fa26046e91b3d6cf751cb`.

Any later documentation-only merge must not be interpreted as a new runtime deploy SHA. The runtime remains pinned to this exact SHA until a future intentional Git-first cutover.
