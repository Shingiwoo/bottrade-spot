**SUPERSEDED 2026-10-10:** A concurrent Git Macro Health UI release `432eac...` became production after this document was written. The below root staging command targeting `bf16816...` / R03 baseline MUST NOT be run. See `docs/operations/P4_WEB_CONCURRENT_MACRO_HEALTH_CUTOVER_BLOCK_20261010.md` for current merged source `3d9b57a...`, 321/321 QA, and root trust gate.

# P1/P4 Combined Web UI — Final Predeploy Visual Acceptance and Root-Stage Gate (2026-10-10)

**Final staging acceptance:** `PASS_P1_P4_FINAL_COMBINED_STAGING_QA / EXACT_WEB_SOURCE_BF16816 / ROOT_STAGE_OPERATOR_PENDING / PRODUCTION_R03_UNCHANGED`. Visual screenshots reviewed directly against the user Library Preview V4. Approval of a future production cutover is a separate gate.

**Final application source SHA:** `bf16816b4c8df8f9f28926bfd076895eac61bb6b`.

**Repo:** `Shingiwoo/bottrade-spot` Draft PR #1065, stacked on existing Draft P4 PR #1063. Subsequent ops/docs commits are separate from the exact **application source** SHA.

## Scope / source trust

Production Web remains `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/795a8f571ffe66ce267432ee8cd6cab103c1815b` with trusted root-owned Python from `presentation/trusted-web-venvs/193178f394036911d61d45efb8ad2b256afa468c/bin/python`. The UI source changes exactly six existing files relative to current Web root release (53 file path closure), with **no Python backend change**:

```
spot_v4_web/static/index.html
spot_v4_web/static/app.css
spot_v4_web/static/app.js
spot_v4_web/static/candidate.html
spot_v4_web/static/candidate-workspace.css
spot_v4_web/static/candidate-workspace.js
```

**Important correction during final QA:** The Candidate Workspace was still referencing the previous global `app.css?v=spot-live-ui-p3-s14-20261010` while homepage used `app.css?v=spot-p4-step-modal-20261010-s3`. Fixed the existing Candidate Workspace stylesheet URL to the same key as homepage, and synchronized old *test cache-version assertions* and copy optional-chaining assertion without altering backend/consumer authority. Superseded source SHA `0171365...` is **not** the approved stage target. New exact Web source SHA is **`bf16816...`**.

## Explicitly reviewed source document

`BOTTRADE_SPOT_Trading_Lane_UI_Design_Preview_V4_2026-10-09.html` from user Library: **visual/layout reference only**, not applied as source code, data, backend fixture, Binance price feed, or trading signal. The actual staged Web screenshots were visually inspected against reference and user corrections.

## Product/UX acceptance matrix (source staging)

| Item | Result | Caveat |
| --- | --- | --- |
| Three panels: Live Alerts, Focused Positions, Market Movers | Desktop same height, side by side | Tablet/mobile stack responsively |
| Market Movers Top 10 Gainers + Top 10 Losers | All 10 each visible, no internal scroll | Never pad missing data; real API |
| Movers per-coin copy + both Copy All | Present and clipboard-tested on real browser | Both sides retained |
| Movers data 1H / 4H / 24H | Columns and ranking horizon buttons retained | Δ Rank and State removed only from DOM |
| Live Alert | Single Keterangan column | Existing server-authority semantics |
| Focused Positions | Keterangan + Action | Existing manual Edit/Stop retained; no POST invoked during QA |
| Four Primary Candidate cards | **No redesign**; original WHY / BLOCKER / NEXT / ARM ALERT / OPEN | Step is *additional* label |
| STEP 1 / 2 / 3 | Source-history driven; no ranking/WATCH/WAIT/READY proxy | Unknown if evidence unverified; no fabricated causal linkage |
| STEP 3 | Only exact-source `CANONICAL_READY_EMITTED` with 4 identity fields | `PLAN_PENDING` never counts as emitted READY |
| OPEN | Native in-page modal on homepage | No page navigation on OPEN |
| Modal | At most three milestones + conservative conclusion | Old/new Sonar/Plan events not falsely joined |
| Detail | Same-symbol existing `/candidate` page | Full charts, Sonar/FAST/plan detail preserved |
| Candidate Workspace | At most 3 history milestones on main view | Full raw journal / source filter / pagination in second modal |
| Perbarui Data | Existing data refresh; current Workspace context fetched where applicable | Does not claim SOP v2.1/2.2 entry analysis |
| Historical detection price | Unavailable unless verified provenance | No synthetic prices or BUY/READY signals |
| UI screenshots | Before/after of root cards 1440/1200/768/390 and separate mobile dialog; history MAGIC four before/after pairs and mobile detail | VPS private operator data; not public Git |

### Tested and retested gates

- Previously staged P1: equal-height desktop, 10+10 movers, clipboard and sorting, 4/4 viewport PASS.
- Previously staged P4 S2: 7 actual coins × 4 widths = **28/28** browser PASS; 3 source/identity edge cases PASS.
- Previously staged P4 S3: 4 widths, OPEN→modal→Detail→same-symbol Workspace PASS; 10 negative Step identity cases PASS.
- **Expanded Web regression** on final cache-parity source: **319/319 PASS**, covering 13 Candidate Workspace test files, final UI, primary cards, P4 exact identity, focused positions and mover UI. First expanded run `302 PASS / 17 FAIL` due to legacy pinned asset expectations/copy optional chaining; after real shared stylesheet fix and updated test contracts `319 PASS`. No S7 waiver, no full repo-wide trading regression claim.
- Browser QA on final `bf16816...` code: **PASS on the final `bf16816...` source** (see receipts below). No production cutover.

