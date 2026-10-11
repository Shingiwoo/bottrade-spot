# P4/P8 M1B — Root-Owned Release QA and Controlled Web Cutover Gate

**Date:** 2026-10-11 WIB.
**STATUS:** PASS_M1B_INDEPENDENT_ROOT_QA / ROOT_CONTROLLED_CUTOVER_PENDING_OPERATOR.

## Canonical source and provenance

- Earlier S6 historical timeline remains **in production** as exact Web source SHA `d664c3428b4a3a5be096d33f5d6ea4ae2ae645be`.
- Root-staged combined M1B exact Web executable source `cee42cc16e7e41e54b0a9df23cf5c53f38c09354` (M1 Current Manual Entry Review + Primary-4 Sonar modal single-scroll + bounded loading).
- Older `b9ad1635326edfb3ac467834e625f4009ffef1bf` M1 root-stage was not deployed and is **superseded**. Never use its earlier root/cutover scripts for combined release.
- Operator receipt `FINAL_STATUS=PASS_P4_P8_M1B_ROOT_STAGED_NO_CUTOVER`, root release `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/cee42cc16e7e41e54b0a9df23cf5c53f38c09354`.
- Expected production rollback `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/d664c3428b4a3a5be096d33f5d6ea4ae2ae645be`, retained intact. Current symbolic link remained S6 for this review; `fresh-rotation-web.service` `active/running` PID `1464262`, `NRestarts=0`, `/health FRESH`, `decision_authority=NONE`. No Web restarts performed.
- Branch `fix/spot-p1-home-compact-trio-20261010` / Draft PR #1065; frozen S7 untouched, no release/merge waiver.
- Exactly **53** Web source paths, precisely **six** static frontend changed assets vs S6. Source Git SHA256 byte parity and root receipt hash parity verified independently. Backend `spot_v4_web/app.py` SHA256 `2163e0c1e0a38649b05a72e3876ffc4b0c976878255375ec91eca3ecd88e9b3e` and pinned `app.cpython-314.pyc` SHA256 `92efefa8d9669aa8632972f3be71630f766b7b2ad9f2110a3e239c440cf142db` are identical to S6. All paths root:root, no group/other write, no extended SentinelX or default ACL. Trusted runtime from root-owned pinned Python. NO BS, Sonar producer, Generation, READY, PAPER, BE, LIVE, scheduler or database mutation.

## Verified staged release HTTP and browser

An ephemeral Web process used only the **root-owned M1B release** and trusted interpreter at `127.0.0.1:8898` with `--lifespan off`. Stopped after QA. Every tested browser request was GET-only.

1. `/health`, `/`, `/candidate`, `/api/v3/live-root`: 200 PASS, FRESH/authority NONE.
2. Six served CSS/JS/HTML assets: SHA256 byte-identical to root-staged release.
3. Historical GET `/api/v2/candidate-workspace/{symbol}/history`: 9/9 PASS: MBL, STRK, CHIP, CETUS, ACT, ROSE, BB, MAGIC, KAIA; execution effect and current READY authority remain NONE.
4. Current Workspace context GET MBL/STRK/CHIP/CETUS 4/4, read-only PASS. Initial cold context took ~12.8 seconds; later warm calls were quick. This is an observed cold cache latency, **not** an SLA measurement.
5. S6 Historical Timeline 4 viewport browser PASS with 40+40 bounded pagination, chronological events, no invented T0 price or current READY from history. Fixture deterministic MBL/STRK/CHIP PASS.
6. M1 Current Manual Entry Review browser 1440/1200/768/390 **4/4 PASS**; MBL/STRK/CHIP actual read-model **3/3 PASS**; current closed-bar price with WIB/time/source and momentum, 1H chart resistance/pivot separate from BS geometry, BTC/USDT.D source/freshness/`DEMO_KEY` disclosed, all missing current BS/room/flow fail closed. Guards reject forming candle, stale captured data, gaps, wrong symbols, false authority. No synthetic BUY/SL/TP.
7. Sonar historical modal on all four widths **4/4 PASS**: only `.primary-sonar-body` scrolls, header/footer remain visible, Escape works and no horizontal overflow. Forced pending promise and client fake time PASS: after 16 seconds `STEP DATA_UNAVAILABLE · RECHECK` rather than endless loading. No fabricated Step.
8. Previous six-column Trade Decision Board **4/4 PASS** including action/lane filters, no false canonical plan, mobile table-only scrolling.
9. S4 upper trio Live Alert/Focused Positions/Market Movers **4/4 PASS** for equal heights where expected, aligned font sizes, three-alert pager and ten gainers + ten losers. **Focused Positions read-model showed unavailable/zero editable rows in staging**; empty state layout was checked, but Edit/Stop interactions were not exercised with an active record. No app code in these controls changed.
10. Priority-4 cards STEP/OPEN/Detail and symbol selection **4/4 PASS** on four viewport widths. M1B code does not alter prior S5/S6 authority gates.
11. Before root staging: broad test regression **354/354 PASS**; M1B controlled cutover safety guards **4/4 PASS**, Bash syntax PASS and non-root launch correctly refuses `ROOT_REQUIRED`. The **exact embedded Python preflight hash/receipt validator** from cutover script was independently run read-only on root source pairs and printed `PASS_P4_P8_M1B_PREDEPLOY_ROOT_PARITY_53_SOURCE_6_STATIC_DELTA_APP_AND_PYC_UNCHANGED`. **Root preflight itself has NOT run.**

