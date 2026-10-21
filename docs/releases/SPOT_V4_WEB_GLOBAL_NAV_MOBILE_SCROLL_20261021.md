# Web Global Navigation — Mobile Visibility and Swipe Scroll

**Date:** 2026-10-21 (WIB)  
**Scope:** R1 Web presentation / read-only HTML, navigation styling only  
**Base main:** `4a5005950ca973cd4c676c9b5934a09b3571e22b`

## Defect and source of truth

On a phone screenshot, the `Menu ▾` dropdown opens toward the left and is clipped beyond the display; its entries become unreadable. The visible global navigation is injected by `spot_v4_web/web_access.py` at `render_page()` using `_NAV_STYLE`, replacing the root page's static `nav-menu`. Therefore a fix to `static/app.css` alone would not repair this menu.

The injected `.bs-global-nav-links` rule used `right:0`, a fixed minimum width and no bounded vertical scrolling. On small/medium viewports, aligning to the left edge of a trigger near the screen's left boundary can place most of the popup outside the screen.

## Repair

- On viewports up to 900 CSS px, align the injected navigation panel using `left:0;right:auto`, with a capped width fitting the viewport. Desktop keeps the existing right-aligned behavior.
- Bound popup height to the viewport, enable vertical `overflow-y:auto`, and support touch/swipe scrolling.
- Permit wrapping of long labels on narrow screens without horizontal overflow.
- Preserve the native `<details>` interaction, existing links and authentication/noindex handling. No new API, scheduler or trading logic.

## Scoped verification

- Relevant regression: `pytest -q tests/test_spot_v4_web_private_access_navigation_v1.py`.
- Verify panel CSS at widths 390, 691, 768 (left-aligned) and 1200 (desktop right-aligned), plus scroll when menu is taller than viewport.
- Confirm private links still remain excluded from unauthenticated global navigation, existing protected API access is unchanged, and root/candidate/API GET smoke checks remain read-only.
- Browser visual verification and actual VPS cutover must be reported separately; code merge alone is **not** a deploy receipt.

## Operational safety

No changes to Unified BS, Strategy Matrix, Signal Dev PAPER, READY, Telegram, BE or LIVE. Web deploy requires pinned source, root-trusted release, previous symlink/rollback, scoped local tests, service health and HTTP smoke per existing R1 runbook.


## Isolated QA result (2026-10-21)

- GitHub content blob parity: `web_access.py=815f5dec632ea7998ed439a205f9bddc2c22982e`, test blob `b90055d7ba0bb887992a98bacc2fb59dbc14f2b3`.
- SentinelX `control-plane`: **6/6 focused test functions PASS**, invoked directly with temporary source copies and an explicit temporary monkeypatch adapter; fake credentials and temporary files only. This is **not** a `pytest` runner result (pytest is unavailable in the checked host interpreter).
- Responsive width arithmetic/checks at 390, 691 and 768 CSS px: PASS. Desktop right alignment remains the baseline CSS path.
- Private navigation exclusion, verifier rotation and fail-closed behavior checks: PASS.
- Actual browser screenshot/drag test: `BROWSER_VISUAL_UNVERIFIED` (no Chromium on connected host).
- Git merge, root-trusted Web release, service switch and public HTTP after-cutover: **PENDING**. Do not label source-only QA as deployed.


## 2026-10-21 — Final R1 Web-only deployment receipt

**Final status:** `DONE_DEPLOYED_AND_VERIFIED_R1_WEB_ONLY`. This section supersedes the earlier `PENDING` release statement above.

- Source PR: [#1411](https://github.com/Shingiwoo/bottrade-spot/pull/1411), merged Git commit `7224779cc38c39976b6db90089e8cf7ab37b152a`.
- Active release: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-mobile-nav-20261021-7224779`; `presentation/current` symlink parity verified PASS after release.
- Previous release retained as rollback: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-macro-equal-height-20261021-1a351fd`.
- Root-only deploy script verified with SHA256 `d88b402d0dbd26bdf64b24e29c569d16498f600ed8f229237c0b494ac2170b5a`; staged nav source SHA256 `de3d9a4e3b2ca5e0b6ead62910170894d248761ee20978887235c855b2b69dce`. Git source blob `815f5dec632ea7998ed439a205f9bddc2c22982e` PASS and `NON_NAV_SOURCE_UNCHANGED=PASS` against the exact previous live release.
- Controlled atomic symlink switch and restart of `fresh-rotation-web.service` only; automatic rollback configured on failure. Rollback **not needed**.
- Loopback HTTP smoke: `/` 200, `/candidate` 200, `/health` 200, `/api/v3/live-root` 200, `/observation` 303, `/api/v2/performance` 401, `/robots.txt` 200. All PASS.
- Independent public HTTPS acceptance with a normal mobile browser User-Agent: `https://bot.frixcore.com/`, `/candidate`, `/health` each returned **HTTP 200** with noindex response header. Root HTML contains `touch-action:pan-y` and the `@media (max-width:900px)` left-anchored menu rule, while private `/research` link remains excluded.
- Independent root readback: active `web_access.py` SHA256 `de3d9a4e3b2ca5e0b6ead62910170894d248761ee20978887235c855b2b69dce`; current symlink points to intended release.
- Source-focused functional regression **6/6 PASS** via direct invocation (not a `pytest` runner); browser visual manual drag/screenshot remains `BROWSER_VISUAL_UNVERIFIED` and must not be mislabeled PASS.
- Trading scope: `PAPER=UNCHANGED`, `BE=UNCHANGED`, `LIVE=UNCHANGED`; no Binance order or Telegram changes. No secrets opened.

**Final verdict:** `WEB_MOBILE_NAV_DEPLOY_PASS` and `PUBLIC_HTTPS_MOBILE_MENU_SOURCE_PASS`.
