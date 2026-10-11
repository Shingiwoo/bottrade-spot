# P4/P8 M1B — Current Manual Review + Sonar UI Polish (11 Oct 2026)

**Status: PASS_M1B_SOURCE_AND_STAGED_QA; ROOT_STAGE_PENDING; PRODUCTION_CUTOVER=NO.**

## Exact sources and authorized boundaries

- **M1B executable reviewed source Git SHA:** `cee42cc16e7e41e54b0a9df23cf5c53f38c09354`.
- Source predecessor/current production: S6 `d664c3428b4a3a5be096d33f5d6ea4ae2ae645be`, Web service `active/FRESH`, authority `NONE` at pre-stage audit.
- Existing intermediate M1 source `b9ad1635326edfb3ac467834e625f4009ffef1bf` was operator **root staged, NOT deployed**. It is superseded for Web cutover by M1B. Do **not** use M1 source's older three-asset cutover script or deploy M1 and M1B sequentially.
- PR #1065 draft/open, branch `fix/spot-p1-home-compact-trio-20261010`.
- Exactly **six** Web asset differences relative to S6: `static/app.css`, `static/app.js`, `static/index.html`, `static/candidate.html`, `static/candidate-workspace.js`, `static/candidate-workspace.css`, 53-source closure unchanged. `spot_v4_web/app.py` and pinned Python bytecode unchanged. No Sonar producer/BS/READY/PAPER/BE/LIVE/database/timers modifications.

## UI bug fixes from actual operator screenshots

1. **Sonar historical modal displayed two nested scrollbars** (native `dialog` and `.primary-sonar-body`). Set the dialog and flex shell non-scrolling/overflow hidden. The modal has exactly one intentional vertical scroll container, `.primary-sonar-body`; header and action footer remain visible and accessible with Escape, X and in-page interaction on desktop/mobile. Browser stressed it with a long conclusion on all four widths. Old HTML page/screenshot remains only historical reference.
2. **Two of four Priority Cards could remain "Memeriksa bukti Sonar…" when nested history scan was slow**. Bounded **16-second UI loading** and fail-closed `STEP DATA_UNAVAILABLE · RECHECK` on a still-pending request, and terminal `DATA_UNAVAILABLE` on error; no fabricated STEP, READY, or timeout-induced promotion. If valid source evidence eventually returns, the badge may update only when the same symbol/card remains connected. The existing OPEN modal still fetches the historical read-model independently. Backend history fetching is unchanged.
3. Preserved Priority-4 card layouts, STEP 1/2/3 historical evidence meaning, OPEN modal, historical chronology, Detail → Candidate Workspace and M1 Current Manual Entry Review. The shared global stylesheet cache key advanced consistently on both homepage and Candidate Workspace.

## Source-backed acceptance / negative controls

- **354/354 targeted broad regression PASS** after the two UI bug fixes. Includes M1 Current Manual Review, S6 Timeline, prior P2/P3 Trading Lane, P4 Priority Cards, S4 Live Alert/Focused/Movers, chart and separate source/ready guards.
- Real-backed ephemeral staging on local `127.0.0.1:8898` with root-owned trusted Web Python, `--lifespan off`, GET-only browser:
  - Modal one-scroll geometry **4/4 PASS** at 1440/1200/768/390. Long overflow content scrolls only in modal body; dialog itself hidden overflow, footer visible, Escape works, zero global page horizontal overflow or JS errors.
  - Simulated non-settling JavaScript-only history promise with browser clock fast-forward **PASS**: at 16.5s badge fail-closes to `STEP DATA_UNAVAILABLE · RECHECK`. This is a test-only client simulation; no provider changes or fake API production events.
  - M1 Current Manual Entry Review **4/4 PASS** in all viewports after all 5M/15M/1H existing chart GETs finished, negative controls for forming/stale/gapped/wrong-symbol/authority candle evidence PASS, no BUY or READY promotion.
  - MBL, STRK, CHIP **3/3 PASS** on actual read-model; source current status (e.g. WAIT/RECHECK) remains authoritative and ephemeral market metrics are not fixed trading recommendations.
- Prior 351/351 M1 regression, 4/4 M1 staging browser and 3/3 MBL/STRK/CHIP acceptance were completed before the modal fixes. This M1B session reran 354/354 on combined source and all cited browser flows.
- Staged screenshots and receipts **private VPS only** at `/mnt/spot/ext/tmp/spot-p4p8-current-review-m1-20261011/`:
  - `scroll-fixed-{1440,1200,768,390}.png`
  - `single_scroll_and_loader_receipt.json`
  - `sonar_scroll_loader_browser.log`
  - `m1_sonar_full_regression.log`
  - `s7combo-manual-review.log`, `s7combo-three-coin.log`
