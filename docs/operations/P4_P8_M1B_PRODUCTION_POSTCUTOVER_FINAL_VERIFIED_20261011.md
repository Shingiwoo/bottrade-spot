# P4/P8 M1B — Production Post-Cutover Verified (2026-10-11)

**FINAL_STATUS=PASS_P4_HISTORICAL_TIMELINE_CURRENT_MANUAL_REVIEW**

## Deployment authority and Git provenance

- Root operator receipt: `FINAL_STATUS=PASS_P4_P8_M1B_WEB_CUTOVER_PREFLIGHT_NO_MUTATION` followed by `FINAL_STATUS=PASS_P4_P8_M1B_CONTROLLED_WEB_CUTOVER` and `TRADING_MUTATION=NO`.
- Exact active **Web executable Git SHA**: `cee42cc16e7e41e54b0a9df23cf5c53f38c09354`. Production Web release:
  `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/cee42cc16e7e41e54b0a9df23cf5c53f38c09354`.
- Directly verified `presentation/current` resolves to exact new release. Old S6 rollback release is **present**:
  `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/d664c3428b4a3a5be096d33f5d6ea4ae2ae645be`.
- Operator backup: `/root/p4-p8-m1b-web-cutover-backup.IoBqCEux`.
- Cutover helper exact SHA256 `d9209432f95e46220a3973a78f7431b0da08f9890055e875513a8ec902934be2`, `scripts/ops/p4_p8_m1b_combined_controlled_web_cutover_20261011.sh`. It has already been executed successfully; **do not redeploy**.
- Previous intermediate M1 staged SHA `b9ad1635326edfb3ac467834e625f4009ffef1bf` was *not* deployed and is superseded. Older S6 staged cutover commands must not be reused.
- Last independent audit around 07:43 WIB: `fresh-rotation-web.service` `active/running` PID `1495469`, `NRestarts=0` (no automatic restart), two fresh HTTP health responses `FRESH` and `decision_authority=NONE`. Two existing BS/PAPER timers still `active`. The transient operator `curl: (7) connection refused` occurred during the expected Web service restart, followed by dual fresh health and full smoke tests; **zero downtime is not claimed**.
- Current PR: #1065, still Draft/unmerged; frozen S7 and P6/S8 separate, **no waiver**.

## Production source / trust / backend safety

- Independent post-cutover read-only scan: **53/53 Web source files** match Git release, **exactly six static frontend assets** differ from previous S6; SHA256 equals root-stage receipt and Git source for those assets. Six served static production files were also byte-matched by operator's cutover smoke; independent root file byte parity reconfirmed after cutover.
- `spot_v4_web/app.py` and pinned compiled `app.cpython-314.pyc` are identical to S6. New release root:root, no group/other write, no extra default/SentinelX ACL, no release symlink nodes. Trusted Python remains pinned to prior reviewed root-controlled Web interpreter.
- No change to Sonar producer, BS, Generation, canonical READY/PAPER, execution BE/LIVE, scheduler, external Binance order, DB, or market engine.
- Official production cutover receipt independently confirmed: six HTTP served static assets PASS, `/api/v3/live-root` authority NONE, nine history HTTP GET for MBL/STRK/CHIP/CETUS/ACT/ROSE/BB/MAGIC/KAIA PASS, current CHIP Workspace GET PASS.
- Independent GET-only browser after cutover verified actual current data and did not send mutating requests; no mock HTTP fixture responses.

## Production browser acceptance

Browser requests targeted **active production** `http://127.0.0.1:8877` on four widths (1440, 1200, 768, 390). Logs, screenshots and receipts are retained privately under:
`/mnt/spot/ext/tmp/spot-p4p8-m1b-postcutover-20261011/`.

| Acceptance | Production result |
|---|---|
| P2/P3 six-column Trading Lane and Lane/Action filters | **4/4 PASS** |
| P2/P3 strict no-canonical-plan gate | **PASS**, no synthetic entry geometry |
| Live Alert / Focused Positions / Market Movers | **4/4 PASS** |
| Alert font same as Movers, pagination 3 rows, 10+10 Movers | **PASS** |
| Focused Positions Edit/Stop dialogs available | **4/4 PASS**, opened and dismissed via Escape; no save/delete submitted |
| Four Priority Candidates, STEP badges, OPEN → Sonar modal | **4/4 PASS** |
| M1 Current Manual Entry Review | **4/4 PASS** |
| MBL/STRK/CHIP current manual evidence | **3/3 PASS** |
| Last closed 5M price, 5M/15M/1H close-to-close, WIB times | **PASS** for independently verified source candle data |
| Forming candle, stale capture, gap, wrong symbol, incorrect authority guards | **PASS**, rejected |
| Single Sonar modal scroll, footer/head visible, mobile 390 | **4/4 PASS** |
| Hang simulation: 16 sec → `STEP DATA_UNAVAILABLE · RECHECK` | **PASS** |
| S6 historical timeline compact modal and full pagination | **4/4 PASS**, 80 rows chrono |
| MBL/STRK/CHIP historical source identity and chronology fixture negatives | **3/3 PASS** |
| Browser JS exceptions / page-wide horizontal overflow in covered flows | **None** |

