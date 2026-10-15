# P1-R1 Web — measured synchronous Spot symbol refresh and compact CONFIRMED-only Native Patterns

**Date:** 2026-10-16 WIB. **Scope:** existing read-only Web Candidate Workspace and Primary-4, without additional producer, scanner, service, readiness authority, strategy, paper trading or execution.

## Exact measured root cause

Baseline current Git `8af1b68d4096a58760fc110994b42bea20296097`, active old Web `15efd4a1d46d84483fec5d1d4c0c5c3a487ab949` (preserved rollback). Previous separate PR #1236 recorded cold Workspace 29.047s and warm 0.006s but had not isolated the dominant function. This session instrumented the **same latest read-only original-BS Web source in a fresh Python process** using FastAPI TestClient against actual current BS research:

- First NEARUSDT request **35.297s**, HTTP 200; `symbol_status(refresh_if_empty=True)` **31.798s**, with its synchronous `_refresh_exchange_info` **31.798s** in the AnyIO request thread. The preexisting asynchronous mover service also fetched `_refresh_exchange_info` in its own worker (27.324s); two competing public Binance GET refreshes during cold startup. `ensure_started` only 0.002s; snapshot 1.569s; detailed Sonar/WS builder 1.909s; warm requests 0.008–0.040s. These are isolated measurements, not inferences.
- Existing `market_stream.py` `symbol_status` calls `_refresh_exchange_info()` synchronously only when `refresh_if_empty=True` and no `_exchange_symbols`. Its original symbol validation still checks Binance Spot `status=TRADING`, `quoteAsset=USDT`, `isSpotTradingAllowed`, and MARKET/LIMIT order types. The existing mover thread invokes `_refresh_exchange_info_async` on cold startup; no new network service is needed. The official Binance Spot REST API documents exchangeInfo in the Spot API, with rate limits (`https://developers.binance.com/en/docs/products/spot/rest-api`).

## One narrow fix without weakening eligibility

- In **only the existing** `/api/v2/candidate-workspace/{symbol}` route, call `MARKET_MOVER_STREAM.symbol_status(normalized, refresh_if_empty=False)`. The existing `MARKET_MOVER_STREAM.ensure_started` still starts asynchronous Binance Spot exchangeInfo validation; when `_exchange_symbols` is empty, `symbol_status` returns `universe_ready=false`, causing exactly the existing **503 `SPOT_SYMBOL_UNIVERSE_UNAVAILABLE_FAIL_CLOSED`**, with `decision_authority=NONE` / `execution_effect=NONE`. Unsupported symbols with an available universe still return 404; only validated Binance Spot symbols can return workspace HTTP 200. No timeout, freshness limit, symbol rules, or backend API semantics have been relaxed.
- Controlled true-cold patched process: first CVXUSDT **1.665s, HTTP503 fail-closed**. After background exchangeInfo completed, **HTTP200 with no ready/order authority** by the eighth 1-second retry, subsequent request **0.368s**, while `symbol_status` calls took ~0s; the actual background `_refresh_exchange_info` ran 11.210s. Current Native evidence can be absent after normal source rotation and must not be manufactured.

## Compact native presentation

- Keep all already-validated original BS Native `pattern_evidence` labels/status/candle timestamps untouched in the existing backend and receipts. Filter *only rendering* to `pattern_evidence.filter(p => p?.status === "CONFIRMED")` on existing Primary-4 and Candidate Workspace. Display **actual pattern label and timeframe**, never summary status counts, `FORMING` or `FAILED` labels. If no confirmed pattern, show `—`. Do not create panels or long explanatory text.
- Primary-4 keeps the existing `NATIVE PATTERN · WATCH` line and the existing **canonical LANE** line (`CURRENT_BS_EXACT_GENERATION` → canonical lane; else `UNCLASSIFIED`); remove the redundant FAST/MEDIUM/SWING `PASS_OBSERVATIONAL` lane dump. No change to ordering, First Seen, Stage source, WHY/BLOCKER/NEXT, alarms, Trading Board, entry/SL/TP, READY/PAPER/BE/LIVE.

## Test/deployment controls

- Focused Python regressions cover cold symbol-universe unavailable **503**, unsupported actual universe **404**, no synchronous re-fetch from Workspace, exact Opportunity/episode/Generation Native joins, stale/future/duplicate identity, false READY, and filtered-only UI. Existing original Native receipt and strategy data remain immutable. JS syntax checks run before release.
- Deploy **only** merged Git-exact 55-file immutable Web package after source tests and governance/docs gates. The package includes already merged PR #1234 and #1235 identity repairs; do not stage obsolete `fc8cd6` as current. Preserve old `15efd4a1...` as rollback, atomic `presentation/current` switch, restart **only** `fresh-rotation-web.service`, verify `/health`, active original BS timer, GET endpoints, served static JS parity, 390/768/1200/1440 Chromium GET-only and real source-positive Native if one qualifies during that moment.
- A cold request before exchangeInfo background readiness may now receive prompt **503**; this is intentional and safer than a >30s blocking response. Once ready, valid symbols continue to return normal 200. If source-native exact current is zero at read time, show `—` and never replay old receipts or claim a missing natural Stage transition. If any gate fails, leave/rollback Web. No modifications to BS owners, READY, PAPER, BE or LIVE.

**Completion must be based on real post-cutover evidence, not this source patch alone.**
