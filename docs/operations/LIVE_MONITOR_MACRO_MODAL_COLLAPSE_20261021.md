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

## 2026-10-21 — Production release and public HTTPS acceptance

**Change PR:** #1396, merged SHA `69754507d2b6fe92e37595f3edaa0a67a46f3f4c` (source branch head `e51d7c21aac01c6863edcd4344614840c7fb5d73`).

**QA and safety receipts:**
- 5/5 stdlib HTMLParser tests PASS: unique element IDs, correct HTML nesting, modal ownership of alert/focused tables, Macro inline, `/macro` detail links, secondary details closed by default.
- `node --check`: `live-monitor-layout.js` and `macro-summary-modal.js` both PASS.
- Isolated, root-owned source overlay at `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-macro-inline-ops-modals-20261021-e51d7c2`; exact source blobs verified before writing. Only four static files were overlaid: `index.html`, `macro-summary-modal.js`, and newly added `live-monitor-layout.css/js`.
- The **newer active production `app.js`**, current `app.py`, and `web_access.py` remain byte-for-byte identical to the previous active release. The new HTML retains the actual production `app.js` cache-buster. All root-owned release trust-mode checks PASS.
- Isolated Web Uvicorn staging HTTP PASS: root UI 200, new CSS/JS 200, `/macro` 200, macro API 200 with model `SPOT_V4_MACRO_ROADMAP_PRESENTATION_V1`, `presentation_only=true`, `decision_authority=NONE`; private pages 303 and API 401; robots 200. The Macro snapshot observed was `PARTIAL`, never hardcoded or upgraded to a trading signal.
- Controlled Web-only atomic symlink cutover and `fresh-rotation-web.service` restart **PASS**. Active release now `web-macro-inline-ops-modals-20261021-e51d7c2`, previous release retained `web-private-global-nav-20261021-7deea8-b5e4` as rollback. Root receipt: `/mnt/spot/research/ops_audit_receipts/root/web_macro_modals_20261021_deploy.json`.
- Public `https://bot.frixcore.com/` HTTP 200 shows the inline Macro section with button `/macro`, both operator dialogs and default-closed workflow, one centralized nav; `/macro`, new static CSS/JS and health 200. Private `/observation` 303, anonymous performance API 401; noindex retained. Cloudflare Tunnel active/enabled.
- No trading, PAPER, Telegram, entry authority, BS scanner, strategy, data contracts, new service or scheduler altered. No secrets inspected.
- **BROWSER_VISUAL_UNVERIFIED:** neither Chromium/Firefox/Playwright is available in the VPS environment; real browser responsive layout/interactions are not claimed tested. Native HTML dialog/details controls and source/HTTP checks passed. Operator may inspect visual on desktop/mobile; if a layout defect appears, rollback remains available.

**Final server-side release status:** `WEB_DEPLOYED_PASS`, `PUBLIC_HTTPS_PASS`, `PRIVATE_SECURITY_PASS`, `STATIC_CONTRACT_PASS`, `BROWSER_VISUAL_UNVERIFIED`.

## 2026-10-21 — Compact Macro height matched to Market Movers (follow-up)

**User presentation correction:** the inline **Ringkasan Macro BTC** must have smaller, denser text and the **same outer height as the adjacent Market Movers on desktop**, instead of making the first row very tall.

- Presentation-only CSS selectors scoped under `.macro-inline-panel` reduce title, status, body, scenario and ETF typography and padding while retaining all M1/M2/M7 data from the same read-only macro API.
- The entire Macro body has independent vertical scrolling (`overflow-y: auto`) inside the panel: no data discarded or hardcoded, and the button **Detail Macro BTC ↗** remains visible in the fixed header and continues to link to `/macro`.
- A read-only browser `ResizeObserver` observes the Market Movers panel. On desktop widths >=1160px, `--bs-mover-panel-height` sets Macro outer height to the current Market Movers measured height, including updates when the market tables populate. Macro cannot expand the row beyond Market Movers. At tablet/mobile widths, the Macro panel uses a bounded height `min(450px, 68vh)` with internal scroll for usability rather than stretching to match a vertically stacked Movers list.
- Cache-bust the two edited UI assets to `v=20261021-v2`. Preserve the real production `app.js` query/version; this Git HTML may lag behind a newer active production release.
- New focused static test verifies scoped density/scroll and the responsive, non-mutating observer rule; the previous modal/details/privacy tests continue unchanged.
- No JS data-writer, signal gate, trading-engine API, password middleware or PAPER/Telegram/BE/LIVE source modifications.