The client-side deterministic negative tests (e.g. a permanently pending badge promise and fixture chronology) were evaluated inside the browser for QA; **production backend HTTP responses were not replaced or mutated**.

### Concrete current evidence controls

- CHIP shows a **last verified closed 5M candle**, **not live ticker price**; historical Sonar DIRECT_ENTRY remains separate from canonical READY. The current review is read-only, never emits a BUY, order, SL or TP.
- STRK was observed as `WAIT_TARGET_EXIT_PLAN` with current blockers including `PHASE5_NOT_ENTRYABLE` / `WAIT_RETEST_CANDIDATE` / `PHASE7_NOT_COMPLETE`. This stays `RECHECK_REQUIRED` rather than ENTRY NOW.
- MBL lacked a complete current BS plan/decision; fails closed to `DATA_UNAVAILABLE`/`RECHECK_REQUIRED`. Structure/room values from chart projection are explicitly labeled observational, not authorized BS resistance/target room.
- BTC/USDT.D market inputs are subject to per-source freshness; one current snapshot exposed USDT.D `DEMO_KEY`. Missing or stale BTC values result in `BTC RECHECK_REQUIRED`, **not** fictitious macro market verification.
- Historical event T0 remains `DATA_UNAVAILABLE` unless source-proven; no time-only Sonar→Generation joins or current READY inferred from archived events.

## Source QA, remaining limitations and handoff

- Prior M1B source scoped regression: **354/354 PASS**; M1B cutover safety guards **4/4 PASS**; exact root-owned production source closure PASS.
- Two temporary connectivity issues occurred during independent QA of the host agent; subsequent direct host checks confirmed Web service remained active and FRESH with unchanged PID. A reused browser harness first required the correct `after` flag, and another assumed a nonempty Focused Positions list. The QA harnesses alone were updated/readjusted; **no executable production source patch**. The final production snapshot did contain one Focused Positions row, allowing no-mutation Edit/Stop modal checks on all four viewports.
- An independent prefinal read-only check initially used a truncated literal rollback SHA, returning a false `MISSING`. Repeating with the exact S6 SHA confirmed **rollback release PRESENT** and matched script `OLD_SHA`. This was an audit input typo, not release deletion or modification.
- Logs sampled from a recent 20-minute window did not show matching Web traceback/exception/failed/denied messages. Both old and new release remain immutable, and no staging process remains listening on `:8898`.
- This PASS concerns **Web UI readiness and information provenance**, not trade profitability, actual READY candidate quality, historical event prices, SOP analyzer completeness, or any BS/BE promotion. It is not a waiver of frozen S7 nor a merge authorization for Draft PR #1065.

~~~text
P4_P8_M1B_ROOT_STAGE=PASS
P4_P8_M1B_CONTROLLED_WEB_CUTOVER=PASS
P4_P8_M1B_PRODUCTION_SERVICE=ACTIVE_FRESH
P4_P8_M1B_LIVE_SOURCE_53_6_PARITY=PASS
P4_P8_M1B_PRODUCTION_BROWSER_TRADING_LANE=4/4_PASS
P4_P8_M1B_PRODUCTION_BROWSER_TRIO=4/4_PASS
P4_P8_M1B_PRODUCTION_BROWSER_PRIORITY4=4/4_PASS
P4_P8_M1B_PRODUCTION_BROWSER_CURRENT_MANUAL_REVIEW=4/4_PASS
P4_P8_M1B_PRODUCTION_BROWSER_MBL_STRK_CHIP=3/3_PASS
P4_P8_M1B_PRODUCTION_BROWSER_MODAL_SCROLL=4/4_PASS
P4_P8_M1B_PRODUCTION_BROWSER_HISTORY=4/4_PASS
P4_P8_M1B_ROLLBACK_RELEASE=PRESENT
PRODUCTION_EXACT_WEB_SOURCE=cee42cc16e7e41e54b0a9df23cf5c53f38c09354
TRADING_MUTATION=NO
FINAL_STATUS=PASS_P4_HISTORICAL_TIMELINE_CURRENT_MANUAL_REVIEW
~~~
