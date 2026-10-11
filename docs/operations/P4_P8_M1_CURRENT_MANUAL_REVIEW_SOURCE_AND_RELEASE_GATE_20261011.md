# P4/P8 M1 — Current Manual Entry Review Source & Root Gate

**Date:** 2026-10-11 WIB. **FINAL_STATUS=PASS_P4_P8_M1_SOURCE_AND_STAGED_BROWSER_QA; ROOT_STAGE_PENDING; PRODUCTION_CUTOVER=NO**

## Reviewed baseline, exact Git, and scope
- **Executable Web source SHA:** `b9ad1635326edfb3ac467834e625f4009ffef1bf`. This is the reviewed commit with the M1 implementation; later commits may contain only ops scripts/docs/tests.
- **Active Web production rollback baseline:** `d664c3428b4a3a5be096d33f5d6ea4ae2ae645be` (P4/P8 S6). Production link and health FRESH independently checked. DO NOT rerun S6 deployment.
- Source branch: `fix/spot-p1-home-compact-trio-20261010`, PR #1065 Draft/unmerged.
- **Only 3 of 53 Web source files changed:** `spot_v4_web/static/candidate.html`, `candidate-workspace.js`, `candidate-workspace.css`; all `spot_v4_web/app.py` and its bytecode, root homepage assets, Sonar producer, BS/Generation, READY/PAPER/BE/LIVE, Cron/systemd unchanged. Existing alert/Trading Lane/S5/Historical Timeline retained.
- Existing GET read-model reused: `/api/v2/candidate-workspace/{symbol}` and 3 existing `/api/v2/candidate-chart/{symbol}?interval=5m|15m|1h`. No new endpoints, scanner, market socket, polling schedule, database, ticker feed, external JS fetch, independent analysis engine or BUY authority.

## Visible current review in existing Workspace

- Distinct `CURRENT MANUAL ENTRY REVIEW` panel with `Perbarui Data` (existing GET reload) and `Buka Detail BS` (existing read-only modal), identity-protected.
- `Harga Close 5M Terakhir`: Binance Spot REST kline source with `captured_at_utc` and last **fully closed** `close_time_ms`, displayed in WIB. **Not a live ticker**; never use forming/latest partial candle for current price.
- 5M/15M/1H close-to-close movement from adjacent fully closed klines, no gaps, bounded capture freshness <=300 seconds, bounded last completed bar age <=1 timeframe+300sec, symbol exactly matched, authority NONE. No entry-timing predictions or fabricated indicators. Chart data may arrive asynchronously; until valid display `DATA_UNAVAILABLE`/`RECHECK_REQUIRED`.
- Chart 5M/15M confirmed pivot labels from **existing backend** `PRESENTATION_CANDLE_PROJECTION_V1` only if closed-bar confirmation and right-bar count validated; 1H/4H **BS structure** displayed separately if read-model supplies it, never equated to chart pivot.
- Binance 1H chart-projected nearest above-price RESISTANCE, touch count, and percentage *distance from closed 1H price* shown **observationally**, not a BS canonical target. `room_to_30d_high_pct` remains independently named 30D-high reference (not executable TP1 room). Unavailable data never filled synthetically.
- Existing backend full_structure flow/taker buy ratio, volume acceleration, relative strength vs BTC included only when present; otherwise `DATA_UNAVAILABLE`. 5M closed candle volume is explicitly labeled as such, not a proxy for verified 1H flow.
- `market_reference` BTC source freshness 300s, USDT.D sample freshness 900s, fields source completeness required; USDT.D exposes `usdt_d_credential_mode`, e.g. `DEMO_KEY`, rather than hiding provenance.
- Current BS `source_evaluated_at` freshness <=300 seconds and symbol match required. Direct joined status and blockers from `candidate_detail.detection_evidence.early_evidence`, such as `WAIT_TARGET_EXIT_PLAN` and `PHASE5_NOT_ENTRYABLE`, displayed with a descriptive NEXT condition; if absent/stale the result is `RECHECK_REQUIRED`.
- Even an `AVAILABLE` plan or a Sonar `DIRECT_ENTRY` historical event **never** becomes `ENTRY NOW`, current READY, PAPER, SL, TP, or an order through this panel. Plan geometry remains governed by the original exact-id current BS/PAPER gates and existing Detail modal, not this UI.

## MBL/STRK/CHIP acceptance (time-bounded observations)

- **MBL**: source current BS lacks complete decision; fields are unavailable, chart pivot/price may still display when source verified; no READY assertion.
- **STRK**: source `current_bs_status=WAIT_TARGET_EXIT_PLAN` and blockers `PHASE5_NOT_ENTRYABLE`, `WAIT_REQUALIFICATION`, `PHASE7_NOT_COMPLETE` appear, NEXT waits for BS target/exit plan; no READY.
- **CHIP**: historical DIRECT_ENTRY shadow remains historical; new current review shows closed candle and market if fresh, no current BUY/plan fabrication.
- Actual browser test read all three symbols against backend GET, **3/3 PASS**, and validated no other coin bleed. Specific prices/returns are ephemeral market snapshots, not archived as trade results or profit.
- Negative controls include ongoing/forming bar exclusion, stale capture, wrong symbol, candle gaps, wrong decision authority, old/joinless BS, no historical→current READY, missing data. No future high/reference leakage.