## 2026-10-21 — Production rollout receipt: compact Macro/Mover equal height

**Source PR #1399 merged** at commit `4bbe122a781849fe14e6d248d41cda8e36faaba0`.

- Staged exact root-owned clone of current production: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-macro-equal-height-20261021-1a351fd`. Only `index.html`, `live-monitor-layout.css` and `live-monitor-layout.js` overlaid from Git blob-verified source. Preserved root-owned `app.py`, actual production `app.js`, `web_access.py`, macro data renderer and all services except Web restart unchanged.
- **Tests PASS:** six HTMLParser contract tests; Node JS syntax check; headless Node VM tests for calculated heights 412→519 px and mobile unset; isolated Uvicorn HTTP checks for `/`, updated assets, Macro API, protected routes, robots and noindex. No browser screenshot available, so actual rendered pixel alignment remains `BROWSER_VISUAL_UNVERIFIED`.
- Atomic Web-only symlink cutover **PASS**, with service `fresh-rotation-web.service` restarted and health verified. Current release is `web-macro-equal-height-20261021-1a351fd`; rollback retains `web-macro-inline-ops-modals-20261021-e51d7c2`. Receipt: `/mnt/spot/research/ops_audit_receipts/root/web_macro_compact_equal_height_20261021.json`.
- **Live public HTTPS PASS:** `https://bot.frixcore.com/` 200 includes new `live-monitor-layout.css?v=20261021-v2`, `live-monitor-layout.js?v=20261021-v2`, Macro detail link and both operator modal openers; CSS and JS are 200 and contain height-match rule and `ResizeObserver`. `/macro` 200, `/health` 200, private `/observation` 303 to login and anonymous performance API 401. `X-Robots-Tag` noindex preserved.
- **No trading pipeline, PAPER, BE, LIVE, Telegram, execution, private login or other DNS changes.** Actual browser visual/responsive testing remains a user-visible QA item, not silently counted as passed.

**Latest: PRODUCTION_WEB_PATCH_PASS; HTTPS_ACCEPTANCE_PASS; PRIVATE_GATE_PASS; VISUAL_BROWSER_NOT_VERIFIED.**


## 2026-10-26 — Sesi 1: Primary-4 empty-slot presentation repair

