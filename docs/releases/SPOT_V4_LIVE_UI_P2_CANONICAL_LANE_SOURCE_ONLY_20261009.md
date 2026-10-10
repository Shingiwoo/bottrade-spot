# Spot Live UI P2 — Canonical Lane filter (source-only, stacked after P1)
Date: 2026-10-09 WIB.

## Provenance / evidence
- Parent PR #1057 (P1) is Draft, base of P2 branch; no P1 browser QA / Web runtime cutover accepted yet.
- Git main as inspected: `89c1f33ddfb54557c859159d33e94d76ef935e85`; production Web release remains `60bf3dc2e23f54352fd09861ca9d532a31e82ce1`.
- Read-only runtime inspection of `spot_v4_canonical_bs_plan_ready_v1/latest.json`: 73 canonical contexts; seven rows with explicit Lane FAST, exact opportunity+generation, `authority_mode=CANONICAL_ACTIVE`, and `decision_authority=SPOT_V4_CANONICAL_BS_PLAN_READY_V1` (sample snapshot only).
- Candidate Reconciliation current root had 82 rows and did not project Lane; prior 10 rotation candidates only sample, not all 73 contexts. No cross-cohort division.
- Source authority: `docs/canonical/sectors/LANE_STRATEGY.md` (exact-generation Lane; Strategy/Profile null unless promoted). Existing `HOLD` refers to operator urgency, not SWING.

## Source-only change
1. Add `canonical_lane` and `canonical_lane_source` to existing `candidate_reconciliation.rows` only when currently listed Unified opportunity matches exact active canonical BS context by opportunity ID, symbol, generation ID, authority and non-shadow flags. If generation is overwritten/mismatched, lane is null. No new route, producer, sidecar or timer.
2. Board selector uses `decisionLane=ALL|FAST|MEDIUM|SWING`, displaying SCALPING / DAY TRADING / SWING TRADING as human aliases only. Legacy internal `decisionMode` remains urgency/horizon for expected-start ranking, not Lane. No HOLD or ROTATION Lane.
3. Rotation candidate to reconciliation link requires exact `opportunity_id` plus symbol and verified provenance; no symbol-only lane enrichment. READY Lane uses exact plan `opportunity_id`+`generation_id`. Null Lane shown as BELUM TERKLASIFIKASI under ALL; lane-specific empty filter never pads.
4. No change to `ENTRY NOW` authority, market quote freshness, action filter, Strategy/Profile, or Candidate Detail. Those remain P3 and are NOT claimed complete.

## Gate, test, rollback
- P2 is stacked source-only behind unaccepted P1. Browser/visual tests pending; P0/P1 acceptance remains independent and mandatory.
- QA exact checkout `4ec0463d1314e48080529d878b430f8ea763e947`: Python compile PASS; Node syntax PASS; **51/51 parameterless deterministic tests PASS** across seven relevant test files (including P2 negative Lane identity/authority tests). No full pytest or browser visual acceptance; production unchanged.
- No source deployed, no restart. Rollback = close/drop P2 branch without impact to P1 or production.
- READY/PAPER/Telegram/BE/LIVE mutations = NO.
- NEXT = P1 visual acceptance; P2 deterministic negative suite & source QA; P3 exact READY+price freshness after P2 acceptance.

## Follow-up verification — 2026-10-09 (separate read-only QA snapshot)
- Current source reconciliation replay at QA: 72 Unified opportunities, 72 canonical contexts, 72 reconciled rows, 4 **exact** verified FAST lanes (CGPT, CRV, MIRA, PROM). None were inferred from horizon and zero untrusted source flags. This is a different cycle from earlier 73/7 and not a conversion rate.
- Existing production `/api/v3/live-root` snapshot: 83 reconciliation rows, 10 Rotation candidates, 20 early evidence candidates, 0 READY. Before P2, board only rendered Rotation and early; therefore valid current BS WAIT Lane rows outside Top-10 could be absent.
- Repair: project **only** exact canonical WAIT rows absent from current board, keyed by opportunity+generation, while refusing colliding symbol records, active OPEN and historical/old READY. They appear as `WAIT` with existing BS Why/Next, without fabricated entry/SL/TP or executable action. Candidate click links to existing Workspace with exact opportunity ID.
- Test added for out-of-Rotation canonical WAIT, empty Lane, historical READY exclusion and zero synthetic ENTRY.
- Regression at `c7dd3f08a0f3ab6fd5158e3c8249c297e9cfec31`: Python compile PASS; Node syntax PASS; **52/52 parameterless deterministic tests PASS**, seven suites. This is *not* a full pytest run and not browser visual acceptance.
- Browser 1440/1200/768/390 still `VISUAL_NOT_RUN` (no installed headless browser on control-plane host). No staging or deploy; P1 and P2 remain Draft.

## QA receipt extension — 2026-10-09 04:17 UTC
- In disposable non-production QA worktree with isolated disposable pytest dependency, **actual `python3 -m pytest -q` passed 52/52** across P1/P2/FUI2B/Reconciliation K1/K2/FPI6/WIB Macro compact suites at source SHA `8528b3a0d25722d6efc74a22184963fb4d908661`. Previously these tests used only a parameterless runner; now pytest confirms they also pass under actual collection. `git diff --check origin/main...HEAD` PASS.
- Two additional runbook suites were attempted and **not accepted**: SEB3 fixture imports `adapter.py` as an isolated module despite relative imports; Web filter cohort suite requires FastAPI missing from QA system/venv. Both errored during collection, **not** counted as PASS. No production deps changed. Full broad regression still PENDING.
- Read-only production smoke at 2026-10-09T04:17Z: all seven preserved routes HTTP 200; compact Live root HTTP 200, 328869 bytes; Web service and BS/PAPER timers active. Production remains `60bf3dc2e23f54352fd09861ca9d532a31e82ce1`; this validates unchanged live baseline, **not** P2 cutover.
- VISUAL_NOT_RUN (desktop/tablet/mobile). Merge, staging and deploy remain blocked pending P1 then P2 acceptance. No trading mutation.

