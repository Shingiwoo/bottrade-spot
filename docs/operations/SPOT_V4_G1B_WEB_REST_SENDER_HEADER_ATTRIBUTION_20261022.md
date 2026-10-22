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


## Actual production deployment and verification receipt — PASS (2026-10-22)

**Code PR:** #1483, source commit 9780af5b7437a2d834a0518a5b554c92b3e2ad76, merged to main at 2380a953ff4fb8591e4dd242b7448ad2cff9d012.

**Audit -> Repair -> Test -> Deploy -> Verify:** PASS **for this scoped Web exact-sender telemetry milestone**. The earlier scoped chart/alert singleflight remains deployed.

**Precutover:** all five original Web Python modules matched exactly the corresponding Git prepatch source SHA. The trusted Web venv imported the new release. App route check: 53 FastAPI route entries, **50 unique paths** (the preflight initially checked entries against the unique-path contract, was corrected before any production cutover). A synthetic fake-opener produced the restricted event without network access. Retained existing Web app.py and did NOT deploy Git main Web app.py.

**Runtime deployment:** immutable production Web copy from the previous release, overlays only six audited files (five existing Web callers plus new telemetry helper). New immutable path: /home/coin_screener_v4_0_0_rc1_1/presentation/releases/s8-web-sender-telemetry-9780af5b-20261022. Atomic /home/coin_screener_v4_0_0_rc1_1/presentation/current symlink switch, Web-only systemctl restart, rollback trap installed for failure. Previous release retained untouched: releases/s8-web-singleflight-4ce5f564-20261022. No BS, PAPER, public broker or Telegram services restarted and no additional Binance requests issued for QA.

**Verify (SentinelX privileged read-only, around 2026-10-22T11:33:53Z):**
- Real Web service fresh-rotation-web.service ACTIVE, PID 1315266 at first verification, process cwd resolves to the exact new immutable release.
- Web /health HTTP200, /api/latest HTTP200, /api/v2/sonar HTTP200; private Evidence without login HTTP401 (auth unaffected).
- SHA256 unchanged Web app.py: 3b96b6d9794b14a6023d85227c32c52aa2fd3a50c81c77190df28567e7967d22.
- SHA256 deployed chart_data.py 505ac1e6cdd6fc00a7f8035930c498ee319c580ad1f665c2e9f82435a4bad6db.
- SHA256 deployed alert_data.py 881e7abeaf48b8a60c2f4db74f54120c204eb94644335875ed7882dd9fb23a1c.
- SHA256 deployed quick_radar_v2_shadow.py 2720da97915b1acf12564a999ead28e74691eadc7a2ddaa6b19783ee2036c63f.
- SHA256 deployed market_stream.py fa384243ba85d8119bd332445bb22ec01a7a4e987ef9fb5298a1510f1c0a2186.
- SHA256 deployed macro_daily.py ff03eaecb269890d9fca50ddf9b7cd0fad52f9c4844810dc14c46ee4885af444.
- SHA256 deployed g1b_spot_rest_sender_telemetry_v1.py c2a6fb18fb4f38ab6d3c2c31026c99c9ac9fdb4ca3e132a51491a6925f06e3cc.
- Both S8 public brokers and both BS/PAPER original timers remain ACTIVE. Latest observed S8 stage status PASS_RESEARCH_STAGE_RECEIPT_CYCLE, native_watch_appended=3 and all READY/PAPER/BE/LIVE mutation flags false.

**Real response header attestation from natural Web operations:** initial bounded journal inspection after cutover found 9 authentic Web events: KLINES=6, TICKER_PRICE=3. HTTP 200=9; valid numeric Binance X-MBX-USED-WEIGHT-1M observed on 9/9; HTTP429/418/403 observed=0 in that small sample. Examples of 1M values in this actual sample include 166, 172, 200, 220, 300. These are **exchange-reported IP counters**, not Web-only per-owner usage nor an observed Binance quota limit. This sample does not establish a shared budget or prove coverage of absent natural EXCHANGE_INFO/Macro calls. No ad-hoc Binance traffic was generated to produce receipts.

**Tests:** 112 relevant Python tests PASS + 7 subtests; 2 unrelated legacy UI markup/JS assertions reproduced with the same failures on the parent source (baseline 2 FAIL / 4 PASS). Premerge Documentation Sync PASS with CHANGELOG updated. No account/trade/private payload exposed in logs.

**Non-promotion:** G1B Gate A FULL SAME-IP TENANT COVERAGE remains HOLD; Gate B shared-IP real atomic rate admission still NOT AUTHORIZED. This released milestone only makes previously unmeasured Web real senders observable and gives reliable external header evidence for future integration design. No READY/PAPER/BE/LIVE authority promoted.
