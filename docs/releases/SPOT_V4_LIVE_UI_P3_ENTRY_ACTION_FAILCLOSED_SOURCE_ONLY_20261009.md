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