- No source/api/chart/ticker/paper order mutation or client POST during read-only QA.

## Git-first root release gates

Reviewed root-only stage helper:
`scripts/ops/p4_p8_m1b_combined_root_stage_20261011.sh`

Hash SHA256: **`66b2bc97a187f690f21d6c43833029803407ea1bf9649c51025486f1791faadd`**.

- Pins `OLD=d664c342...` current S6, `NEW=cee42cc1...` M1B, all six file SHA256, 53 source paths and unchanged Macro P1 `app.py`/`pyc`.
- Requires root, production health FRESH/authority NONE, systemd PID and locks, no unexpected release, root ownership/ACL and trusted Python. Writes new immutable release and root receipt, does **not** alter `presentation/current` or restart Web.
- `bash -n` PASS; executing without root correctly blocks `ROOT_REQUIRED`; independent embedded source hash parity **PASS** `PASS_P4_P8_M1B_SIX_PINNED_WEB_ASSETS_53_CLOSURE_BACKEND_UNCHANGED`.

Prepared exact controlled Web-only cutover/rollback helper:
`scripts/ops/p4_p8_m1b_combined_controlled_web_cutover_20261011.sh`

Hash SHA256: **`d9209432f95e46220a3973a78f7431b0da08f9890055e875513a8ec902934be2`**.

- Pins active S6 → new M1B, 53/6 hashes/receipt, trusted interpreter and root/ACL, two old FRESH checks, no concurrent deploy lock, atomic symlink Web-only switch, only `fresh-rotation-web.service` restart, two new FRESH checks, served six static hashes and read-only histories including MBL/STRK/CHIP/CETUS/ACT/ROSE/BB, plus automatic/manual rollback to S6. Four fail-closed safety tests PASS; Bash syntax PASS, nonroot preflight denied.
- **Not permitted to run before root-stage operator receipt and an independent root release/production-safety check.** A short Web connection interruption may occur during eventual service restart; no zero downtime promise.
- S6 rollback path and backup remain intact. Do not merge draft stacked PRs or waive frozen S7 by implication.

### Stage-only root operator command

The vetted operator copy is `/mnt/spot/ext/tmp/p4-p8-m1b-root-stage-cee42cc-20261011.sh`.

~~~bash
sudo sh -c 'install -o root -g root -m 0700 /mnt/spot/ext/tmp/p4-p8-m1b-root-stage-cee42cc-20261011.sh /root/p4-p8-m1b-root-stage-cee42cc-20261011.sh && echo "66b2bc97a187f690f21d6c43833029803407ea1bf9649c51025486f1791faadd  /root/p4-p8-m1b-root-stage-cee42cc-20261011.sh" | sha256sum -c - && bash /root/p4-p8-m1b-root-stage-cee42cc-20261011.sh --stage-only'
~~~

Expected `FINAL_STATUS=PASS_P4_P8_M1B_ROOT_STAGED_NO_CUTOVER`, `SOURCE_GIT_SHA=cee42cc16e7e41e54b0a9df23cf5c53f38c09354`, `PRODUCTION_STILL=.../d664c342...`, `DEPLOYMENT=NO`, `SERVICE_RESTART=NO`.

## Next

1. Root operator runs stage-only; report exact PASS/blocked receipt. Do not execute original M1 (b9ad163) cutover helper.
2. Independently check **new** M1B root release SHA, 53/6 closure, owner/ACL, Web Python import, static served hash, GET-only historical and Current Review browser 4/4. Only after PASS, run reviewed M1B cutover preflight/deploy (root required), then independent production browser and update Git.
3. `PASS_P4_HISTORICAL_TIMELINE_CURRENT_MANUAL_REVIEW` requires production M1B and post-cutover verification, not merely source/staging success.

~~~text
M1B_SOURCE=cee42cc16e7e41e54b0a9df23cf5c53f38c09354
M1B_SOURCE_REGRESSION=354/354_PASS
M1B_SINGLE_SCROLL_BROWSER=4/4_PASS
M1B_BADGE_HANG_FAILCLOSED=PASS
M1B_CURRENT_REVIEW_BROWSER=4/4_PASS
M1B_MBL_STRK_CHIP=3/3_PASS
M1B_ROOT_STAGE=PENDING_OPERATOR
M1B_PRODUCTION_CUTOVER=NO
S6_PRODUCTION=d664c3428b4a3a5be096d33f5d6ea4ae2ae645be
TRADING_MUTATION=NO
~~~
