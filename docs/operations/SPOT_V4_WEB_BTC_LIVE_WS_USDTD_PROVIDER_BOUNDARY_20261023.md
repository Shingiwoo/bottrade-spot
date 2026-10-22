# Web BTC live spot reference / USDT.D stale source — 2026-10-23

## Verified production incident
User screenshot shows BTC/USDT NO LIVE PRICE and USDT.D STALE / CAUSAL SAMPLE STALE. Real /api/latest was fresh in the overall snapshot but missing btc_usdt_price. The original adapter looks for optional spot_v4_major_mover_context_v1/latest.json as the price source; that file is absent from actual BS research runtime. Its remaining Unified Market Context fallback has fresh BTC momentum but no live price.

USDT.D is a different producer/source failure: latest immutable causal sample observed_at 2026-10-21T22:38:07Z (around 1465 minutes behind the actual 2026-10-23 06:03 WIB snapshot). The real Unified Market Context refresh attempts consistently report CoinPaprika primary GLOBAL_URL_ERROR:gaierror and CoinGecko fallback URL_ERROR:gaierror. The original BS unit has PrivateNetwork=yes, RestrictAddressFamilies=AF_UNIX, and IPAddressDeny for all IPs. No provider response can be retrieved in this isolation. CoinGecko key was also not configured. Failure is independent from G1B BS Binance GET broker response telemetry.

Binance official spot rolling-WebSocket all-market ticker specification provides symbol s, last trade price c and event time E in already-active 1h stream; see https://developers.binance.com/en/docs/products/spot/web-socket-streams . The Web backend already has one connected combined 1h/4h/1d market ticker stream. No need for additional public Binance REST or a second WebSocket stream.

## Scoped change
- market_stream.py caches only BTCUSDT last price from preexisting 1h rolling market stream before coin mover eligibility filtering; BTC remains excluded from mover ranked candidate output.
- Cache is strict presentation-only. Reader requires connected true, 5-second receive freshness, 15-second Binance event timestamp freshness, positive finite price, and strictly increasing event time. No stale quote can be published as live.
- GET /api/latest adds the fresh last price, timestamp and BINANCE_SPOT_ROLLING_WS provenance to a copy of its response only if the current canonical absolute BTC price is absent. It does not alter underlying Unified BS research, stages, strategy or trading authority.
- If the WebSocket is disconnected or stale, original NO LIVE PRICE continues truthfully. No additional REST calls, WebSocket subscriptions or collectors. No Web JS replacement: active static/app.js differs from Git main from an earlier independently pinned Sonar UI patch.

## Acceptance and deployment
Original current Web app.py SHA256 3b96b6d9794b14a6023d85227c32c52aa2fd3a50c81c77190df28567e7967d22 and market_stream.py SHA256 fa384243ba85d8119bd332445bb22ec01a7a4e987ef9fb5298a1510f1c0a2186 match Git prepatch. Offline regression coverage: 23 PASS in combined stream tests + dedicated freshness and time-order tests, including ranking nonpromotion and stale/disconnect. Production Web Python venv import and 50 unique FastAPI paths tested.

Only create a fresh immutable copy of the currently serving Web release; overlay the two tested Python modules; preserve all other bytes, especially static/app.js. Atomic current symlink change, bounded restart of fresh-rotation-web.service only, rollback if HTTP200 /health /api/latest /api/v2/sonar, unauthenticated private HTTP401, source SHA, active Web PID/cwd, and active BS/PAPER services/timers do not pass. No synthetic Binance request may be made for verification.

## Remaining blockers
USDT.D status must remain STALE until a legitimately refreshed provider-owned sample exists. Do not remove private network restrictions on original BS, route CoinPaprika/CoinGecko through the Binance-only public market broker, fabricate current timestamp, or promote old sample. A separate approved safe external-macro-data source/egress integration and causal-history ownership resolution are required before implementing freshness. G1B shared-IP Gate A full coverage remains HOLD; real global Gate B weighted governor NOT AUTHORIZED. NO READY/PAPER/BE/LIVE mutation.

Deployment at original source commit: pending; append separate production receipt after real validation.
