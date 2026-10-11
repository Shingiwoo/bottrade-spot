# Spot V4 Live UI — P3-S01/S02 ENTRY ACTION FAIL-CLOSED (SOURCE ONLY)

Date: 2026-10-09 WIB
Repository: Shingiwoo/bottrade-spot
Branch: `fix/spot-live-ui-p3-entry-action-failclosed-20261009`
Base: P2 `fix/spot-live-ui-p2-canonical-lane-20261009` (P1 stacked below).
Class: PRESENTATION ONLY, read-only action status and board/detail rendering. **No BS/BE/PAPER/READY producer/LIVE/Telegram/timer mutations.**

## Pre-change evidence and reason
- Old `decisionActionForReady(plan)` returned **ENTRY NOW** when `position_state=READY` and basic entry/SL/target geometry existed. It ignored current exact plan identity, authoritative owner, quote timestamp and current entry location; a past/current-mismatched READY could appear actionable.
- `detailActionability` also reported `entryNow: YES · CURRENT PLAN` from geometry alone. Board and detail could disagree after a safe guard is applied.
- Read-only 2026-10-09 production `/api/v3/live-root` had `ready_pending_positions=[]` (zero natural READY). No positive natural signal was invented.
- Existing `market_movers` data has timestamped observational **last price**, not independently authenticated executable best bid/ask. The existing reconciliation row may not project plan-level `signal_id` and `plan_hash`. Therefore full current executable parity **is NOT established**.

## Changes (existing files only)
1. `decisionActionForReady(plan, payload, nowMs)` now enforces exact symbol/opportunity/generation/signal/plan hash, a unique current BS reconciliation owner with `canonical_ready=true` and `current_plan_available=true`, valid target and structure, no OPEN/consumed/invalidation, fresh BS times (5 min), fresh symbol-matched market mover snapshot (2 min), consistency of observed prices and **an explicit frozen entry zone**. Missing evidence returns WAIT; invalidation/TP1 consumed SKIP; never invent a zone or promote PAPER/historical READY.
2. Board shows `WAIT/VERIFY CURRENT PLAN` instead of TP projection for unverified READY; WHY/NEXT expose verification reasons. Candidate Detail action text is conditional on the same guard, instead of ALWAYS stating YES on basic geometry. No automatic order action exists.
3. Added `SKIP` action filter to the existing board. Existing `INVALID` and `EXTENDED` status labels/reasons are retained but grouped into SKIP; no BS decision-policy changes.
4. Guard tolerates malformed/null source lists without JavaScript exceptions.

## Test scenarios (deterministic/decision-time only)
- Controlled all-identities-pass fixture: exact current source identity + frozen plan hash + recent observational last price within a verified entry zone. **Expected result is still WAIT**, explicitly `EXECUTABLE BUY QUOTE NOT VERIFIED`. No synthetic fixture may produce ENTRY NOW until real executable quote provenance is available.
- Negative controls: no READY, missing ID/hash, wrong generation, wrong hash, historical/dead owner, ambiguous owner, stale BS, stale/missing/wrong-symbol/conflicting market price, absent/far zone, invalidated structure, consumed TP1, already OPEN.
- Existing P1/P2/FUI2B/K1/K2/FPI6/Macro compact suites must remain passing.
- All quote and plan fixtures are synthetic test data; they were **never injected into production**.

## Remaining acceptance BLOCKERS
- **P3-S01/S02 PARTIAL**: Observational mover price does not prove actual executable best ask/book depth. A truly executable `ENTRY NOW` is **not produced anywhere by this partial P3 source patch**; it must not be promoted until a sanctioned current quote source and explicit plan-zone authority/parity are mapped in the existing read-model and verified end-to-end. No additional REST writer, new producer or service is authorized by this patch.
- **P3-S02/S03 PENDING**: Complete source/copy-detail parity and external detail/workspace validation, current stale supersession, and current `NEAR ENTRY` strict generation provenance; negative cases for NEAR have not yet been enforced.
- **P1/P2 VISUAL STAGING only**: Browser QA at 1440/1200/768/390 and staged P2 root completed as documented on P2 branch, but P1/P2 not merged/deployed; production Web source remains older.
- `FULL_PYTEST`, full Add/Edit/Stop workflow E2E, natural READY parity, review, controlled Web cutover, hash receipt still PENDING.

## Deployment policy
Do not merge or deploy out of order. Run P1 → P2 → P3 staged acceptance, exact SHA, reversible Web-only cutover, parity and smoke checks. Retain all BS/PAPER/BE safety flags.

## QA receipt — P3 fail-closed, 2026-10-09
- Tested source `748d9eec0cd1ab59a024097192a3657f6df9843b` via actual isolated `pytest`: **55 passed**, 0 failed across P1/P2/P3/FUI2B/Reconciliation K1/K2/FPI6/Macro compact modules. `node --check`, `python -m py_compile` and `git diff --check origin/main...HEAD` PASS.
- Headless Chromium browser with isolated source + **GET-only read-only production API proxy**: **1440px and 390px PASS smoke**; no current READY; direct READY simulation missing provenance returns WAIT; SKIP filter clickable and active, no document overflow, **0 browser page errors**. Note that this used the older production read-model API, so it is **not an end-to-end P3 current READY parity test**.
- Current Spot official docs reviewed: `GET /api/v3/ticker/bookTicker` returns `bidPrice`, `askPrice` and quantities, whereas `/api/v3/ticker/price` supplies last price. Neither endpoint was called from UI, no new data fetch or rate-limit cost. Future Web read-model must carry authoritative capture time and executable quote provenance before `ENTRY NOW` can be enabled.
- Overall **P3_PENDING_ACCEPTANCE / SOURCE_ONLY**. P3-S02 quote/plan-hash parity, P3-S03 NEAR/source WHY/NEXT/detail-copy parity, visual end-to-end and release cutover remain pending.

## Final focused regression after cache-version alignment
- Git source SHA tested: `37064f9ecc2299e492ef62952ce97e66ac39ad45`.
- **55/55 focused pytest PASS**, Python compilation PASS, Node syntax PASS, `git diff --check origin/main...HEAD` PASS.
- Live UI stylesheet and JavaScript cache tokens set to `spot-live-ui-p3-20261009`; corresponding existing FUI2B/WIB tests updated. This avoids reusing P2's immutable-cache JS when P3 is eventually deployed.
- Real executable Binance Spot quote source is NOT in the current Live root. All paths of `decisionActionForReady` correctly remain WAIT/SKIP (no ENTRY NOW); this is an intentional interim safety state, **not P3 acceptance**.


## P3-S03 follow-up — 2026-10-09, generation-aware NEAR and Copy parity

### New read-only runtime evidence
- At `2026-10-09T05:02:36Z`, production root (older Web SHA) returned **37 `current_disposition=NEAR_ENTRY` reconciliation rows and 0 containing `generation_id`**, with **0 ready_pending_positions**. A `NEAR_ENTRY` *disposition* alone cannot prove a current accepted generation or entryable trigger.
- Later isolated browser at source SHA `05656e083e0bf47eee92f1876bad95abefc8e605`, using GET-only loopback API proxy, saw **36 `NEAR_ENTRY` rows, 1 with generation ID, 0 READY**. These are changing independent snapshots, not a trend comparison.
- Important: `CURRENT_CANONICAL_PLAN` source membership and exact opportunity identity do not establish accepted retest by themselves; `root_blocker.blocker_class=RESEARCH` must not promote action.

### Patch scope
1. Existing `app.js` checks `decisionCurrentGenerationForCandidate(c,payload)`: exact current symbol + opportunity, one unique accepted reconciliation owner with nonempty generation, matching candidate generation when supplied, `identity_quality=EXACT_OPPORTUNITY`, `CURRENT_CANONICAL_PLAN` membership, nonhistorical/nonstale disposition, both current root and reconciliation evaluation times within 300 s. Null/stale/ambiguous/symbol-only → no current generation.
2. Existing `decisionActionForCandidate` can label `NEAR ENTRY` **only** if that current generation has `NEAR_ENTRY` disposition, owner/blocker WAIT_RETEST or WAIT_REQUALIFICATION specific evidence, no current READY/plan, non-RESEARCH root blocker and supportive timing/flow. Previous FAST horizon/flow-only “NEAR” now becomes WATCH or WAIT; unchanged anti-chase/INVALID SKIP authority.
3. Verified NEAR WHY/NEXT use exact reconciliation `operational_explanation.why/next` (HTML-escaped); research-only and unverified rows retain observational status, not synthetic canonical trigger.
4. `detailPlanEvidenceSafe(plan)` now hides actionable entry reference, invalidation, TP and risk/edge in existing Candidate Detail **and Copy Detail** when READY actionability is not verified; OPEN management remains visible. Stale selection identity continues to invalidate its detail/copy. This is a UI-only display guard, not deletion/mutation of immutable canonical plans.
5. Action filter empty messages explicitly explain absence of validated NEAR or executable ENTRY rather than generic “No rows”. `ENTRY NOW` remains disabled until true executable best ask/available quantity and independent current-plan parity are available; **no new Binance API calls or WebSocket subscription**.

### Tests and browser receipt
- Actual isolated `pytest` at SHA `33dfaff6e394b558de6d4464630ea2953729bb20`: **59/59 PASS** across P1/P2/P3/FUI2B/Reconciliation K1/K2/FPI6/WIB macro compact. `node --check`, Python compile, and `git diff --check origin/main...HEAD` PASS.
- Expanded P3 deterministic negative suite: accepted exact current generation fixture → NEAR; null/wrong/ambiguous/current-vs-historical generation, research-only blocker, stale root/owner, wrong opportunity, missing trigger → WATCH/WAIT; no synthetic READY. Separate Detail/Copy tests reject unverified READY geometry but allow OPEN position information.
- Disposable Chromium Headless browser (Ubuntu 24.04 compatibility fallback on Ubuntu 26.04) at prior code SHA `05656e083e0bf47eee92f1876bad95abefc8e605`, viewport **1440 and 390 px**, read-only GET loopback production API: **0 actionable NEAR**, 0 READY, NEAR filter activated, no document-level overflow, no JS page errors, no POST/PUT/DELETE requests. Browser test preceded final *copy-only empty-text* patch; that text has static regression coverage, but not a repeat screenshot on final SHA.
- All staging dependencies, browser binaries, server, worktrees and QA temp files cleaned after tests. No root, no service restart, no production Web source mutation.

