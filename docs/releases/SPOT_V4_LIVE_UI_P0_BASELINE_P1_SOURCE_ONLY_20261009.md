# Spot V4 Live UI — P0 baseline and P1 source-only handoff (2026-10-09 WIB)

## Authority and boundaries
- Parent: BOTTRADE_SPOT_FINAL_LIVE_UI_TRADING_LANE_MASTER_PLAN_2026-10-09.md
- Runbook: BOTTRADE_SPOT_P0_P3_IMPLEMENTATION_RUNBOOK_TRADING_LANE_UI_2026-10-09.md
- Git main at inspection: `89c1f33ddfb54557c859159d33e94d76ef935e85`.
- Web runtime symlink observed: `presentation/releases/60bf3dc2e23f54352fd09861ca9d532a31e82ce1`, **not** Git main.
- Read-only loopback `GET /health`: 200; `GET /api/v3/live-root`: 200, observed 329,690–331,988 bytes and ~0.021s, sample only.
- `fresh-rotation-web.service` active; PAPER timer active; Unified BS timer named `spot-v4-unified-bs-v1.timer` (avoid similarly named nonexistent timer).
- Exact release file hashes/receipt readback and screenshots **PENDING**, no claimed runtime parity.
- UI and Web source **read-only**: no canonical READY/PAPER/BE/Telegram/LIVE changes, no new producer/timer/order call.

## P0 selector / API dependencies
| Preserved UI | HTML selector | Existing data scope |
|---|---|---|
| Market BTC/USDT.D/Market/BS/Open | `btcRefPrice`, `usdtRef`, `marketFreshnessCompact`, `bsFreshnessCompact`, `activeCount` | existing market reference and source freshness |
| Live Alerts | `customSignalRows`, `liveAlertBanner` | existing Live Alert presentation |
| Focused Positions | `focusedPositionRows`, `focusedPositionAddBtn` | existing Focused manual advisory read-model |
| Primary-4 and Watch/Reentry/Captured/Not Now | `primary4Grid`, `reconciliationGroupRows` | `candidate_reconciliation` (attention only) |
| Macro summary / event warning | `windowMacroState`, `windowMacroEventRisk`, `windowMacroFreshness` | existing read-only macro fields; P5 drawer out of scope |
| Trade Decision Board | `decisionBoardRows`, `decisionBoardStatus` | existing `ready_pending_positions`, candidates and attention |
| Market Movers | `gainerRows`, `loserRows`, `gainerCopyAll` | separate current movers with 1H/4H/24H controls |
| Rotation and Open PAPER | `rotationSourceStatus`, `rows`, `activeRows` | existing rotation pool and current economic PAPER context |

Seven original navigation routes are preserved: /, /sonar-v2, /observation, /performance, /sonar, /capital-rotation, /research.

## P1 change
- Changed existing header navigation into one semantic `details` Menu with links intact, outside click / Escape close and return focus.
- Repositioned **the same** Trade Decision Board after Primary-4 and before Market Movers. Rotation and Open PAPER remain below.
- Minimal responsive CSS and cache-version bump; all existing selector IDs preserved.
- No canonical Lane or READY policy modification. **Legacy FAST/MEDIUM/HOLD/ROTATION remain horizon filters pending P2**; do not advertise them as canonical Lane.
- Added deterministic source acceptance tests. Browser 1440/1200/768/390 and dynamic control smoke: **VISUAL_NOT_RUN** pending browser/staging. Natural READY: **NOT ASSERTED**.

## Phase gate / deployment
- P0 API/runtime inventory: PARTIAL; runtime marker confirms Web release SHA `60bf3dc2e23f54352fd09861ca9d532a31e82ce1`, but exact source blob parity and visual inventory are still pending.
- P1: SOURCE_ONLY until focused test suite, keyboard/browser screenshot and reviewed PR acceptance.
- P2/P3: NOT IMPLEMENTED in this PR. Do not map `HOLD` to SWING or promote READY from historical/research rows.
- Runtime deployed: NO. Rollback: drop/revert P1 branch; production Web remains on prechange release.
- Exact next bounded task: run focused regressions on isolated exact SHA test checkout; complete desktop/mobile browser acceptance; audit canonical Lane data before P2.

