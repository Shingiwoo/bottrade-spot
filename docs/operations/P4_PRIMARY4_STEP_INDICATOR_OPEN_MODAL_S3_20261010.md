# P4 S3 — Primary-4 Sonar Evidence Steps and OPEN In-Page Modal (2026-10-10)

**Result:** `PASS_P4_S3_SOURCE_AND_STAGED_QA / PRODUCTION_CUTOVER=NO / USER_VISUAL_SIGNOFF=PENDING`.

**Exact Web source commit:** `0171365cdfd006fc2afb563c213387635edccd53`.

**Scope:** Existing `spot_v4_web/static/{index.html,app.css,app.js}` plus targeted layout/navigation tests. No new root page, app/service, producer, DB, scheduler, or analysis engine. Previously approved **four** Priority Candidates cards/WHY/BLOCKER/NEXT/WATCH/WAIT/READY/ARM ALERT remain unchanged in structure. Preview V4/user screenshot was used as **visual specification only**, not HTML implementation or market-data source.

## User-required progression rules

| User-visible Step | Strict observational evidence | Rejected |
| --- | --- | --- |
| STEP 1 · TERDETEKSI | Retained FAST Strength / Sonar Decision / Sonar Qualification evidence in the history coverage | Mere rank, WATCH, proximity, canonical pending alone, missing journal |
| STEP 2 · SETUP TERDETEKSI | `SONAR_DECISION` `ENTRY_DECISION_CHANGED` with decision ID and `to` in `BREAKOUT_CONFIRMATION`, `DIRECT_ENTRY`, `SECOND_LEG_ARMED` | WAIT_RECLAIM/WAIT_PULLBACK/WAIT_RETEST alone, missing decision ID, inferred chain |
| STEP 3 · RENCANA TERCATAT | `CANONICAL_PLAN` `CANONICAL_READY_EMITTED` **source event** with nonblank `opportunity_id + generation_id + signal_id + plan_hash` | `PLAN_PENDING`, initialization, an unrelated/incomplete tuple, CURRENT READY promotion |
| STEP BELUM TERVERIFIKASI | No supported evidence or history GET fails | Fabricated Step 1, placeholder BUY/READY |

**Step is an independent historical evidence indicator**, not a proof that all Step 1→2→3 records share an episode or that the coin currently qualifies for BUY. Displayed current disposition/status stays separate and unchanged.

The home Web only reads the existing `/api/v2/candidate-workspace/{symbol}/history` contract with `read_only=true`, `execution_effect=NONE`, `current_ready_authority=NONE`, and `historical_price_status=HISTORICAL_PRICE_UNAVAILABLE` verified for each packet. Source-specific SONAR_DECISION / CANONICAL_PLAN scans are capped at six 60-event pages each (360 events per source) and conservatively mark older uninspected evidence as partial. The fallback Step 1 uses actual FAST/Sonar coverage; absent evidence shows UNKNOWN, never a forced Step. Per-symbol read cache 120 seconds prevents repeated full scans every live-home refresh.

## Exact user navigation

```
Original Four Priority Candidates card
   + one Step evidence badge (independent of WATCH/WAIT/READY)
   + existing WHY / BLOCKER / NEXT and ARM ALERT unchanged
   OPEN  →  native dialog overlay on existing homepage
               symbol / USDT
               max 3 source-backed Sonar milestones
               conservative one-paragraph quick conclusion
               no same-episode assertion
               Detail → existing /candidate?symbol=<SAME_SYMBOL>&source=PRIMARY4
               Perbarui Data → read-only new journal + current Workspace context GET
                                not a full SOP v2.1/v2.2 trading analysis
               Escape / X / outside click → close
```

Modal uses the **same compactMilestones and compactConclusion source functions** copied from P4 S2 Candidate Workspace, maintaining the previously approved bounded UI style. If the verified Stage 2/3 proof was found in a source-specific older page, the modal displays that particular event instead of replacing it with latest unrelated PLAN_PENDING. Detailed raw history and chart 5M/15M/1H remain on the **existing** Candidate Workspace page, not recreated on the homepage.

## Verification — nonroot staging on VPS; exact source and actual production data