### Binance Spot source verification and remaining blockers
- Official Binance Spot REST general documentation checked `https://developers.binance.com/en/docs/products/spot/rest-api` (general REST API, modified 2026-06-26) and Spot WebSocket spec `<symbol>@bookTicker` (best bid/ask price and qty, update ID). Current Web mover stream uses observational price rather than verified executable ask/qty. Design of any live executable market quote feed must be separately accepted for resource/latency/provenance/freshness; not smuggled into this UI patch.
- **P3 status: SOURCE_ONLY / PARTIAL_PASS / PENDING_ACCEPTANCE**. Real current READY positive acceptance still NATURAL_READY_NOT_OBSERVED, current executable quote gate blocked, broad full pytest and full operator Add/Edit/Stop/UI accessibility E2E pending. Parent P1/P2 PRs still Draft; no merge or deploy.

### Provenance hardening addendum — 2026-10-09T05:10Z
Code inspection found `candidate_reconciliation.py` also accepts `generation_id` from external Early Evidence (`current_generation_id`) and same-opportunity recent historical signals, besides the current canonical BS context. Requiring a non-null reconciliation `generation_id` and `CURRENT_CANONICAL_PLAN` membership alone was **insufficient to prove generation origin**.

The new P3 NEAR verifier now additionally **requires `canonical_lane_source == CURRENT_BS_EXACT_GENERATION` and exact FAST/MEDIUM/SWING lane**, projected by P2 only after active canonical authority and exact matching generation. Legacy horizon and early/historical generation provenance cannot promote NEAR. Test fixtures now include early-only generation and legacy horizon rejection.

Focused pytest rerun at SHA `8f184cf8f7690fd8d6641cd4e7fb29663c1a1397`: **59/59 PASS**; Python compile, Node syntax, and Git diff check PASS. Still source-only. No real accepted current NEAR/READY naturally evidenced in browser smoke.

## 2026-10-09 follow-up P3 — exact BS↔PAPER identity, Copy Detail leak, expanded browser QA

**Session time:** ~2026-10-09 05:20–05:33 UTC / 12:20–12:33 WIB. Source and test work only; 20-minute repair ceiling respected.

### Git / VPS frozen baseline
- Git `main`: `89c1f33ddfb54557c859159d33e94d76ef935e85`; P1 Draft PR #1057 and P2 Draft PR #1058, P3 stacked Draft PR #1060. No review/merge/promotion performed.
- Production presentation SHA: `60bf3dc2e23f54352fd09861ca9d532a31e82ce1`; service Web, Unified BS and PAPER timer were all `active`, loopback live-root HTTP 200. Production source remains **unchanged**.
- Existing `market_stream.py` single combined source uses `!ticker_1h@arr`, `!ticker_4h@arr`, `!ticker_1d@arr`. These are rolling trade statistics with last price, **not executable order-book best ask/quantity**; no market stream or extra Binance connection added.
- Official Binance Spot Market API `https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market`: `GET /api/v3/ticker/bookTicker` offers `bidPrice/bidQty/askPrice/askQty`, IP weight **2** for one `symbol`, **4** for batch `symbols`; `GET /api/v3/ticker/price` is latest trade price and does not prove executable best ask. The REST sample does not provide a per-response event timestamp; a future authorised backend capture must store its own observed/received-at timestamp. No REST price/book call was added or invoked by this patch. Binance WebSocket `<symbol>@bookTicker` is an alternative but increases stream scope; it requires a capacity/resource and freshness review before adoption.

### Code changes and authority
1. Existing `candidate_reconciliation.py`: **additive read-model schema 1.2.1**, optional `signal_id`, `plan_hash`, `current_ready_identity_source=EXACT_ACTIVE_BS_AND_PAPER_READY`. Emit these fields **only** when one unique READY PAPER signal for the symbol matches the active Unified opportunity, exact current canonical BS context (authorized owner, `CANONICAL_ACTIVE`, not shadow/retrospective/symbol-only), same opportunity, generation, immutable signal ID and plan hash, and no duplicate canonical context ID. Null otherwise. Identity is never guessed from symbol, old READY or early evidence. No BS producer, reconciliation selection/rank or economic state mutations.
2. Found and repaired a real P3 **Copy Detail risk section leakage**: after the earlier entry/TP guard change, the separate RISK/TP1 edge section still tested `currentRealPlan` instead of `detailPlanEvidenceSafe`. Both Copy Detail sections now require the same exact READY action guard. Economically OPEN positions continue exposing historical/current position management context.
3. Existing READY action function also tolerates malformed `open_positions` input rather than throwing on `.some()`.
4. Tests: new `tests/test_spot_v4_live_ui_p3_exact_plan_identity_projection_v1.py` covers positive authoritative exact-match plus >20 negative mismatches, absent/old/duplicate owner, duplicate canonical contexts, research/legacy Lane and different Early Evidence generation. P3 Copy Detail regression asserts **the risk section inside the actual Copy function** is fail-closed.

### Acceptance data
- **Final focused test source SHA:** `3b8453789eb2db26ef5698e0b058ae98fe27acbc`. Real isolated `pytest` **63/63 PASS** (P1/P2/P3/FUI2B/K1/K2/FPI6/WIB compact); `node --check`, Python compile and `git diff --check origin/main...HEAD` PASS. Isolated worktree/dependencies discarded.
- **Read-only real P3 replay** at intermediate source SHA `4fa8e8daca285b327054bec72869968b343981e3`: 78 reconciliation rows, 2 exact canonical Lane, 0 current PAPER READY, 2 plan statuses `CANONICAL_READY` but **0 exact READY identities**. `CANONICAL_READY` context alone is not sufficient for executable PAPER READY.
- **Real Chromium Headless E2E** at source SHA `232eb1f3ded94099dcd69edb681222eed547b2ac`, using an ephemeral GET-only read-only server, static source of P3 Draft PR, and *actual P3 adapter+compact root* built from current BS artifacts: **391580 bytes (<500 KB)**, 88 reconciliation rows, 2 exact canonical Lanes, 0 PAPER READY, 0 READY identities. Four browser viewports **1440, 1200, 768, 390**: all HTTP 200, no document overflow, board after Primary-4 and before Market Movers, Menu 7 hrefs, keyboard Enter/Escape with focus returned, FAST/MEDIUM/SWING/ALL Lane controls, ENTRY/NEAR/SKIP/ALL action filters, truthful empty ENTRY/NEAR explanations, SKIP INVALID evidence, Focused **Add Position** dialog open/close PASS, zero page JavaScript exceptions. No POST/PUT/DELETE accepted. The subsequent schema/duplicate-context/open-array hardening is covered by focused tests but has not received another four-viewport browser run; do not mislabel it as full E2E acceptance at final SHA.
- **Broader legacy regression** at intermediate source SHA `232eb1f3ded94099dcd69edb681222eed547b2ac`: **78 passed, 24 failed**, with **the same 24 failed test names** reproduced against untouched `main` SHA `89c1f33ddfb54557c859159d33e94d76ef935e85` (main: 78 passed, 24 failed). The six additional failures initially introduced by P1/P3 semantics were corrected by strict modernization of affected checks (not simply skipped). The pre-existing 24 are historical markup/version/UI1/FUI expectations; **broad suite remains FAIL, not PASS**.

### Remaining release gate (do not bypass)
- `P3_EXECUTABLE_QUOTE=BLOCKED`: Current bounded read-model has no order-book ask price + ask quantity with trusted capture time and freshness. Current `ENTRY NOW` intentionally cannot pass. Future design should reuse **existing** Web infrastructure with rate-limited, READY-scoped, cached quote acquisition (REST batch or dynamically subscribed same Web stream), only after explicit resource/compliance review. Do not poll Binance from each browser.
- `NATURAL_READY_NOT_OBSERVED`: 0 naturally observed active PAPER READY in sampled runtime; no synthetic fixture was sent to production.
- `BROAD_REGRESSION=24_BASELINE_FAIL`: requires separate baseline test migration/review and confirmation of unchanged green live workflows. Full Add/Edit/Stop positive E2E, candidate workspace full click/copy, independent quote provenance, staged exact-SHA cutover and reversible production receipt are still pending.
- Status remains **P3_SOURCE_ONLY / PARTIAL_PASS / PENDING_ACCEPTANCE**, PR #1060 Draft and stacked on unmerged P1/P2. No restart/BS-READY/PAPER/BE/Telegram/LIVE/order mutation. QA temporary browser/packages/worktrees and read-only server were torn down.

## P3 follow-up 2026-10-09 12:40–12:53 WIB — Workspace exact identity & upstream Custom Plan V2 preservation

### Upstream and runtime
- At session start, Git `main` advanced to `1b589bf4b06f613958e9875bc47627138b9cc4e6` via merged PR #1059 (`Custom Plan Alert V2`). This was **after** P1/P2/P3 stacked draft branches originated; new upstream changes must not be clobbered during eventual P1→P2→P3 integration.
- Production Web remains `60bf3dc2e23f54352fd09861ca9d532a31e82ce1`, BS/Web/PAPER active, root API HTTP 200. **No deploy** and no current runtime mutation. Frix Ops not available; SentinelX used.
- Official Binance Spot REST documents `GET /api/v3/ticker/bookTicker` as best bid/ask price and quantity, IP weight **2** for one `symbol` and **4** for batch `symbols`. Rolling ticker price remains last trade, not executable best ask. WebSocket `<symbol>@bookTicker` pushes bid/ask updates; the documented message has update ID, symbol, prices and quantities. Neither REST bookTicker nor WebSocket provides authoritative order-fill ability or guaranteed depth for a full order; capture timestamp, quote freshness, intended size/depth and spread safeguards still require a separately approved read-only source. **No Binance fetch, extra socket, poll, or browser quote authority added in this change.**

