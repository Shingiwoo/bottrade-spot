# P8-WEB-R03 — Independent Staging QA & Reconciliation Fix (2026-10-10)

**Status:** `WEB_SOURCE_QA_PASS / REVISED_ROOT_STAGE_PENDING / NO_CUTOVER`  
**Repo / PR:** `Shingiwoo/bottrade-spot` / Draft #1063  
**Trading:** NO CHANGE (BS / Sonar / READY / PAPER / Telegram / BE / LIVE / S8 / S7 frozen)

## 1. Verified trusted base remains isolated

Operator root bootstrap from the previous R03 session returned `PASS_TRUSTED_WEB_IMPORT`, `PASS_ROOT_OWNERSHIP_NO_GROUP_OTHER_WRITE`, `FINAL_STATUS=PASS_R03_ROOT_STAGED_NO_CUTOVER`. Independently verified:
- Root-owned release: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/193178f394036911d61d45efb8ad2b256afa468c`.
- Root-owned pinned virtualenv: `/home/coin_screener_v4_0_0_rc1_1/presentation/trusted-web-venvs/193178f394036911d61d45efb8ad2b256afa468c`; `pip check` PASS.
- `fresh-rotation-web.service` still active using the **old nonroot-writable Python venv** until a separately approved cutover. `presentation/current` still points at `b6d970054fa7012ebe23d7b2bb9a1a2232fb5277`.
- Trust of the unused stage does **not** imply the active root-run service has been remediated.

## 2. Staging API verified before source correction

Using the exact root-owned staged Web release `193178f...` and trusted virtualenv, temporary localhost `127.0.0.1:8898` with Uvicorn lifespan OFF (no Web observer thread):
- Nine live-journal history endpoint requests `200/200`: MAGIC 2,115; KAIA 918; BAT 1,445; ZK 1,248; RLC 2,318; PIXEL 816; C98 1,194; ALT 309; LUMIA 560 retained events at test time.
- Historical price unverified; current READY authority NONE; cross-source link FALSE; read-only TRUE; six allowlisted sources.
- Invalid filter, unbounded limit/offset => 3 HTTP 400; high bounded offset returned empty.
- Sequential nine-query sample about 10.63 seconds, including first query 1.72 seconds. These are measurements, not a declared universal SLA.
- Receipt: `/mnt/spot/ext/tmp/spot-p8-web-r03-20261010/r03_staged_9_coin_api.json`.

**New defect found:** The real `candidate_workspace_context` GET did not emit `bs.current_reconciliation_member` or `bs.current_reconciliation_evaluated_at`, though the frontend requires them and P4-S03 recorded browser fixtures contained them. Thus production would say `CURRENT MEMBERSHIP UNVERIFIED` rather than report real current-vs-historical membership. The helper `_p4_reconciliation_current_membership` existed but was not wired to the actual route. This is a **release blocker**, not a reason to waive S7.

## 3. Targeted source correction and genuine staged QA

The existing `spot_v4_web/app.py` now exposes membership from the snapshot's exact `candidate_reconciliation.rows` and its `evaluated_at` timestamp. Missing/malformed reconciliation remains UNKNOWN, never treated as FALSE or actionable READY. No trading-producer logic changes.

**Reviewed new Web source SHA**: `795a8f571ffe66ce267432ee8cd6cab103c1815b`  
**Updated app.py SHA256**: `7e0c8255fba0cb25aa7f12d354902ae15ffb92571536784d87e7e0431061aa62`  
**Git blob**: `131c07c749d3c48e9aef98b6f55ce7022bc08a09`

Evidence from an isolated nonroot Git worktree at that exact commit, importing dependencies from the already trusted root-owned venv:
- Targeted Web/history/asset tests: **17/17 PASS**, including the new actual Workspace GET contract test.
- Captured nine real source-derived Workspace GET JSON responses at `2026-10-10T09:21:48Z` (not synthetic fixtures); membership: MAGIC/KAIA/BAT/ZK/PIXEL/C98/LUMIA TRUE, RLC/ALT FALSE; all have as-of timestamps and remained read-only.
- Chromium: **36/36 PASS** (9 symbols × 1440/1200/768/390); 54 actual staged historical GETs, zero browser JS errors, zero failed history GETs, zero non-GET attempts, no document horizontal overflow; RLC/LUMIA historical pagination, source filter and manual reanalysis dialog checked.
- Browser QA uses real staged HTML/assets/history, recorded **real API capture from this staging source** for Workspace context, and intentionally blocks unrelated APIs/external requests. It is **not** full unrestricted end-to-end production or a test of live writer routes.
- Receipts: `/mnt/spot/ext/tmp/spot-p8-web-r03-20261010/{r03_targeted_pytest.log,r03_browser.log,r03_browser_receipt.json,workspace_capture/snapshot_manifest.json}`.
- First cold Workspace capture took ~23.4 seconds; subsequent nine-symbol context reads were much faster. Record this for performance review before cutover; it is not a universal percentile. Browser acceptance itself took ~18.3 seconds.

## 4. Rollback and immutable staging gate

A dummy symlink under the isolated QA directory was atomically switched previous→candidate→previous and verified, while `presentation/current` was checked unchanged and service stayed active. **This is rollback-link simulation, not a real production rollback drill.**

Because the code fix happened **after** the first root bootstrap, the root-owned `193178f...` release remains outdated. It is **not eligible for cutover**. The updated exact source `795a8f...` has passed source/staging QA but **has not** been provisioned as a root-owned release yet.

Prepare-only helper, in this PR:
`scripts/ops/p8_web_r03_stage_reviewed_fix.sh`

Matching VPS operator script:
`/mnt/spot/ext/tmp/p8-web-r03-revised-source-stage-795a8f5.sh`

Verified script SHA256: `c2db1e4c76d6a7863b6be94f13108d3bf848c68748f2ec070ec8f17045bd590c`. Root helper checks the exact app bytes and Git blob, compares all 53 Web files against the already trusted staged base (only app.py may change), validates post-copy SHA to avoid a race, reuses trusted Web venv, and installs a new **root-owned unused** release at:
`/home/coin_screener_v4_0_0_rc1_1/presentation/releases/795a8f571ffe66ce267432ee8cd6cab103c1815b`.

### Privileged prep (operator, NOT YET EXECUTED)

```bash
sudo sh -c 'install -o root -g root -m 0700 /mnt/spot/ext/tmp/p8-web-r03-revised-source-stage-795a8f5.sh /root/p8-web-r03-revised-source-stage-795a8f5.sh && echo "c2db1e4c76d6a7863b6be94f13108d3bf848c68748f2ec070ec8f17045bd590c  /root/p8-web-r03-revised-source-stage-795a8f5.sh" | sha256sum -c - && bash /root/p8-web-r03-revised-source-stage-795a8f5.sh'
```

The above does not change the active venv, production symlink, any systemd unit, any trader owner, or any order endpoint. **Cutover is still forbidden.**

## 5. Outstanding acceptance gates

- After privileged prep, independently audit the new root-owned source SHA/file parity and trusted interpreter chain; ensure no symlink or ACL introduces nonroot code write.
- Review first cold Workspace request performance, browser refresh and resource/freshness; check full Web drop-in and allowed Web write-path behaviors.
- Run actual rollback procedure safety review (no real cutover until separate operator sign-off); define deployment unit override/traffic impact and exact backup.
- Obtain **separate explicit approval of deploy SHA `795a8f...` and cutover plan** before switching `presentation/current`, altering service ExecStart or restarting Web.
- Keep Draft PR #1063 and frozen S7 separate. No S8-2, Sonar continuity or PAPER changes during Web session. No paid Actions requested.

### Current verdict

```text
R03_TRUSTED_BASE_ENV=PASS_STAGED_NO_CUTOVER
R03_OLD_WEB_RELEASE=SUPERSEDED_BEFORE_CUTOVER
R03_9_COIN_HISTORY_API=9/9_PASS
R03_RECONCILIATION_API_DEFECT=REPAIRED_SOURCE_ONLY
R03_TARGETED_TESTS=17/17_PASS
R03_BROWSER_STAGED=36/36_PASS
R03_REVISED_ROOT_STAGE=PENDING
R03_PRODUCTION_CUTOVER=NO
R03_EXACT_SHA_DEPLOY_APPROVAL=PENDING
FROZEN_S7_WAIVER=NO
P6_S8_TRUSTED_CODE_ROOT_CHANGE=NO
```

Change control: `SPOT_V4_P8_WEB_R03_RECONCILIATION_HANDOFF_FIX_20261010`; owner existing P8 Web presentation; backward-compatible GET read-model response field repair only; no authority changes; source unit/isolated browser holdout PASS; runtime deploy NO; rollback target `b6d9700...`; permanent docs updated in PR.
