# Live Monitor — Inline Macro BTC, Operator Modals and Default-Closed Workflow

**Date:** 2026-10-21  
**Classification:** R1 Web presentation only, no changes to BS/READY/PAPER/Telegram/BE/LIVE authority.  
**User target:** `https://bot.frixcore.com/`, matching screenshot boxes.

## Required visual/behavior contract

1. **Top-left previous Alert + Focused panels:** replaced by one **Ringkasan Macro BTC** panel beside the unchanged Market Movers panel. The macro summary renders the existing M1 forecast, M2 verified actual, M7 context, weekly BASE/BULL/BEAR scenarios, daily 07.00 WIB scenario and ETF BTC flow from the **existing** `GET /api/v3/macro-roadmap` source. Missing data remain unavailable; no amounts or forecasts are hardcoded. The top-right button is **Detail Macro BTC ↗** linking to `/macro`, **not** a `Tutup ✕` button.
2. **Live Alert / Signal Notifications** and **Manual Focused Positions** are two independent native HTML `<dialog>` modals, opened via explicit toolbar buttons. Both retain original table/action IDs and underlying `app.js` rendering/click handlers, including alert detail, focused detail, Add Position, pagination, and live notification update logic. ESC/close controls use native dialog semantics. Live Alerts and Focused Positions are no longer permanently visible in the top grid.
3. All content from **Watch / Reentry / Captured / Not Now**, **Trade Decision Board**, **Rotation Candidates** and **Open PAPER Positions** is enclosed in one `<details id="secondaryWorkflowDetails">` with **no `open` attribute**. Initial state is **closed**; click summary to reveal. **Pure Priority Candidates / Primary-4 and Market Movers stay visible**.
4. The existing login middleware, unified navigation, HTTP X-Robots-Tag/no-index, public GET APIs and trading engine are unchanged.

## Implementation files

- `spot_v4_web/static/index.html`: move Macro summary content without changing its data nodes, relocate the two operator panels into dialogs, wrap four lower sections in native closed details. The main-header Macro BTC link also points directly to `/macro`.
- `spot_v4_web/static/macro-summary-modal.js`: existing read-only macro summary renderer now fetches immediately on page load and refreshes once a minute while tab visible; `refresh` button still works; no modal opener required.
- New `spot_v4_web/static/live-monitor-layout.css` and `live-monitor-layout.js` contain presentation-only styling and modal opener/close bindings.
- New `tests/test_spot_v4_web_live_monitor_layout_v1.py`: stdlib HTMLParser contract/DOM nesting checks for IDs, modals, macro route button, details closed and retained bindings.

## Release safety

At initial inspection the active production Web release was `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-private-global-nav-20261021-7deea8-b5e4`. Its `app.js` has **newer live-alert and two-stage entry-recheck presentation code** than the current Git main snapshot. **Do not copy Git `app.js` into production.** The new release must be an exact, root-owned clone of the currently deployed release with only the above static assets overlaid. Preserve `app.py`, `app.js`, all middleware, source adapters, runtime secrets and read-only bindings; keep rollback pointer to previously active release. Keep the existing trusted Web venv and systemd drop-ins unchanged.

### Targeted acceptance

- Verify unique IDs and HTML nesting; exact four sections in collapsed details, absent `open`.
- `node --check` on both modified/new JS.
- Real HTTP in isolated trusted Uvicorn, `GET /`, Macro API 200 with presentation-only authority, and checks for external `/macro`, private page 303, private API 401, robots 200. No test sends a POST or changes PAPER/Telegram.
- Browser layout smoke at desktop/mobile if an existing browser is accessible; otherwise label **BROWSER_VISUAL_UNVERIFIED**, do not claim a full visual QA.
- After release cutover verify current symlink points to exact reviewed root-owned release, `fresh-rotation-web.service` is active, same critical API and private security gates; rollback via atomic symlink switch + Web-only restart if any acceptance fails.

**No data-source, alert selection criteria, canonical lane, order, execution, or backtest policy changes are permitted by this UI update.**