### Verified fixes in existing UI
1. `app.js` `candidateWorkspaceUrl` and `openCandidateWorkspace` carry exact available `opportunity_id`, `generation_id`, `signal_id`, `plan_hash` (from source row or selected identity) instead of symbol-only fallback after a Board selection.
2. `candidate-workspace.js` reads those URL identity constraints. The loaded `candidate_detail.identity` must match **all supplied** fields. If a symbol's current BS opportunity/generation is different or identity unavailable: fail-closed UI, suppress plan detail, disable stale detail and alert action buttons, block charts tied to original selection, show explicit `SELECTION STALE` reason. No synthetic replacement entry or automatic reselection. An explicit new manual `SEARCH` drops identity constraints and remains observational.
3. **Main V2 regression conflict found and repaired:** P3 had an older `candidate-workspace.js`/backend tracker while `main` PR #1059 added Custom Plan V2. Preserve current-main V2 JS validator/lane-stage/expiry rules, `app.py` supported-schema metadata, canonical `scripts/spot_v4_custom_signal_tracker_v1.py`, upstream test `tests/test_spot_v4_custom_plan_lane_stage_v2.py`, existing alert tests, V2 contract document. `candidate.html` now references `candidate-workspace.js?v=p3-exact-identity-v2-20261009`. The only remaining Workspace JS diff vs current main is the new identity continuity, not removed V2 logic.
4. New `tests/test_spot_v4_live_ui_p3_workspace_exact_identity_v1.py` verifies linked navigation preserves four IDs, exact/partial match behavior, mismatch (opportunity, generation, signal, hash), missing source identity fail-closed, and manual search reset.

### QA receipts
- On source SHA **`cf30c84fa42929699a3d7023d0bfda0b28ef0cfb`**, isolated VPS pytest ran **106/106 PASS** across current-main Custom Plan V2 suite and alert legacy suite, plus P1/P2/P3/Reconciliation/FUI2B/FPI6/WIB selected suites. Node syntax (both UIs), Python compile (tracker, API, reconciliation), and git diff whitespace check PASS.
- Disposable Playwright Chromium source QA **on same SHA** with read-only GET proxy and HTTP 405 for any POST/PUT/DELETE: tested **1440 and 390 px**. Focused Positions **Add/Edit/Stop dialogs** opened and closed with in-memory QA row (no submit), Workspace stale linked `BTCUSDT` opportunity/generation was denied, stale plan/detail/alert disabled, fresh explicit symbol SEARCH cleared stale selection and returned to a valid observational Workspace, existing Custom Plan Alert **V2 constant active**. **No JS page errors and no horizontal overflow.**
- Earlier broader four-size Board/Focused Add QA (1440/1200/768/390), exact adapter snapshot, 0 naturally READY, is preserved above; new source after upstream sync has two-viewport follow-up, not a full four-viewport final acceptance.
- All QA temp tools, browser, server and worktrees are removed automatically; no root access or production service restart.

### Explicit pending gate
- P3 is **SOURCE_ONLY / PARTIAL_PASS / PENDING_ACCEPTANCE**, not deployable. `ENTRY NOW` remains WAIT/SKIP until current authoritative plan/size and fresh executable best ask/quantity/depth/source provenance are available. Natural current PAPER READY was not observed; no positive production acceptance.
- New `main` code/PR #1059 requires a **reviewed staged merge/rebase of P1, P2 and P3** before release; copying the V2 compatibility files into P3 is source-preservation, not a full ancestry reconciliation. Do not force-push or merge Draft PRs without gates.
- Old full FUI/UI suite still has **24 known baseline failures** (78 PASS, 24 FAIL on both previously tested `main` and P3); broad tests on the new `main` SHA and complete non-mutating Candidate Copy, Edit/Stop **submit** behavior still pending. Form submit was deliberately not attempted in browser QA.
- No changes to BS canonical authority, PAPER, Telegram, BE, exchange trading, new logical components, or production.

### 2026-10-09 12:54 WIB — newest-main broad baseline confirmation
- Re-ran the exact same **102 historical FUI/UI tests** in two disposable, detached Git worktrees with equal dependency environment:
  - `main=1b589bf4b06f613958e9875bc47627138b9cc4e6`: **78 PASS / 24 FAIL**.
  - `P3=78ba38a0f6a0455b3e56854ab96bbb48d77212bc` (doc-only over tested code): **78 PASS / 24 FAIL**.
  - Machine-compared all failed test names: **SAME_FAILED_NAMES=YES**, `NEW_ONLY_FAILURES=0`, `FIXED_BASELINE_FAILURES=0`. This proves only no *additional failures within this selected historical 102-test subset*, not full suite acceptance. Broad regression is still explicitly FAIL, due to old UI markup/assets/assumptions.
- No production actions; QA worktrees and temporary dependencies removed. The 106 PASS focused+V2 count above refers to the previous tested code SHA, and current P3 HEAD changed only the release document.

### 2026-10-09 12:55 WIB — concurrent production Web SHA change (READ-ONLY FORENSIC)
**This supersedes the earlier session-start statement that production SHA was unchanged throughout the session.** On initial audit `2026-10-09T05:41:08Z`, production marker was `60bf3dc2e23f54352fd09861ca9d532a31e82ce1`. On final audit `2026-10-09T05:55:17Z`, current Web marker was `1b589bf4b06f613958e9875bc47627138b9cc4e6`, from upstream merged `main`, even though this P3 session performed **no deployment, restart or mutation** on the Web service.
- Read-only resolved `presentation/current` now points to `presentation/releases/b6d970054fa7012ebe23d7b2bb9a1a2232fb5277`; Web service process shows it started 2026-10-09 07:42:22 CEST (05:42:22 UTC). Release's `DEPLOY_CUSTOM_PLAN_V2_RECEIPT.txt` identifies `PR_SOURCE_GIT_SHA=b6d970054...`, `MERGE_GIT_SHA=1b589bf4...`, and `DEPLOY_SCOPE=user_manual_alert_v2_only`. This is a **separate Custom Plan Alert V2 source cutover**, not P3.
- Verified real production files at `current/spot_v4_web/static/`: `CUSTOM_PLAN_SCHEMA_V2` **present**, while P3 `workspaceSelectionIdentityMatches` and `decisionCurrentGenerationForCandidate` **absent**. Therefore **P3 remains NOT DEPLOYED**. Web, BS and PAPER services `active`, root HTTP 200. No need to rollback this independent V2 release as part of P3.
- P3 PR's added V2 compatibility changes align against the observed new main SHA; **re-check exact production release provenance at each future session**, never infer production SHA from PR base or old receipt.

## P3 follow-up — 2026-10-09 13:00–13:08 WIB: causal Workspace freshness and independent plan identity

**Source-only scope:** existing `spot_v4_web/app.py` and `spot_v4_web/static/candidate-workspace.js`, one expanded existing P3 test. No new logical component, API call, exchange connection, BS producer, PAPER, BE, Telegram, or LIVE order.

### Read-only forensic root cause
- Before this change, a Board link's opportunity/generation/signal/hash had to match `candidate_detail.identity`, but **source freshness was not checked**. The response `source_evaluated_at`, `bs.source_evaluated_at`, and `candidate_detail.source_evaluated_at` were already available. An old but identical plan identity was not sufficient proof of a *current* BS state.
- More importantly, existing `_candidate_deep_detail_payload` builds `identity.opportunity_id` and `identity.generation_id` by preferring the same-symbol **Rotation candidate**, while `extended_targets` can be built independently from a **PAPER READY/OPEN plan**, potentially belonging to a different opportunity/generation. Checking only that mixed top-level identity could have authorized display of TP/SL data from the wrong plan.
- A current production read-only snapshot at `2026-10-09T06:00:03Z` had root source time `2026-10-09T05:59:47Z`, `ready_pending_positions=0`, `reconciliation rows=81`. These are observation counts, **not natural READY evidence**.

### Repairs
1. When an explicit Board-origin identity exists, `workspaceSelectionIdentityMatches` now requires the **three independent BS source timestamps** (root, BS, detail) to parse and be within **300 seconds** of the client sample, with maximum +60-second future clock skew. Missing/old/future timestamps -> `SELECTION STALE` with plan/alert/selected charts disabled. Standalone explicit symbol SEARCH is still observational and not an exact plan claim.
2. `_candidate_deep_detail_payload` now projects **`extended_targets.plan_identity`** from the actual PAPER plan's own `opportunity_id`, `generation_id`, `signal_id`, `plan_hash`, separately from the existing priority-mixed `candidate_detail.identity`. It emits `null` when no valid current READY/OPEN plan geometry exists. This is an additive *presentation-only* field; it does not modify or resolve BS/PAPER ownership.
3. Linked Workspace with `extended_targets.available===true` additionally requires all four independent plan IDs to be present and **exactly equal to both the detail identity and each explicitly supplied Board identity**. A candidate from generation A and numeric plan from generation B is rejected. Manual standalone symbol SEARCH remains observational; this guard prevents a linked plan from inheriting another generation's geometry.
4. Both cases show an explicit mismatch-or-stale explanation rather than trying to infer a replacement plan or retry with symbol-only authority.

