# BOTTRADE-SPOT — P8-S26 Exact-Source Browser Acceptance (GET-only) and Replayable QA Harness

**Date:** 2026-10-10 WIB; bounded work session, max 20 min. **Final result: SOURCE-ONLY READ-ONLY CHROMIUM UI ACCEPTANCE PASS, P8 RELEASE STILL BLOCKED, NOT DEPLOYED.**

## Governance and exact source

- Git: `Shingiwoo/bottrade-spot`, source under test **P3 Draft PR #1060 exact baseline** `0c1ee5c7ac04e506100c8dfece98b44b88c8c64c`, P2 Draft #1058 `14471495d91c55b36e201577c5e965bc7f9bde32`, P1 Draft #1057 `d327930a8894b5c59de05d5d58b21aee4ea2f81b`, main `1b589bf4b06f613958e9875bc47627138b9cc4e6` at session start. Three PRs remain Draft and no merge was made.
- Applicable contracts: `docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md`, `docs/canonical/CHANGE_CONTROL.md`, P8-S23–S25 receipts, and `docs/releases/SPOT_V4_LIVE_UI_P3_S14_CHROMIUM_FOCUSED_SCROLL_20261010.md` (older browser receipt). **Only BS** can issue immutable READY/trade plans; **only BE** executes them; UI/Market Movers/Focused Positions are observational/operator surfaces and have no READY or exchange-order authority.
- **No** P8 S26 changes to Web runtime implementation (`spot_v4_web`), research source, S7/PR916 frozen fixtures, BS/BE services, producers, scheduler, trading strategy, LIVE/PAPER state, schema, Telegram, or production deployment.
- Source baseline SHA's root `static/index.html`, `app.js`, `app.css`, Workspace JS and `spot_v4_web/app.py` were loaded from a fresh isolated exact-branch checkout. The additional checked-in QA runner and this release note do **not** mutate those previously tested application asset blobs. No Binance Spot private/order API call is made; live market sources are consumed solely through existing loopback **GET** endpoints.

## Methodology and privacy/safety boundary

- New reusable QA-only script under the **existing Web QA sector**: `tests/browser/spot_v4_p8_get_only_browser_acceptance.js`.
- Requires Node.js plus Playwright/Chromium **pre-existing on the VPS**; no browser packages installed or runtime altered during S26. Example invocation, from the repository root, using an already installed QA Playwright package and a QA directory outside production:

```bash
NODE_PATH=/mnt/spot/ext/tmp/pwqa/node_modules \
QA_OUTPUT_DIR=/mnt/spot/ext/tmp/spot-live-ui-p8-s26-20261010 \
EXPECTED_GIT_SHA=0c1ee5c7ac04e506100c8dfece98b44b88c8c64c \
node tests/browser/spot_v4_p8_get_only_browser_acceptance.js
```

- QA origin is **virtual `http://spotqa.test`**, with static resources fulfilled directly from the checked-out Git asset bytes in Playwright request routes. No staged Web server/port was deployed. GET `/api/v3/live-root` is captured once from existing localhost production Web (`127.0.0.1:8877`) and fixed for viewport comparisons; auxiliary Web reads use localhost GETs through Playwright's routing. Any non-GET is returned HTTP **405**, never forwarded. Unexpected API errors, page exceptions, assertion failure, forbidden write attempt, or broken GET cause a **nonzero** QA exit.
- The browser's `navigator.clipboard.writeText` is replaced with a **test-only in-memory capture**; clicks test payload correctness but never modify real system clipboard or trigger server mutations. Focused Positions dialogs are opened and canceled, never submitted. Market Mover row click only opens the Workspace with **symbol-only observational metadata**; never forwards `opportunity_id`, `generation_id`, `signal_id`, `plan_hash` or `require_exact_identity=1` from the discovery source.
- Screenshots, per-viewport DOM/layout metrics, source SHA, **SHA256 of captured Web JSON**, model and test results are retained in a QA-only receipt on VPS. Raw snapshot files are **not committed** to Git; don't confuse recorded current Web read-model with independently executable Binance depth/ask evidence. Source screenshots are QA records, not production deployment screenshots.

## Browser acceptance result (latest Git application source)

A fresh Chromium run against exact original P3 application source was executed at all four required viewport widths, with data-ready waiting instead of judging first `Loading...` paint.

| Acceptance item | Result |
|---|---|
| **Four resolutions** | 1440, 1200, 768, 390 px; all tested |
| **Test assertions** | **100/100 PASS**, zero assertion failures |
| **JavaScript page errors** | 0 |
| **Non-GET request attempts / forwarded writes** | 0 / 0 |
| **Failed API GETs** | 0 |
| **Live Alert + Focused Positions + single Market Movers panel** | Alignment on >=1200px, vertical stack on <=768px; PASS |
| **Horizontal document scroll** | None at any viewport; PASS |
| **One Market Movers panel / duplicate element IDs** | 1 / 0; PASS |
| **Gainers/Losers each window 1H / 4H / 24H** | 10 gainers and 10 losers in each window; 4×3 horizon checks PASS |
| **Copy All gainers & losers** | 10 symbols each; payload matches exact visible table order at each viewport/horizon; PASS |
| **Seven menu links + keyboard Escape** | PASS |
| **FAST / MEDIUM / SWING canonical Lane presentation controls** | PASS; no READY promotion |
| **Focused Positions Add dialog open/Escape cancel, local horizontal table scrolling** | PASS; no POST or server mutation |
| **Market Mover → Candidate Workspace navigation** | `MARKET_GAINER` source + exact symbol only, no fabricated plan/generation identity; PASS |

