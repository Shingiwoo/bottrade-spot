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
