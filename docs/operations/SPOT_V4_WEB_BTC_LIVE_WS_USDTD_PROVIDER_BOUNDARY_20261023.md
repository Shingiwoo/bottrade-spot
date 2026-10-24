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


## Actual production deployment receipt — 23 October 2026, ~06:15 WIB

**Git source:** PR #1492 merged at fd64c681e6805824dd973c859312bf90ebc593e4. This receipt is scoped to Web-only read-only BTC/USDT price projection; USDT.D remains a separate HOLD.

**Important concurrent release reconciliation:** Before staging, the effective Web pointer had been independently moved by another workstream to the newer immutable release releases/sonar-backend-fast-aef0a8db-20261023. The first predeploy guard correctly failed without changing production because the original Web base release assumption was no longer true. Instead of replacing Sonar UI with older Git source, operator copied this actual latest immutable release and changed ONLY the BTC-related Python code: exact original current app.py SHA256 ef9797b7a5663f64a20fdcdd8c1fd47fef991945f524a43811784de08452152e (includes separate Sonar changes), plus market_stream.py baseline fa384243ba85d8119bd332445bb22ec01a7a4e987ef9fb5298a1510f1c0a2186. Preserved the exact current production static/app.js and G1B sender helper/alert adapter bytes. This reconciled the existing Web workstream; no whole Git app or frontend overwrite.

**Immutable cutover:** New release /home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-sonar-btc-rolling-reference-84b96c1b-20261023, Web symlink atomically switched and only fresh-rotation-web.service restarted, preserving releases/sonar-backend-fast-aef0a8db-20261023 as the exact rollback target. Runtime Web process PID 1574540 active after cutover. New app.py SHA256 c57768ee005d2cc74324b1f679ebb8d794427ac87bc6f03c1af074dc8630e7e2, new market_stream.py SHA256 fba79680948f957ad485106af9ff357160c77eaea7138f96a63199314e90f3dd. Trusted Web venv imported source, 50 unique FastAPI route paths present, offline patched latest() mocks assert fresh replacement only if canonical price missing and no overwrite of existing source. No direct synthetic Binance REST probes were sent.

**Observed Web HTTP and actual result:** localhost GET /health, /api/latest, /api/v2/sonar returned HTTP200; private /api/v2/research/evidence without session returned HTTP401. After live stream had naturally reconnected, actual GET /api/latest returned btc_usdt_price 81340.01, btc_price_source BINANCE_SPOT_ROLLING_WS, btc_price_age_ms 946. This is a point-in-time observed exchange rolling-ticker last price, not a guaranteed current price or entry authority. When stream disconnects/ages beyond 5s receive/15s event threshold, Web must again show NO LIVE PRICE instead of stale quote.

**USDT.D observed simultaneously:** usdt_d_available false, usdt_d_freshness EXPIRED, reason CAUSAL_SAMPLE_STALE. Latest true causal sample 2026-10-21T22:38:07Z and live provider errors CoinPaprika GLOBAL_URL_ERROR:gaierror / CoinGecko URL_ERROR:gaierror; original BS PrivateNetwork=yes, RestrictAddressFamilies=AF_UNIX, IPAddressDeny all IP. No security change, no fabricated sample, no external service egress expansion and no quota increase. **USDT.D remains HOLD_PROVIDER_EGRESS**, not fixed in this Web-only release. It needs a separate approved secure external-data-owner route under exact causal history and G1B isolation.

**Safety/other services:** spot-s8-public-market-bs.service, spot-s8-public-market-paper.service, spot-v4-unified-bs-v1.timer and spot-v4-canonical-signal-dev-paper-v1.timer remained active; original active canonical signal, PAPER, BE and LIVE pipelines were not changed. This is not a G1B global quota governor. Gate A full shared-IP coverage and Gate B admission continue to HOLD.

**Acceptance:** AUDIT=PASS, REPAIR=PASS, SOURCE_TEST=PASS (23), DOC_SYNC=PASS, IMMUTABLE_WEB_DEPLOY=PASS, HTTP_SECURITY_VERIFY=PASS, REAL_FRESH_BTC_UI_PROJECTION=PASS. USDT.D EXTERNAL_PROVIDER_REPAIR=HOLD; G1B SHARED_IP_GATE_B=HOLD.

## 2026-10-25 — Route-parity follow-up candidate

Production diagnosis found the pre-existing rolling BTC stream healthy while route
projection was inconsistent. At the same observation point `/api/latest` exposed
`btc_usdt_price` from `BINANCE_SPOT_ROLLING_WS`, but `/api/v3/live-root` and
Candidate Workspace returned the same market reference without an absolute BTC
price. This is a Web read-model projection gap, not a Binance or Unified BS
source outage.

The scoped follow-up reuses the existing strict `fresh_btc_usdt_price()` reader
for all three Web GET read-models. `/api/latest` and `/api/v3/live-root` now
idempotently call the existing singleton stream's `ensure_started()` so a cold Web
restart no longer depends on another UI route to activate the stream. This does
not create a second subscription/feed; it uses the stream's existing bootstrap
behavior, including its normal exchangeInfo refresh when cold. Existing rules
remain authoritative: connected stream, bounded receive age, bounded Binance
event age, positive finite price, strictly increasing event time, no overwrite of
a canonical absolute price, and no publication when the quote is stale or
disconnected.

Candidate Workspace identity matching is explicitly unchanged. A stale Board
selection may continue to show `SELECTED BS PLAN STALE` even when a fresh manual
symbol search can load the current workspace; stale opportunity/generation tuples
must remain fail-closed.

## 2026-10-25 — Production closeout

Final source is PR #1627 merge `884a5802cb095dc577d60343a0ba5178dc43ff4c`, deployed as immutable Web release `web-btc-route-projection-884a5802-20261025` with rollback `web-canonical-snapshot-stability-a34f32a0-20261024`.

Cold-start acceptance passed: requesting current live-root starts only the existing singleton market stream, then strict `fresh_btc_usdt_price()` projection becomes available. Production localhost and public-domain verification showed HTTP 200/FRESH and matching `BINANCE_SPOT_ROLLING_WS` BTC prices on live-root and Candidate Workspace. `/api/latest` retained the same projection behavior.

No frontend asset was replaced. Existing `market_stream.py`, `static/app.js`, and `static/candidate-workspace.js` hashes were preserved. Candidate Workspace exact-selection identity checks remain fail-closed; the repair does not make an old opportunity/generation tuple current.

Two guarded deployment attempts of PR #1626 rolled back automatically and are retained as negative acceptance evidence: one caught cold exchangeInfo cache bootstrap on Candidate Workspace, and one proved root reads did not yet activate the singleton stream. PR #1627 repaired that activation dependency without adding a second stream, endpoint, service, trading authority, or order path.
