# P8 Live Monitor · Quick Analysis V2 Dual Radar · 2026-10-19

Status: **R1 WEB OBSERVATION CANDIDATE / NOT DEPLOYED**

## Goal lock
- Problem: day-trade ranking overlooked pre-gainer compression and delayed early recheck for ALT, OSMO and SENT (retrospective six-coin audit).
- Goal: show a read-only, closed-candle market-regime and dual-radar advisory directly in the existing Live Monitor `/`, without replacing canonical decision makers.
- Scope: existing P8 Web presentation; `spot_v4_web/quick_radar_v2_shadow.py`, GET `/api/v2/quick-radar`, existing `/static/index.html`, isolated CSS/JS and scoped tests.
- Non-goals: no new scheduler, server process, strategy engine, READY/PAPER/Telegram/BE/LIVE mutation, backfill to historic episodes, automatic BUY or increased Binance API privileges.

## Contract
1. Two separate lists: **PRE_GAINER** (compression/early ignition) and **ACTIVE_SECOND_LEG** (post-expansion/reacceleration).
2. BTC market regime is `PARTIAL` unless unavailable contextual evidence is genuinely verified. No invented BTC.D, USDT.D, ETH/BTC or breadth.
3. Relative strength uses same-timestamp **closed** 5m/15m Spot klines and returns **percentage points**.
4. Buyer is taker-buy *quote* volume divided by traded quote volume; RVOL uses prior bars.
5. WAIT remains in the radar. `RECHECK_RISK_PENDING` never means BUY, READY, filled order, or live alert authorization.
6. If input, candle currency, timeliness or source fails: fail closed / `UNAVAILABLE` with no trade decision.
7. Risk sizing, spread, depth, orderbook, absolute liquidity and structural exit levels remain unverified; no executable entry plan is output.
8. Refresh through the existing Web user page with one-minute server snapshot cache; it does **not** schedule a new background producer.

## Evidenced checks
- Exact Git blob of latest `spot_v4_web/quick_radar_v2_shadow.py` observed: `72180e90b9c70ea06f0ff4c0d4ffe58667abffb2`.
- Exact test blob `tests/test_web_quick_radar_v2_shadow.py`: `8d4522af1c9e7194fd5f6b517e03d8c1ad69f9d9`.
- VPS SentinelX `control-plane` isolated memory/temp-directory unittest run on 19 Oct 2026: **15 run / 15 PASS / 0 error**. Tests cover closed-bar isolation, stale input, synchronized RS, beta-shock risk-off, shape, symbol normalization, duplicate/future candles, cache reuse and no trading authority. Tested **backend-only**. No production code or services were changed.
- Git clone managed action was blocked because SentinelX agent 0.11.18 does not meet the tool's 0.14.0 requirement; test execution used temporary source injected from exact GitHub blob, not a claimed full repository checkout.

## Release boundary / remaining gate
- R1 candidate only; **NOT_DEPLOYED**. Need scoped integration QA of GET API and DOM/JS, exact main/head SHA governance/documentation sync, trust/dependency check that no shared trading source is touched, rollback and Web runtime parity before any R1 deployment.
- All canonical READY/PAPER/BE/LIVE gates are untouched; no real Binance positions or orders observed.
- Historical six-coin replay is research evidence, not a forward-trading performance claim.
- No paid GitHub Actions.

Final status on authoring: **CODE_IN_GIT_BRANCH + BACKEND_QA_PASS + WEB_QA_PENDING / NOT_DEPLOYED**.
