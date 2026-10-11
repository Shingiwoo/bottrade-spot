# P8-WEB-R03 — Controlled Production Cutover Verified (2026-10-10)

**Final result:** `PASS_R03_CONTROLLED_WEB_CUTOVER` confirmed independently on VPS after operator's privileged command.

**Scope:** P8 existing Web Candidate Workspace/manual discovery only. No new scanner, strategy, BS/Sonar producer, canonical READY, PAPER, BE, LIVE, orders, S8 trust activation, scheduler, or Telegram trading modification.

## 1. Authorized production deployment

Operator executed the reviewed and hash-verified Web-only cutover script `scripts/ops/p8_web_r03_controlled_web_only_cutover.sh` SHA256 `6b9a42ff73b88c4e132d19ae9ee1e7fe942a2896c2e9fa69f9576092f89270a3`. The previous 8-second old-health preflight block had been corrected separately and passed.

Operator receipt output:

```text
PASS_OLD_HEALTH_TWO_CONSECUTIVE_FRESH
PASS_EXACT_SHA_PREFLIGHT
FINAL_STATUS=PASS_R03_DEPLOY_PREFLIGHT_NO_CUTOVER
PASS_ROOT_BACKUP_CREATED
PASS_WEB_SERVICE_RESTART_REQUESTED
PASS_NEW_WEB_HEALTH_FRESH
PASS_PRODUCTION_9_SYMBOL_HISTORY_AND_WORKSPACE_GET
PASS_EXACT_WEB_SOURCE_SERVICE_PARITY
FINAL_STATUS=PASS_R03_CONTROLLED_WEB_CUTOVER
SOURCE_GIT_SHA=795a8f571ffe66ce267432ee8cd6cab103c1815b
```

- **Exact deployed Web source:** `795a8f571ffe66ce267432ee8cd6cab103c1815b`.
- **Production release:** `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/795a8f571ffe66ce267432ee8cd6cab103c1815b`.
- **Previous rollback release:** `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/b6d970054fa7012ebe23d7b2bb9a1a2232fb5277`.
- **Active trusted Python:** `/home/coin_screener_v4_0_0_rc1_1/presentation/trusted-web-venvs/193178f394036911d61d45efb8ad2b256afa468c/bin/python`.
- **Root-only backup:** `/root/p8-web-r03-deploy-backup.36uJPNqL` (operator path; no claim of reviewing root-private bytes).
- **Deployment receipt:** `/mnt/spot/ext/tmp/spot-p8-web-r03-20261010/r03_cutover_receipt.txt`; independently read from VPS with expected exact SHA.

## 2. Independent post-cutover VPS verification

Checked directly with SentinelX agent (read-only) after operator supplied receipt:

| Assertion | Result |
| --- | --- |
| `presentation/current` resolves to exact new release | PASS |
| `fresh-rotation-web.service` active, new PID | PASS, PID `1142073` |
| Uvicorn ExecStart uses pinned root-owned Python | PASS |
| New systemd `98-p8-web-r03-trusted-runtime.conf` | PRESENT, root:root mode 0644, overrides ExecStart only |
| Previous 90/95/96/97 drop-in semantics | PRESERVED, including account-performance V2 and write-paths |
| ProtectSystem=strict, ProtectHome=read-only, PrivateTmp=yes, NoNewPrivileges=yes | PRESERVED |
| SHA256 `spot_v4_web/app.py` | `7e0c8255fba0cb25aa7f12d354902ae15ffb92571536784d87e7e0431061aa62` PASS |
| Pinned trusted Python `pip check` | PASS |
| HTTP `/health`, `/candidate`, `/api/v3/live-root` | 200/200/200 |
| Independent history GET 9 symbols | **9/9 PASS** |
| History read-only, missing historical price, no READY authority, six journal sources, no exact cross-source link | PASS |
| Real Workspace GET source membership and as-of for RLC/MAGIC/ALT | 200/200/200; expected field types and as-of PASS |
| Invalid source and limit parameters | Two HTTP 400 PASS |
| Other Web read-model endpoints `/api/v2/focused-positions`, `/api/v2/market-movers/live` | 200/200 |
| No sandbox Uvicorn leftover listener | Only production loopback `127.0.0.1:8877` observed |
| Rollback performed | **NO — not needed; backup and script retained** |

Latest independently sampled health JSON: `{"ok":true,"service":"spot-v4-canonical-presentation","status":"FRESH","decision_authority":"NONE"}`.

### Final production browser QA: 36/36 PASS

Chromium headless opened the **actual production** Candidate Workspace HTML/assets at `127.0.0.1:8877`, with **real live Workspace GET and history GET responses**. Other APIs/external hosts were blocked in the browser acceptance harness; no POST/order endpoints tested.

