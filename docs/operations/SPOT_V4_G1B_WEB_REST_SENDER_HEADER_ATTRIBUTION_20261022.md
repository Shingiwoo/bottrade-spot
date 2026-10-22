# G1B Web Spot REST actual-sender telemetry — 22 October 2026

**Scope:** Incremental Gate A milestone after PR #1479 and Web same-key singleflight PR #1480/1481. This is sender-level telemetry, NOT the final shared-IP quota governor or authorization for Gate B.

## Source and Binance authority

- Verified official Binance Spot limits: https://developers.binance.com/en/docs/products/spot/rest-api#limits ; REQUEST_WEIGHT counted per IP, headers X-MBX-USED-WEIGHT-*, HTTP 429/418, Retry-After and possible 403 WAF. Endpoint-specific market weights https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market.
- Protected BS public broker accepts only UID979 via SO_PEERCRED. Protected PAPER broker accepts only UID978. Web production process is separately owned and must NOT be routed through either owner's socket or granted their UID.
- Exact source SHA matched production in all five Web modules before the patch. Web app.py is separately pinned, not byte-identical to Git main: DO NOT replace production app.py in this scope.

## Change

New existing-package helper: spot_v4_web/g1b_spot_rest_sender_telemetry_v1.py. It wraps the **existing** urllib opener exactly once, returns the original successful response object, preserves original HTTP exceptions, does not retry, read response body, alter headers/credentials, or send new requests. It denies unknown origins, non-HTTPS, non-GET, non-public paths before calling opener. Only api.binance.com and data-api.binance.vision; Spot GET routes /api/v3/klines, /api/v3/ticker/price and /api/v3/exchangeInfo.

Five current source modules now call this helper instead of a bare urlopen: chart_data.py, alert_data.py, quick_radar_v2_shadow.py, market_stream.py, macro_daily.py. All response formats, cache TTLs and presentation-only semantics stay unchanged. WebSocket transport remains separate and is NOT logged as REST weight.

Each actual wrapped HTTP attempt generates one stdout/journald line prefixed SPOT_V4_WEB_G1B_REST_SENDER_RESPONSE_V1 with fixed WEB_PRESENTATION owner, endpoint class, HTTP status or transport-error flag, safe numeric X-MBX-USED-WEIGHT interval counters, validated numeric Retry-After seconds or unparsed flag, bounded latency and UTC timestamp. NO query, full URL, hostname, IP, symbol, arbitrary headers, body, exception text, API keys or private data. Environment SPOT_V4_G1B_WEB_REST_TELEMETRY=0 disables emission without disabling existing HTTP functionality.

## Acceptance and deployment policy

Audit: real current production source parity on all five modules, and effective Web identity (distinct from BS/PAPER) PASS.

Repair/Test: new strict offline fake-opener tests cover exactly-once call, response object identity, numeric headers, HTTPError 403/418/429 and retry-after, transport timeout, unknown/private route rejection, no symbol/query/key logged and flag-off behavior. 86 PASS plus 7 subtests with chart/alert/Quick Radar/market-stream regressions; additional 26 PASS on macro/market compatibility = 112 PASS + 7 subtests total. Two unrelated old HTML/JS UI tests are failing identically on parent Git baseline (2 failed/4 passed before patch) and are NOT falsely marked PASS.

Deploy guard: copy current immutable Web production release, overlay only the six audited files; preserve app.py unchanged; import under pinned production venv and assert 50 Web routes, check original current symlink before atomic cutover. Restart only existing fresh-rotation-web.service, check HTTP /health, /api/latest, /api/v2/sonar = 200 and unauthenticated /api/v2/research/evidence = 401. Rollback symlink and Web restart if any check fails. Preserve original immutable rollback release. No extra Binance probes to generate fake proof.

Safety: DECISION_AUTHORITY=NONE; READY_MUTATION=NO; PAPER_MUTATION=NO; BE_MUTATION=NO; LIVE_ORDER_CHANGE=NO; NO_NEW_BINANCE_REST_CALLS=TRUE. Gate A still HOLD until all actual sender/tenant/retry paths and authoritative shared-IP counter are covered. Gate B NOT AUTHORIZED; Web sender telemetry alone cannot safely co-govern IP weight across all brokers and Web. Entry SOP v2.1 primary; experimental v2.2 irrelevant to this gate.

**Deployment status at source commit:** awaiting exact runtime preflight and live verification. Append a separate Git receipt only once VPS verification PASS.