### Executable quote remains BLOCKED
- Official Binance Spot docs: `GET /api/v3/ticker/bookTicker` (IP weight 2 for one symbol, 4 for `symbols`) provides best bid/ask and top-level quantities, **not multi-level order depth or executed fill assurance**. `GET /api/v3/depth` has minimum weight 5 (limit 1–100) and can support size-aware depth inspection if separately approved. WebSocket `<symbol>@bookTicker` can multiplex symbol streams but implies new subscriptions and a source-timestamp design. The REST `bookTicker` JSON examples do not contain an exchange quote event timestamp; any future producer must record server-received `captured_at` and enforce quote age, spread, size and exact BS plan-source parity.
- **No additional Binance polling/WebSocket/producer was implemented**, no `ENTRY NOW` unblocked. Before implementing a low-load READY-only quote read-model within the existing Web infrastructure: approve explicit maximum requests/subscriptions, stale TTL, snapshot cadence, depth/size policy, provenance and fail-closed outages. Do **not** mistake Market Movers last-trade price for executable best ask.

### QA evidence
- Source SHA `56bb7f3b425ae02cd0a80856793577a36790dd38`: isolated VPS regression **109/109 PASS** across P1/P2/P3, Custom Plan V2 and existing alert tests, reconciliation and selected FUI read-model tests; Python compile, Node syntax and `git diff --check origin/main...HEAD` PASS.
- Integration fixtures exercise the **real Python `_candidate_deep_detail_payload`**: Rotation OPP/GEN A plus PAPER OPP/GEN B produce **different independent identifiers**; current no-plan case emits `plan_identity=null`; JS rejects mismatched/missing plan identity or stale root/BS/detail timestamps while allowing a fresh exact match. Synthetic fixtures were never sent to production.
- Disposable Chromium source browser at **1440px and 390px** at same SHA, GET-only localhost (writes HTTP 405) with deterministic synthetic responses, three scenarios: `same` displays TP1, `mixed` rejects and hides TP, `stale` rejects and hides TP. Zero JavaScript page errors and no horizontal overflow; Custom Plan V2 still present. This validates presentation behavior, **not actual trade readiness**.
- Historical selected 102-test broad FUI/UI suite checked on current `main=1b589bf4b06f613958e9875bc47627138b9cc4e6` vs P3 code SHA `56bb7f3b425ae02cd0a80856793577a36790dd38`: both **78 PASS / 24 FAIL**, identical failing names, `NEW_FAILURES=0`; broad suite still FAIL and needs separate legacy test reconciliation.
- Production observed earlier in session: SHA `1b589bf4b06f613958e9875bc47627138b9cc4e6`, active Web/BS/PAPER, root HTTP 200; P3 is **not deployed**. All QA worktrees and temporary browser dependencies removed.

**Session stop:** P3 `PARTIAL_PASS / SOURCE_ONLY / DRAFT`. Outstanding natural READY, executable quote source, deeper size/depth acceptance, full operator mutation E2E, old 24 baseline failures, reviewed P1→P2→P3 integration and exact deploy receipt.

## P3-S04 follow-up — 2026-10-09 13:11–13:19 WIB: manual Workspace geometry parity

### Preconditions and constraints
- Latest checked Git `main=1b589bf4b06f613958e9875bc47627138b9cc4e6`, P1/P2/P3 still **Draft**, P3 stacked. Current production presentation `1b589bf4b06f613958e9875bc47627138b9cc4e6` (separate merged Custom Plan V2 Web release); Web/Unified BS/PAPER active, `/api/v3/live-root` HTTP 200, and **P3 Workspace guard absent in production**.
- Revisited current official Binance Spot REST Market documentation and Spot WebSocket specs. `GET /api/v3/ticker/bookTicker` supplies best bid/ask and top-of-book bid/ask quantities; it is **not a fill guarantee**, nor a multi-level price impact/depth proof. `GET /api/v3/depth` (limit 1–100 weight 5) is a separate endpoint if/when independently approved. No new Binance API queries, browser subscriptions, timers or executable quote feed added.

### Repaired current UI behavior
Existing `spot_v4_web/static/candidate-workspace.js` had a **second display path** bypassing earlier P3 safeguards: standalone manual symbol searches rendered PAPER target geometry on `extended_targets.available` without checking the independently projected `extended_targets.plan_identity` versus `candidate_detail.identity` or the source timestamps. This could expose an old/mixed PAPER TP in the *Current Canonical Plan* panel despite no verified BS actionability.

Introduced small reusable fail-closed presentation guards:
1. `workspaceSourcesFresh(payload, nowMs)` requires root, BS, and candidate detail evaluated timestamps, parsed and within 300s age with at most +60s future skew.
2. `workspacePlanGeometryVerified(payload, nowMs)` requires `extended_targets.available===true`, matching symbol, all four nonblank opportunity/generation/signal/hash identities from PAPER vs display identity, and the three fresh source timestamps. No syntheses, no write actions.
3. Manual Workspace Search continues to show **observational** market/Sonar/structure/charts while a stale/mixed/unknown plan renders **`CURRENT PLAN GEOMETRY = NOT VERIFIED`**, suppresses TP target numbers and marks Plan `NOT VERIFIED`. Board-linked Workspace retains its stronger whole-selection fail-closed behavior by reusing these same guards.
4. Relabeled the numeric panel **`PAPER Plan Geometry · Read-only`**, including a clear `BS/BE ENTRY authorization NOT verified` note even on a fresh exact identity. Displayed PAPER geometry ≠ current BS READY or executable Spot ask. All existing source authority unchanged.

### Test/observability receipts
- **Actual code SHA `3559600f424a557512e109ff62cf85845e945806`: 111/111 PASS** across P1/P2/P3/Custom Plan V2/legacy alert/reconciliation/FUI2B/FPI6/WIB focused suites. JS `node --check` for both UI entry points, `py_compile` for backend/trackers, and `git diff --check origin/main...HEAD` PASS.
- Disposable Chromium Playwright HEADLESS, same SHA, GET-only localhost (POST/PUT/DELETE blocked), desktop **1440** and mobile **390**. Deterministic scenario `match` shows TP1 with explicit PAPER observational/nonentry label; `mixed` generation does **not** show TP and says `NOT VERIFIED`; `stale` source does **not** show TP and says `NOT VERIFIED`. `Custom Plan V2` present. Across 6 browser cases: no page JS errors and no horizontal overflow. Previous browser test at intermediary SHA also verified `linked-mixed` whole-selection fail-closed. All fixtures synthetic; no current real READY positive observed and none injected into production.
- Replayed **102 selected historical FUI/UI tests** against current `main=1b589bf4b06f613958e9875bc47627138b9cc4e6` vs P3 SHA `3559600f424a557512e109ff62cf85845e945806`: both **78 passed / 24 failed**, **BASELINE_IDENTICAL=YES**, **NEW_FAILURES=0**. Broad suite remains FAIL; these tests contain legacy UI/asset assumptions and require separate triage.
- Temp worktrees, browser, local server and test dependencies removed at end. No restart, no root, no order, no BE/PAPER/BS mutation.

**Gate remains:** P3 `SOURCE_ONLY / PARTIAL_PASS / DRAFT`. True executable Spot quote with size/depth, real READY positive evidence, full operator write workflow testing in safe isolated environment, baseline FUI tests and reviewed P1→P2→P3 merge/cutover remain PENDING. No release acceptance claimed.

## P3-S05 follow-up — 2026-10-09 14:21–14:32 WIB: hardened READY authority & main merge readiness

**Refer to canonical new receipt:** `docs/releases/SPOT_V4_P3_QUOTE_EVIDENCE_AND_MAIN_MERGE_GATE_20261009.md`. It records official Binance Spot `bookTicker`/depth and WS source semantics, proposed ZERO-new-traffic-by-default quote source contract, size/depth/fee gate, exact conflict paths and Git merge dry-run tests.

- Source SHA `14733e1dc25bfb66c527e343ab1298b5e7d622cd`: strengthened `decisionActionForReady` to verify explicitly valid `open_positions` + `ready_pending_positions` arrays, exactly one READY plan for symbol with matching immutable opportunity/generation/signal/hash, and exact authoritative reconciliation flags `current_ready_identity_source=EXACT_ACTIVE_BS_AND_PAPER_READY`, `canonical_lane_source=CURRENT_BS_EXACT_GENERATION`, `plan_status=CANONICAL_READY`, FAST/MEDIUM/SWING Lane, exact opportunity identity and current canonical plan membership. All negative cases remain WAIT; **no ENTRY NOW enabled**.
- Isolated pytest `111/111 PASS`, JS syntax, Python compile and whitespace diff PASS.
- Merge readiness `main=1b589bf4b06f613958e9875bc47627138b9cc4e6` vs P3: two content conflicts, exactly `spot_v4_web/static/candidate.html` and `tests/test_spot_v4_candidate_workspace_alert2_custom_plan_v1.py`; both resolved in a throwaway detached Git worktree using the P3 versions already carrying upstream Custom Plan Alert V2 and updated asset cache bust. **Simulated merge** 111/111 focused PASS; merged *uncommitted* tree `4a9c700d65a3fcfd205650c72745f93f723d131d`. No merge commit, push, branch rewrite, PR merge or deployment.
- Simulated merge's historical 102 FUI/UI tests: **78 PASS/24 baseline FAIL**, identical fail names vs latest `main`, zero added failures. Broad suite still FAIL.
- Binance `bookTicker` offers top-of-book best ask/quantity but no guaranteed full fill or REST event timestamp. `/api/v3/depth` and BE-approved sizing/slippage would need an explicitly approved resource budget/read-model design. No new network calls or producer.
- The source and deployment remain isolated; next step is a reviewed merge acceptance and a bounded, authorization-approved quote acquisition design with natural READY forward evidence.

**Status: P3 DRAFT / SOURCE_ONLY / PARTIAL_PASS.**

## V4 3-PANEL INTEGRATION — 2026-10-09 16:35–16:53 WIB (P1→P2→P3, source-only)

