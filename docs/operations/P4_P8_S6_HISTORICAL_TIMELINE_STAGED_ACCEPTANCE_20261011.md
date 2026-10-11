# P4/P8 S6 — Historical Timeline Implementation & Staging Acceptance (2026-10-11)

**FINAL_STATUS=PASS_P4_P8_S6_SOURCE_AND_STAGED_BROWSER / ROOT_STAGE_PENDING / PRODUCTION_CUTOVER=NO**

## Canonical baseline and scope

- Prior audited source-contract handoff: `docs/operations/P4_P8_SESSION1_SOURCE_CONTRACT_MBL_STRK_CHIP_20261011.md`.
- **Exact executable Web source commit:** `d664c3428b4a3a5be096d33f5d6ea4ae2ae645be`.
- **Active production baseline:** `bfe8d3f3294b5b4186daf2ec3e7660015ab85abd` (P2/P3 S5, active/FRESH/NONE at session). No production mutation.
- PR #1065 `fix/spot-p1-home-compact-trio-20261010` remains Draft/unmerged. Do not merge stacked #1057/#1058/#1060/#1063 for this patch or waive frozen S7.
- Scope: `spot_v4_web/static/{app.js,app.css,index.html,candidate-workspace.js,candidate-workspace.css,candidate.html}` only, with regression test assertions adapted to the new static cache version. **53 Web code paths**, exactly **6 static deltas**, `spot_v4_web/app.py` and prior compiled backend bytecode remain unchanged.
- No scanner, engine, DB, scheduler, new page, Sonar decision owner, BS READY owner, PAPER, BE, LIVE or actual order operation. Source actions are GET-only.

## Implemented S6

1. Existing four Priority Candidate cards/STEP badges unchanged. Existing `OPEN → compact Sonar modal → Detail → Candidate Workspace` retained.
2. On the existing root modal and Workspace compact summary, **EVENT 1–3** are explicitly chronological **selected historical events**. Badge `STEP 1/2/3` retains its earlier meaning as **historical evidence stage**, not the event ordinal, current canonical readiness, or proof of a single causal episode.
3. Up to three events are chosen from a **bounded read API page** by meaningful source-backed status changes; latest Sonar status is preserved even if transition is unchanged (STRK `WAIT_RECLAIM→WAIT_RECLAIM`). Older historical `DIRECT_ENTRY` shadow remains historical (CHIP) and does not become BUY. Only shown event times are labeled `Asia/Jakarta` to minute (`WIB`) and preserve original event UTC in expandable technical metadata.
4. Read-only source/status labels, from→to, and source-local identity surfaced; separate source events clearly marked `UNLINKED ACROSS SOURCES`. No symbol/timestamp-only cross-episode joins, no constructed Sonar→Generation link.
5. Event T0 price is **`HARGA T0 DATA_UNAVAILABLE`** on current read-model because six journals and the existing projector do not contain verified event price. A future read-model would have to introduce properly authenticated historical as-of prices; no generic current price, future max/high, or user audit price may be backfilled as T0.
6. Candidate Workspace Detail modal orders **only loaded** bounded journal pages chronologically oldest→newest; loading older events via existing `Event sebelumnya` pagination re-sorts the visible rows, re-numbers `EVENT 1…N`, preserves source filter, and never unbounded-scans new sources. Shows reason if a `WAIT_*` status says what is awaited, but states **detailed blocker DATA_UNAVAILABLE** when journal does not contain a causal WHY.
7. Primary home modal adds **CURRENT BS** separate from historical timeline by GET-only existing Candidate Workspace context. Validates symbol, `decision_authority=NONE`, `execution_effect=NONE`, source `FRESH` timestamp age <=300s; otherwise `RECHECK_REQUIRED`. `current_plan=AVAILABLE` is explicitly labeled **availability ≠ READY**. Canonical READY/PAPER is never inferred from this historical page.
8. No change to existing chart adapter, BS condition/policy, operator-defined alerts, P2/P3 six-column Decision Board, P4 Sonar source, S4 Alert/Focused/Movers, or BE.

## Acceptance fixtures (WIB, time-window-specific facts verified by prior source audit)

| Fixture | Accepted chronology | Trade authority |
| --- | --- | --- |
| MBLUSDT | 10 Oct 12:21:13 Qualification `WAIT_RECLAIM→BREAKOUT_CONFIRMATION`; 12:21:14 Sonar `WAIT_RECLAIM→WAIT_RETEST` | Separate source evidence; no inferred READY |
| STRKUSDT | 10 Oct 21:28:02 FAST episode OPENED; 21:28:12 Sonar `WAIT_RECLAIM→WAIT_RECLAIM`; 21:29:59 Canonical Plan PENDING | Cannot connect FAST→Generation without exact source IDs; PENDING not READY |
| CHIPUSDT | 11 Oct 00:31 BREAKOUT_CONFIRMATION, 00:33:13 Sonar DIRECT_ENTRY shadow, 00:35:15 Sonar WAIT_RETEST | DIRECT_ENTRY not canonical READY or PAPER |

The fixture browser tests inject deterministic read-model rows **only into browser evaluation**, never the backend or live production. Separate GET-only staging browser checks use existing real market and journal sources (no mock API or fixture overlays). No profit/performance claims follow from these sequences.

## Regression, safety and browser QA

