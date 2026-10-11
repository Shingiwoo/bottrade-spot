# P2/P3 S5 — Production Web Cutover and Independent Browser Acceptance

Date: 2026-10-11 WIB / 2026-10-10 UTC.

**FINAL_STATUS=PASS_P23_S5_PRODUCTION_POSTCUTOVER_VERIFIED**

## Exact deployment provenance

- **Reviewed and running Web source Git commit:** `bfe8d3f3294b5b4186daf2ec3e7660015ab85abd`.
- **Current production release:** `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/bfe8d3f3294b5b4186daf2ec3e7660015ab85abd` (confirmed by independent `presentation/current` resolution).
- **Rollback release:** `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/e57ccb9c890efd6165e9f8552bc154d92e6f27ce` (retained, available).
- **Rollback backup made by root operator:** `/root/p23-s5-web-cutover-backup.11did5yS`.
- **Controlled cutover script:** `scripts/ops/p23_s5_six_column_board_controlled_web_cutover_20261011.sh`, vetted SHA256 `aa1eb8b16a0c2679d078f2c3980c77bd9047c793361ec2e785550c5fe5aaac9c`.
- **PR:** #1065, branch `fix/spot-p1-home-compact-trio-20261010`, **Draft/unmerged** at independent audit.
- The user/operator returned `FINAL_STATUS=PASS_P23_S5_WEB_CUTOVER_PREFLIGHT_NO_MUTATION` followed by `FINAL_STATUS=PASS_P23_S5_CONTROLLED_WEB_CUTOVER`, `TRADING_MUTATION=NO`.
- During the Web-only service restart, a transient `curl: (7) Failed to connect to 127.0.0.1 port 8877` was emitted before the listener came back; two following FRESH health checks passed, plus all smoke checks. Do not claim zero downtime.

## Root-owned production integrity independently verified

Independent read-only VPS checks, `2026-10-10T21:38:32Z` through `21:41:51Z`:

- Web service `fresh-rotation-web.service`: `active/running`, PID `1414630`, `NRestarts=0` following cutover, health HTTP 200 `FRESH`, `decision_authority=NONE`, `ExecMainStatus=0`.
- Exactly **53 Web source files**, exactly **four source deltas** against the S4 rollback release (`static/app.css`, `static/app.js`, `static/candidate.html`, `static/index.html`), all SHA256 values matching the staged root receipt.
- Active Macro P1 Web `app.py` source and `app.cpython-314.pyc` bytecode remain **byte-identical** to previous production S4. Root-owned source tree passed ownership/no group-other writable check on all 62 nodes, no SentinelX/default extra ACL.
- Six Web asset HTTP GET outputs (`index.html`, `app.js`, `app.css`, `candidate.html`, `candidate-workspace.js`, `candidate-workspace.css`) exactly SHA256 match files in the **running** root-owned release.
- GET `/api/v3/live-root` has decision authority `NONE`. Existing `spot-v4-unified-bs-v1.timer` and `spot-v4-canonical-signal-dev-paper-v1.timer` remained active.
- No traceback/exception/error/failed/denied messages found in the latest 30 minutes of the Web service journal at final audit; service still `active/FRESH`. These are bounded checks, not a claim of zero possible future failures.

## Live production browser acceptance (no fixtures, GET-only)

Played in headless Chromium against the **real Web production** `http://127.0.0.1:8877/`, all browser requests restricted to GET, no POST/edit/stop/BE/order calls. The browser's local synthetic READY geometry test ran only in a JS page evaluation, not against the backend.

### P2/P3 Trade Decision Board

**4/4 PASS** at 1440, 1200, 768, 390 pixels:

- Six authoritative UI headers: `Coin/Lane`, `Current Action`, `WHY/Alasan`, `NEXT/Pemicu`, `Current Evidence`, `Entry/SL/TP`.
- On the real live snapshot at test time, eight decision rows appeared. All eight displayed `NO CANONICAL PLAN`; **zero current READY plans were proven from that Board snapshot**, so no fabricated Entry/SL/TP.
- Lane filter FAST, Action ENTRY and reset controls worked. Exact current READY informational display guard confirmed valid test-only identity and rejection of owner/hash mismatch, stale evidence, missing PAPER READY membership.
- Desktop 1440/1200: six-column table fits without horizontal scrolling. Tablet 768 and mobile 390: scroll confined inside the Board's table region, not the entire page. JavaScript errors: zero; global page overflow: none.
- Production screenshot visually inspected for 1440 pixels and verified operator-readable six-column text, with distinct plan evidence/NO CANONICAL PLAN. Prior matched before/after screenshot set retained separately.

### Preserved P4 and upper-panel UI

- S4 Live Alert/Focused Positions/Movers **4/4 viewports PASS**: alert body font matches Movers exactly 9/8/9/10px by viewport; 3 alert rows/page, 20 returned alerts/7 pages, Prev/Next works; 10 Gainers and 10 Losers; Edit/Hapus 32x32 opens existing dialogs, no save/stop submission.
- Desktop upper-panel heights remain identical: 457.52px at 1440, 477.61px at 1200. No JS error or global overflow.
- P4 four Priority Candidate Step and `OPEN → Modal → Detail`: **4/4 PASS** with same-symbol Candidate Workspace. Compact Sonar historical modal, pagination and source filtering: **28/28 PASS**, JavaScript errors zero.
- Source regression conducted before staging: **343/343 PASS**. Cutover script safety assertions: **4/4 PASS**. Production browser acceptance complements, rather than replaces, these tests.

### Private QA artifacts (VPS, not public Git)

`/mnt/spot/ext/tmp/spot-p23-s5-postcutover-20261011/`:

- `prod_board.log`, `after_browser_receipt.json`, `after-board-{1440,1200,768,390}.png`.
- `prod_trio.log`, `trio_browser_receipt.json`, `prod-trio-{1440,1200,768,390}.jpg`.
- `prod_sonar_step.log`, `prod_sonar_history.log`, four-viewport and 28-case P4 browser receipts.
- The pre-cutover comparison and frozen read-only source evidence remain under `/mnt/spot/ext/tmp/spot-p23-board-s5-20261010/`. Do not commit live market payload, snapshots, or private operational data to a public repo.

## Final disposition

```text
P23_S5_ROOT_STAGING=PASS
P23_S5_CONTROLLED_PRODUCTION_CUTOVER=PASS
P23_S5_INDEPENDENT_RUNTIME_SOURCE_AND_SERVICE_AUDIT=PASS
P23_S5_PRODUCTION_BOARD_BROWSER_4_WIDTHS=PASS
P23_S5_PRODUCTION_UPPER_TRIO_BROWSER_4_WIDTHS=PASS
P23_S5_PRODUCTION_P4_SONAR_OPEN_4_WIDTHS=PASS
P23_S5_PRODUCTION_P4_COMPACT_HISTORY_28_CASES=PASS
P23_S5_PRODUCTION_HEALTH=FRESH
P23_S5_PRODUCTION_DECISION_AUTHORITY=NONE
P23_S5_TRADING_MUTATION=NO
P23_S5_PR_1065=DRAFT_UNMERGED
FROZEN_S7_WAIVER=NO
```

This acceptance is limited to the existing **Web read-only UI** and does not validate trading profitability, READY promotion, BS planner strategy, BE order execution, S7 strict-source gate, or eventual editing/deletion transactions. Future Web deployments must treat `bfe8d3f...` as production baseline unless independently shown otherwise; retain S4 rollback release until superseded by a reviewed rollback policy.