**Authority:** updated Library `BOTTRADE_SPOT_FINAL_LIVE_UI_TRADING_LANE_MASTER_PLAN_2026-10-09.md` **v1.1**, `BOTTRADE_SPOT_P0_P3_IMPLEMENTATION_RUNBOOK_TRADING_LANE_UI_2026-10-09.md` V4, `BOTTRADE_SPOT_P4_P6_FOCUS_WATCH_TO_CANONICAL_SIGNAL_HANDOFF_2026-10-09.md`. V4 supersedes the previous **visual order only**; canonical BS/PAPER/BE authority still follows Git freeze.

### Exact source ancestry, no force/deploy
- Git `main=1b589bf4b06f613958e9875bc47627138b9cc4e6`, production Web deployed same SHA at session start; Web, BS and PAPER active, `GET /api/v3/live-root` HTTP 200.
- **P1 #1057**: existing Menu + operational Live Alerts + Focused Positions retained; physically relocated the single Market Movers node into top `.alert-focused-grid.ops-trio` (desktop columns `1fr/1fr/1.3fr` at >=1160px). Primary-4/Watch then Board/Rotation/Open PAPER follow. Added `loserCopyAll`; existing `gainerCopyAll` and 1H/4H/24H source windows preserved. Renderer uses actual `market_movers.windows`, current horizon list membership and up to ten source rows per side. Clipboard-denied falls back to a manual copy dialog without a false success toast. Fixed older Menu/QuickLens/window event listeners accumulating during periodic Mover refresh. CSS locally scrolls table, stacks on tablet/mobile. Code/test SHA `fd0be7008b3e6a90425ca5068b47c889341bb671`; **39/39 P1/FUI2B/FPI6/WIB focused PASS**.
- **P2 #1058** merged updated P1 in a reviewed isolated worktree then pushed **non-force** merge SHA `13d3c9e514c403fff31b9a12ca516fc9b383bf7f`, preserving FAST/MEDIUM/SWING canonical exact generation filters and P2 asset versions; 46/46 focused PASS before commit. See P2 release note for 3 examined conflicts.
- **P3 #1060** then cleanly merged updated P2 branch in a separate isolated worktree; non-force merge SHA `b203334855dab6066a7ead48deb6acb4431b5bd0`. **115/115 focused tests PASS** across P1 V4 + P2 canonical Lane + P3 exact READY/Workspace safety + Custom Plan Alert V2 + reconciliation and prior FUI tests. `node --check` both Web JS entrypoints, Python reconciliation compile and staged diff check PASS. All three PRs remain DRAFT, not merged to main or deployed; P3 source has current canonical V4 layout and P3 guards.

### Real P3 read-model/browser QA at merged SHA b2033348...
A disposable Chromium headless test served P3 HTML/CSS/JS with an **isolated P3 adapter compact root constructed from current read-only BS artifacts** and GET-only proxy to existing Web APIs; POST/PUT/DELETE returned HTTP 405. Root **378465 bytes** (below 500KB target), 79 reconciliation rows, **0 naturally READY**. No fake READY added.
- **Viewport 1440:** top y Live Alert = Focused Positions = Movers = 164, each as a separate CSS grid column (width ~407/407/529); Primary-4 begins y=802, Board after Primary y=1633. Ten Gainers and ten Losers loaded, **one Movers DOM**, Copy All returns **10 names each**, 4H horizon tab changes successfully.
- **Viewport 1200:** same-row y=164 (width ~335/335/435); 10+10, two copies 10 each, Primary and Board below.
- **Viewport 768 and 390:** operational sections stacked in order, 10+10 source rows, copies 10+10, no horizontal document overflow.
- All four widths: canonical Lane `ALL/FAST/MEDIUM/SWING` present, **0 page JS exceptions**. Current Movers producer windows `1h/4h/24h` reported 304 eligible with independent 10+10 members in runtime snapshot; no synthetic 10 rows when source missing. One browser QA run before P2 merge had 1440 placeholder still loading after 1s; this final **merged-P3 browser run waited until 10+10 rows loaded**, resolving that coverage gap.
- Existing menu, green operational panel IDs, FPI dialog and old pages preserved by static checks. Browser positive Edit/Stop submit has NOT been run; there were **no writes**.

### Regression / outstanding release gates
- Latest 102-test legacy historical FUI/UI comparison `main=1b589bf4...` vs merged P3 SHA `b203334855dab6066a7ead48deb6acb4431b5bd0`: **both 78 PASS / 24 FAIL, same failing test names, 0 newly failing tests**. Broad legacy suite still FAIL; not waived.
- P3 stronger fail-closed READY remains unchanged; unverified executable Spot quote/quantity/depth and natural READY (currently zero) still BLOCKED. V4 Movers remains **observational**; cannot bypass READY or grant Entry Now.
- Verified no forced PR merge to `main`, no Web runtime deploy, no BS/PAPER/Telegram/BE/OCO/LIVE order changes, no new market-data upstream calls, no new timer/service. Source-only rollback is a reviewed revert of the three Draft branch merges; production was never cut over.
- The source S02/S03 UI is **ready for review**, not P8 accepted; broad legacy 24 failures and full operator workflow acceptance pending. P4 Focus Watch and P6 bridge work only after their separate gates as stated in Library.

**SESSION STOP:** `P1_V4_SOURCE_PASS / P2_V4_INHERITED_PASS / P3_V4_INHERITED_PASS / RUNTIME_NOT_DEPLOYED`. Exact test source `b203334855dab6066a7ead48deb6acb4431b5bd0`; HEAD after this doc-only amendment will be distinct and requires SHA readback.

## P3-S06 — 2026-10-09 16:56–17:08 WIB: operator Focused Add/Edit/Stop and actual Candidate Workspace smoke

**Review basis:** latest Library V4 Master Plan v1.1 + P0–P3 runbook + P4/P6 handoff, and existing Git canonical BS/PAPER/BE split. `main=1b589bf4b06f613958e9875bc47627138b9cc4e6`, P1→P2→P3 Draft stack already source-merged. Production Web marker `1b589bf4...` distinct from Draft; Web, BS, PAPER active and `GET /api/v3/live-root` 200. No deploy, restart, scheduler, order or new outbound Binance call.

### Smallest scoped repair: prevent false operator success
The existing `spot_v4_web/app.py` Focused Position POST/PATCH/Stop APIs already provide explicit per-action acknowledgement fields; the P3 Web UI formerly checked HTTP status for Add but did **not** validate the same authority invariants as Edit/Stop. Old Edit/Stop checked only a subset of the available no-exchange/no-BS mutation flags. This was a presentation trust gap, not a finding that the server had executed an exchange order.

On exact source `spot_v4_web/static/app.js`, added shared `focusedPositionMutationReceiptValid`, now used by the three *existing* Focused operator submit handlers before a success toast. It requires:
- Correct model/status (`INTAKE_V1 ADDED`, `EDIT_V1 UPDATED`, `STOP_V1 STOPPED`), `decision_authority=NONE_CANONICAL`, `execution_effect=NONE`, `canonical_ready_mutation=false`, `paper_mutation=false`, `be_mutation=false`, `live_order_change=false`.
- Edit/Stop also require `history_preserved=true`, `exchange_position_changed=false`, `canonical_telegram_signal_mutation=false`.
- **Identity parity** on every success: returned `row.focused_position_id` is nonblank and Add matches submitted symbol/position type; Edit and Stop match the exact selected position ID and symbol. A different symbol or claim of BE mutation cannot be acknowledged as successful. Existing server handlers were **not changed**.
- On invalid authority/identity result the operator modal stays open with a visible error and **does not give new success toast**. This is UI fail-close, not transaction rollback: if a server actually persisted a write but replied malformed/mismatched, the UI cannot undo it; operator must re-check server state. This must be distinguished from claim of atomic operation.

### Tests and negative controls
- New `tests/test_spot_v4_live_ui_p3_focused_operator_receipt_v1.py` executes the real JS helper in Node against accepted Add/Edit/Stop receipt fixtures and negatives (missing/wrong model/status, future LIVE/BE/PAPER/READY mutation, missing flags, history/Telegram invariants), and checks integration to the three handlers and source API contract.
- **Source code SHA `16a4b2eae35604a3ffd03893013384a738ba1cb9`** (Git commit after preceding test/patch): VPS isolated `pytest` P1 V4/P2/P3/Custom Plan V2/reconciliation/FUI focused selection **117/117 PASS**; Node JS syntax (both UI files), backend Python compile and `git diff --check origin/main...HEAD` PASS.
- Disposable Chromium **1440px and 390px**, source same SHA; HTML/CSS/JS from isolated P3 worktree, server only handles GET and returns HTTP **405 for all non-GET**. All Focused Position GET/POST/PATCH/Stop calls were **intercepted in the browser and fulfilled with in-memory QA fixtures**, never forwarded to production. Full UI operator flow Add `DYMUSDT` (fictional QA record, `actual_entry=0.02057`) → Edit note → Stop Monitoring, correct per-endpoint POST/PATCH/POST and modal transitions. Negative server receipts `row.symbol=OTHERUSDT` and `be_mutation=true` on Add were both denied with `ADD POSITION AUTHORITY INVARIANT`, modal remained open; zero page errors and no horizontal body overflow. Staged writes **were NOT sent to production or exchange**, and do not prove production endpoint write acceptance.
- A second actual-source read-only Chromium smoke for `/candidate?symbol=ACEUSDT&source=SEARCH`, selected from **current live reconciliation**, proxied **GET only** to the existing Web service at 1440/390: source `BINANCE SPOT USDT · VALID`, Candidate Detail available, `Plan NOT VERIFIED` and ARM disabled, V2 retained, zero JS page errors or document overflow. This is a valid no-READY observational case, not an entry positive, not an endorsement to trade `ACEUSDT`. No Candidate Workspace order/write calls occurred; Copy function on this page not claimed (its current UI does not expose old inline `copyDetailBtn`).
- 102 selected historical FUI/UI tests still **78 PASS / 24 FAIL**; failure names were previously identical on baseline main and merged P3, hence **0 new failure names**, but full acceptance remains FAIL. Failure inventory was re-extracted: legacy FUI1/FUI2A/FUI2C/FUI3/FUI4/FUI5/FUI6/FUI7 and UI1/UI3/UI6/UI7 areas, including old root inline Detail, ordering and asset-version assertions; no wholesale test deletion or blanket waiver. Old root contains legacy JS helpers for `copyDetailBtn` while V4 actual Candidate Workspace uses `candidate.html`; do not mistake absent old embedded detail control for a new UI failure without exact behavioral comparison. Review each before updating expectation.
- QA dependencies, throwaway worktrees and localhost server are removed by traps. No production file change, root command, new engine or Binance request rate change.