One reused S5 browser harness initially failed because its required `after` CLI mode was omitted; corrected invocation passed 4/4. The S4 trio harness originally assumed an active Focused Position existed; staging returned `Focused Positions unavailable.`. The QA-only harness was adapted to recognize the real source-backed empty state rather than fabricating a position; four-viewport layout passed. Neither incident required executable Web changes.

Private VPS QA receipts/logs: `/mnt/spot/ext/tmp/spot-p4p8-m1b-rootstage-qa-20261011/` and `/mnt/spot/ext/tmp/spot-p4p8-current-review-m1-20261011/`. Existing operator screenshots are not Git-public fixtures.

## Exact Web-only cutover / rollback

- New controlled script (Git): `scripts/ops/p4_p8_m1b_combined_controlled_web_cutover_20261011.sh`.
- Verified byte-identical operator VPS copy: `/mnt/spot/ext/tmp/p4-p8-m1b-controlled-cutover-cee42cc-20261011.sh`.
- Exact SHA256 **`d9209432f95e46220a3973a78f7431b0da08f9890055e875513a8ec902934be2`**.
- `--preflight`: requires root, current exact S6, M1B root receipt and 53/6 byte parity, preserved app.py/pyc, active expected Web service unit and trusted interpreter, release owner/ACL, no parallel Macro/Web deploy locks, and two consecutive FRESH/NONE old health checks; no changes.
- `--deploy` repeats preflight, saves backup to root, atomically swaps only the Web release link and restarts **only** `fresh-rotation-web.service`; requires two new FRESH/NONE health responses, six served static hash parity, nine read-only histories, one current Workspace context GET, and current BS/PAPER timers active. Failed post-swap gate attempts automatic rollback to S6. Short transient Web connection refusal during restart can occur; zero downtime is not guaranteed.
- `--rollback` manual emergency mode only when M1B is active. S6 rollback release retained; use root-installed script if needed.
- **No Web production mutation was executed by the assistant.** Root permission via SentinelX unavailable, operator action required.

### Operator command (once, no concurrent Web deployment)

~~~bash
sudo sh -c 'install -o root -g root -m 0700 /mnt/spot/ext/tmp/p4-p8-m1b-controlled-cutover-cee42cc-20261011.sh /root/p4-p8-m1b-controlled-cutover-cee42cc-20261011.sh && echo "d9209432f95e46220a3973a78f7431b0da08f9890055e875513a8ec902934be2  /root/p4-p8-m1b-controlled-cutover-cee42cc-20261011.sh" | sha256sum -c - && bash /root/p4-p8-m1b-controlled-cutover-cee42cc-20261011.sh --preflight && bash /root/p4-p8-m1b-controlled-cutover-cee42cc-20261011.sh --deploy'
~~~

Expected `FINAL_STATUS=PASS_P4_P8_M1B_WEB_CUTOVER_PREFLIGHT_NO_MUTATION` followed by `FINAL_STATUS=PASS_P4_P8_M1B_CONTROLLED_WEB_CUTOVER` with `TRADING_MUTATION=NO`.

Emergency only if M1B is active:
~~~bash
sudo bash /root/p4-p8-m1b-controlled-cutover-cee42cc-20261011.sh --rollback
~~~

## Next gate

1. Operator executes pinned root `--preflight && --deploy` exactly once, shares receipt. **Do not use the old M1 root-staged three-asset cutover**.
2. Independent production read-only verification: active SHA/root ownership/parity and Web health, six static HTTP assets, MBL/STRK/CHIP and other symbol history, four viewport browser STEP/OPEN/modal single scroll, actual current manual review, S5 Board, S4 trio, and post-restart observer safety. Update Git deployment canonical receipt.
3. Only then declare final `PASS_P4_HISTORICAL_TIMELINE_CURRENT_MANUAL_REVIEW`. PR remains Draft unless separate review/merge governance. No trading authority or S7 waiver.

~~~text
M1B_ROOT_RELEASE_HASH_PARITY=PASS
M1B_ROOT_RELEASE_HTTP_STATIC_AND_HISTORY=PASS
M1B_ROOT_RELEASE_BROWSER_CURRENT_REVIEW=4/4_PASS
M1B_ROOT_RELEASE_BROWSER_SONAR_ONE_SCROLL=4/4_PASS
M1B_ROOT_RELEASE_BROWSER_PREVIOUS_UI=PASS
M1B_CUTOVER_BASH_AND_SAFETY_TESTS=PASS
M1B_PRODUCTION_CUTOVER=NO
PRODUCTION_WEB=d664c3428b4a3a5be096d33f5d6ea4ae2ae645be
TRADING_MUTATION=NO
~~~