### Baseline differential for additional Web cohort test
- Tested `tests/test_spot_v4_web_filter_cohort_consistency_v1.py` on both P2 `57d8618eb86fea11d52f243d54367ee1a029a9a8` and untouched `main` `89c1f33ddfb54557c859159d33e94d76ef935e85` in disposable isolated `pytest+fastapi` environments.
- **Both returned 4 passed / 1 failed** at the same `test_performance_summary_uses_period_status_and_lane_filtered_cohort` assertion: expected `tp1_count == 1`, got `0`. Classified `PRE_EXISTING_BASELINE_FAILURE`, not introduced by P1/P2, and not marked PASS. A separate future test/contract repair must own it; no unrelated production performance logic changed in this UI patch.
- SEB3 module-loading fixture remains `COLLECTION_BLOCKED`. Do not count it as executed or passing.

## 2026-10-09 browser QA — P1/P2 isolated source, no production cutover
- Installed disposable Playwright 1.56.1 + Chromium Headless Shell fallback Ubuntu 24.04 binary in `/tmp` on control-plane (VPS OS 26.04 unsupported native binary). Browser actually launched and tested. No apt/root installation, production service restart, write API, or order attempted. Staging adapter, GET-only localhost QA server and Git detached worktree used.
- Exact tested Git source `d390b68736f7ab4c936b38dd8a80b803e4243d55`. Four viewport smoke sizes **1440, 1200, 768, 390**: single Primary4 Grid, Decision Board, Movers, gainers/losers, reconciliation, Focused Add and Menu; correct vertical DOM order; zero document-level horizontal overflow; **zero JS page errors**. Seven existing navigation hrefs present. Menu opens and closes via Escape; keyboard Enter opens, Escape returns focus to trigger at 1440/768/390.
- First test with production API projection served via read-only GET proxy: UI worked at four widths; expected canonical Lane tabs had empty states because old production root payload **does not have P2 canonical_lane**. This does not prove P2 data path.
- Second test with isolated **actual P2 `adapter.snapshot` plus `app._live_root_payload` on current read-only BS artifacts**, production unaffected: API compact payload **376491 bytes** (under 500 KB); **79 reconciliation rows, 3 exact authoritative FAST Lane, 0 READY** at sampled timestamp. Browser 1440/768/390: FAST filtered **two** legitimate `WAIT_TARGET_EXIT_PLAN` opportunities QUICK and SYN; WAIT action returns same two; MEDIUM and SWING give truthful empty states; no JS errors.
- Third exact-lane row MIRA had `plan_status=CANONICAL_READY` but `canonical_ready=False`, no current READY plan. Correctly excluded from WAIT-only board and not counted as ENTRY; counts of Lane evidence and displayed WAIT are **different by design**.
- All QA tests are **staging only**, not actual production source/hash parity, not full interaction regression (e.g. Add/Edit/Stop dialog behavior) and not controlled deployment. P1/P2 remain Draft with `PENDING_REVIEW_AND_CUTOVER`; production SHA unchanged. Images/logs were temporary QA evidence in VPS /tmp, not permanent repo assets.

## V4 P1 visual correction inherited — 2026-10-09 16:49 WIB

The user's Library Master Plan v1.1 supersedes the old **Primary → Board → Market Movers** ordering. Source-only P1 PR #1057 was updated to place Live Alert, Focused Positions, and the **one** Market Movers panel in one desktop 3-column row, followed by Primary-4 and the canonical Trade Decision Board. Market Movers shows 10 Gainers/10 Losers for selected 1H/4H/24H current producer windows and has independent Copy All (including clipboard-denied manual copy). The seven existing Menu routes and operational panel IDs survive.

**Stacked PR alignment completed without force-push or main merge.**
- Updated P1 Draft branch now contains V4 patch and new `tests/test_spot_v4_live_ui_p1_v4_ops_trio_market_movers_v1.py`.
- P2 branch merged updated P1 HEAD **non-fast-forward merge commit `13d3c9e514c403fff31b9a12ca516fc9b383bf7f`**. Three conflicts resolved after inspection in isolated VPS worktree: `spot_v4_web/static/index.html` kept P2's canonical Lane controls then moved the *existing* Movers node to ops row, `tests/test_spot_v4_final_live_ui_fui2b_decision_board_v1.py` and `tests/test_spot_v4_live_ui_wib_macro_compact_v1.py` preserved P2-specific asset versions. No duplicate DOM or source authority.
- **P2 source tests:** 46/46 PASS in the pre-commit merged tree, Node JS check and Git diff check PASS. Source-only integration push to existing P2 Draft PR #1058 (no squash/rebase/force). P3 subsequently merged this P2 source and validated with its own regression; see P3 release note.
- Runtime production Web remained `1b589bf4b06f613958e9875bc47627138b9cc4e6` (separate Custom Plan V2 cutover); Unified BS and PAPER active, no Web deploy in this session.
- Canonical FAST/MEDIUM/SWING Lane remains exact BS generation; legacy urgency HOLD is not SWING. No P2 policy/data migration, no BE/order/Telegram/PAPER mutation.

Status `P2_V4_SOURCE_INHERITED_TESTED` / `DRAFT` / `NOT_DEPLOYED`. Final operator full-stack acceptance remains P8; natural current READY was not observed. Re-run exact-SHA checks if branch moves.