### Remaining hard gates
1. Missing naturally accepted canonical READY/size-aware executable ask provenance; `ENTRY NOW` remains WAIT/SKIP.
2. Production Focused write submission and Candidate Copy acceptance **not proven** by staged mock; production mutations deliberately prohibited in this session.
3. Review legacy 24 tests against current V4 accepted markup/behavior without masking substantive regressions; user acceptance + exact Git SHA and deploy receipt/rollback before Web-only cutover.
4. Existing P4 Focus Watch/P5 Macro/P6/P7/P8 remain on separate phase ownership and should not be started as another subsystem to fix P3.

**Status:** P3-S06 `SOURCE_ONLY / OPERATOR_MOCK_E2E_PASS / NATURAL_READY_WAIT / BROAD_TESTS_BASELINE_FAIL / PENDING_DEPLOY`. No PAPER/BE/Telegram/LIVE order mutation.

### P3-S06 supplemental closeout — 2026-10-09 ~17:10 WIB

- **Focused Position Detail → Copy Analysis browser acceptance:** at source SHA `bcba4a676f12e2ddd05a772427649c29f53f403b` (doc-only since code tested), Chromium 1440 and 390 px from isolated P3 static worktree + pure fixture GETs: valid `shadow_only=true`, `deep_evidence_loaded=true`, `decision_authority=NONE_CANONICAL`, `execution_effect=NONE` detail displayed WATCH · SHADOW and copied exactly one descriptive human-readable analysis. Negative `execution_effect=LIVE_ORDER` was rejected with `DETAIL_AUTHORITY_INVARIANT_FAILED` and clicking Copy produced **no second clipboard write**. No page JS errors or horizontal overflow, and local test server HTTP 405 for non-GET requests. These are simulated user interactions, not evidence of real exchange execution or natural READY.
- **Legacy baseline final recheck at documented P3 branch head `bcba4a67...` vs latest unchanged `main=1b589bf4...`:** 102 historical tests both **78 PASS / 24 FAIL**, failure-name sets identical, `NEW_FAILURE_NAMES=0`. Do not remove the 24 failures from P8 exit gates.
- Separate Candidate Workspace read-only from actual live `ACEUSDT` current reconciliation already showed `Plan NOT VERIFIED` and ARM disabled. Its absence of old inline root `copyDetailBtn` is a historic UI split, not proof Copy Analysis of Focused Detail is missing.
- **No new UI program change** for this supplement; P3 remains `SOURCE_ONLY / DRAFT`. No production writes, producer changes, additional Binance traffic, BS/BE/PAPER/Telegram changes, or LIVE order.

## P3-S07 — 2026-10-09 18:09–18:17 WIB: Focused Detail race & clipboard honesty (SOURCE ONLY)

**Checks before changes:** Git `main=1b589bf4b06f613958e9875bc47627138b9cc4e6`; Draft P1 #1057, P2 #1058, P3 #1060 stacked, all unmerged. Production Web exact marker `1b589bf4b06f613958e9875bc47627138b9cc4e6`, Web/Unified BS/PAPER active and root HTTP 200. P3 guards remain **absent** in production. Read existing P3 release and `spot_v4_web/focused_position_detail.py` API contract. Reviewed latest Binance Spot REST Market documentation: current `bookTicker` best ask/qty is NOT actual full-size fill assurance; **no new quote producer, REST/WS subscription, background timer, new Lane, READY path, BE or live order** introduced.

### Root cause and scoped source repair
1. `openFocusedPositionDetailDialog(row)` originally awaited a deep-detail GET without checking that the operator was still viewing the same Focused Position. A response for previously opened position **A** could overwrite newly selected **B**, and then its Copy Analysis could appear to pertain to B. It also accepted detail payloads with valid SHADOW flags but wrong `focused_position_id`/`symbol`.
2. Added `focusedDetailRequestVersion` token incremented on each open and close, plus `isCurrentRequest()` requiring latest request, dialog still open and selected exact ID. Stale responses/errors exit without affecting UI. The backend-projected `focused_position_id` and `symbol` must exactly match the requested row before rendering or enabling Copy. Copy stays disabled while loading, after closing or on errors. Copy click also independently checks the selected/payload identity and open dialog, preventing stale clipboard extraction. No new endpoint or server store change.
3. Shared legacy `copyText()` used to display **“Copied”** unconditionally after trying `document.execCommand("copy")`, even if that method returned false. Now it returns true and shows Copied only when native Clipboard API succeeds or fallback returns **true**; false/exception shows **Clipboard unavailable** and a user-initiated manual-copy prompt (when the browser allows prompts). Empty input returns false. No claim of copying unless confirmed.
4. Historical FPI6 tests still had a pre-V4 order `Live→Focused→Primary→Movers→Board` and pre-V4 asset signature `focused-link-detail-v1-20261008`. **Exactly three** such assertions were updated to current approved Library V4 3-panel order `Live→Focused→Movers→Primary→Board` and paired `spot-live-ui-p3-20261009` asset version. Existing feature, identity, risk and data semantics assertions were retained. This is explicit test migration, **not a waiver** of other legacy suites.

### Evidence / exact test source
- Current tested code SHA **`dc98534ad1d9a1539a43f3b40719de4f06fc5377`**: **188/188 focused, FPI6/FPI7 + Focused store/adapter/truth, P1/P2/P3, reconciliation, Custom Plan V2 tests PASS**. `node --check` app.js and candidate-workspace.js, Python compile and `git diff --check origin/main...HEAD` PASS. New `tests/test_spot_v4_live_ui_p3_focused_detail_race_clipboard_v1.py` includes deterministic JS clipboard success/failure and required request/identity guard assertions.
- Actual disposable Chromium browser, source SHA **`5d5591a79a141ad842b974e09bff44fbcb7da67f`** (same application JS as tested final SHA, later changes only targeted historical tests), widths **1440 / 390**. Pure local static server with all non-GET writes HTTP 405, browser-intercepted Focused list/deep GET fixture. Open A, defer A's reply, close, open B, accept B, then let A's reply complete: **B title/summary and B-only clipboard preserved**. Valid SHADOW flags with mismatched B response ID/symbol: **DETAIL_AUTHORITY_INVARIANT_FAILED**, button disabled and no new copy. Force both Clipboard API rejection and `execCommand=false`: returns false, manual-copy prompt and **no false Copied toast**. 0 page JS exceptions, 0 horizontal overflow. No production write, order or any artificial READY injection.
- Previous true production read-only Candidate `ACEUSDT` `Plan NOT VERIFIED`/ARM disabled preserved; Browser test fixtures are **not** live trading evidence. Real natural READY still missing.
- The separate 102 historical FUI/UI suite still has its **previously measured 24 baseline failures** (78 pass on main and earlier P3 source, identical failed names). Three FPI6/FPI7 expectation updates here do **not** imply those 24 FUI/UI failures are repaired. Full P8 acceptance remains FAIL/PENDING; explicitly re-run baselines at actual cutover source.

### Pending / stop rule
Source PR #1060 stays DRAFT. Unverified executable Spot best ask, order size/depth, natural READY and P8 full acceptance remain blockers. This session has **no deployment, restart, BS/PAPER/BE/Telegram/live order mutation, new Binance call or scheduler change**. Worktrees/browser/temporary resources removed after each QA by shell traps. Do not extend past the 20-minute session limit.

**RESULT:** `P3_S07_FOCUSED_DETAIL_RACE_FIX_SOURCE_PASS` / `TESTS_188_188_PASS` / `PROD_NOT_DEPLOYED`.


**P3-S07 final legacy test verification (2026-10-09 18:17 WIB):** ran exactly the 102 historical FUI/UI tests in two disposable detached worktrees with identical isolated dependencies, at `main=1b589bf4b06f613958e9875bc47627138b9cc4e6` and P3 documentation HEAD `632562350f69d0f66ccef9a078a4c909dbb86282` (doc-only over tested source code). Both **78 PASS / 24 FAIL**; failing test-name sets **identical**, `NEW_FAILURE_NAMES=0`. Broad suite remains explicitly FAIL and must be triaged against accepted V4 semantics, not waived. QA worktrees and dependencies removed.

## P3-S08 / P8 regression baseline triage — 2026-10-09 18:20–18:27 WIB

**Scope:** incrementally reconcile V4's already approved visual contract with 102 legacy FUI/UI regression tests. No BS/PAPER/BE/Telegram, Binance market source, scheduler, order, READY or quote authority changes. Production remains a separate Git source SHA and is not to be cut over in this session.