## Privileged staging plan (stage ONLY, no restart)

Reviewed script `scripts/ops/p4_s3_stage_exact_root_release.sh` pins **six SHA256 source hashes** against Git commit `bf16816...` and compares all 53 Web files to the running root-owned baseline. It copies prior root release into root-owned temp directory, replaces exactly six assets, rechecks exact closure hashes, imports using trusted Python, and atomically renames the completed **root-only release directory** to `presentation/releases/bf16816...`. It explicitly refuses to change `presentation/current`, does not call `systemctl restart` or modify existing 90/95/96/97/98 drop-ins, and does not mutate BS/Sonar/READY/PAPER/BE/LIVE.

Source file in operator staging:
`/mnt/spot/ext/tmp/p8-web-final-stage-bf16816.sh`

**Script sha256:** `8839bee51816173ff82c316b48532dc360e8cdff8c8f8f5c7c4eee4cf160b96d`.

The agent cannot `sudo` or modify root-owned release directory. **Operator action required** if a privileged root stage is approved:

```bash
sudo sh -c 'install -o root -g root -m 0700 /mnt/spot/ext/tmp/p8-web-final-stage-bf16816.sh /root/p8-web-final-stage-bf16816.sh && echo "8839bee51816173ff82c316b48532dc360e8cdff8c8f8f5c7c4eee4cf160b96d  /root/p8-web-final-stage-bf16816.sh" | sha256sum -c - && bash /root/p8-web-final-stage-bf16816.sh --stage'
```

Expected `FINAL_STATUS=PASS_P4_S3_ROOT_STAGED_NO_CUTOVER`. This is **not a deployment command**. Production remains R03 until reviewed root source and browser acceptance, explicit separate exact-SHA cutover approval, and a prepared Web-only rollback. Never point `presentation/current` to `bf16816...` solely on the strength of this stage.

## Risk, limitations, deferred tasks

- Root script is **only shell-validated and source hash manifest reviewed** so far; root staging has not occurred. Require actual operator run and independent post-stage hash/security, static GET, lifespan, browser regression before any cutover.
- Production live availability cannot be inferred from staging fixtures; all values stay sourced from real BS/Sonar/history API.
- Primary-4 historical scanning is bounded to 360 source-specific retained journal events per source. Unknown older evidence may not be promoted to Step 2/3; this is fail-closed.
- Independent frozen S7 strict-source failure stays unwaived; P6/S8 trusted-root activation/BS trade-plan producer remain out of scope.
- Browser QA does not submit any manual ARM ALERT/Focused Stop/Edit operations; their write semantics must stay as currently deployed.

**Final status at creation:**

```text
P1_P4_FINAL_APPLICATION_SOURCE_SHA=bf16816b4c8df8f9f28926bfd076895eac61bb6b
P1_P4_WEB_CLOSURE=53_PATHS_6_ASSETS_CHANGED
P1_P4_UI_FOUR_PRIMARY_CARDS=UNCHANGED_LAYOUT
P1_P4_BROAD_WEB_REGRESSION=319_OF_319_PASS
P1_P4_BROWSER_FINAL_SHA_RERUN=PASS_P1_4_P4S2_28_P4S3_4
P1_P4_ROOT_STAGE=PENDING_OPERATOR_ACTION
P1_P4_PRODUCTION_CUTOVER=NO
P1_P4_PRODUCTION_R03=795a8f571ffe66ce267432ee8cd6cab103c1815b
P6_S8_READY_PAPER_BE_LIVE_MUTATION=NO
```

## Final verified receipts (supersedes any earlier pending checkpoint in this document)

- Verified at **2026-10-10T12:27:47Z** on control-plane VPS.
- Full related Web regression: **319/319 PASS** (`/mnt/spot/ext/tmp/spot-p4-step-modal-s3-20261010/web_broad_regression_v3.log`).
- Final exact-source browser: P1 **4/4**, P4 S2 seven coins × four widths **28/28**, P4 S3 real four Priority cards × four widths **4/4**, no page JS errors in these scripted checks.
- Browser logs: `combined_final_p1.log`, `combined_final_p4_s2.log`, `combined_final_step_open.log` under `/mnt/spot/ext/tmp/spot-p4-step-modal-s3-20261010/`.
- Verified closure: **53 paths exactly equal**, **six changed static Web assets** versus production R03, no Python backend delta.
- `presentation/current` continues to resolve to production source `795a8f571ffe66ce267432ee8cd6cab103c1815b`; `fresh-rotation-web.service=active`, PID `1142073`, `/health=FRESH`, no stage 8898 listener left, new root release absent.
- Root-stage helper SHA256 `8839bee51816173ff82c316b48532dc360e8cdff8c8f5c7c4eee4cf160b96d` syntax validated; **operator root execution still required**. Not a Web deployment.
- **Remaining:** operator root stage of final six-asset release, final root-owned predeploy QA, operator exact SHA Web-only cutover approval, controlled production smoke + rollback receipt. No implicit permission to start trading.
