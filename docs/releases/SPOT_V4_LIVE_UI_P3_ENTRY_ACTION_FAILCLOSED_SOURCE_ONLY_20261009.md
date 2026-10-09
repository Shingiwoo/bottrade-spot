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
