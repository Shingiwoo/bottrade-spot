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

## 2026-10-20 — Controlled canonical Web cutover and production acceptance

The earlier source-tested deployment gate above has now been executed successfully, with no canonical trading-authority change.

- Git source merged in **PR #1340**, SHA `1e0a4d48a50d9d828ff3f696802d311cf9d02c35`.
- Existing presentation service: `fresh-rotation-web.service`; existing `/home/coin_screener_v4_0_0_rc1_1/presentation/current` symlink was atomically switched to a **new separate versioned immutable release** `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/p0-p2-ready-explain-1e0a4d48-20261020`. The previous `macro-etf-91bd9ee9-20261020` release was preserved in full for rollback.
- Exactly one application source changed between the old and new presentation releases: `spot_v4_web/candidate_reconciliation.py`. SHA256 `15af6c9b30793e9134884ca402f94b33013668207e2f64226c4a03cb4687a5c1` matches the merged Git source and isolated tested copy. Four focused regressions PASS; documentation sync PASS.
- A first deploy script failed a **package-diff check before source switch** because `diff -qr` returns code 1 when it correctly finds a differing file. The original Web remained running and `FRESH`; the check was corrected to accept exactly the intended one-file delta before the successful activation.
- Successful controlled restart and post-cutover verification **2026-10-20 10:36:45 UTC (17:36:45 WIB)**: `/health` HTTP 200 `FRESH`; `/api/latest` `ui.status=FRESH`, `lifecycle_error_count=0`, `decision_authority=NONE`. Both Unified BS and Signal Dev timers remain active, unchanged Native bridge hash.
- Two current `PRIORITY_NOW` discovery candidates (CVXUSDT, KITEUSDT) lacked exact READY identities and now surface `CURRENT_READY_IDENTITY_UNVERIFIED` and `WAIT_EXACT_CURRENT_READY`, **not** `Canonical READY aktif`; P2-A `entry_plan_authorized=false`, exact READY count 0, best trade coin still null.
- The continuously refreshed Primary4 watchlist at acceptance comprised CVXUSDT, KITEUSDT, CHIPUSDT and ZROUSDT. It is a timestamped **discovery shortlist**, not a promise of same candidate identities at future cycles. Source selection and slot semantics were untouched.
- Signal Dev still has **0 admitted** (183 rejected at final receipt, including historical candidates); no admission bypass, synthetic READY, Telegram route modification, BE link, Binance order or LIVE mutation was made.
- Protected root-only evidence with full pre/post endpoint snapshots, diff, original release path and final acceptance: `/mnt/spot/research/ops_audit_receipts/root/p0_p2_ready_explain_cutover_20261020T1035Z/ACCEPTED.json` plus event log and health snapshots.

**Final disposition:** `DEPLOYED_ACCEPTED_P0_P2A_WEB_PRESENTATION_GUARD`. This fixes a misleading entry instruction but does **not** prove the canonical BS can issue more qualified entry signals. Next roadmap work should focus on P0 macro source quality and P2 FAST timing/structural invalidation causal evidence, then P3–P5 in sequence. Do not prioritize repair of the non-authoritative stale Research Web A2 page absent proven operational dependency.
