# P8-WEB-R03 — Predeploy Acceptance / Exact-SHA Approval Packet (2026-10-10)

**Final update (2026-10-10):** `PASS_R03_CONTROLLED_WEB_CUTOVER / PRODUCTION_BROWSER_36_OF_36_PASS / OBSERVER_CONTINUITY_PASS`. Original predeploy and pending-root statements below are preserved as an **historical change-control trail**, not current state. Independently confirmed production symlink and ExecStart on exact source SHA `795a8f571ffe66ce267432ee8cd6cab103c1815b`; root deployment receipt and Web-only service active; nine histories, real Workspace current membership, 36/36 production Chromium checks and focused-position artifact refresh PASS. No rollback required. **Source-of-truth final receipt:** `docs/operations/P8_WEB_R03_PRODUCTION_CUTOVER_VERIFIED_20261010.md`.

**Historical predeploy verdict:** `PASS_WEB_R03_PREDEPLOY_QA / NO_PRODUCTION_CUTOVER / CONDITIONAL_OPERATOR_APPROVAL_GRANTED / ROOT_ACTION_PENDING` (superseded by final update above)  
**PR:** [#1063](https://github.com/Shingiwoo/bottrade-spot/pull/1063) (Draft; unmerged).  
**Sector owner:** existing P8/P4 Web Manual Discovery presentation.  
**Allowed scope:** Web-only source, static assets, GET-only history, Workspace reconciliation read-model.  
**Not allowed:** BS, Sonar detection/qualification, S7 plan/READY, S8 trust activation, PAPER, BE, LIVE, trading Telegram or any new autonomous scheduler.

## 1. Exact release identity

- **Source to deploy:** `795a8f571ffe66ce267432ee8cd6cab103c1815b` (not the later documentation-only PR HEAD).
- Root-owned release: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/795a8f571ffe66ce267432ee8cd6cab103c1815b`.
- Root-owned trusted interpreter (reusable; name reflects first bootstrap, not changed Web code): `/home/coin_screener_v4_0_0_rc1_1/presentation/trusted-web-venvs/193178f394036911d61d45efb8ad2b256afa468c/bin/python`.
- `spot_v4_web/app.py` SHA-256: `7e0c8255fba0cb25aa7f12d354902ae15ffb92571536784d87e7e0431061aa62`; Git blob `131c07c749d3c48e9aef98b6f55ce7022bc08a09`.
- Relative to first reviewed Web archive: **53/53 file paths match**; **only `app.py`** differs, implementing the missing `bs.current_reconciliation_member` and source as-of timestamp in actual Workspace GET.
- Original Web baseline/rollback SHA: `b6d970054fa7012ebe23d7b2bb9a1a2232fb5277`.
- The Git commits after source `795a8f...` are **docs/ops-only**; no later Web executable changes at this checkpoint.

## 2. Verified predeploy controls

| Gate | Result | Evidence |
| --- | --- | --- |
| Operator root bootstrap/revised root staging | PASS | `R03_REVISED_SOURCE_RECEIPT.json` under exact root release |
| Root runtime owner/mode/symlinks | PASS | 53 file hashes, root-owned release & venv recursively verified, no group/other-writable code path |
| Import trust and Python package consistency | PASS | module locations on root-owned source/site-packages; `pip check` no broken requirements |
| Existing Web service preserved | PASS | `fresh-rotation-web.service` active, previous PID/ExecStart; current symlink still `b6d9700...` |
| Targeted Web history/asset regression | **17/17 PASS** | `/mnt/spot/ext/tmp/spot-p8-web-r03-20261010/r03_targeted_pytest.log` |
| Live journal nine-symbol history | **9/9 PASS** | `r03_staged_9_coin_api.json`; 3 negative HTTP 400, bounded empty offset, no synthetic prices |
| Real-source Workspace membership | **9/9 PASS** | actual GET snapshots from source `795a8f...` (RLC/ALT false; MAGIC, KAIA, BAT, ZK, PIXEL, C98, LUMIA true **at snapshot time**) |
| Final root-release staging browser | **36/36 PASS** | nine coins × 1440/1200/768/390; 54 real history GETs, 0 JS errors, 0 failed history GET, 0 non-GET, no document overflow |
| Web lifespan startup on trusted release | PASS IN ISOLATED STAGING | focused-position observer writes only QA sandbox files `focused/{live_alert_events,intelligence_latest,mi_demand_latest}.json` |
| Rollback symlink rehearsal | SIMULATED PASS | isolated QA symlink old→candidate→old; production untouched; real rollback can only be tested during approved deployment |

Sources: `/mnt/spot/ext/tmp/spot-p8-web-r03-20261010/{r03_final_root_browser.log,r03_browser_receipt.json,r03_root_stage_performance.json,r03_lifespan_on.log,workspace_capture/snapshot_manifest.json}` and prior R02 receipts.

### Performance sampling (not an SLA)

A repeated cold-request sample on exact root-owned release: Workspace cold **8.439 s**, warmed **0.005–0.006 s**; `/api/v3/live-root` **0.032 s**; history cold **1.072 s**, warmed **0.010 s**; staging RSS **197820 KiB** with lifespan OFF. Separate earlier source QA cold Workspace measured ~23.4 s. Thus **cold-start latency varies**, and the operator must accept post-cutover monitoring instead of treating this as a proven latency SLA. Root-release browser staging took **16.511 s for 36 combinations**.

### Runtime interaction boundary

Effective service fragment and **all four original drop-ins**:
- `90-canonical-presentation.conf`: `WorkingDirectory`, `PYTHONPATH`, current ExecStart, strict protection.
- `95-custom-signal-write.conf`: custom signal root/intake write-path.
- `96-account-performance-v2.conf`: account performance read-model environment (mode 0600; preserved).
- `97-focused-position-write.conf`: focused position data root/write-path.

Effective service: `User=` empty (root), `NoNewPrivileges=yes`, `PrivateTmp=yes`, `ProtectSystem=strict`, `ProtectHome=read-only`; loopback `127.0.0.1:8877`; `ReadWritePaths` includes the existing custom-signal intake and focused-position root. Do **not** chmod active shared venv, change these scope/write-path entries, or activate S8 trusted root during Web-only cutover.

## 3. Proposed controlled Web-only deployment (NOT AUTHORIZED / NOT RUN)

After explicit operator approval **for the exact SHA and the service plan**:

1. **Preflight fail-closed:** confirm PR/source identity, root-owned venv/release, 53 file manifest parity, app SHA, baseline `presentation/current` equals `b6d9700...`, service active on `127.0.0.1:8877`, root operator available, target drop-in unused and backup space sufficient.
2. **Backup, root-only:** record `systemctl cat`, `systemctl show` (including all four existing drop-ins), baseline symlink `readlink -f`, old unit override, target SHA/checksums, initial health/API receipts and service PID. No market/trading producer file changes.
3. **Minimal new systemd drop-in:** `98-p8-web-r03-trusted-runtime.conf`, with **only** the following `ExecStart` replacement (all preexisting unit/drop-in environments, isolation and write paths retained):

   ```ini
   [Service]
   ExecStart=
   ExecStart=/home/coin_screener_v4_0_0_rc1_1/presentation/trusted-web-venvs/193178f394036911d61d45efb8ad2b256afa468c/bin/python -m uvicorn spot_v4_web.app:app --host 127.0.0.1 --port 8877 --no-access-log
   ```

4. **Controlled cutover:** atomically point `presentation/current` to the approved root-owned `releases/795a8f...`, `systemctl daemon-reload`, then restart **only** `fresh-rotation-web.service`. A short Web HTTP interruption can occur; no zero-downtime claim. Do not touch Unified BS, Sonar, PAPER or other services.
5. **Production verification:** `ActiveState=active`, verified PID/executable trusted venv, `/health`/root/`/candidate` 200, nine coin history reads including RLC/LUMIA 200, real Workspace membership/as-of, GET-only P4 historical context with no actionable READY promotion, read/write semantics for existing manual Web features, browser checks and resource/freshness. Save receipts with timestamps and exact code SHA.
6. **Post-cutover monitoring:** focus cold Workspace latency, journal freshness, Web CPU/RSS, queue/response errors and focused observer continuity. No automatic PAPER promotion.

### Rollback if production smoke fails

While only the Web service has changed, atomically restore `presentation/current` to original `releases/b6d9700...`, restart **only Web**, recheck `/health`/`/candidate` and expected old history 404, record rollback receipt. **First try keeping the trusted Python override**, since both Web releases used the same pinned package versions. If the old Web cannot start on the trusted interpreter, inspect root operator backup and obtain explicit authorization before restoring the old interpreter override (it reopens the nonroot-writable root-execution security defect). Never silently revert trust or modify other services.

Rollback rehearsal has so far been **dummy symlink-only**, not a real production cutover/rollback. Real service restart is a change control boundary.

### 2026-10-10 operator preflight timeout correction

The operator's first approved deploy attempt **failed closed before cutover** when the old snapshot-backed `/health` exceeded the previous 8-second curl deadline. Forensic recheck confirmed unchanged old symlink/service/PID, no 98 override or deployment receipt, and later HTTP 200 / status FRESH. The old health implementation can retry source snapshot reads for roughly 18 seconds; the 8-second timeout is incompatible with that design. Exact reason for that individual stall remains unproven.

**Revised script hash above is mandatory**: `--preflight` now requires two consecutive JSON `status=FRESH` responses within bounded 30-second per-probe deadlines; 200/UPDATING does not pass. Root-owned stage smoke on revised script and actual connected VPS preflight PASS, while no production restart has occurred. See `docs/operations/P8_WEB_R03_PREFLIGHT_HEALTH_TIMEOUT_AND_SAFE_RETRY_20261010.md`. If another preflight fails, stop and investigate; do not force cutover.

## 3A. Operator authorization and executable control (same day, after source review)

Operator **conditionally approved controlled Web-only cutover** for source `795a8f571ffe66ce267432ee8cd6cab103c1815b` if the Web release gates pass. This approval does **not** waive the separate frozen S7 strict source-provenance failure or authorize any P6/S8, BS, Sonar, PAPER, BE or LIVE changes. All required **Web-specific** gates are PASS, including the release-root browser and 9-coin API; the **global full repo suite is not all PASS** (existing S7 failure).

The **post-approval cutover preflight script was actually dry-run on the VPS** with `--preflight` and returned:

```text
PASS_EXACT_SHA_PREFLIGHT
FINAL_STATUS=PASS_R03_DEPLOY_PREFLIGHT_NO_CUTOVER
```

The actual production smoke test embedded in the deploy script was extracted and replayed against a localhost Uvicorn instance started from the *exact root-owned release and trusted interpreter*, passing nine history GET checks and Workspace reconciliation. Independent rollback compatibility proved the old `b6d9700...` Web application can start and serve `/health`/`/candidate` from the **trusted** venv, with old historical endpoint 404.

**Privilege restriction:** SentinelX agent UID 994; both `sudo -n` and agent-provided `sudo:true` were explicitly denied. Therefore no Web production deployment was executed from this session. The user/operator must run the following exact command on the VPS:

```bash
sudo sh -c 'install -o root -g root -m 0700 /mnt/spot/ext/tmp/p8-web-r03-controlled-cutover-795a8f5.sh /root/p8-web-r03-controlled-cutover-795a8f5.sh && echo "6b9a42ff73b88c4e132d19ae9ee1e7fe942a2896c2e9fa69f9576092f89270a3  /root/p8-web-r03-controlled-cutover-795a8f5.sh" | sha256sum -c - && bash /root/p8-web-r03-controlled-cutover-795a8f5.sh --preflight && bash /root/p8-web-r03-controlled-cutover-795a8f5.sh --deploy'
```

Repo source script: `scripts/ops/p8_web_r03_controlled_web_only_cutover.sh`, SHA256 `6b9a42ff73b88c4e132d19ae9ee1e7fe942a2896c2e9fa69f9576092f89270a3` (script copied to `/root`, hash-checked *before root executes it*). It pins old/new symlinks, verifies release code and trusted site-packages nonroot-write denial and old health, backs up original four drop-ins under root-private `/root/p8-web-r03-deploy-backup.*`, adds only `98-p8-web-r03-trusted-runtime.conf`, atomically switches Web symlink and restarts only `fresh-rotation-web.service`. It checks service, /health, /candidate, 9 histories and actual current reconciliation, and automatically returns the Web symlink to old release with **trusted Python preserved** on any failed post-change check. It prints `PASS_R03_CONTROLLED_WEB_CUTOVER` only after smoke and records `/mnt/spot/ext/tmp/spot-p8-web-r03-20261010/r03_cutover_receipt.txt`.

The independent explicit **post-cutover rollback** script is `scripts/ops/p8_web_r03_manual_web_only_rollback.sh`, VPS copy `/mnt/spot/ext/tmp/p8-web-r03-manual-rollback-795a8f5.sh`, SHA256 `3e5cffa52ec4d8b0ec4e92fe5f33444554aab7d3113574605773923147719f64`. This has **not** run (production still old), and requires explicit `--rollback` root execution after any post-deploy fault.

No unattended deployment was scheduled. The old production release/service remains active until operator action and the root command result is verified. Short Web service interruption is possible during controlled restart; no zero downtime guarantee.

## 4. Remaining acceptance / signoff

- **Operator approval:** received, conditional on the Web-specific predeploy gates (all PASS). **Still required:** execution of the hash-verified root-only cutover command, then independent production acceptance and monitoring. No permission to merge or change trading systems implied.
- **Not done:** production deployment, real rollback exercise, production/browser smoke after release, long-duration performance monitoring.
- **Known independent blocker:** frozen S7 strict-source failure remains unresolved and **cannot** be waived for P6/S8 or trading-related changes. The Web-only predeploy evidence is not a trading full-suite PASS.
- **Git state:** PR #1063 remains Draft; source baseline is pinned independent of subsequent docs additions; no paid hosted CI invoked. No permission to merge implied.

```text
R03_EXACT_WEB_RELEASE_STAGE=PASS
R03_ROOT_INTERPRETER_TRUST=PASS
R03_9_COIN_API=9_OF_9_PASS
R03_BROWSER_FINAL_ROOT_SOURCE=36_OF_36_PASS
R03_LIFESPAN_SANDBOX=PASS
R03_ROLLBACK_REHEARSAL=SIMULATED_PASS
R03_PREDEPLOY_QA=PASS_WITH_MONITORING_CONDITIONS
R03_EXACT_DEPLOY_AUTHORIZATION=CONDITIONALLY_APPROVED_WEB_ONLY
R03_PRODUCTION_CUTOVER=NO
R03_ROOT_OPERATOR_EXECUTION=PENDING
P6_S8_MUTATION=NO
```

Change control: `SPOT_V4_P8_WEB_R03_EXACT_RELEASE_ACCEPTANCE_20261010`; `EXISTING_WEB_PRESENTATION`; no new canonical owner; rollback `b6d9700...`; exact deploy source SHA `795a8f...`; deployment receipt `NOT_DEPLOYED`; Web-only review/QA, not trading promotion.

## Final state superseding historical pending statements

```text
R03_PRODUCTION_DEPLOYMENT=PASS
R03_EXACT_SOURCE_SHA=795a8f571ffe66ce267432ee8cd6cab103c1815b
R03_PRODUCTION_BROWSER=36/36_PASS
R03_REAL_WORKSPACE_GET=38
R03_REAL_HISTORY_GET=54
R03_OBSERVER_CONTINUITY=PASS
R03_ROLLBACK_NEEDED=NO
R03_LONG_DURATION_MONITORING=NOT_PROVEN
R03_PR1063=DRAFT_UNMERGED
S7_INDEPENDENT_TEST_FAILURE=UNWAIVED
P6_S8_READY_PAPER_BE_LIVE_CHANGES=NO
```

The originally prepared deploy/root command is now **historical**; do not run it again against active release. For incidents, use the separately approved Web-only manual rollback procedure; retain the root backup. See final receipt document linked above.