## Tests and protected UI

- Scoped broad frontend/BS/legacy compatibility regression **351/351 PASS**.
- Four viewport browser 1440/1200/768/390 **4/4 PASS** after all 5M/15M/1H existing chart GETs finished; refresh and BS detail shortcut PASS; no JS exceptions or global overflow in tested workflow.
- Focused staging browser MBL/STRK/CHIP **3/3 PASS** with actual current read-model. Source-specific STEP/OPEN/P4 timeline and S5 Trading Lane/S4 upper trio regression tests included in 351/351.
- Script guards **4/4 PASS**, `bash -n` both scripts PASS, root staging rejects nonroot, and read-only embedded 53/3 exact source closure hash verification PASS.
- Screenshots/receipts private on VPS: `/mnt/spot/ext/tmp/spot-p4p8-current-review-m1-20261011/after-review-{1440,1200,768,390}.png`, `browser_receipt.json`, `three_coin_receipt.json`, `broad_final4.log`. No live payload or screenshots uploaded publicly.

## Web-only release scripts — staged deployment gate (NOT YET EXECUTED)

- Root-only stage script `scripts/ops/p4_p8_m1_current_manual_review_root_stage_20261011.sh`, SHA256 **`4dc4b449707e711c17c9091dcffeb44d55eed9bf2fb6abead876464efdd161e5`**. Pins baseline S6, exact source M1, 53-file closure, exactly three static SHA256 changes, root ownership/ACL, trusted Web Python, unchanged `app.py`/bytecode, active production PID/health; never changes Web symlink or service.
- Web-only controlled cutover/rollback script `scripts/ops/p4_p8_m1_current_manual_review_controlled_web_cutover_20261011.sh`, SHA256 **`afb3055ee78eaa7da9147a43701f619ab8abb5a22fc8fa1cb05c6cd68a392f33`**. Pins **S6→M1**, exact staged root receipt, 53-file/3 static byte parity, dual prior FRESH, atomic current link swap, Web-only restart, new served asset hashes + read-only history/API, automatic and manual rollback to S6. Gate tests 4/4 PASS. **Not eligible to run until root stage receipt and independent source/runtime/browser QA PASS.**
- A short Web HTTP interruption during eventual Web service restart is possible; no zero-downtime guarantee. No root deployment actions were executed in this M1 session.

### Operator root stage-only command

Do not run in parallel with another Web deploy:

~~~bash
sudo sh -c 'install -o root -g root -m 0700 /mnt/spot/ext/tmp/p4-p8-m1-root-stage-b9ad163-20261011.sh /root/p4-p8-m1-root-stage-b9ad163-20261011.sh && echo "4dc4b449707e711c17c9091dcffeb44d55eed9bf2fb6abead876464efdd161e5  /root/p4-p8-m1-root-stage-b9ad163-20261011.sh" | sha256sum -c - && bash /root/p4-p8-m1-root-stage-b9ad163-20261011.sh --stage-only'
~~~

Expected `FINAL_STATUS=PASS_P4_P8_M1_ROOT_STAGED_NO_CUTOVER`; `SOURCE_GIT_SHA=b9ad1635326edfb3ac467834e625f4009ffef1bf`; `DEPLOYMENT=NO`.

## Next gate

1. Operator root-stages candidate M1 using hash-pinned command, returns full receipt.
2. Independent SHA/ownership/ACL/python checks directly on root release plus ephemeral GET-only browser 1440/1200/768/390 and MBL/STRK/CHIP.
3. Only after independent PASS, run exact controlled Web-only preflight/cutover with rollback script; then repeat production QA and update canonical docs Git. No waiver of frozen S7 or merging stacked PR by default.
4. Overall target `PASS_P4_HISTORICAL_TIMELINE_CURRENT_MANUAL_REVIEW` is **pending production M1 cutover + independent post-cutover acceptance**, not yet attained.

~~~text
P4_P8_S6_HISTORICAL_TIMELINE=PRODUCTION_PASS
P4_P8_M1_CURRENT_REVIEW_SOURCE=PASS
P4_P8_M1_SCOPED_REGRESSION=351/351_PASS
P4_P8_M1_BROWSER_4_WIDTHS=PASS
P4_P8_M1_FIXTURES=MBL_STRK_CHIP_3/3_PASS
P4_P8_M1_ROOT_STAGE=PENDING_OPERATOR
P4_P8_M1_PRODUCTION_CUTOVER=NO
PRODUCTION_CURRENT=d664c3428b4a3a5be096d33f5d6ea4ae2ae645be
TRADING_MUTATION=NO
~~~
