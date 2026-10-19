# P8 Live Monitor — Quick Radar V2 Shadow, 19 Oktober 2026

**Change ID:** SPOT_P8_LIVE_QUICK_RADAR_V2_SHADOW_20261019
**Release class:** R0 ISOLATED CODE + candidate R1 WEB OBSERVATION ONLY
**Git repository:** Shingiwoo/bottrade-spot
**Branch:** feat/p8-live-quick-radar-v2-shadow-20261019
**Status:** ISOLATED_QA_PASS / GITHUB_REVIEW_PENDING / **NOT DEPLOYED**
**Owner:** Existing P8 Web Presentation, under frozen architecture. No independent discovery/READY owner.

## Goal lock
Observed failure (19 Oct): quick ranking preferred AMP/ENA/ERA while ALT/OSMO/SENT had stronger later early-mover opportunities. A 5M buyer downturn should not evict a compression candidate from the watchlist. Deliver a bounded **informational** dual-lane radar on existing Web Live Monitor (/), permitting operator-selected 1–8 coins and market regime context. Avoid trading mutation, alerts, new scheduler, Telegram, account keys, independent signal producer, and live order routing.

## Files / transitive source
- **New** spot_v4_web/quick_radar_v2_shadow.py — public 5M/15M/1H/4H Spot OHLCV fetched exclusively through existing spot_v4_web.chart_data.SPOT_KLINE_CACHE, aligned BTC RS, quote-weighted taker buyer, 20-candle RVOL, stage, bounded rankings, PARTIAL market regime, 55s process cache.
- **Modified** spot_v4_web/app.py — one GET /api/v2/quick-radar endpoint and one imported P8-only module, with fail-closed invalid/unavailable responses.
- **Modified** spot_v4_web/static/index.html — panel after Market Movers, before Four Priority Candidates; fixed IDs; operator coin input.
- **New** spot_v4_web/static/quick-radar-v2.js / .css — isolated responsive UI with 60s visible-page GET; never submits orders and never alters existing decision boards.
- **New** tests/test_web_quick_radar_v2_shadow.py — reproducible synthetic negative checks, including HTF recent pump, stale/future bars, RS clock alignment, BTC shock, input validation.

The backend imports only existing P8 chart_data and Python stdlib. This is **not** a shared BS/Stage/READY/PAPER root-run implementation; it is separate from the offline Quick Analysis V2 CLI/Streamlit package saved in Library.

## Decision boundaries
- decision_authority=NONE, execution_effect=NONE, canonical_ready=false, can_buy=false, trade_execution_enabled=false, presentation_only=true
- BTC market regime is PARTIAL if ETH/BTC, BTC.D, USDT.D or breadth is unavailable; no invented proxy or permission inferred.
- PRE_GAINER / EARLY_IGNITION 5M requires cross-check for preceding 1H/4H expansion. Existing major expansion downgrades pre-gainer stage.
- RECHECK_RISK_PENDING means **check spread, room, risk, and canonical source**: it is *not* BUY or automatic permission.
- WAIT/NO DATA candidates remain visible, not deleted from consideration.
- No durable background monitoring while browser closed; browser visibly refreshes at most every 60 seconds plus manual request, via GET.
- Universe is bounded **operator-selected symbols**, not a complete Binance market-wide screener.
- Quote buyer%, RS and RVOL are observable indicators, not a proven profitable setup.

## Source/replay and exact-time constraints
19 Oct 05:40–08:00 WIB, connector historical Spot 5M/15M, BTC time-aligned:
ALT WATCH ~05:40; recheck 06:45. OSMO WATCH 05:45; recheck 07:10. SENT WATCH 05:40; recheck 06:25. Rechecks are after candle close and cannot claim fills at prior lows. Thresholds were constructed after observing the same date; **in-sample/overfit risk**. Offline V2 replay report and full policy addendum saved in Library, not automatically promoted to live READY.