- **346/346 tests PASS** across relevant Candidate Workspace/P4, P1/P2/P3, S4 trio, live UI, market movers and Macro P1 integration. Latest full suite was before a CSS-only mobile EVENT text adjustment; all targeted runtime browsers were repeated after it and PASS. Both JS syntax checks + `git diff --check` PASS.
- Browser baseline from running S5 production on `127.0.0.1:8877` **4/4** widths at 1440/1200/768/390: when loading 80 historical rows via existing pagination the visible order was not chronological.
- Browser patched from an **ephemeral staged Uvicorn** on `127.0.0.1:8898`, trusted root-owned interpreter, nonproduction Git worktree, `--lifespan off`: **4/4 PASS** 1440/1200/768/390. 80 visible historical events ordered oldest→newest, ordinal 1..80 sequential, 40-row Sonar filtered selection retained, max 3 compact events, WIB minutes/T0 unavailable, expanded technical metadata, source badge, Escape close, no JavaScript errors/global overflow. Three actual MBL/STRK/CHIP root modals PASS. Deterministic three-fixture chronological current-READY negative tests PASS. Ephemeral server stopped after browser runs.
- Screenshots, frozen test script and receipts **private on VPS**: `/mnt/spot/ext/tmp/spot-p4-p8-timeline-s6-20261011/{before,after}-compact-{1440,1200,768,390}.png`, `after-home-modal-1440.png`, `before-browser-receipt.json`, `after-browser-receipt.json`, `after-browser-release.log`, `broad_final.log`. Inspect 1440 and 390 screenshots confirmed readable layout. Do not commit live read-model snapshots to public Git.
- HTTP API history contract and indexer backend entirely unchanged; existing six journal allowlist, 32 MiB/3000 event retention per source, bounded offset/limit remain valid.

## Reviewed stage-only root script (operator execution pending)

Source script `scripts/ops/p4_p8_s6_historical_timeline_root_stage_20261011.sh` is adapted from previously audited S5 root-only stage and pins exact source S6 plus baseline S5. It requires root, simultaneous deploy lock checks, two-step source ownership/ACL and FRESH service guard, compares all 53 source paths to baseline with **exactly six** SHA256 static deltas, copies the root-owned release, verifies exact closure/hash/backend app and pinned bytecode, imports under trusted Web Python, and **does not change production symlink or restart Web**.

- **Source SHA:** `d664c3428b4a3a5be096d33f5d6ea4ae2ae645be`.
- **Baseline:** `bfe8d3f3294b5b4186daf2ec3e7660015ab85abd`.
- **Script SHA256:** `c150ac005e5f52de2b6f1eb36533d505c4a19d2ddcb3b788215e810591fe24c7`.
- `bash -n`: PASS; nonroot execution blocked as expected `ROOT_REQUIRED`; separately executed **read-only embedded source parity**: `PASS_P4_P8_S6_SIX_PINNED_WEB_ASSETS_53_CLOSURE_BACKEND_UNCHANGED`.

Stage-only operator command (no parallel Web deploy):

```bash
sudo sh -c 'install -o root -g root -m 0700 /mnt/spot/ext/tmp/spot-p1-home-compact-trio-20261010/source/scripts/ops/p4_p8_s6_historical_timeline_root_stage_20261011.sh /root/p4_p8_s6_historical_timeline_root_stage_20261011.sh && echo "c150ac005e5f52de2b6f1eb36533d505c4a19d2ddcb3b788215e810591fe24c7  /root/p4_p8_s6_historical_timeline_root_stage_20261011.sh" | sha256sum -c - && bash /root/p4_p8_s6_historical_timeline_root_stage_20261011.sh --stage-only'
```

Expected `FINAL_STATUS=PASS_P4_P8_S6_ROOT_STAGED_NO_CUTOVER`, `SOURCE_GIT_SHA=d664c342...`, production still S5, `DEPLOYMENT=NO`, `SERVICE_RESTART=NO`.

## Remaining roadmap steps

1. Operator root-stage S6 via command and send output; independent full root-staged release audit, GET-only nine history/API smoke, four-viewport screenshot and rollback preflight.
2. Review exact-SHA **new** Web-only controlled cutover/rollback script from S5 to S6; only execute once root release integrity, browser QA, trusted Python/ACL, dual FRESH old health and rollback checks all PASS. Do not reuse old S5 cutover script or deploy Web source directly from writable nonroot Git tree.
3. P4/P8 **Current Manual Entry Review**, separate session max20min: current price with source/freshness, existing chart closed 5M/15M/1H if verified, flow/RS, BTC/USDT.D, WHY/BLOCKER/NEXT, room to supply if data valid, `RECHECK_REQUIRED` and `DATA_UNAVAILABLE` when not. Refresh GET vs manual review explicit; never BUY/SL/TP fabrication.
4. Preserve production P2/P3 S5 Board, P4 Step cards, S4 trio, P6/S8 frozen controls, and canonical READY/PAPER Chat B authority.

```text
P4_P8_S6_SOURCE_AND_SCOPED_REGRESSION=346/346_PASS
P4_P8_S6_BROWSER_4_WIDTHS=PASS
P4_P8_S6_FIXTURE_MBL_STRK_CHIP=PASS
P4_P8_S6_TESTED_LIVE_BACKEND_MUTATION=NO
P4_P8_S6_ROOT_STAGE=PENDING_OPERATOR
P4_P8_S6_PRODUCTION_CUTOVER=NO
CURRENT_WEB_SOURCE=bfe8d3f3294b5b4186daf2ec3e7660015ab85abd
```