Staged Web `127.0.0.1:8898` using root-owned trusted Python executed as nonroot with `--lifespan off`; current production `127.0.0.1:8877` remained read-only. Browser and source QA:

| Gate | Verdict |
| --- | --- |
| 4 actual live Priority cards × desktop 1440 / 1200, tablet 768, mobile 390 | **4/4 browser viewport PASS** |
| Step text and badge, WHY/BLOCKER/NEXT, both existing buttons | PASS |
| OPEN opens native modal on same URL, Step 1/2/3 distinct from disposition | PASS |
| Detail navigates to existing Workspace with exact selected symbol | PASS |
| Modal max three milestones, one quick conclusion | PASS |
| Perbarui Data re-fetches read-only journal and current Workspace context | PASS |
| Escape modal closes without navigation | PASS |
| Browser JavaScript errors, page horizontal overflow | 0 |
| Negative source fixtures: no journal, detection only, PLAN_PENDING with complete IDs, READY missing plan_hash, wrong source, Sonar missing ID, valid setup, valid emitted READY, old READY/new pending, setup despite pending | **10/10 PASS** |
| Existing P1/P4 regression + new Step/modal contract | **84/84 PASS** |
| `node --check` and `git diff --check` | PASS |
| Producer/trading/READY/PAPER/BE/LIVE/root service changes | NONE |

**Real sampled candidates are not fixtures or permanent classifications.** Snapshot candidates changed while QA ran (e.g. RAY, VTHO, BEL, LAYER at one snapshot; RAY, CETUS, LAYER, BB at another). Step 3 on those candidates means **historical emitted plan evidence with exact event tuple**, never current READY or proof of a single causal journey. Do not present example CTK/ORCA/BEL/LAYER statuses from the user-supplied visual mock as live classifications.

### Before / after screenshot evidence

Private VPS QA directory `/mnt/spot/ext/tmp/spot-p4-step-modal-s3-20261010/` contains:
- `before-four-card-1440.jpg` vs `after-four-card-1440.jpg`
- `before-four-card-1200.jpg` vs `after-four-card-1200.jpg`
- `before-four-card-768.jpg` vs `after-four-card-768.jpg`
- `before-four-card-390.jpg` vs `after-four-card-390.jpg`
- `after-priority-modal-mobile-390.jpg`
- `qa_real.json`, `qa_real_final.log`, `qa_step_negative.json`, `qa_negative_final.log`, `regression_final.log`, scripts `qa_real.cjs`, `qa_negative.cjs`, `qa_capture.cjs`

Screenshots deliberately **not copied into the public Git repository** because they contain operator/live information. All results are QA **staging-only**; screenshots do not establish that production has changed.

## Production / work remaining

- Existing production remains R03 exact SHA `795a8f571ffe66ce267432ee8cd6cab103c1815b`; `fresh-rotation-web.service` left ACTIVE and FRESH. **No cutover, no restart, no root staging of S3**.
- PR #1065 is Draft, stacked on P4 Draft PR #1063, source SHA pinned independent of subsequent docs changes. S7 strict-source failure remains frozen/unwaived; P6/S8 and BS/Sonar producers unchanged.
- Remaining: operator compare before/after visual screenshots; final combined homepage/P4 final acceptance and exact-sha root-owned Web-only production release/rollback signoff in **next bounded session**. No implicit deployment authorization from earlier R03 because this is a different source SHA.
- **Potential bounded limitation:** historical scan checks at most 360 events/source; an older qualifying event beyond that may not be promoted to Step 2/3. The UI remains conservative and identifies incomplete provenance; this is preferable to a false progression.

```text
P4_S3_SOURCE_SHA=0171365cdfd006fc2afb563c213387635edccd53
P4_S3_PRIMARY4_LAYOUT=RETAINED
P4_S3_REAL_BROWSER=4/4_VIEWPORTS_PASS
P4_S3_NEGATIVE_CASES=10/10_PASS
P4_S3_TARGETED_REGRESSION=84/84_PASS
P4_S3_MODAL_DETAIL_ROUTING=PASS
P4_S3_CURRENT_READY_PROMOTION=NO
P4_S3_PRODUCTION_DEPLOYED=NO
P4_S3_S7_WAIVER=NO
```