**FINAL_STATUS: PASS_WEB_P1_DEPLOYED_VERIFIED** (R1 Web-only). PR [#1653](https://github.com/Shingiwoo/bottrade-spot/pull/1653) merged source SHA `67105b9a6f40c241fa0d7c6271dc5fca1815f19b`.

### Root cause

Existing `spot_v4_web/static/app.js:renderPrimary4()` rendered all 4 M37 `selection.slots` regardless of candidate presence. Production GET `/api/v3/live-root` before repair reported `selected_count=0`, `empty_slot_count=4`, `omitted_without_reason_count=0`; the UI consequently showed four `EMPTY` cards.

### Scoped patch

- Only populated `primaryRowForSlot(payload, slot)` values render as `article.primary-candidate-card`. Original M37 slot numbers and order are preserved, including sparse positions (e.g. slots 2 and 4).
- Zero populated slots yield exactly one `div.primary-empty` with Indonesian text `Belum ada kandidat prioritas yang memenuhi syarat saat ini.`
- No WATCH backfill, ranking, tradeability, M19/M37, authority, READY, PAPER, Telegram, BE or LIVE changes.
- `spot_v4_web/static/index.html` only increments `/static/app.js?v=p1-primary4-no-empty-20261026-r1` to avoid stale client caching. `app.css`, density and desktop font sizes unchanged.
- Regression Node DOM fixture added to **existing** `tests/test_spot_v4_window_aware_live_funnel_k3_v1.py`: zero, one, two, three, four, and sparse [2,4] slots.

### Acceptance and caveats

- Git-reviewed app JS blob `da898c492c8209d27e628dd32015732ac7ab5419` and index HTML blob `908e9b8142ffc0230fcc6b7f0b8944ad783e3e79` matched locally verified exact source bytes; no extra release-file differences.
- `node --check`: PASS. Isolated renderer DOM behavior `PASS_0_4_SPARSE`: PASS. The newly added Node-based K3 regression: PASS.
- Several **pre-existing K3 static assertions** fail against current Web source because their legacy expectations reference older K3 layout/contract. They were not edited or counted as acceptance for this narrowly scoped repair.
- Production release: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-p1-primary4-67105b9a-20261026`.
- Rollback retained: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-btc-route-projection-884a5802-20261025`.
- Root-only atomic symlink cutover and restart of `fresh-rotation-web.service` only. Production `/health=FRESH`, `GET /` contains updated JS pin, served `/static/app.js` hash matches active release, `/api/v3/live-root` returned `selected_count=1` with omission guard 0 at verification. Counts are live, not frozen.
- Independently read-back deployment receipt: `/home/coin_screener_v4_0_0_rc1_1/presentation/deployments/web-p1-primary4-67105b9a-20261026-receipt.json`, status `PASS_WEB_P1_DEPLOYED_VERIFIED`.
- CSS and unrelated Web assets byte-identical to rollback. Browser visual acceptance is **not claimed**; DOM regression and production GET/asset proof cover this Sesi 1 behavior.
- Trading mutation flags: BS/READY/PAPER/Telegram/BE/LIVE **NO**. No Binance data endpoint or order request added.


## 2026-10-26 — Sesi 2: Four Priority mobile swipe scroll-snap R1 Web

**FINAL_STATUS: PASS_WEB_P2_DEPLOYED_VERIFIED** (scope: existing R1 presentation only). Implementation PR [#1655](https://github.com/Shingiwoo/bottrade-spot/pull/1655), merged source SHA `97d03b9ff1d0031057581bd577a794e0defcc3ae`.

### Root cause and scope

Existing `spot_v4_web/static/app.css` grouped `.primary4-grid` with other panels under `@media (max-width: 680px)`, enforcing `grid-template-columns: 1fr` and stacking candidate cards vertically on mobile. This session does not change Primary-4 selection, M37 source/slot/identity, buttons or backend.

### Repair

- At width **<=680 CSS px only**, Primary-4 now uses the existing grid in horizontal auto-flow with fixed track width `calc(100% - 34px)`, `overflow-x:auto`, `scroll-snap-type:x mandatory`, and per-card `scroll-snap-align:start` / `scroll-snap-stop:always`; next-card peek indicates swipe availability.
- `:has(> :only-child)` makes zero/one existing card full width without horizontal scroll or snap. The Sesi 1 single empty-message behavior remains intact.
- The existing desktop four-column and tablet two-column grid layout is unchanged. Font changes and minimum button height 36px are restricted to mobile `.primary4-grid`; **desktop 7–9px density is preserved**.
- Existing `div#primary4Grid` has `role=region`, an accessible name and `tabindex=0` for keyboard access. Same card actions and existing JS listeners; **`app.js` is byte-identical to Sesi 1**. No library or JavaScript carousel added.
- Bumped only the `app.css` cache pin in `index.html` to `p2-primary4-mobile-swipe-20261026-r1`.
- Reused `tests/test_spot_v4_window_aware_live_funnel_k3_v1.py` for a targeted responsive CSS/semantic regression.

### Tests, release and verified receipt

- Early offline browser prototype identified that `minmax(0, calc(100% - 34px))` permitted tracks to shrink and fail to overflow. **Fixed** to `grid-auto-columns: calc(100% - 34px)` before final source QA/merge.
- Offline headless Chromium + Playwright **isolated CSS-layout fixture** PASS 40/40 across viewport widths `360,390,430,680,681,768,1180,1181,1440,1920` and row counts `0,1,2,4`: 2+ cards swipe on mobile only, 0/1 full-width and no swipe, no horizontal page overflow, tablet/desktop grid preserved.
- Three **targeted repository test functions PASS** on exact Git branch via VPS isolated test copy (mobile scroll-snap contract, existing Sesi1 0–4 render and existing CSS shell). This is not a claim that all legacy K3 static assertions pass.
- Reviewed exact blobs: `app.css=d7c11d42e75ed1033e594c39d1fac82b689c4f54`; `index.html=d84e36e8afd60f33ee2f98b8da97140d6b9095ea`. `app.js=da898c492c8209d27e628dd32015732ac7ab5419` unchanged.
- Trusted root-owned new release: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-p2-primary4-swipe-97d03b9f-20261026`; previous release retained as rollback `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-p1-primary4-67105b9a-20261026`.
- Atomic `presentation/current` symlink cutover; restarted **only** `fresh-rotation-web.service`. Production GET `/health` returned `FRESH`, GET `/` served updated CSS pin/accessibility attributes, served `/static/app.css` hash matched exact release. GET `/api/v3/live-root`: `selected_count=1`, `omitted_without_reason_count=0` at verification (live values may change).
- Independently read receipt `/home/coin_screener_v4_0_0_rc1_1/presentation/deployments/web-p2-primary4-swipe-97d03b9f-20261026-receipt.json` confirmed `PASS_WEB_P2_DEPLOYED_VERIFIED` and safe rollback path. Existing `app.js` and unrelated Web assets byte-identical to prior release.
- **Live browser screenshot/swipe of the deployed site is not claimed**: connected VPS has no Chromium/Playwright, and the offline browser test used an isolated layout fixture. Source, real HTTP CSS, and runtime parity checks are verified independently.

### Safety and upstream authority

Presentation-only `R1`. No API endpoint, Binance network request, new module/dependency/service/scheduler, Canonical BS READY, M19, M37, PAPER, Telegram, BE, LIVE or trade-order changes. Official Binance Developer documentation reviewed; the Spot API boundary is unchanged by this static CSS/HTML patch.


## 2026-10-26 — Sesi 3: Nested reconciliation groups inside Analisis Lanjutan

**FINAL_STATUS: PASS_WEB_P3_DEPLOYED_VERIFIED**, classification R1 existing Web presentation only. Implementation PR [#1657](https://github.com/Shingiwoo/bottrade-spot/pull/1657), merged SHA `5fd44136e58cbe76d4ff5c64161fb50093d70b58`.

### Defect and minimal repair

- `renderReconciliationGroups` previously inserted up to 16 secondary reconciliation card buttons directly into a 4-column desktop / single-column mobile grid. Expanding `#secondaryWorkflowDetails` produced a long mobile column with no internal grouping.
- The same existing sorted/filterable maximum 16 rows remain authoritative in presentation. No reassignment of WATCH/REENTRY/CAPTURED/NOT NOW dispositions and no modification of current source eligibility, M19/M37, or Quick Lens filters.
- The existing `#reconciliationGroupRows` now contains up to 4 native `<details class="reconciliation-row-group">` groups, each with up to 4 existing cards in original display order. Group labels show the actual positional range (e.g., 1–4, 5–8). Groups default closed.
- Group `open` state is reconstructed from existing DOM on each read-only 30s data refresh to avoid unexpected closure while an operator is reading. No new state server, storage, timer, script module or API fetch.
- The existing `button.reconciliation-mini-row` card and its exact `openCandidateWorkspace(row, "RECONCILIATION_" + reconciliationGroup(row).replace(" ", "_"))` handler, WHY/BLOCKER/NEXT, title, and 0-row empty-state text remain unchanged.
- Nested group grid remains 4 columns desktop / 2 columns tablet / 1 column mobile. Four Priority slider Sesi 2 and desktop compact fonts are untouched. `#secondaryWorkflowDetails`, Trade Decision Board, Rotation Candidates, and PAPER remain unchanged.
- Bumped `app.js` and `app.css` cache pins in existing `index.html` to `p3-reconciliation-nested-20261026-r1`.

### Exact source QA and Web production receipt

- Production baseline before patch: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-p2-primary4-swipe-97d03b9f-20261026`.
- Reviewed Git blobs: `app.js=609817c6c6ed697f5101d4fc4d7737232f243afc`; `app.css=4d0a9d7fa6c977617d647d28077c5e8a9bff7840`; `index.html=5a7896ecec31f74d09ed8ae01d64b66f571eda61`. Exactly these three Web runtime files differ from rollback.
- `node --check` PASS; 4 focused repository test functions PASS on exact Git source isolated on VPS: new DOM fixture for counts 0/1/4/5/8/12/16/18, maximum 4 groups × 4 rows, native closed defaults, retained expanded state on rerender, exact candidate-button click behavior; existing Sesi 1 empty-state and Sesi 2 mobile-slider regression PASS. The existing CSS version assertion for Sesi 2 was updated to follow the intentionally changed P3 cache pin.
- First pre-deployment `/health` was `UPDATING`; *no cutover occurred*. Follow-up 6/6 live reads were `FRESH`. Controlled retry then proved two consecutive `FRESH` baseline responses before cutover.
- Root-owned immutable Web release staged and activated via atomic symlink and restart of **only** `fresh-rotation-web.service`:
  `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-p3-reconciliation-5fd44136-20261026`.
- Rollback release preserved unchanged:
  `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-p2-primary4-swipe-97d03b9f-20261026`.
- Production `/health` FRESH; `GET /` serves P3 app JS/CSS pins; served actual P3 `app.js` and `app.css` bytes match active reviewed Git release. `/api/v3/live-root` had 1 selected Primary-4 candidate, 91 reconciliation rows and M37 omission guard 0 at verification. These are time-varying observations, not hardcoded UI data.
- Verified root production receipt read back through SentinelX:
  `/home/coin_screener_v4_0_0_rc1_1/presentation/deployments/web-p3-reconciliation-5fd44136-20261026-receipt.json`.
- **Live-browser screenshot/physical mobile swipe has not been tested for Sesi 3**, because the connected VPS lacks Chromium. Source-side DOM behavior tests and real production HTTP asset parity were separately confirmed. Do not claim full browser visual acceptance.
- No paid GitHub Actions or other hosted CI; no Binance API/credential/trading request changes. The official Binance Spot API documentation remains the reference for existing external endpoints and is out of scope for this presentation-only patch.
- Trading impact BS, canonical READY, PAPER, Telegram, BE, LIVE: **NO MUTATION**.


## 2026-10-26 — Sesi 4: Trade Decision Board mobile usability

**FINAL_STATUS: PASS_WEB_P4_DEPLOYED_VERIFIED**, classification R1 existing Web-only presentation. Implementation PR [#1661](https://github.com/Shingiwoo/bottrade-spot/pull/1661), source merge SHA `6094d27ec1640a223cbed5b75e43f1fd76be1bbc`.

### Audit and repair scope

- Defect: the existing Trade Decision Board already retained six evidence columns and a horizontal scroll area, but mobile filter chips could wrap, the trading pair disappeared as the table scrolled, and evidence/decision text was difficult to read on narrow screens. No backend or entry authority issue was claimed.
- The existing `spot_v4_web/static/app.css` now scopes mobile-only changes to `@media (max-width: 680px)` and `.trade-decision-panel`: independent horizontal scroll for six-column table (`980px` internal width), `overflow-x:auto; overflow-y:hidden`, touch/overscroll containment, sticky Coin/Lane first column, independently scrollable no-wrap Lane/Action filter rows, 36px minimum filter button height, and 10–11px mobile type.
- Desktop font density and table layout remain unchanged. On mobile a visible, factual scroll hint accompanies the existing table; its six `col` elements, `tbody#decisionBoardRows`, current plan WAIT/READY statuses and six source fields are intact.
- `spot_v4_web/static/index.html` only contains that hint, a more descriptive existing table-region `aria-label`, and the new CSS version pin `p4-board-mobile-20261026-r1`.
- **`spot_v4_web/static/app.js` unchanged**, verified as Git blob `609817c6c6ed697f5101d4fc4d7737232f243afc`, byte-identical to Sesi 3 production. No new JavaScript, dependency, Web API, source or trading rule.

### QA, production and rollback

- Focused exact-source VPS QA: 4 PASS — mobile six-column/scroll/desktop CSS contract, HTML nesting, existing Sesi 3 secondary-collapse structure, and untouched macro/operator bindings. `node --check` PASS for unchanged JS. Scope diff verified as **only** `app.css` and `index.html`.
- Reviewed blobs: `app.css=5aa8fbb4e9b512c8d488f864763146ed6860f659`; `index.html=56137bfa3b62310de80a260befdb42de7b39e2d0`.
- Root-trusted deployment safety preflight initially BLOCKED: eight consecutive `/health=UPDATING` readings, **no cutover occurred**. Further probes recovered to four consecutive FRESH; deployment retry required two consecutive FRESH before switching, allowing transient UPDATING but never skipping the health gate.
- Immutable active release:
  `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-p4-trade-board-6094d27e-20261026`.
- Existing rollback release preserved:
  `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-p3-reconciliation-5fd44136-20261026`.
- Root-owned controlled symlink cutover, restart **only** `fresh-rotation-web.service`. After cutover GET `/health=FRESH`, GET `/` serves the new CSS pin/hint, HTTP-served `app.css` and unchanged `app.js` bytes match the trusted release; `/api/v3/live-root` M37 omission guard remained 0, selected_count=1 at verification.
- Read-back receipt via SentinelX:
  `/home/coin_screener_v4_0_0_rc1_1/presentation/deployments/web-p4-trade-board-6094d27e-20261026-receipt.json`: `PASS_WEB_P4_DEPLOYED_VERIFIED`, `served_asset_bytes=PASS`, `trading_mutation=NO`.
- **Direct browser screenshot / real mobile swipe and sticky-column visual acceptance was NOT verified** because no Chromium/Firefox/Playwright browser is installed on the connected VPS. Do not portray static CSS/HTML verification as a live mobile-browser pass.
- No changes to Unified BS, M19/M37, Canonical READY, source decision statuses, PAPER, Telegram, BE, LIVE, execution/credentials, external endpoints or Binance Spot API behavior. No separate worker or scheduler added.


## 2026-10-26 — Sesi 5: Bahasa Indonesia dan konsistensi UI

**FINAL_STATUS: PASS_WEB_P5_DEPLOYED_VERIFIED**, existing Web R1 presentation only. Implementation PR [#1665](https://github.com/Shingiwoo/bottrade-spot/pull/1665), exact source merge SHA `3ff56382eba9bf645cfe8c82c732b536433f51d3`.

### Scope, root cause and safeguards

- Previously the existing operator homepage mixed English and Indonesian headlines, filter captions, labels, statuses and plan badges, making WATCH/WAIT/NEAR harder to distinguish for general users.
- `spot_v4_web/static/index.html` labels: `4 Kandidat Prioritas`, `Filter Cepat`, `Papan Keputusan Trading`, `Kandidat Rotasi`, `Posisi Simulasi (PAPER) Aktif`; six-column headers now `Koin / Gaya`, `Tindakan Saat Ini`, `Alasan`, `Pemicu Berikutnya`, `Bukti Terkini`, `Entry / SL / TP`. Operator action-filter names changed **only in displayed text**, not the `data-decision-action` / `data-quick-lens` keys.
- `spot_v4_web/static/app.js` translated Primary-4 facts, WHY/BLOCKER/NEXT card terms, quick-filter status, secondary card dispositions and Board-facing statuses. Examples: `Dipantau · WATCH`, `Menunggu · WAIT`, `Mendekati Entry · NEAR`, `Lewati · SKIP`. The raw `WATCH/WAIT/NEAR/SKIP/ENTRY` codes and all eligibility/authority logic remain untouched.
- Plan badges now show `Rencana BS Terverifikasi` or `Rencana Entry Belum Tersedia`; raw provenance labels `CURRENT CANONICAL PLAN` and `NO CANONICAL PLAN` are preserved as tooltips. They are presentation strings, never added to or used by the readiness gate.
- Existing candidate OPEN and alert buttons display `LIHAT DETAIL` / `PASANG ALARM` where applicable; original element classes and listener behavior remain unchanged. No field is synthesized, status promoted, or order permission changed.
- HTML JS cache pin `p5-operator-bahasa-20261026-r1` prevents clients retaining English UI code. Existing `app.css`, responsive behavior, mobile scroll and desktop 7–9px density unchanged. No new functional module, library, writer, endpoint, service or scheduler.

### Test and deploy verified on VPS

- Targeted QA isolated on the VPS and exact reviewed Git source: **6 PASS** (HTML nesting, default-closed advanced workflow, Sesi 4 six-column mobile table scope, localized text with preserved canonical filter codes/plan tooltips, original UI bindings, Sesi 1 zero-to-four slot renderer). `node --check` PASS. Existing historical tests that hardcode the original English headlines or obsolete cache pins were not modified or declared all PASS.
- Reviewed Git file blobs: `index.html=f01de3b8cac603454a60a036a4245240982745b2`; `app.js=05ff8bad547fc515f1ecfe0cbcc113663069fe91`. Production `app.css=5aa8fbb4e9b512c8d488f864763146ed6860f659`, byte-identical to previous Sesi 4 release.
- Two consecutive pre-cutover `GET /health` responses were `FRESH`; root-owned immutable Web-only release staged with **exactly two altered files**. Atomic `presentation/current` link cutover and restart **only `fresh-rotation-web.service`**.
- Active production release:
  `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-p5-id-language-3ff56382-20261026`.
- Rollback retained:
  `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-p4-trade-board-6094d27e-20261026`.
- Production Web `GET /health=FRESH`, active symlink and systemd Web service verified; `GET /` displays localized headings and new JS cache pin; HTTP-served `app.js` and `app.css` byte-identical to reviewed release. `GET /api/v3/live-root`: M37 selected_count 1 and omission guard 0 at verification; dynamic counts can change naturally.
- Root-owned deployment receipt read back through SentinelX:
  `/home/coin_screener_v4_0_0_rc1_1/presentation/deployments/web-p5-language-3ff56382-20261026-receipt.json`, `status=PASS_WEB_P5_DEPLOYED_VERIFIED`, `trading_mutation=NO`, `served_js_css_bytes=PASS`.
- **Live browser mobile screenshots have not been verified**. Connected VPS has no supported browser installation; no claim of browser visual QA. Structural/syntax/source and actual HTTP asset checks passed independently.
- Binance official Spot API and Glossary were reviewed as references for code terminology. This task does not alter any Binance integration or interpretation of market/order enums and no trading calls were made.

### Five-session UI remediation closure

Completed sequentially: Sesi 1 (hide unfilled Primary-4 cards), Sesi 2 (mobile Primary-4 native swipe), Sesi 3 (native collapsible groups of up to 4 × 4 reconciliation cards), Sesi 4 (mobile six-column Board scroll, sticky Coin and readable filters), Sesi 5 (display-only language consistency). Each release used existing Web-only root-trusted atomic cutover with a retained rollback; no changes to Unified BS, M19/M37/READY selection, PAPER, Telegram, BE, LIVE or trading orders. **Remaining limitation:** real deployed browser visual tests are not verified.


## 2026-10-26 — Correction — Four independent Analisis Lanjutan section collapses

**FINAL_STATUS: PASS_WEB_FOUR_SECTION_COLLAPSES_DEPLOYED_VERIFIED**. Supersedes the *intended UI behavior* documented in the previous Sesi 3 paragraphs about candidate groups of 4; those entries remain in Git as historical implementation/deployment evidence only. Change PR [#1667](https://github.com/Shingiwoo/bottrade-spot/pull/1667), merged exact source SHA `c88ef7d1ca34f49e5447f5ec918eea73998b1515`.

### User clarification and root cause

- User explicitly clarified: the four sections *Watch / Entry Ulang*, *Papan Keputusan Trading*, *Kandidat Rotasi*, and *Posisi Simulasi (PAPER) Aktif* must EACH have their own independent collapse; all remain inside a default-closed parent *Analisis Lanjutan*. Candidate cards themselves should NOT be grouped into extra 1–4, 5–8, 9–12, 13–16 collapses.
- Previous Sesi 3 implementation mistakenly inserted `details.reconciliation-row-group` under `#reconciliationGroupRows`, leaving the other three sections uncollapsed inside the outer workflow.
- Corrective patch wraps existing sections in exactly four default-closed native `details.bs-secondary-section` nodes with IDs `secondaryWatchDetails`, `secondaryDecisionDetails`, `secondaryRotationDetails`, `secondaryPaperDetails`. No nested details around individual cards.
- Reconciliation renderer remains read-only and keeps existing source rows, grouping/category sort, Quick Lens gating, `.slice(0,16)` upper bound, presentation labels, existing exact `openCandidateWorkspace` click handlers, empty message. Candidate cards are direct `button.reconciliation-mini-row` children of `#reconciliationGroupRows` within the Watch section.
- Restored responsive cards as 4 columns on desktop, 2 columns tablet, 1 column mobile. Desktop compact typography and Sesi 2 Four Priority slider and Sesi 4 six-column Decision Board scroll remain as before. No fresh API, script module, custom timer, order action or dependency.
- Existing HTML `index.html`, `app.js`, `app.css` pins move to `p3-four-section-collapses-20261026-r2` for updated JS and CSS. Outer `#secondaryWorkflowDetails` remains unchanged and default-closed.

### Tests, production evidence and rollback

- Exact Git VPS isolated QA: `node --check` PASS, **10 targeted tests PASS**: strict HTML nesting; default-closed four nested sections with existing table/body IDs; simple candidate buttons 0/1/4/5/8/12/16/18 with exact click identity and Quick Lens; and Sesi 1, 2, 4, 5 regressions. The former candidate-accordion test was correctly replaced to assert the user-requested behavior.
- Reviewed blobs: `index.html=a6a1668b59ce32670544035a0515071442589058`; `app.js=e15742ebbc3c83f058b55c0ab73fe9cd17372b02`; `app.css=3981486f63d6a83a01ba3ce2714d9e9d90c96a5c`. Immutable release differs from former active release in these **three reviewed files only**.
- Initial deployment was **safely auto-rolled-back** after an overly strict verification asserted that the HTTP root HTML must equal source index bytes. Existing FastAPI runtime injects additional navigation/shell content, so byte equality of rendered HTML is not a valid contract. Active rollback returned to Sesi 5 with `/health=FRESH`.
- Retry reused and reverified the same immutable staged source, required two consecutive FRESH preflight checks, and verified rendered HTML using all four section IDs, 4 summary toggles and both cache pins, while requiring **exact byte equality** for the served JS and CSS assets. Health after Web-only restart was FRESH; no unrelated service touched.
- Production release: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-p3-four-sections-c88ef7d1-20261026`.
- Retained rollback: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-p5-id-language-3ff56382-20261026`.
- Root deployment receipt read back: `/home/coin_screener_v4_0_0_rc1_1/presentation/deployments/web-p3-four-sections-c88ef7d1-20261026-receipt.json`, `PASS_WEB_FOUR_SECTION_COLLAPSES_DEPLOYED_VERIFIED`, `nested_section_count=4`, `nested_candidate_group_count=0`, `js_css_source_parity=PASS`, `trading_mutation=NO`.
- `GET /api/v3/live-root` after deployment returned M37 selected_count 2 and omission guard 0 (observational live values; no model change).
- **Real mobile/desktop browser screenshot and pointer/touch testing are not claimed.** Production HTTP/DOM-template, health, code behavior fixture and asset parity pass; connected VPS lacks suitable GUI browser tooling.
- Boundary: existing R1 Web-only presentation correction; no mutation of BS/M37/M19, canonical READY, PAPER, Telegram, BE, LIVE or Binance endpoints/trade execution.

## 2026-10-26 — Watch / Entry Ulang: viewport empat kartu mobile

**FINAL_STATUS: PASS_WEB_WATCH4_SCROLL_DEPLOYED_VERIFIED.** Implementasi PR #1671, SHA `96ad799a853ab55ba29bc24ed0f10d070cf29877`.

Masukan operator: screenshot mobile menunjukkan banyak kartu Watch tersusun memanjang. Permintaan bukan menyaring daftar hingga empat kandidat, melainkan menampilkan **empat kartu sekaligus** dalam area dengan scroll vertikal internal. Daftar sebelumnya tetap tersedia sampai 16 kandidat; tidak ada collapse tambahan pada kartu.

File Web `app.js` menghitung `maxHeight` hingga batas bawah kartu keempat dengan ukuran aktual tiap kartu, saat Watch dibuka, data diperbarui, atau viewport diubah. CSS membatasi scroll pada layar maksimal 680px hanya jika kartu lebih dari empat. `index.html` menambahkan nama region dan petunjuk scroll. Dalam 0–4 kandidat tidak dipaksa scroll. Empat collapse Analisis Lanjutan dan filter Quick Lens tetap.

Bukti: 9 tes terfokus PASS, JavaScript syntax PASS. File source yang berubah hanya `index.html`, `app.js`, `app.css`. Blob Git: `1570c125ef6cf5242646f246d08b3b2503a864ac`, `669e22d531f28747b8b304b6aaf33907b331f089`, `df8c59fe25169640eee0228bd7c43b3dc76955e3`.

Release aktif: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-watch4-scroll-96ad799a-20261026`. Rollback: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-m10-htf-ltf-fc0fd434-20261026`. Receipt VPS: `/home/coin_screener_v4_0_0_rc1_1/presentation/deployments/web-watch4-scroll-96ad799a-20261026-receipt.json`.

Service `fresh-rotation-web.service` ACTIVE, HTTP `/health` FRESH setelah restart Web-only, aset JS/CSS yang dilayani cocok byte-for-byte dengan source release, M37 omission guard 0 dan selected_count 2 saat verifikasi. Tidak ada perubahan pada BS/READY/PAPER/Telegram/BE/LIVE maupun integrasi Binance. Browser mobile langsung belum diuji; tidak diklaim lulus secara visual.