## Isolated VPS QA (control-plane / SentinelX)
- 15 Python unittest cases PASS, using exact branch-file bytes in a temporary non-production source tree.
- Python compilation on Web app/module/test PASS (no app process launched).
- Main Live Monitor panel IDs and references validated with html.parser PASS.
- FastAPI GET route present in AST at /api/v2/quick-radar PASS.
- JS syntax checked via node --check PASS.
- Public unauthenticated GET Binance Spot klines from VPS PASS (2 rows). Does not prove full 28-request concurrent runtime, UI rendering in a real browser, authenticated Web source, load capacity, or exact deployed SHA.
- No paid GitHub Actions used; no live orders or services stopped, modified, or started.
- Replay of alt six coins is informative and not a validated forward profitability test.

## Remaining release steps (R1 only)
1. Align feature branch with the latest main; rerun exact-SHA tests and governance/documentation-sync checks. No forced pushes.
2. Confirm active Web service/current root SHA and transitive import isolation (no shared BS trading root/writer). No secret reads.
3. Create reversible R1 scoped backup/rollback of the actual affected Web release and verify isolated restoration.
4. Verify running app GET 200 /api/v2/quick-radar, 400 invalid symbol, 503 unavailable source, view panel DOM/API, stale source fail closed, and reasonable query latency.
5. Record exact deployed SHA, runtime parity, HTTP acceptance and rollback receipt. Until then STATUS=NOT_DEPLOYED. Production source and order systems remain untouched.

Rollback: revert this P8-only feature commit series (or restore exact prechange Web release). Never reset or mutate trading histories.

## Acceptance boundary
DONE_R0_ISOLATED_QA_PASS; R1 WEB DEPLOYMENT: **PENDING**. Do not report "live monitor already running new radar" before runtime parity and acceptance.

## 2026-10-19 — Production R1 Web deployment receipt (supersedes pre-deploy status)

**Current verified state: DEPLOYED R1 WEB_OBSERVATION_ONLY.** Statements above describing NOT_DEPLOYED or staging were accurate prior to the 19 October deployment and are now historical.

- GitHub PR #1283 merged: `a13087b1dd2da9770b1c896122de78701779fa72`.
- Production symlink `presentation/current` and running `fresh-rotation-web.service` process CWD both resolve to `presentation/releases/a13087b1dd2da9770b1c896122de78701779fa72`.
- Rollback release preserved: `86814524231234a6c2364b81b9036e696f384198`.
- VPS source closure: **66/66 Web files match exact Git source**. Only `app.py`, `static/index.html` updated, plus `quick_radar_v2_shadow.py` and isolated JS/CSS newly added.
- Trusted, root-owned Web Python preserved. No shared trading root/BS, Sonar, PAPER/READY, Telegram or order deployment.
- Scoped QA on final merge source: **15/15 PASS**, Python/JS checks PASS, canonical governance PASS, documentation sync PASS.
- Stage import + real Binance six-coin query PASS (about 1.6 s in one sample).
- After controlled restart, production health reported **FRESH**, main panel and assets HTTP 200, candidate page HTTP 200, six-coin radar GET HTTP 200 with `decision_authority=NONE`, `execution_effect=NONE`, `can_buy=false`; duplicate-symbol request rejected HTTP 400.
- Independent post-deploy readback: live service process CWD == deployed SHA; active `/health` FRESH; all six candidates returned; original release still present. Atomic symlink rollback validated **in isolation**; no production rollback was required/executed.
- Sanitized root receipt: `/mnt/spot/research/ops_audit_receipts/root/p8_quick_radar_v2_r1_20261019T061206Z.txt`.
- Real-browser visual inspection remains **UNVERIFIED**; not a release blocker under approved R1 owner policy after DOM/API tests. The radar is operator-selected six-symbol advisory with market regime PARTIAL where independent market breadth/dominance is unavailable, not proven forward trading performance.

**Deployment completed at approximately 06:12 UTC / 13:12 WIB on 19 October 2026.** Further code/documentation merges to `main` do not automatically change the pinned production Web release.
