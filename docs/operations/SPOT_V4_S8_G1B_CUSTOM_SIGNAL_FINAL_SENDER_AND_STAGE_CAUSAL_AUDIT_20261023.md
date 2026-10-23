# S8/G1B Custom Signal actual Binance Spot 1m Klines sender — 2026-10-23

## Scope and source audit
This is a scoped Gate A response attribution milestone, NOT live Gate B global IP admission. The three-step order is an assistant recommendation accepted for work, not a list the user authored. Sonar UID980 remains in another chat.

Official Binance Spot request weight and 429/418 limits: https://developers.binance.com/en/docs/products/spot/rest-api#limits. Historical Klines source: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market#kline-candlestick-data . X-MBX-USED-WEIGHT intervals count IP-wide activity, not Custom Signal budget.

Current root-owned Custom Signal minute timer runs custom_signal/current scripts/spot_v4_custom_signal_tracker_v1.py from immutable b6d970054fa7012ebe23d7b2bb9a1a2232fb5277. Its source SHA256 50778daf0579b5376af7bdda7e92c99f32f7f8ab321e0cedc2d5d80000e982aa differs from Git main and must not be overwritten wholesale. Active CUSTOM_PLAN lifecycle _apply_custom_lifecycle invokes _fetch_1m, up to six GET pages at https://api.binance.com/api/v3/klines with existing params, original timeout=15. This direct sender bypasses BS and PAPER public-only UDS brokers; local Web requests and Telegram POST are different traffic classes.

## Source change
New scripts/spot_v4_g1b_custom_signal_sender_receipt_v1.py invokes the original requests.get once with identical URL and kwargs, passes back the same Response or raises the same original requests.RequestException. It emits only fixed owner/endpoint, timestamp, HTTP status, numeric X-MBX-USED-WEIGHT intervals and Retry-After for 403/418/429; a transport exception emits ONLY exception type without message. No symbols, URLs, private headers, bodies, API keys, response content or arbitrary params. Logging failure cannot alter market data. Fixed Klines URL is required. The tracker changes a single call inside _fetch_1m and imports the helper inside that function.

No new Binance REST call, retry, cache, concurrency, throttle, trading decision, lifecycle/Telegram change, or new quota authority. The original existing risk of up to six pages is attributed, not yet globally admitted.

## Source test and safe cutover
33 offline tests PASS including original Custom Signal regression and no extra request, same Response, HTTP 200/429/418 headers, bad weight, same transport exception, endpoint restriction. Source docs policy sync PASS. Production cutover must copy the ACTUAL pinned active release and overlay only the new helper plus original _fetch_1m surgical change; source main has divergent behavior, thus may not be installed wholesale. Pause only the Custom Signal timer, wait for inactive original oneshot, atomically switch current symlink to the new immutable release, restore timer and verify first natural run. Keep old symlink release for rollback. Never trigger an extra Binance GET or fake a natural receipt; if open plans do not fetch 1m Klines, natural sender evidence remains PENDING.

## Point 3 read-only evidence
S8 active research at 2026-10-23 ~08:58 WIB: Stage receipts file had eight parseable receipts: PRE_GAINER=7, EARLY_IGNITION=1; BASE_CONFIRMED=7 and FIRST_RECLAIM_ACCEPTED=1, patterns DOUBLE_BOTTOM=7 and FALLING_WEDGE=1. Native Pattern WATCH archival pieces: 261+261+65=587 parseable records, each PASS_ALL_LANES_WATCH_ONLY. This does NOT establish full 8 Movement Stage natural coverage or confirmed 14 Pattern categories or a complete episode and Generation causal join. One Stage receipt has prior PRE_GAINER -> EARLY_IGNITION with previous receipt reference and verified context rollover. Full invariant tests remain open.

## Remaining holds
G1B complete Gate A IP-wide conditional senders/retry enumeration = HOLD. Gate B shared-IP atomic reservation, real exchange-header reconciliation and global 429/418 cooldown = NOT ENABLED. Stage/Pattern 8x14 live natural coverage, episode-generation sequence and native closed-bar join acceptance = HOLD. G3 Sonar UID980 writer is separately owned.