## Read-only validation receipt (2026-10-09 WIB)
- Web release `DEPLOY_SOURCE_GIT_SHA` readback: `60bf3dc2e23f54352fd09861ca9d532a31e82ce1`; active release unchanged.
- All seven **prechange production route endpoints** returned HTTP 200. This validates existing route availability, not staged Menu browser behavior.
- Live-root at audit: `ready_pending_positions=0`, `open_positions=0`, `candidate_reconciliation.rows=82`, `rotation_candidates=10`, `early_evidence_candidates=20`. Snapshot counts may change each refresh.
- Current reconciliation row sample includes `opportunity_id`, `generation_id`, blocker and `operational_explanation` but **no authoritative canonical `lane` field**; rotation row also lacks generation-level Lane. P2 MUST fail closed to UNCLASSIFIED unless exact current BS/READY authority can be proven.
- Isolated test checkout SHA `0c200926f639d90598d6c5c272695a3d077ecb9b`; Node `--check`: PASS. Stdlib execution of parameterless deterministic tests from P1, FUI2B, K1, K2, FPI6 and WIB Macro source suites: **45/45 PASS**. This is not a complete `pytest` run (system pytest is not installed).
- No Chromium, Google Chrome, Firefox, local Playwright or Puppeteer available on inspected VPS. Visual/browser interaction acceptance = `VISUAL_NOT_RUN`; no replacement screenshot claims.
- `GATE_P1=PENDING_ACCEPTANCE`; `DEPLOYED=NO`. `P2/P3=NOT_STARTED_CODE` pending P1 review and evidence. No synthetic READY generated.

## P1-S02/S03 V4 visual delta implementation — 2026-10-09 16:36–16:46 WIB

**New canonical planning basis:** Library `/screener/BOTTRADE_SPOT_FINAL_LIVE_UI_TRADING_LANE_MASTER_PLAN_2026-10-09.md` v1.1, `/screener/BOTTRADE_SPOT_P0_P3_IMPLEMENTATION_RUNBOOK_TRADING_LANE_UI_2026-10-09.md` V4 addendum, and `/screener/BOTTRADE_SPOT_P4_P6_FOCUS_WATCH_TO_CANONICAL_SIGNAL_HANDOFF_2026-10-09.md` for future phases. Older “Primary → Board → Movers” is **SUPERSEDED for visual order**. The P2/P3 canonical authority and tests remain in their existing separate Draft PRs.

### Current Git and read-only VPS before change
- Current `main=1b589bf4b06f613958e9875bc47627138b9cc4e6`, separate Custom Plan V2 production `presentation/current/DEPLOY_SOURCE_GIT_SHA=1b589bf4...`; fresh-rotation-web, Unified BS timer, PAPER timer **active**, `GET /api/v3/live-root` HTTP 200, payload 381151 bytes sampled at ~16:36 WIB. This did **not** mean P1–P3 were deployed.
- Runtime `market_movers` read-model `SPOT_V4_MARKET_MOVER_ROTATION_V2` had `windows.1h/.4h/.24h`, each **gainers=10 and losers=10**, `available_count=304`, `complete=true`, period fields `change_1h_pct / change_4h_pct / change_24h_pct`, snapshot capture timestamp present. **No new fetcher or Binance polling is required for V4**. The three horizons are separate source top-10 membership sets, not merely resorting a static 24H Top10. Asynchronous Web live stream may take more than first-page DOM ready to paint the list; keep truthful loading state.