The source API snapshot identified producer read-model `SPOT_V4_MARKET_MOVER_ROTATION_V2`, with `market_movers.windows` each providing 10×10 members across the three windows. `ready_pending_positions` and `open_positions` at the check moment were both **0**. Do **not** interpret `canonical_ready_count` metadata (historical cumulative count) as active executable READY. No natural entry/BE trading authorization was observed or claimed.

Source QA `tests/browser/spot_v4_p8_get_only_browser_acceptance.js` (source-only) plus doc is the complete change. Independent focused P1/P2/P3/FUI/Custom Plan regression on the same baseline SHA: **234/234 PASS**; Node syntax for both application JS files and QA runner, Python compile for Web and tracker, Git whitespace: PASS.

## Machine receipts (VPS only)

- JSON: `/mnt/spot/ext/tmp/spot-live-ui-p8-s26-20261010/s26-browser-qa.json` with **100 PASS, 0 fail** for the enhanced live-read-only QA. Fixed GET snapshot SHA256 and four screenshot SHA256 values are recorded in JSON, not merely claimed in prose.
- Screenshot set: `s26-ui-1440.png`, `s26-ui-1200.png`, `s26-ui-768.png`, `s26-ui-390.png` under the same QA directory; only the staging browser's **own** virtual origin is depicted.
- Execution and re-run logs: `s26-browser-execution.log`, `s26-browser-execution-enhanced.log`, `s26-browser-repro-from-git.log`. Focused Python QA: `s26_p3_focused_regression.log`.
- The browser script dynamically reads `git rev-parse HEAD` and optionally rejects a mismatch to `EXPECTED_GIT_SHA`; after the documentation/test commit the SHA changes but actual app static bytes remain identical, as must be checked in the final Git receipt. Re-run against the new commit with the new `EXPECTED_GIT_SHA` for exact commit-level acceptance if time allows.

## Unresolved P8 gate matrix

1. **UI read-only staging**: PASS for exact P3 application sources on snapshot/live GET, without deployment. **Production exact-release hash parity and approved cutover**: NOT DONE.
2. **S7 frozen exact source replay**: FAIL by provenance drift, as established P8-S17/S23 and S25 full suite: **5,009 PASS / 1 FAIL**, sole frozen S7 strict assertion. No S7 fixture mutation, no xfail/skip, independent holdout/successor authorisation absent.
3. **Natural positive READY**: NOT OBSERVED in source read-model (`ready_pending_positions=0`) at browser acceptance. Exact generation + plan hash + independently fresh Binance Spot best ask/quantity/order-book depth, size, slippage, TP1 >= 4%, structural SL and true executable edge: **NOT VERIFIED**. Do not infer approval from accumulated canonical counts or Market Movers gainers.
4. **PR ordering & deploy**: P1 #1057 → P2 #1058 → P3 #1060 currently Draft, all HEADs must be reviewed again before merge. Operator-approved Git SHA Web-only deployment, source/live runtime parity, rollback readiness, and change-control evidence are **PENDING**.

## Change control

```text
CHANGE_ID=SPOT_V4_P8_S26_GET_ONLY_BROWSER_ACCEPTANCE_20261010
PLAN=P8_SOURCE_ONLY_BROWSER_AND_FAIL_CLOSED_QA
SECTOR_OWNER=EXISTING_SPOT_V4_WEB_PRESENTATION_QA
CHANGE_TYPE=TEST_ONLY_BROWSER_RUNNER_AND_READ_ONLY_STAGING_ACCEPTANCE
CANONICAL_BEHAVIOR_CHANGE=NO
DIRECTLY_AFFECTED=NEW_BROWSER_QA_SCRIPT,RELEASE_DOC
INDIRECTLY_AFFECTED=P8_UI_STAGING_ACCEPTANCE_EVIDENCE
EXPLICITLY_UNCHANGED=BS_READY,BE,LIVE_ORDERS,PAPER_RUNTIME,TELEGRAM,STRATEGY,PROFILE,SCHEDULERS,PR916,S7_FROZEN_FIXTURE,APPLICATION_STATIC_ASSETS
INPUT_CONTRACT_CHANGE=NO
OUTPUT_CONTRACT_CHANGE=NO
SCHEMA_VERSION_BEFORE=UNCHANGED
SCHEMA_VERSION_AFTER=UNCHANGED
RESEARCH_EVIDENCE=READ_ONLY_WEB_UI_CONTRACT_ONLY_NOT_TRADING_EVIDENCE
HOLDOUT=NOT_COMPLETED
FORWARD_VALIDATION=NOT_COMPLETED
REPLACED_RULE=NONE
RETIRED_COMPONENTS=NONE
ROLLBACK_TARGET=0c1ee5c7ac04e506100c8dfece98b44b88c8c64c
DEPLOY_SHA=NOT_DEPLOYED
RUNTIME_PARITY=NOT_CLAIMED
DOCUMENTATION_UPDATED=YES
```

**FINAL: P8-S26 GET-ONLY CHROMIUM UI SOURCE QA PASS; NO READY/BE/PAPER/LIVE CLAIM; FULL RELEASE STILL BLOCKED.**
