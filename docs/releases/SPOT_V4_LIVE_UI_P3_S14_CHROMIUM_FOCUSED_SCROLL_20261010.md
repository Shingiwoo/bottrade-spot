# BOTTRADE-SPOT — P3-S14 Chromium V4 UI Acceptance and Focused Positions Repair

Date: 2026-10-10 WIB, session window approx. 05:27–05:38 WIB. Maximum bounded repair session: 20 minutes.
Status: **SOURCE + CHROMIUM STAGING QA PASS / NO MERGE / NO PRODUCTION DEPLOY / P8 RELEASE PENDING**.

## Git/provenance

- Repo `Shingiwoo/bottrade-spot`, starting Draft P3 PR #1060 commit `2db7ab2900f1bc543e9798b7018b2682d0799c6d` (P3 parent #1058/P2, #1057/P1).
- Git `main` confirmed `1b589bf4b06f613958e9875bc47627138b9cc4e6`; PR #1057/#1058/#1060 remain Draft, #1059 Custom Plan V2 already merged. No ancestry merging was attempted.
- Isolated source checkout: `/mnt/spot/ext/worktrees/spot-live-ui-p3-s14-browser-20261010` (fresh branch clone, not production).
- Browser acceptance used GET-only localhost staging proxy on port 8893 for exact proposed static UI and real production GET-only read evidence from loopback 8877. Writes were blocked in both browser request routing and HTTP proxy. The staging proxy and browser closed after QA.
- Source-only QA is not proof that P3 canonical Lane projection or executable quote are deployed in the current production API.

## Real V4 visual defect fixed

Screenshots at widths 1440 and 390 on the S14 initial baseline showed `Focused Positions` row Updated/Action cells cramped/overlapping in the new narrow desktop three-panel V4 layout. Previously the table wrapper had `overflow-x: hidden`, the fixed-layout table was forced to 100% of a narrow panel, and Action buttons could exceed their allocated cell width.

**Scoped patch (presentation only):**

1. `.ops-trio .focused-position-table-wrap` permits **local horizontal scrolling** (not document-level scroll), with overscroll containment.
2. `.ops-trio .focused-position-table` has 620px minimum width, with adjusted relative column widths (Coin 22%, P/L 12%, Type 16%, Action 15%; existing Monitoring/Updated retain 18%/17%). This avoids text/action collisions while preserving all six columns and their actual content.
3. Table wrapper now has `role="region"`, `tabindex="0"`, and an Indonesian accessible horizontal-scroll label. Existing Focused Add/Edit/Stop/Detail handlers and operator state are unchanged.
4. Both root `/static/app.js` and `/static/app.css` cache tokens bumped together to `spot-live-ui-p3-s14-20261010`. Candidate Workspace global CSS cache token updated to match. Historical token assertions advanced to the corresponding exact new release token; none removed or skipped.
5. Added deterministic source regression asserting the focused local-scroll region and safe table minimum width; existing single Movers and V4 hierarchy tests retained.

## Browser receipt — Chrome/Chromium 153 headless

- **140/140 browser assertions PASS**, four viewports: **1440, 1200, 768, 390**.
- Exactly one V4 operational row containing Live Alerts, Focused Positions, and Market Movers; aligned horizontally on wide desktop and stacked on tablet/mobile; Market Movers singleton.
- Primary-4 precedes Trade Decision Board; Rotation follows; no document horizontal overflow and no duplicate DOM IDs.
- Seven Menu links retained; keyboard Escape closes and returns focus to Menu trigger.
- Canonical Lane ALL/FAST/MEDIUM/SWING tabs and Action ALL/ENTRY/NEAR/WAIT/SKIP switch correctly.
- Market Movers 1H/4H/24H switching; 10 gainers + 10 losers in real snapshot; both Copy All payloads exactly match visible order; denied clipboard gives manual-copy fallback, not false success. Market Movers remains observational.
- Focused Add, Edit, Stop dialogs open and cancel on every viewport against two naturally present manual focused rows. No submitted writes. Narrow tables get internal scrolling; on 768px the table fits, so unnecessary scrolling is not required.
- Market Mover click enters existing Candidate Workspace as symbol-only observational navigation, without a fabricated READY plan identity; Workspace search is present.
- **0 browser page JavaScript errors; 0 non-GET requests recorded.** These are visual/interaction acceptance, not trading execution acceptance.

Screenshots and local QA receipt (staging VPS, no source mutation): `/mnt/spot/ext/tmp/spot-live-ui-p3-s14-qa-20261010/s14-{1440,1200,768,390}.png` and `browser-qa.json`.
Screenshot SHA256: 1440 `e9d9a0c34c3f6e6ff982db462881b2ee16990c7057d37184fa398c22f4a1bb4d`; 1200 `d337326bf9b76ee760fab59c4f6ac4e835e73cf252cfe57ab435dfaf08b9be1c`; 768 `43d5d82f261f8fe5e630418e30d0b32f3d9e3f223985e0403aea61c3b3c9cf98`; 390 `6a0b6bc74432bf4e5321437d7932f9a074f07ee08a9328abc7adefd348819804`.

## Source QA receipt

- Scoped historical suites: `tests/test_spot_v4_final_live_ui_fui*.py`, `tests/test_spot_v4_live_ui_*.py`, and `tests/test_spot_v4_custom_plan_lane_stage_v2.py`.
- Final **224/224 pytest PASS, 0 skipped**, including the new Focused scroll guard.
- Frontend Node syntax for `app.js` and `candidate-workspace.js`: PASS.
- Web app/reconciliation Python compile: PASS; `git diff --check`: PASS.
- Test-only FastAPI/requests installed to an isolated temp QA directory (not production Python env).
- Real production loopback GET read: `ready_pending_positions=0`, `open_positions=0` for this sampling moment; market mover data is observational, not executable best ask/depth.

## Outstanding release gates (mandatory)

1. P3 natural current READY with exact current generation/plan hash, independent executable ask/quantity/depth and timestamp, and valid entry geometry is **NOT VERIFIED**. `ENTRY NOW` must remain fail-closed; do not use synthetic READY to claim natural acceptance.
2. Full-repository regression (beyond the scoped 224) and user/operator signoff, plus staged mutation-workflow behavior against isolated non-production state, remain open.
3. Review stacked P1 #1057 → P2 #1058 → P3 #1060 ancestry against current main, including previously merged #1059. Do not merge/deploy out of order or use force push.
4. No release exact-SHA Web-only deployment, production asset-hash parity, rollback or deployment receipt yet. Maintain no live orders/READY producer/BS/BE/PAPER/scheduler mutations.

**Final verdict: PASS_P3_S14_SOURCE_AND_BROWSER_STAGING; P8_RELEASE_PENDING.**
