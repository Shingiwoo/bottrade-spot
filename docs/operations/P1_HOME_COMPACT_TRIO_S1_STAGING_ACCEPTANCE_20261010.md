# P1/P4 Existing Web — Homepage Compact Trio Correction, Session 1 (2026-10-10)

**Exact Web source/code commit:** `ca57baa8a611ff807152a30893aaf4565f7da9c0` (six Web/UI+test files; no producer changes).

**Status:** SOURCE_FIX_AND_STAGED_BROWSER_QA_PASS / NO_NEW_PRODUCTION_CUTOVER / PRODUCT_ACCEPTANCE_PENDING_SCREENSHOT_REVIEW.

**Mandate:** Refer to user-supplied `BOTTRADE_SPOT_Trading_Lane_UI_Design_Preview_V4_2026-10-09.html` strictly as a *visual specification*, not application code or price/signal source. Existing `spot_v4_web` and API remain in service. Product acceptance for previous R03 remains NOT PASS, despite R03 technical deployment PASS.

## Scope of this 20-minute session

Change only the existing root homepage:
- `spot_v4_web/static/index.html` — one-column Alert cards, two-column Focused Positions, Market Movers five columns, 1H/4H/24H controls, Copy All labels and individual copy icons for both Gainers and Losers; cache busting.
- `spot_v4_web/static/app.js` — presenter only, existing GET APIs; deduplicate only equivalent alert display events and order newest timestamp first; preserve modal details, Focused Edit/Stop and manual links, symbolic watch-only P/L, shadow status, real server timestamps (WIB). Movers read live 1H/4H/24H values, retain Copy All and per-coin copy and candidate links, remove rank-delta/state *only from DOM*; no backend processing changes.
- `spot_v4_web/static/app.css` — equal-height 3-column desktop cards, Gainers/Losers side by side and 10 rows visible without internal mover scroll, alert and focused scroll vertically when content exceeds equal panel height, responsive stacked on tablet/mobile with no page overflow.
- Update targeted layout tests that previously codified the superseded 6-column table and 620px internal horizontal scroll behavior. No changes to any producer or trading paths.

## Browser acceptance — actual data read, staged source

QA source tree `/mnt/spot/ext/tmp/spot-p1-home-compact-trio-20261010/source`, based on previous PR #1063 head `dcb41dc7b25d2211d7838db20db83612f2ede0f8` (the R03 **deployed** Web application remains exact old source `795a8f571ffe66ce267432ee8cd6cab103c1815b`). QA launched on isolated loopback `127.0.0.1:8898` using root-owned trusted interpreter as **nonroot** with `--lifespan off` to avoid observer write/mutation. Production `127.0.0.1:8877` was used **only to capture before screenshots**.

| Viewport | Before (production original) panel heights px | After (staged Web) panel heights px | Movers | Scroll / overflow | Result |
| --- | --- | --- | --- | --- | --- |
| 1440 | ~416 / 162 / 630 | **415 / 415 / 415** | 10 Gainers + 10 Losers | no internal mover scroll, no document overflow | PASS |
| 1200 | ~608 / 169 / 671 | **414 / 414 / 414** | 10 + 10 | no internal mover scroll, no document overflow | PASS |
| 768 | ~425 / 169 / 380 | stacked ~319 / 154 / 441 | 10 + 10 | no internal mover scroll, no document overflow | PASS |
| 390 | ~437 / 186 / 672 | stacked ~331 / 166 / 808 | 10 + 10 | no internal mover scroll, no document overflow | PASS |

Browser Playwright acceptance asserted:
- Alert header **Keterangan** only; Focused headers **Keterangan / Action**.
- Both market mover lists expose **# / Coin / 1H / 4H / 24H**, no `Δ Rank` or `State` in DOM header.
- **10 individual coin copy buttons** on each side, and 2 Copy All buttons; copied individual symbol and 10 ticker lines verified through a real browser clipboard; 4H tab and Losers Copy All exercised.
- All top 3 panels aligned equally in desktop (same top coordinate & height), empty content does not shrink left panels.
- No JS page errors, no horizontal page overflow, mover scroll never required.
- No BUY/READY authority promotion or order actions; these are read-only public GET screens; Focused mutation controls were tested only for presence and opening behavior, *not* submitted.

### Evidence stored on VPS (QA-only, non-public)

```text
/mnt/spot/ext/tmp/spot-p1-home-compact-trio-20261010/qa/
  before-1440.jpg, after-1440.jpg
  before-1200.jpg, after-1200.jpg
  before-768.jpg,  after-768.jpg
  before-390.jpg,  after-390.jpg
  s1_browser_qa.cjs, s1_staged_browser_qa.json
  regression_v4.log, staged-app.log
```

Images are intentionally **not published into the public Git repository**, because they contain private runtime/operator content. Screenshots are retained on VPS for operator review and can be examined without claiming production appearance has already changed.

### Regression and safety

```text
SOURCE_JS_NODE_CHECK=PASS
REVISED_TARGETED_TESTS=38/38_PASS
BROWSER_QA_STAGING=4/4_VIEWPORTS_PASS
DESKTOP_EQUAL_HEIGHT=PASS
MARKET_MOVERS_TEN_PER_SIDE_NO_INTERNAL_SCROLL=PASS
INDIVIDUAL_AND_ALL_COPY=PASS
TRADING_PRODUCER_OR_ORDER_MUTATIONS=NONE
PRODUCTION_CUTOVER=NO
```

Existing layout tests with obsolete static expectations (legacy asset version, 620px horizontal focused table, six-column row render) were modified to assert the new user specification. Existing separate S7 strict-source failure remains frozen/unwaived. No paid CI, no root service restart, no live order, no root-owned production Web code mutation.

## Remaining work / next sessions

1. **Release decision / screenshot review:** compare the private before/after screenshots with Preview V4 and approve UI before new exact SHA root stage/cutover. Production R03 UI still old.
2. **Session 2:** compact Sonar Discovery (max 3 evidence-backed milestones, one quick trader-readable conclusion) inside existing P4 Candidate Workspace; Detail = in-page modal with raw timeline and pagination; no fabricated historical prices or causal linking.
3. **Session 3:** honest Perbarui Data / Analisis Ulang UX, nine symbol evidence/screenshot acceptance, production deployment of reviewed combined source under an exact SHA with Web-only root-controlled rollback, with no trading/S7/S8 changes.

Acceptance must not be declared just because unit tests or HTTP health pass; operator still needs a visual review and later **production** screenshots after cutover.