### Source delta in original P1 Draft PR #1057, not a greenfield UI
1. `spot_v4_web/static/index.html`: **physically moved the one existing** `panel mover-panel` into the same `alert-focused-grid ops-trio` as existing Live Alert and Focused Positions, before Primary-4/Watch. Board follows Primary; Rotation and Open PAPER follow Board. No IDs duplicated or controls removed. Added `loserCopyAll` beside the existing Gainer Copy All; retained 1H/4H/24H selector, three visible timeframe % columns and the existing mover tables. CSS/JS query string cache bust `spot-live-ui-p1-v4-20261009`.
2. `app.css`: desktop **>=1160px** `minmax(0,1fr) / minmax(0,1fr) / minmax(0,1.3fr)`; <=1159px stacked operational panels, and movers side-by-side inside the panel on tablet where width permits; <=700px movers stacked. Only local mover table overflow, no document horizontal scroll; sticky table heading. Existing alert/focused actions and dialogs retain original IDs.
3. `app.js`: renders both 10-row lists from `moverWindowData(payload, selectedHorizon)`, original source; independent Copy All Gainers and Losers use the **visible ten symbols and order** for the selected horizon, one literal exchange symbol per line, no trade instructions. Clipboard rejection opens a manual-copy prompt and **does not show a false Copied toast**. Moved existing Menu, Quick Lens and window context event-listener registration out of the periodic `renderMarketMovers()` routine to avoid repeated binding on each refresh; no market stream scheduling cadence changed.
4. `tests/test_spot_v4_live_ui_p1_trading_lane_hierarchy_v1.py` now asserts V4 hierarchy and new Copy All. New `tests/test_spot_v4_live_ui_p1_v4_ops_trio_market_movers_v1.py` asserts single Movers descendant of ops-trio, unique preserved green-area IDs, three horizons, 10 limit, responsive CSS, independent copy including clipboard failure and handler one-time binding. Two existing P1-tagged asset cache-bust tests updated to explicit new P1 V4 static asset version.

### QA / evidence receipts
- **Tested exact P1 source SHA:** `fd0be7008b3e6a90425ca5068b47c889341bb671`: isolated VPS `pytest` **39/39 PASS** across P1/V4/FUI2B/FPI6/WIB Macro focused subsets, `node --check` PASS, Python test file compile PASS, `git diff --check` PASS.
- Actual Chromium headless, temporary read-only GET proxy on separate localhost port, source-only P1 Draft vs **current production read-only root API** at source SHA `fd0be700...`, widths **1440/1200/768/390**. Desktop 1440/1200: Alert, Focused and Movers all top y=164 on a 3-column CSS grid; Primary-4 y=558/603 follows the trio; Decision Board y=799/843 follows Primary, Rotation follows Board. 768/390 stacked operational sections, no horizontal page overflow. Only **one Movers DOM node**. Menu Enter/Escape works, no JS page errors. Selected 4H tab activates. For 1200/768/390 once async market load completed, current evidence shows 10+10 rows and **both independent copy lists contain exactly 10 symbols**; first 1440 DOM snapshot was taken too early (1s, `Memuat Market Movers…`), and therefore is **not yet counted as async-loaded-data acceptance** for 1440. Recheck with data-ready wait, do not interpret a loading placeholder as 0 source movers.
- Broad selected 102 historical FUI/UI tests checked `main=1b589bf4...` vs P1 SHA `fd0be700...`: both **78 PASSED / 24 FAILED**, **0 new failure names**; broad suite remains FAIL due to pre-existing legacy assumptions, not waived. No root access.
- Real **focused Add/Edit/Stop submission** and older V2 merged-main integration are NOT validated in this P1 UI-only session; no live submit to production.

### Status/dependency
- `P1_V4_SOURCE=IMPLEMENTED_TESTED`, `GIT_PR=1057_DRAFT`, `RUNTIME_DEPLOYED=NO`, `BE/PAPER/READY/TELEGRAM_MUTATIONS=NO`, `LIVE_ORDER_CHANGE=NO`. Visual/browser evidence supports layout; independent current quote/BS READY gates remain P3, not a V4 UI prerequisite to reposition Movers.
- **Important stacked-history gap:** P2 PR #1058 remains based on original P1 commit, P3 PR #1060 remains based on original P2; updating P1 branch DOES NOT automatically update either descendant branch. Integrate the exact P1 V4 diff into P2/P3 with reviewed ancestry merge/rebase and run their focused test suites before claiming the full stack reflects V4; never force-push/merge/deploy Draft PRs by inference.
- Rollback: revert P1 V4 source commits on P1 branch, or do not deploy; production remains on its independently deployed V2 release. No service restart or exchange activity occurred.
