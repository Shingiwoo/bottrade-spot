# P2/P3 S5 — Six-Column Trade Decision Board UI Acceptance (2026-10-10)

**FINAL_STATUS: PASS_P23_S5_SOURCE_AND_STAGED_QA / ROOT_STAGE_PENDING / NO_PRODUCTION_CUTOVER.**

## Baseline and PR provenance

- Production Web release: `e57ccb9c890efd6165e9f8552bc154d92e6f27ce` (P4-S4; Live Alert, Focused, Movers completed).
- Reviewed **S5 Web source exact commit**: `bfe8d3f3294b5b4186daf2ec3e7660015ab85abd`. Git code includes four existing frontend source changes plus UI regression assertions.
- Draft PR #1065 branch `fix/spot-p1-home-compact-trio-20261010` holds source and documentation; PR not merged.
- Reviewed older stacked Draft PR #1058 (P2 exact canonical lane projection) and #1060 (P3 fail-closed current READY action/Workspace continuity). Their earlier source-only SHAs are **not** production targets; current verified S4 Web source and exact-identity guards remain authoritative. No implicit S7 waiver.
- Existing UI preview HTML and user-provided screenshot were used only as visual guidance; no fixture symbols, prices, action statuses, or trade permissions copied into actual Web runtime.

## Implemented (frontend only)

Four existing frontend files:
`spot_v4_web/static/index.html`,
`spot_v4_web/static/app.js`,
`spot_v4_web/static/app.css`,
`spot_v4_web/static/candidate.html` (global CSS cache token only).

1. Existing full-width Trade Decision Board carries `MAIN OPERATOR WORKFLOW · READ ONLY`, title `Trade Decision Board / Trading Lane`, Lane/Action filter rows, and canonical horizon guidance.
2. **Six exact columns**: Coin/Lane | Current Action | WHY/Alasan | NEXT/Pemicu | Current Evidence | Entry/SL/TP. Removed legacy rank/potential column; no change to existing sorting/filtering, decision buckets or signal producers.
3. WHY/NEXT render operator-friendly Indonesian text derived only from existing canonical `operational_explanation`, candidate flow, Sonar context or blocker codes. Evidence indicates `BS CURRENT GENERATION`, `BS SOURCE MATCH`, `EARLY EVIDENCE`, or `BELUM DIVERIFIKASI` as justified. No fabricated causality.
4. `NO CANONICAL PLAN` and unavailable Entry/SL/TP whenever plan identity cannot be independently verified. A *valid* current READY plan is displayed as **informational geometry**, only when exact current active PAPER READY matches BS reconciliation by symbol/opportunity/generation/signal/hash, verified lane/current owner, singleton, current data freshness, no consumed/invalid plan, and non-OPEN. A visible plan is **not** `ENTRY NOW`: the pre-existing P3 executable best-ask/size guard remains independently enforced.
5. Six cells constructed with `textContent` (not interpolated HTML for current source text). Entire row remains navigable to existing Candidate Workspace for same symbol/identity.
6. Desktop text aligned left; six explicit column widths. On mobile/tablet, only the table region scrolls horizontally, avoiding full-page overflow. Four Priority Candidates, rotation candidates, Open PAPER positions, top trio, Sonar milestones and manual actions unchanged. No new page, DB, service, scheduler, order API or runtime data producer.

## QA evidence