### Pre-change facts
- Latest `main=1b589bf4b06f613958e9875bc47627138b9cc4e6`; PR #1057 (P1) / #1058 (P2) / #1060 (P3) all Draft with stacked ancestry. VPS presentation still at `1b589bf4...`, fresh-rotation-web + Unified BS timer + PAPER timer active, root HTTP 200.
- Historical **102 FUI/UI tests** on existing P3 before edits: **78 PASS / 24 FAIL**. Their failed names matched latest untouched main.
- Failures included exactly **eight** old static-asset tests expecting superseded JS/CSS query strings `10a40`, `10a35`, `10a41`, `custom1a3`. These cache strings do NOT identify the current V4 P3 JS and CSS deployed together; updating the asset pin is legitimate only when tested against the current actual files.
- **Real source issue found:** `spot_v4_web/static/candidate.html` still loaded shared global `/static/app.css?v=10a41` while root `index.html` loaded `/static/app.css?v=spot-live-ui-p3-20261009`. This can serve stale cached global styling on Candidate Workspace despite V4 current CSS. No new stylesheet is needed.

### Source-only implementation
1. Updated Candidate Workspace global CSS URL to **`/static/app.css?v=spot-live-ui-p3-20261009`**; did not replace or remove its independent `candidate-workspace.css?v=lwc1a2` or the P3 exact identity workspace JS. Original root global CSS/JS remain paired on the same existing V4 P3 query string.
2. In exactly eight legacy `test_spot_v4_final_live_ui_fui{1,2a,2c,3,4,5,6,7}*.py` files, **only** obsolete asset-cache test function expectations were pinned to the approved P3 root JS/CSS version. All unrelated selectors, copy/selection/geometry assertions retained—failures elsewhere in the old tests remain visible.
3. New `tests/test_spot_v4_live_ui_p8_asset_contract_v1.py` performs positive and negative assertions: both pages must load **exactly one** copy of the same versioned global CSS, root must load its current JS exactly once, Workspace exact-identity JS remains unchanged, V4 ops trio is unique, Market Movers sits before Primary-4/Decision Board, FAST/MEDIUM/SWING Lane controls, two independent copy controls, search/detail/alert IDs still exist.
4. No new module, query producer, cron, on-chain/exchange connection, trading or READY logic. Changes made in a throwaway Git worktree and pushed to original **Draft P3 branch non-force**, not merged into main. Initial new test incorrectly escaped a URL regex and failed; corrected test to strict substring/count checks, fully reran before commit. No test failure hidden or suppressed.

### Evidence, reproducibility, and remaining strict gates
- **Exact tested and committed source SHA:** `260cce8b783499a5dd2a46b4debaee50e66edcda`. `node --check` both Web JS files, Python compile `app.py` / reconciliation, `git diff --check origin/main...HEAD` **PASS**. Combined selected P1/P2/P3/FPI6/FPI7/Custom Plan V2 tests plus new P8 asset contract: **190/190 PASS**.
- Historic 102 FUI/UI tests on updated P3: **86 PASS / 16 FAIL** (eight migrated version-only assertions newly pass). Including the 2 new P8 asset tests, the 104-test total is **88 PASS / 16 FAIL**. This is *not* 8 repaired UI capabilities—only 8 obsolete version assertions migrated after verifying actual assets. Broad suite remains **FAIL**. Main remains **78 PASS / 24 FAIL** under its existing, unchanged old tests; the counts are no longer directly equivalent assertion-for-assertion.
- Remaining 16 historical failures **unchanged substantive tests**, grouped:
  - FUI1: 2 old five-panel/inline-selection assertions.
  - FUI2A: 2 old comparison order/inline rotation selector assertions.
  - FUI5: 1 old embedded three-button deep-detail assertion.
  - FUI6: 1 old embedded Copy Detail guard assertion.
  - FUI7: 3 old two-column desktop + inline candidate-panel/mobile/standalone-tables assertions.
  - UI1: 2 previous inline root cards/selection assertions.
  - UI3: 1 old inline Candidate Detail 01–06 assertion.
  - UI6: 1 old inline rotation selection assertion.
  - UI7: 3 old embedded lazy detail/copy action assertions.
  Each requires **behavior-level review against actual separate `/candidate` workspace**; do not drop, automatically rewrite, or mark them green without evidence.
- Disposable Chromium 1440 and 390 px at **same source SHA**, local-only static server and GET-only proxy to current production API, all non-GET HTTP 405: root and Candidate Workspace `app.css?v=spot-live-ui-p3-20261009` loaded HTTP 200 at both widths, original Workspace-specific stylesheet still present, current V4 three-panel layout (1440: three columns; 390: stacked), unique Market Movers, no horizontal overflow or JavaScript page errors. **Candidate 1440 response still `VALIDATING...` when evidence was sampled**; this is asset/layout smoke only, not full deep-detail acceptance or current READY.
- All QA worktrees, temporary Python packages, Chromium/browser files and localhost proxy removed via traps. There was no server route mutation, no form submit, no live order or deployment.

### Stop/go
**Current status:** `P3_S08_ASSET_CACHE_PARITY_FIXED_SOURCE_ONLY / P8_LEGACY_16_FAIL_PENDING`. Keep Draft PR #1060 unmerged and undeployed. Before eventual P8 cutover, validate relocated Candidate Workspace selection/detail/copy behavior, executable quote/size/depth and natural canonical READY, complete baseline triage with regression evidence, then Git-exact production cutover and rollback receipt.

## P3-S09 / P8 behavioral recovery — 2026-10-09 18:30–18:42 WIB

**Authority/baseline:** user-approved Library `/screener` Master Plan V1.1, P0–P3 Runbook V4 and P4–P6 handoff. Git `main=1b589bf4b06f613958e9875bc47627138b9cc4e6`, PR #1057/#1058/#1060 still stacked Draft. VPS production remains `1b589bf4...`; Web, BS and PAPER active and `GET /api/v3/live-root` HTTP 200. No deployed P3 guards. Official Binance Spot quote/size/depth scope remains BLOCKED and was not modified.

### Specific user-visible functionality gap, not a test-only migration
- V4 root intentionally navigates to dedicated `/candidate` Workspace; however the existing Workspace modal had **no Copy Detail action** even though the retired root inline Candidate Detail once had a human-readable Copy contract. The remaining historical FUI6/UI7 copy assertions were therefore **not migrated blindly**.
- Added exactly one `copyCandidateDetailBtn` to the **existing Candidate Detail modal** in `candidate.html`, with `aria-live` status and disabled-by-default state. No new page, component, engine, endpoint, fetcher, scheduler, canonical BS authority, BE executor or PAPER change.
- `candidate-workspace.js` now builds a bounded, multiline, human-readable **six-section** observational copy from the **currently loaded** Workspace payload; explicitly `ENTRY NOW: NOT AUTHORIZED`, no order instructions or fake READY, no JSON/internal cache identity dump. It requires matching loaded symbol + detail identity, `symbol_status.supported=true`, and three source timestamps (root, BS, detail) within the existing 300s + 60s-future-skew policy. Independently rechecks these gates **at copy-click time**.
- PAPER target prices are copied (labelled `PAPER only`) **only** if `workspacePlanGeometryVerified` validates matching symbol/opportunity/generation/signal/hash and current sources. Otherwise the copy emits `NOT ACTIVE / NO CURRENT PLAN GEOMETRY` and **no numeric target**. Captured room is always labelled observational, not an executable target. Max ten actual positive-price targets; never synthesize geometry from Market Movers.
- New symbol search invalidates and clears copy payload/token, disables Copy and Detail, closes any old modal and clears previous content while validation is in progress. Only the latest successful `loadWorkspaceSymbol()` restores the current detail payload. Reversed-order fetches cannot restore a previous symbol's copy.
- Clipboard success appears only after `navigator.clipboard.writeText` resolves; on denied/unavailable clipboard it reports `COPY UNAVAILABLE · SALIN MANUAL` and provides manual text selection via prompt. No false success toast; no result is claimed when modal is closed or loaded snapshot is missing.
- Renamed the misleading modal eyebrow from `CANONICAL READ-ONLY DETAIL` to **`CANDIDATE EVIDENCE · READ-ONLY`**, and header to **BS Context**; current Plan stays independent of canonical BS readiness. When Spot symbol itself is valid but read-model timestamps are stale, Workspace now says **`BINANCE SPOT USDT · VALID · SOURCE STALE`**, Plan `SOURCE STALE`, and Copy remains disabled.

### Tests, negative cases and actual user-interface QA
- **Final tested source SHA `9100ee8c9526323a9ef881d4ca5e22741e1a5e16`: 193/193 focused and integrated P1/P2/P3/FPI/Custom Plan V2 tests PASS**. Node syntax both UI JS, Python backend compile and Git whitespace diff PASS. New `tests/test_spot_v4_live_ui_p8_candidate_copy_v1.py` verifies six actual text headings, only exact/fresh PAPER targets, empty copy on stale/missing/foreign sources, and UI copy invalidation/status labels.
- Disposable Chromium on source `46d0dbbaaa104eb849cc58c823f153dc6fa7a93f` (same Copy implementation; subsequent source changes only text labels and two legacy test assertions), **1440/390**, synthetic **GET-only** localhost: fresh exact A shows human-readable six sections and TP1 explicitly PAPER only; same-symbol mismatched PAPER generation B produces no numeric TP1; stale source C has disabled Copy. Six cases PASS, 0 page JS errors and 0 horizontal overflow. These positive PAPER cases are **deterministic fixtures, not natural READY forward evidence**.
- Disposable Chromium on source `1a711562d63216e7ac5826ead0f670dc5895e01c` (same Copy implementation), **1440/390**: Clipboard API denial shows only `COPY UNAVAILABLE · SALIN MANUAL`, one manual prompt, never false `COPIED`; deliberately deferred A response after B selection does **not** overwrite current B title or re-enable stale copy. All non-GET localhost requests HTTP 405, no actual production write or Binance request.
- Only after above behavioral evidence, updated exactly two legacy failing copy assertions: `tests/test_spot_v4_final_live_ui_fui6_copy_clear_v1.py::test_fui6_copy_handler_refuses_empty_stale_copy` and `tests/test_spot_v4_live_ui_ui7_lazy_deep_detail_v1.py::test_ui7_copy_detail_is_human_readable_plain_text_not_json` to assert **current V4 modal, payload/freshness/identity gate, six-section plain-text semantics and new Copy handler**. Existing other tests retained in full. This migrates two superseded inline-copy expectations to the actually tested replacement, not a waiver.
- Selected **102 historical FUI/UI assertions** now **88 PASS / 14 FAIL** at after-migration source (plus 2 new P8 Copy tests => 92 PASS /14 FAIL when including P8 asset + Copy contract tests); down from previous 86 PASS / 16 FAIL. The remaining 14 are substantive/legacy root assumptions grouped: FUI1(2), FUI2A(2), FUI5(1), FUI7(3), UI1(2), UI3(1), UI6(1), UI7(2). They remain **NOT ACCEPTED**; preserve for deliberate behavioral review against V4's relocated Workspace, not deletion.
- No Binance quote source/subscription/API addition; `ENTRY NOW` stays BLOCKED without independent executable best ask/quantity/depth, BE order size and natural current READY. No true position/order/mutation acceptance claimed.

