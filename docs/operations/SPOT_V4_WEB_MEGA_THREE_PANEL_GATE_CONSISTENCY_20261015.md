# SPOT V4 Web — MEGAUSDT 3-panel BS gate consistency (2026-10-15)

## Screenshot triage: primary #1, decision board #2, rotation #3

User-supplied screenshot of current Web showed the same MEGAUSDT in three places:
1. Primary Four Priority Candidates: **WATCH — BS NEAR UNVERIFIED** (no current canonical plan).
2. Trade Decision Board with **SKIP** action filter selected: **SKIP / INVALID**, generic structure explanation.
3. Rotation Candidates: rank #1, score ~80.4, **HOT ROTATION**, flow STRONG, and `WAIT_TARGET_EXIT_PLAN`.

These are three different decision layers. `HOT_ROTATION` is **observational rotation strength**, not one of the 8 canonical Movement Stages or proof of tradable entry. `WATCH` is a research attention state; `READY` requires exact qualified BS identity + plan.

## Actual root cause, confirmed with current GET-only production data

Real `GET /api/v3/live-root` had a MEGAUSDT candidate with the same exact current Opportunity ID in both reconciliation and rotation. The Rotation row's authoritative **research root blocker** was:
- `code=MICRO_INVALIDATION_NOT_ACCEPTED_AS_FINAL_ENTRY_STOP`
- `status=WAIT_RETEST`, `blocker_class=RESEARCH`
- `label=Micro invalidation belum layak menjadi stop final`
- P5 genuine origin; P6/P7/P8 upstream propagation, ending in `WAIT_TARGET_EXIT_PLAN`
- `canonical_ready=false`, reconciliation `generation_id=null`, no canonical Lane or current plan.

The shipped Trade Decision Board code had `code.includes("INVALID")`, which accidentally matched the word **INVALIDATION** inside a legitimate WAIT blocker. This led to a **false terminal INVALID/SKIP visual classification** even though the actual BS root status was WAIT_RETEST. Current `SKIP` action filter was selected in screenshot: after correction this WAIT research candidate is no longer supposed to be listed under SKIP. It is eligible for WATCH display only if independent observational flow checks pass; it is **never** promoted to NEAR/ENTRY NOW by this change.

## Narrow fix

- Replace string-substring terminal verdict with exact terminal INVALID/INVALIDATED status or underscore-bounded INVALID/INVALIDATED token. Genuine terminal invalid statuses still SKIP; MICRO_INVALIDATION_NOT_ACCEPTED_AS_FINAL_ENTRY_STOP remains WAIT_RETEST, not terminal invalid.
- Show actual WAIT root blocker label and the next BS recheck instruction in Trade Decision Board instead of generic SKIP/invalid explanation.
- Add original BS WAIT gate detail to Rotation Candidates row, without changing rotation score, source rank, READY, or classification.
- Rename misleading table heading `Stage / Status` to `Rotasi / Gate BS` because HOT ROTATION is not canonical Movement Stage.
- Bust `app.js` browser asset cache via existing `index.html` to ensure the fix is displayed.

Scope R1 `WEB_OBSERVATION_ONLY`: `spot_v4_web/static/app.js`, `spot_v4_web/static/index.html`, relevant tests and Git docs only. No API/backend code, Binance requests, account credentials, new services, Stage producer, PAPER, Telegram, BE, or LIVE changes. Reconciliation FIRST SEEN and Native WATCH exact owner/freshness rules remain unchanged.

## Acceptance

- Node parses the exact new JS, and executed JS verdict cases distinguish WAIT_INVALIDATION, real terminal invalid, WAIT geometry and anti-chase.
- Existing Trade Decision Board, Rotation Source and Primary-4 near fail-close suites pass with updated heading contract.
- Canonical governance and documentation synchronization pass for pinned Git SHA.
- Root-staged Web package matches Git bytes, previous Web release is a proven rollback target, controlled Web-only cutover shows HTTP/API health, exact serving PID path, and no READY creation.
- At Web UI, with action filter SEMUA or WATCH, MEGAUSDT may be WATCH if supported by current flow/BS data. With action filter SKIP, a WAIT_RETEST must **not** appear under FALSE INVALID. Watch list may change with actual market data; no fixed label is promised.

## Other UI concerns for a separate bounded follow-up

- Source reconciliation's `PHASE7_NOT_COMPLETE` blocker may be the **propagated** P8 reason, whereas P5 micro stop invalidation is earliest BS research root blocker. The new Rotation/Decision displays that original reason; Primary4 still shows canonical gate explanation. A future identity-verified source provenance grouping can further unify presentation without overwriting facts.
- Sonar detail text `Memeriksa bukti Sonar…` appearing indefinitely in screenshot needs separate asynchronous loading/error/stale state validation.
- Market macro PARTIAL, BTC/USDT.D freshness, 0 current canonical READY, incomplete Native Stage/Pattern as-of specific snapshots require distinct evidence; do not fill unavailable fields with fabricated labels.
- Four-panel responsive/browser acceptance should be measured on release; static syntax PASS is not screenshot PASS.

This release fixes a **frontend classification defect**, not the underlying market structure or genuine BS entry blockers.
