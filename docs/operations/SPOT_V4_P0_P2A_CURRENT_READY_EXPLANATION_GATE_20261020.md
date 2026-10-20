# P0/P2-A — Exact READY claim gate and candidate selection integrity (2026-10-20)

**Milestone:** Roadmap P0 source/runtime and Canonical READY→Signal Dev; P2-A comparative coin selection. This is a narrowly scoped **presentation-accuracy correction**, not a new selection algorithm, new scheduler, Sonar bypass, entry rule, or promotion of Strategy/Profile/Expected Move.

## Current original production evidence, 2026-10-20 approximately 17:20 WIB

- Git `main` before change: `7152f65540f4fc8eb1d27d7437e4dc7740647e2b`. Production Native bridge hash `72bebdbc852b51958e7cc8bd8be845ed2552f3e3da476cadf62c494a260eb542`, post-L3.4. Both Unified BS and Signal Dev timers active, canonical Web /api/latest FRESH; source/release mismatches must not be assumed to be bugs.
- Canonical READY registry had 2,812 **historical/feed** signal rows. That is NOT 2,812 currently entryable signals. Canonical Signal Dev PAPER had `admitted_count=0`, `rejected_count=181`, `lifecycle_error_count=0`, `status=PASS_WITH_BLOCKED_ROWS`, with no BE/LIVE order effects.
- FAST admission lifecycle: 173 `HISTORICAL_GENERATION_INACTIVE`, 4 `EPISODE_SUPPRESSED`, 4 `TEMPORARY_WAIT`; active current decision coverage **4/4**. Raw `SONAR_DECISION_MISSING` on historical rows (170) is **not** a finding of missing fresh decisions on the active cohort. `PAPER_ENFORCE` gate remained fail-closed; 0 admitted is not permission to relax policy.
- P2-A Web comparison: 67 protected candidates, 60 exact current Opportunity IDs, 4 discovery-focus symbols (CVXUSDT / KITEUSDT / QNTUSDT / PEPEUSDT), **0 exact current canonical READY**, `best_coin_now=null`. These four are a **discovery watchlist, not a trade recommendation**. Each has `P6_PARTIAL_OBSERVATION` and missing structural entry/SL/RR or independent immediate-flow/quote comparability. The existing P6 entry policy did not request spot quote liquidity: do not add unauthorized requests or force a best-coin selection.
- Market context at audit: 65/65 internal context records complete; macro calendar/reaction context still source-incomplete, USDT.D fallback provided a sample but CoinGecko primary returned `GLOBAL_HTTP_403`. These are separate source-quality observability issues, not license for fabricated USDT.D data.

## Exact defect and correction

The existing read-only reconciliation derived `PRIORITY_NOW` from a current upstream discovery `canonical_ready=True` hint, then unconditionally displayed **"Canonical READY aktif pada opportunity current"** and **"FOLLOW_CURRENT_READY_PLAN"**. For CVXUSDT/KITEUSDT at the verified snapshot, `current_ready_identity_source=null`, and no exact READY signal/plan hash was bound. The separate P2-A comparison correctly marked `canonical_ready_identity_verified=false`; the narrative was therefore internally contradictory and could encourage false entry.

Correction in existing `spot_v4_web/candidate_reconciliation.py`:

1. Compute the complete existing exact-identity predicate first (opportunity + generation + current BS context + immutable READY signal and plan hash; no symbol-only or historical fallback).
2. Supply that predicate to the existing operational explanation.
3. For `PRIORITY_NOW` without exact READY proof, explain **discovery priority, unverified current READY**, set descriptive blocker `CURRENT_READY_IDENTITY_UNVERIFIED`, and action `WAIT_EXACT_CURRENT_READY`.
4. Preserve old "Canonical READY aktif"/`FOLLOW_CURRENT_READY_PLAN` wording only when exact READY is proven.
5. Do **not** alter Primary4 ordering, raw discovery disposition, the original `canonical_ready` evidence flag, Signal Dev, live quote collection policy, READY/BE/LIVE authority, or any trade plan.

## Tests and deployment gate

- Focused four hermetic regression cases: unverified priority, verified current READY, unchanged NEAR_ENTRY, and P2-A comparison never authorizing an unverified entry.
- Isolated VPS source staging SHA256 **`15af6c9b30793e9134884ca402f94b33013668207e2f64226c4a03cb4687a5c1`**; verified byte-identical to Git branch source. Four focused tests PASS under existing trusted Web venv; prior original release remains untouched.
- Before production acceptance, create a **separate versioned presentation release**, update only this one source file; pin all original dependencies; atomically switch the original presentation `current` symlink through the existing `fresh-rotation-web.service` process, preserve old symlink/release for rollback, and validate `/health`, `/api/latest`, and active P2-A semantics. NEVER overwrite the immutable old release in place.
- If deployment hasn't been independently verified, state `SOURCE_TESTED / DEPLOY_HOLD`, not `DEPLOYED_ACCEPTED`.

## Roadmap boundaries and next decision

P0 owner/READY integrity is the current first gate. P1 L3 ledger is already deployed and should not be reopened. P2-A currently provides valid observational shortlist only; next authoritative improvement area is **P2 FAST 15M/5M/1M timing and structural SL/risk causal evidence**, using the named independent regression fixtures, rather than boosting signal count. P3 insufficient independent samples, P4 calibration and P5 forward promotion remain gated.

The **Research Web A2 stale** status is **deprioritized** and should not be repaired merely to make a research dashboard green unless an actual dependency on canonical decision quality is proven.

No manual candidate trades, no BE connection, no Binance order placement.