### Decision / next session
**`P3_S09_COPY_WORKSPACE_FUNCTION_RESTORED_SOURCE_PASS`**, **`P8_LEGACY_14_FAIL_PENDING`**, `PR1060_DRAFT`, `PRODUCTION_UNCHANGED`. Next focus should be Source Selection/Rotation deep-detail contract, then FUI7 layout assertions and P8 broad acceptance. Only reviewed Git exact-SHA production cutover after all gates and reversible receipt. All staging/browser/Python dependencies/worktrees cleaned by traps.


### P3-S09 final asset-cache and regression closeout (2026-10-09 18:45 WIB)

**This addendum supersedes the preliminary S09 SHA above**; Copy implementation and the modal did not change after the browser QA, but its linked JS asset version was corrected:
- `candidate.html` now uses **`/static/candidate-workspace.js?v=p3-copy-evidence-v4-20261009`**, not old `p3-exact-identity-v2-20261009`. This avoids a browser reusing pre-Copy JS with new Copy markup. Exact matching cache-version assertions were updated in `tests/test_spot_v4_candidate_workspace_alert2_custom_plan_v1.py` and `tests/test_spot_v4_live_ui_p8_asset_contract_v1.py`. No CSS/routing/backend/producer changes.
- **Final tested source SHA `52a6d049055bf66979b45a82720f2e0fa84b43e6`**: full selected P1/P2/P3/FPI/Custom Plan V2 suite **193/193 PASS**, Node syntax both JS assets, Python compile, Git diff check PASS on detached VPS QA worktree.
- Reran selected legacy FUI/UI subset on **exact final source SHA**: **14 failed / 93 passed** including P8 asset (2) and new P8 Candidate Copy (3) tests; excluding those five added tests, historical original 102 = **88 pass / 14 fail**. Failure families: FUI1 (2), FUI2A (2), FUI5 (1), FUI7 (3), UI1 (2), UI3 (1), UI6 (1), UI7 (2). Test process returns nonzero: **P8 BROAD = FAIL**; do not present 193 focused PASS as a release acceptance.
- Both source-level Copy tests and Chromium evidence used 1440/390 GET-only staging; the code was unchanged by the subsequent asset query-version correction. No browser production cache interaction was performed. For P8, repeat all operator/browser cases after the final approved merge SHA.

**Stop:** `P3-S09 PARTIAL_PASS SOURCE_ONLY`. No merge to main, deployment, restart, new quote producer, BS/PAPER/Telegram/BE/LIVE order mutation; 14 historic test blockers and natural READY/executable quote remain.


## P3-S10 / P8 Cross-Page Source Identity — 2026-10-09 21:47–22:02 WIB

**Authority:** Library `screener` Master Plan v1.1, P0–P3 V4 runbook and P4–P6 handoff. Reviewed existing release notes and canonical BS/PAPER/BE separation. `main=1b589bf4b06f613958e9875bc47627138b9cc4e6`; P1 #1057, P2 #1058 and P3 #1060 remain stacked **Draft**. VPS `control-plane` presentation at `1b589bf4...`, Web/Unified BS/PAPER active, GET live-root HTTP 200. SentinelX read-only inspection after one brief reconnect. Official Binance Spot REST market/depth/bookTicker docs inspected; no exchange call, quote producer, timer or data-collection change was necessary for UI-only source continuity.

### Root cause and exact presentation contract

On the existing V4 root, `openCandidateWorkspace` was already the correct navigation path for Market Movers, Sonar, Rotation Source and Rotation Review. However `candidateWorkspaceUrl` forwarded **any partial** `opportunity_id / generation_id / signal_id / plan_hash` supplied in a discovery row; the Workspace's `workspaceSelectionIdentityMatches` accepted **partial expected identity** (e.g. matching only `opportunity_id`). This is insufficient evidence for an immutable canonical plan.

**Live read-only root sample:** 10 current Rotation candidates, each of the first five carried `symbol + opportunity_id` but not generation/signal/hash; natural current READY count **0**. That explains why a generic full-identity rule must **not** block ordinary discovery navigation.

Changes in the **existing** `spot_v4_web/static/app.js` and `candidate-workspace.js`, no new subsystem:

1. **Discovery-only sources** (`MARKET_GAINER`, `MARKET_LOSER`, `ROTATION_SOURCE`, `ROTATION_REVIEW`, `SONAR_*`, `PRIMARY4`, FOCUSED etc) now navigate to `/candidate` with **symbol and source only**, never attaching the partial/full row's non-authoritative immutable tuple. These remain observational: no automatic READY, entry/SL/TP authority, or invented generation.
2. **Explicit plan sources** `READY_PENDING` and `OPEN_PAPER_POSITION` must carry all four immutable identity values; their URLs include `require_exact_identity=1`. If any value is absent, the strict marker remains but no partial plan tuple is sent. The Workspace rejects the request as `SELECTION STALE · FAIL CLOSED`, disables Detail and ARM and clears chart/copy context rather than silently downgrading to unqualified symbol browsing.
3. `DECISION_*` routes preserve a complete four-field tuple for exact read-only source reconciliation; incomplete tuples become **observational symbol navigation**, not a false exact generation claim. They do **not** acquire READY or BE authority.
4. `workspaceSelectionIdentityMatches` rejects every *partial* explicit expectation and checks current Workspace symbol plus exact four-field identity and root/BS/detail source freshness. The strict query flag survives URL canonicalization and initial page load. Manual symbol searches stay observational.
5. Root URL symbol is validated as Unicode alphanumeric with USDT suffix and bounded length; invalid/blank symbols yield no navigation. No BE/telegram/API write was introduced.

### Evidence and tests

- **Exact tested source SHA `8fc9c7f3730987d05414e196fb704cfe8ac16b48`**: **196/196 focused integration tests PASS** (P1 V4, P2 canonical FAST/MEDIUM/SWING, P3 exact plan / READY guards, Focused Position, current Candidate Copy, Custom Plan V2, reconciliation); `node --check` both UI JS files, Python compile and `git diff --check origin/main...HEAD` PASS.
- Added `tests/test_spot_v4_live_ui_p8_workspace_source_continuity_v1.py`: Node-evaluated navigation contracts for full READY/PAPER, incomplete READY, independent Rotation Review, Market Gainers/Losers, incomplete/complete Decision, focused symbol-only and malformed symbols; Workspace exact/partial/strict and selected-symbol negatives. Updated existing P3 exact identity test to reject partial identity and include the strict query flag.
- Disposable Chromium browser **1440 and 390 px**, isolated P3 HTML/CSS/JS with production API root **GET-only**, Workspace GET fulfilled with deterministic observational fixture, **ALL POST/PATCH/PUT/DELETE HTTP 405**. On actual Rotation Source row `CYBERUSDT` carrying only `opportunity_id` in current root, click navigated to `/candidate?symbol=CYBERUSDT&source=ROTATION_SOURCE` (no partial immutable tuple), with valid observational symbol and no fake plan. Synthetic `READY_PENDING` with only opportunity ID created `require_exact_identity=1` and was rejected with `SELECTION STALE · FAIL CLOSED`, Detail/ARM disabled. A full synthetic tuple remained complete in the generated URL. Both viewports: **zero JS exceptions, no horizontal overflow**. Coin/synthetic IDs are QA evidence, not trading recommendations or a natural READY positive.
- Only after browser evidence, migrated two **previously failing** retired inline-select assertions to current `openCandidateWorkspace` in `tests/test_spot_v4_final_live_ui_fui2a_one_screen_layout_v1.py` and `tests/test_spot_v4_live_ui_ui6_rotation_review_v1.py`; the real selection/identity behavior is now covered by positive/negative P8 tests and Chromium. No test removal or broad skip.
- **Historical 102 FUI/UI suite on final tested SHA: 90 PASS / 12 FAIL**, down from 88/14. Test exit is **nonzero**. Outstanding failures: FUI1(2), FUI2A(1), FUI5(1), FUI7(3), UI1(2), UI3(1), UI7(2), primarily obsolete inline/Deep Detail and layout expectations; need behavior-level audits, **not blanket test rewriting**.
- One preliminary remote QA bash syntax issue and one unit assertion omission of new strict URL marker were corrected; final full runs above PASS. Every disposable worktree/test dependency/localhost server was cleaned by traps.

### Release decision / stop

**`P3-S10 SOURCE_PASS / P8 HISTORICAL_12_FAIL / PROD_NOT_DEPLOYED`**. Production, BS, PAPER, BE, Telegram, scheduler and LIVE orders were not changed. Executable quote/size/depth and naturally observed canonical READY still block any `ENTRY NOW` positive. Next accepted unit of work: verify relocated Deep Detail/three-section interaction and desktop/mobile layout against final V4 design, then triage 12 remaining historical failures. Before P8 cutover, review stacked PR integration and use Git exact SHA with reversible deployment receipt.
