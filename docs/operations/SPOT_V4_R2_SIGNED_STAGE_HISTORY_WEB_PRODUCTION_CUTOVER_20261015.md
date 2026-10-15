# R2 Stage WATCH historical Web-only release — actual production cutover

**Date:** 2026-10-15; actual cutover **03:39:29 UTC / 10:39:29 WIB**. **Result:** `PASS_R2_WEB_ONLY_EXACT_SHA_CUTOVER`. **Scope:** Web GET observational only. **Not** activation of the native Stage/Pattern producer, BS trader, PAPER, Telegram, BE, LIVE or canonical READY.

## Source and exact runtime identity

- GitHub PR #1207 merged to main **`fc2aede7ea2ac014e84a4ba1065831796af06ee8`**. Release immutable root `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/fc2aede7ea2ac014e84a4ba1065831796af06ee8` with **54/54** exact Git blob byte parity, Git regular-file modes and root-owner checks. Compared to previously active R1 source `0ad125fbcaec87fc3f3d10a34e18ca2c2b55c8d7`, only Web `adapter.py`, `candidate_reconciliation.py`, new `stage_history.py` and `static/app.js` differ. Production main source was clean, Git remote main SHA matched exact staged SHA.
- Trusted Web venv reused and unaffected. Prior `presentation/current` symlink (root-owned R1 `0ad125fb…`) atomically replaced with relative symlink to exact `fc2aede7…`; **only** `fresh-rotation-web.service` was restarted. Original PID **3812435** replaced by PID **3856923**. Actual `/proc/3856923/cwd` resolves exactly to the immutable new release. Old source and older `cee42cc…` remain as rollback targets.
- Health and GET smoke after restart: `/health`, `/`, `/candidate`, `/api/v3/live-root` HTTP 200. Health **FRESH**, Web decision authority **NONE**. Initial post-cutover API had **80 candidates**, 32 historical Stage event records in the bounded response, zero falsely populated current `movement_stage_current` or current `patterns`; source ledger at test time had **36** validated old Stage WATCH receipts (all **PRE_GAINER**).
- No Stage history was bound to the current API candidate rows during QA because their opportunity/episode identities did not match the older historical receipts. This is **expected**, not a Stage producer result. UI Stage current and native Pattern current continue to display `UNAVAILABLE`, not historic values reused as current. There are **no fabricated READY/Entry/SL/TP signals**.

## Regression, real browser QA and boundaries

- Source Web/API regression on the exact merged SHA: **57/57 PASS**, including malformed/forged hash, future timestamps, changed Opportunity ID/episode, bad chronology, writable/symlink ledger and no-trade authority. JS syntax PASS; prior docs/governance PASS.
- Real Playwright 1.56.1 Chromium Headless Shell (Chromium 141.0.7390.37) against **exact staged SHA** served only on `127.0.0.1:18877`, `--lifespan off`, no permanent listener. Chrome GET-only loopback routing, external and non-GET requests blocked. Visual browser layout 390, 768, 1200, 1440 px **4/4 PASS**: First Seen, Stage, Pattern labels, Live Alert + Focused Positions + Market Movers responsive layout, zero JS exceptions, zero whole-page horizontal overflow. Actual screenshots for 390 and 1200 px inspected; four screenshots persisted.
- Screenshot evidence on VPS `/mnt/spot/ext/tmp/spot-r2-history-web-fc2-browser-qa-20261015/artifacts/`:
  - 390px SHA256 `bceb6810cd9a9268dc7c92635b80ca7cc4d7d5025178eab8c1c94c759a77e967`
  - 768px SHA256 `9d9adefcfc4390bc075d05631765f7f1582d655e67102a6b0b6f8986601978c3`
  - 1200px SHA256 `4b19242ad15bf3256b8f221707e3853dc60c1b5d2557b3b22cf1a3aeddf099a9`
  - 1440px SHA256 `ea713888dabb22a40d53c474d209df89edc4518acaeea042450da295ba08504f`
- Dedicated staging browser server and Chromium processes ended before Web-only cutover. Live QA checked new PID and source CWD, health, landing/candidate pages and API after Web restart; **actual rollback was prepared but not exercised because all acceptance tests passed**. No claim of tested live rollback action.
- Postcutover root readback: five S8 candidate units stayed inactive, S8 PAPER approval marker absent, original Web release unchanged on disk. No changes to BS timers, protected ledgers, public-market broker, Telegram, BE/LIVE or exchange operations.

## Next engineering goal (not a release paperwork gate)

- Native R2 Stage+Pattern owner at staged BS source `/opt/bottrade-spot/releases/f74074a079e48e030215a083952f208f042dfcf1` is still **inert**. A distinct bounded no-trading BS-only natural cycle must prove signed current 1h Stage and 14 Pattern geometry/current as-of and three Lane WATCH identities with protected-state pre/post parity. Missing/currently unavailable values must remain unavailable; legacy Stage receipts must not be rebranded as current.
- Then connect exact current-generation native producer data to Web via identity-bound GET read model. Maintain canonical READY-only Entry/SL/TP and independent Web four-viewport QA.

**STATUS:** `R2_STAGE_WATCH_HISTORY_WEB_PRODUCTION_PASS / R2_NATIVE_PRODUCER_NOT_ACTIVATED / FULL_THREE_OBJECTIVES_UI_NOT_DONE`.