- Symbols: MAGIC, KAIA, BAT, ZK, RLC, PIXEL, C98, ALT, LUMIA (all USDT).
- Viewports: **1440 / 1200 / 768 / 390 px**.
- **36/36** search/history UI checks PASS, current reconciliation badge from the real response, RLC/LUMIA pagination and Sonar filter, manual reanalysis modal, no overflow.
- **38 real Workspace GET**, **54 real history GET**, **0 non-GET**, **0 history HTTP failures**, **0 JavaScript exceptions**.
- Duration **43.025 seconds** for full browser script (not an SLA).
- Production QA receipt: `/mnt/spot/ext/tmp/spot-p8-web-r03-20261010/r03_production_browser_receipt.json`.
- Browser log: `/mnt/spot/ext/tmp/spot-p8-web-r03-20261010/r03_production_browser_real_api.log`.
- Harness: `/mnt/spot/ext/tmp/spot-p8-web-r03-20261010/r03_production_browser_real_api.js` (operational test copy only, not shipped release source).

### Observer continuity

Production process `PID 1142073` has a `spot-v4-focused` thread; after cutover the following existing root-owned focused-position artifacts continued to update:
- `intelligence_latest.json`: checked mtime **2026-10-10 12:04:15 +0200**.
- `mi_demand_latest.json`: checked mtime **2026-10-10 12:04:09 +0200**.
- `live_alert_events.json`: checked mtime **2026-10-10 12:04:15 +0200**.

These mtimes are strictly after the Web service restart observed at **2026-10-10 12:00:08 +0200**; earlier independent inspection saw the same files refreshed at ~12:02, providing actual post-cutover continuity evidence. Data content was not read because files are mode 0600 root-only.

### Resource snapshot / remaining monitoring

- 2026-10-10 10:04:50Z: service still active; PID unchanged; production process RSS **1,281,744 KiB**, ~36.2% cumulative CPU and 12 threads. Host memory ~8.28 GiB available (reported by `free -m`). One snapshot is not a long-duration resource or stability guarantee.
- Current HTTP probes responsive; no repeated production Web errors observed in tested GET paths.
- Journal details unavailable through nonroot SentinelX (journal access denied): **do not claim full journal error audit**. If problems emerge, root operator can inspect `journalctl -u fresh-rotation-web.service`.
- Browser harness intentionally prevents Web write operations; manual Web mutation flows were **not** invoked, preserving state. Their deployment-time compatibility is from preserved service environment/write-paths, not an exhaustive write E2E test.
- Frozen independent S7 strict-source full-repo test failure remains **not waived**. P6/S8 and trading promotion remain out of scope. PR #1063 remains Draft/unmerged; source is an exact SHA from that PR, not current branch HEAD. No GitHub Actions invoked.

## 3. Operational final status and rollback

```text
P8_WEB_R03_SOURCE_SHA=795a8f571ffe66ce267432ee8cd6cab103c1815b
P8_WEB_R03_CUTOVER=PASS
P8_WEB_R03_PRODUCTION_SYMLINK=PASS
P8_WEB_R03_TRUSTED_PYTHON=PASS
P8_WEB_R03_SERVICE_ACTIVE=PASS
P8_WEB_R03_HEALTH_FRESH=PASS
P8_WEB_R03_NINE_COIN_HISTORY=9/9_PASS
P8_WEB_R03_BROWSER_PRODUCTION=36/36_PASS
P8_WEB_R03_BROWSER_NON_GET=0
P8_WEB_R03_OBSERVER_CONTINUITY=PASS
P8_WEB_R03_ROLLBACK_REQUIRED=NO
P8_WEB_R03_POSTDEPLOY_MONITORING=SHORT_WINDOW_ONLY
FROZEN_S7_STRICT_SOURCE_FAILURE=UNCHANGED
P6_S8_READY_PAPER_BE_LIVE_MUTATION=NO
```

**Rollback procedure retained**, but **not executed**: `scripts/ops/p8_web_r03_manual_web_only_rollback.sh`, SHA256 `3e5cffa52ec4d8b0ec4e92fe5f33444554aab7d3113574605773923147719f64`; operator must initiate explicitly, restoring old Web release while preserving trusted interpreter. The root backup path, exact release and service drop-in above must be retained until sufficient forward observation. Avoid reverting to the old nonroot-writable Python venv.

### References / change control

- `docs/operations/P8_WEB_R03_TRUSTED_RUNTIME_PREFLIGHT_20261010.md`: initial root trust issue and bootstrap.
- `docs/operations/P8_WEB_R03_STAGING_QA_AND_SOURCE_FIX_20261010.md`: missed reconciliation GET contract fix, staging QA.
- `docs/operations/P8_WEB_R03_EXACT_SHA_RELEASE_APPROVAL_PACKET_20261010.md`: operator-approved exact SHA cutover.
- `docs/operations/P8_WEB_R03_PREFLIGHT_HEALTH_TIMEOUT_AND_SAFE_RETRY_20261010.md`: early no-cutover preflight timeout incident; revised bounded FRESH probe.
- This document closes **R03 production verification**, not full repository regression, S7/P6/S8, nor long-duration performance monitoring.

`CHANGE_ID=SPOT_V4_P8_WEB_R03_POST_CUTOVER_VERIFIED_20261010`; sector existing Web presentation; additive bounded GET read model only; no authoritative trading producer/schema mutation; release source SHA pinned; root backup preserved; rollback trigger = Web health, history, security or browser regression.
