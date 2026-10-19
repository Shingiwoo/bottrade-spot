# BOTTRADE-SPOT · Modal Ringkasan Weekly Macro BTC (R1)

19 October 2026 | Sector owner: existing `spot_v4_web` presentation M5 | SOP: `SOP-Weekly-Macro-BTC-v1.4`.

## Intent

Provide one visible **Macro BTC** button in the Live Monitor's existing top action row. A native, accessible, responsive HTML `<dialog>` shows a **summary**, not an independent macro analysis pipeline. Full details remain linked to `/macro`.

Summary displays:
- Active week, macro status, confidence, point-in-time BTC price from M1.
- Frozen BASE/BULL/BEAR scenario from M1 plus bull/bear switch prices (not market entries).
- Two latest and three upcoming event rows from the same `/api/v3/macro-roadmap`: schedule WIB, original forecast range, and M2 `OFFICIAL ACTUAL` only when verified. Otherwise `WAIT_OFFICIAL`.
- Same-week M7 revision if present, else a truthful pending message; old-week M7 is already filtered at the API.
- `Buka analisis lengkap` linking to `/macro`, refresh button, click-outside/Escape and Close handling.

The dialog reads from the existing same-origin Web GET `/api/v3/macro-roadmap` only **when opened**; subsequent refresh is at 30-second intervals only while open/visible. No periodic polling at page load. Client-side render uses `textContent` rather than `innerHTML` for untrusted source strings. No Google Drive or extra data service.

## Scope and release class

**R1 presentation only**. Three Web files changed: original `spot_v4_web/static/index.html`, new `spot_v4_web/static/macro-summary-modal.js` and `spot_v4_web/static/macro-summary-modal.css`. No changes to `app.py`, massive `app.js`, `app.css`, M1/M2/M3/M7/M9 producers, API contracts, order/READY/PAPER/BE/LIVE or WebAnalisa service.

Source contract: original frozen M1 input and official M2/latest M7 guards remain owned by `spot_v4_web/macro_roadmap.py`; only display summary here. The existing M4 Market & Macro compact context remains in its window panel.

## Validation and deployment

Use exact Git SHA for changed static files, JS syntax + static HTML contract + same-origin read-only API smoke, root-owned immutable Web release directory, pointer rollback to last trusted Web release, and Web-service-only restart. Do not stop/restart trading writers. No visual re-layout of existing Live Monitor boards. If source or API fails, render explicit `UNAVAILABLE` (no fake official actual). Synchronous browser source loads one new small CSS and JavaScript file.

Current week sample: W43 `MW-2026-W43-PRE_RELEASE-OPERATOR-v2` confidence LOW, 6 events; earlier W41 M7 must not appear in current W43 summary.