- **343/343** relevant P1/P2/P3/P4 and Macro Web regression tests PASS; JavaScript syntax PASS and `git diff --check` PASS. Earlier first run had 22 failures entirely tied to changed DOM heading / asset cache token / old potential assertion; those *tests* were updated to new reviewed UX and all 343 rerun PASS, without relaxing P3 READY guard.
- Real production `GET /api/v3/live-root` captured once and reused in Playwright for before/after comparison, ensuring identical data without fixture market symbols. **1440/1200/768/390** before baseline and after S5 **4/4 PASS each**.
- All after screenshots show **six columns** and eight decision rows. Current captured sample contains **zero verified plan/ENTRY NOW**, so all eight rows correctly read `NO CANONICAL PLAN`, not synthetic prices.
- Lane FAST and Action ENTRY filters exercised; no accidental promotion. Additional synthetic *test-only* valid BS+PAPER exact READY identity shows informational Entry/SL/TP. Changing plan hash, staling the current source or deleting PAPER READY collection each fails closed. These are safety fixtures, not actual live trading signals.
- On tablet 768 and mobile 390, horizontal scroll confined inside Board table. Desktop 1440/1200 has no table scroll. No page horizontal overflow or JavaScript errors.
- QA screenshots (operator-private on VPS, **not committed to public Git**, because sourced from current Web read-model):
  `/mnt/spot/ext/tmp/spot-p23-board-s5-20261010/before-board-{1440,1200,768,390}.png`
  `/mnt/spot/ext/tmp/spot-p23-board-s5-20261010/after-board-{1440,1200,768,390}.png`.
- Browser receipts: same folder `before_browser_receipt.json`, `after_browser_receipt.json`, `after_browser_final.log`. Scoped regression: `broad_final.log`. Frozen GET capture: `frozen_live_root_get.json` (VPS only).

## Exact SHA root-stage handoff — NOT executed

- Git script: `scripts/ops/p23_s5_six_column_board_root_stage_20261010.sh`.
- Script SHA256: `19411d7f3f42045fa828e0d30e7e1e6f5e8163847fa8cd451ff7dd1bc5c884cc`.
- Exact source SHA: `bfe8d3f3294b5b4186daf2ec3e7660015ab85abd`.
- Exact baseline/current production: `e57ccb9c890efd6165e9f8552bc154d92e6f27ce`.
- Script pins all four changed frontend SHA256 bytes, checks 53 Web source paths, active Macro P1 app.py and pyc unchanged, requires root and no concurrent known Macro/P4 deploy lock, current FRESH/NONE source, immutable active owner/ACL and Web MainPID, builds root-owned staged release only with trusted Python import. Root-only stage helper was syntax-checked, non-root fail-closed tested, and its embedded source closure/hash check run separately as read-only: PASS.
- It does **not** switch `presentation/current`, restart Web, change BS/Sonar/READY/PAPER/BE/LIVE, or submit orders.

Root operator **stage-only** command, when no parallel Web deploy:

```bash
sudo sh -c 'install -o root -g root -m 0700 /mnt/spot/ext/tmp/spot-p1-home-compact-trio-20261010/source/scripts/ops/p23_s5_six_column_board_root_stage_20261010.sh /root/p23_s5_six_column_board_root_stage_20261010.sh && echo "19411d7f3f42045fa828e0d30e7e1e6f5e8163847fa8cd451ff7dd1bc5c884cc  /root/p23_s5_six_column_board_root_stage_20261010.sh" | sha256sum -c - && bash /root/p23_s5_six_column_board_root_stage_20261010.sh --stage-only'
```

Expected `FINAL_STATUS=PASS_P23_S5_ROOT_STAGED_NO_CUTOVER`, `DEPLOYMENT=NO`, `SERVICE_RESTART=NO`. Run independently after reviewing no concurrent deployments. Stop on unexpected current SHA, do not bypass baseline checks.

## Remaining

1. Root-operator stage above, receipt returned, independently audit new root-owned release.
2. Run **from root-owned source** GET/live API, browser four viewport screenshots, and rollback preflight; compare before/after to prior screenshots.
3. Prepare a separate source-SHA-pinned **Web-only** preflight/cutover/rollback script once those tests PASS. Do not reuse obsolete S4 deploy scripts. Production cutover **not attempted during this S5 session**.
4. Preserve frozen S7 unwaived, trading BS/BE authority and P4-S4 completed UI.

```text
P23_S5_SOURCE_QA=343/343_PASS
P23_S5_BROWSER_1440_1200_768_390=4/4_PASS
P23_S5_BEFORE_AFTER_SCREENSHOTS=8_FILES_STORED_PRIVATE
P23_S5_ROOT_STAGING=PENDING_OPERATOR
P23_S5_PRODUCTION_CUTOVER=NO
P23_S5_TRADING_MUTATION=NO
```
