# BOTTRADE SPOT — P3 S12 / P8 Historical UI Contract Acceptance (Source Only)

Date: 2026-10-10 05:00–05:12 WIB (VPS UTC 2026-10-09).
Status: **SOURCE QA PASS / NO MERGE / NO PRODUCTION DEPLOY / P8 RELEASE PENDING**.

## Baseline and scope

- Git main / active production Web SHA: 1b589bf4b06f613958e9875bc47627138b9cc4e6 (separate merged Custom Plan V2).
- Stacked Draft P3 PR #1060 tested parent: ae5b091bb11871273a4e7ce10004c58d8fd4bf1f; P3 stacks on P2 #1058 on P1 #1057.
- Production Web, Unified BS and Canonical Signal PAPER all active; HTTP 200 on the live-root endpoint.
- Canonical V4 design: Live Alert | Focused Positions | single Market Movers (Gainers and Losers), then Primary-4, Trade Decision Board, Rotation Candidates and Open PAPER.
- V4 Candidate Detail belongs to the explicit /candidate Workspace modal, not the retired inline root panel. Four evidence cards: Current BS, Structure/Qualification, Detection Evidence and PAPER Plan Geometry (fail-closed by workspacePlanGeometryVerified).
- Discovery Market Mover/Sonar/Horizon/Rotation clicks use observational symbol navigation. READY/PAPER links require exact opportunity/generation/signal/hash and freshness. BS remains decision authority, BE remains execution authority.
- Official Binance Spot REST general documentation was checked. This session adds no Spot REST/WS/order calls and no executable quote authority.

## Cause, changes and preserved contracts

1. The 12 remaining historical V3 test failures were obsolete root-inline Candidate Detail, two-column comparison and deprecated inline selection-handler assertions. All 12 were migrated individually to behavioral V4 assertions; none was removed or skipped.
2. Two additional legacy Horizon/Recent Strong Sonar selection assertions were migrated to actual openCandidateWorkspace navigation, retaining source-only provenance and non-READY semantics.
3. Genuine UI HTML defect corrected: a literal escaped backslash-n displayed between the CANDLE PROJECTION and WHEEL ZOOM overlay legend chips in spot_v4_web/static/candidate.html. Replaced with an actual line break; added negative regression test.
4. No changes to strategy, BS READY, profile, immutable plan, scheduler, PAPER lifecycle, BE/order routing, Telegram, Alert evaluator or data producers.

## Staged QA evidence

- Detached source QA worktree at parent SHA above; only test updates, Candidate Workspace static newline and this documentation.
- Historical FUI/UI subset **131/131 PASS** (previously 12 fails, then two additional obsolete tests identified by the broader historical suite).
- Focused P1/P2/P3/P8 and Custom Plan V2 **87/87 PASS**.
- Combined selected **218 PASS / 0 FAIL**; includes new escaped-newline regression test.
- Node syntax both frontend JS assets PASS; Git diff whitespace check PASS.
- Missing fastapi and requests packages installed into isolated /tmp/spot-ui-p8-s12-deps-20261010 for QA only. No production Python package installation.
- NO fresh browser automation or full repository regression claimed in this session; previous source-only browser checks are separate receipts. Positive natural READY still absent, and no executable Spot quote, quantity/depth or order-authorization evidence exists.

## Remaining gates

1. Re-run interactive V4 Chromium 1440/1200/768/390 against approved final SHA; cover Menu, operational trio, mobile layout, Workspace selection, Copy, and safe Add/Edit/Stop without production writes.
2. Review P1/P2/P3 stacked ancestry and reconcile with current main before any merge; rerun full tests after integration.
3. Separate P3 ENTRY NOW acceptance needs naturally current BS READY plus independently sourced executable best ask, quantity/depth and order size. All unverified action remains WAIT/SKIP.
4. Exact SHA Web-only production deploy, reversible receipt, rollback and service parity required. Not approved by this source QA.

**Final: P3 S12 source contracts reconciled; P8 release acceptance remains pending; no production deployment.**
