# P4/P8 S6 — Production Historical Timeline Post-Cutover Verification

**Date**: 2026-10-11 WIB.
**FINAL_STATUS=PASS_P4_P8_S6_PRODUCTION_POSTCUTOVER_VERIFIED**

## 1. Exact operator receipt and release provenance

- Root operator reported `FINAL_STATUS=PASS_P4_P8_S6_WEB_CUTOVER_PREFLIGHT_NO_MUTATION` then `FINAL_STATUS=PASS_P4_P8_S6_CONTROLLED_WEB_CUTOVER`, `TRADING_MUTATION=NO`.
- Active Web code/source Git SHA: `d664c3428b4a3a5be096d33f5d6ea4ae2ae645be`.
- Current Web release (independently verified): `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/d664c3428b4a3a5be096d33f5d6ea4ae2ae645be`.
- Preserved rollback release: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/bfe8d3f3294b5b4186daf2ec3e7660015ab85abd`.
- Operator backup: `/root/p4-p8-s6-web-cutover-backup.nWe3dV04`.
- Web-only cutover script: `scripts/ops/p4_p8_s6_historical_timeline_controlled_web_cutover_20261011.sh`, SHA256 `29e2b0bf8f485cb5fec3fd03c2101ceb767ad39fa2784e941d6344dd3012011c`.
- A transient `curl: (7) connection refused` occurred during the expected Web restart; **two following fresh health checks passed**, then static/live-root/historical/Workspace checks. Do not claim zero downtime.
- No active Web cutover remains pending. Never rerun this script's `--deploy` after source is already S6. Emergency `--rollback` may only be used if S6 remains current and the release is compromised.

## 2. Independent read-only VPS audit after controlled cutover

At approximately 06:30–06:34 WIB:

- Production `presentation/current` resolves exactly to S6 root-owned release.
- `fresh-rotation-web.service`: `active/running`, MainPID `1464262`, `NRestarts=0`, health HTTP 200 `FRESH`, `decision_authority=NONE`.
- Exactly 53 matching Web code/source files relative to S5 with precisely six static UI differences. All new hashes match root-staging receipt, source Git bytes, and six served production assets (HTTP SHA256 parity).
- Web `app.py` and compiled `app.cpython-314.pyc` are byte-identical between S5 and S6. Every release path root:root and without group/other write or extra SentinelX/default ACL. No unexpected symlink nodes in release.
- Rollback S5 release exists and BS/PAPER existing timer units were `active`.
- The Web service journal for the latest bounded 30-minute window had no matched traceback/exception/failed/denied/error message; the service remained `active/FRESH` after QA.
- `GET /api/v3/live-root` exposes `ui.decision_authority=NONE`. Nine historical GETs were smoke-checked by operator after cutover; independent subsequent checks again covered MBL/STRK/CHIP. All have `read_only=true`, `execution_effect=NONE`, `current_ready_authority=NONE` and `historical_price_status=HISTORICAL_PRICE_UNAVAILABLE`. At one live snapshot, bounded retained row counts were MBL 352, STRK 2611, CHIP 2195; these are **retained projection counts**, not all-time detection totals.

## 3. Live production browser QA (not only source/staging QA)

All browser requests were GET-only against `127.0.0.1:8877`. No network fixture substitution, POST, Edit/Delete submit, BS mutation or trading order. Deterministic MBL/STRK/CHIP assertions were evaluated in browser JS memory only.

| Verification | Result |
|---|---|
| P4/P8 S6 compact timeline and Workspace, 1440/1200/768/390 | **4/4 PASS** |
| CHIP history: bounded 40+40 loaded, chronological oldest→newest, EVENT 1…80, Sonar filter | **PASS** |
| MBL, STRK, CHIP root historical modal and deterministic source-identity/step negatives | **3/3 PASS** |
| Source/event WIB minute, historical provenance and unknown T0 price fail-closed | **PASS** |
| S5 six-column Board, Lane/Action filters, canonical geometry fail-closed, 4 viewports | **4/4 PASS** |
| S4 upper trio Alert/Focused/Movers, pagination 3/page, 10+10 Movers, Edit/Hapus dialog (no submit) | **4/4 PASS** |
| Previous P4 Priority Candidate STEP and OPEN workflow, 4 viewports | **4/4 PASS** |
| Previous P4 Sonar full modal/source paging, seven symbols × four widths | **28/28 PASS** |
| Browser JavaScript exceptions / page-wide horizontal overflow in covered flows | **None** |

The first run of the older S2 modal QA harness failed because it asserted the **obsolete label** `Harga historis belum tersedia`; the S6 source intentionally replaced it with `Harga T0: DATA_UNAVAILABLE`. The *QA-only* text expectation in a private temporary Playwright script was updated, no Web code or server mutation, and the exact same **28/28 scenarios reran PASS**, zero JS errors. This is a historical label change, not a regression or license to fill T0 pricing without provenance.

Operator-visible screenshot samples `after-compact-1440.png` and `after-compact-390.png` were inspected; selected historical events show explicit EVENT labels and WIB times, source/status, T0 unavailable, and historical-vs-current distinction, without global page overflow.

Private VPS receipts and screenshots (do not push production payload to public Git):
- `/mnt/spot/ext/tmp/spot-p4-p8-s6-postcutover-20261011/prod_timeline.log`, `after-browser-receipt.json`, `after-compact-{1440,1200,768,390}.png`, `after-home-modal-1440.png`.
- Same directory: `prod_board.log`, `prod_trio.log`, `prod_sonar_step.log`, `prod_sonar_history.log` and case receipts/screenshot files.
- Prior source/rerunnable staged root receipts remain under `/mnt/spot/ext/tmp/spot-p4-p8-s6-rootstage-qa-20261011/`. Regression 346/346 source PASS, 4/4 root cutover script guards PASS.

## 4. Final dispositions and remaining separate roadmap scope

`P4_P8_S6_PRODUCTION_POSTCUTOVER_VERIFIED=PASS`. No further cutover or stage command is necessary. Keep S5 rollback intact.

**S6 does not claim** that every historical event is linked to the same episode, that shadow `DIRECT_ENTRY` implies canonical READY, or that historical price T0 is verified. There is no evidence for a new BUY, SL/TP, READY/PAPER admission or profit outcome.

**Pending next maximum-20-minute engineering session**: P4/P8 `Current Manual Entry Review` in existing Candidate Workspace with source/freshness and current price timestamps, closed 5M/15M/1H if independently validated, flow/RS, BTC/USDT.D, WHY/BLOCKER/NEXT, room/resistance only if verifiable, and explicit `DATA_UNAVAILABLE`/`RECHECK_REQUIRED` otherwise. Preserve existing BS/READY/PAPER/BE/LIVE authority; do not deploy any code without independent exact SHA, root stage, QA and rollback gates.

PR #1065 stays Draft/unmerged; S7 remains frozen/unwaived and P6/S8 unchanged. Do not claim the overall `PASS_P4_HISTORICAL_TIMELINE_CURRENT_MANUAL_REVIEW` until the Current Manual Entry Review is implemented and passed.

~~~text
P4_P8_S6_CONTROLLED_WEB_CUTOVER=PASS
P4_P8_S6_INDEPENDENT_PRODUCTION_SOURCE=PASS
P4_P8_S6_INDEPENDENT_PRODUCTION_BROWSER_4_WIDTHS=PASS
P4_P8_S6_PREVIOUS_UI_REGRESSIONS=PASS
P4_P8_S6_TRADING_MUTATION=NO
P4_P8_S6_PRODUCTION_SOURCE=d664c3428b4a3a5be096d33f5d6ea4ae2ae645be
NEXT_SCOPE=CURRENT_MANUAL_ENTRY_REVIEW
~~~
