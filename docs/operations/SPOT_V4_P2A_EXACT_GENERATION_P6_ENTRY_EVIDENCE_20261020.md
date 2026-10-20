# P2-A — Exact-generation P6 entry evidence for current candidate comparison
**2026-10-20 | Roadmap P0–P5: P2-A | Read-only additive projection, NO TRADE AUTHORITY**

## Purpose and original source

The current operational roadmap P0–P5 prioritizes better BS candidate selection and truthful WAIT/SKIP evidence before P2-B FAST entry timing or P3–P5. Primary4 is discovery, not BUY, and UI cannot manufacture a trade ranking.

VPS preflight 2026-10-20: Canonical Web FRESH; 72 protected candidates, 60 exact current opportunities, zero current exact READY; best_coin_now=null. The original BS P6 research packet contains entry_policy_status, entry_execution_readiness.state, generation_id, original Market Context ID and closed-bar geometry. Market Context and P6 can update asynchronously: observed earlier 67/67 P6 IDs differed from new MC; later coherent pair 67/67 IDs matched. The proper solution is never to join by symbol or infer P6 data on a newer MC cycle.

On one coherent snapshot, two of four focus candidates had exact original research entry evidence: CVXUSDT WAIT_RETEST / WAIT_5M_BEARISH_STRUCTURE and KITEUSDT WAIT_RETEST / WAIT_15M_STRUCTURE_RESET. These are observed BS research WAIT states, not order signals, and focus symbols may change with later cycles.

## Read-model change

Original Web comparative_market_rs.py adds verified_source_p6_entry_context for existing original P6 and MC packets. No new network request, scheduler, data collector, API endpoint, trading owner, or market feed.

The verifier requires original P6 RESEARCH_ONLY source, no trading mutation, no future/retrospective/outcome reads, monotonic timestamps with bounded freshness; one-to-one exact current Opportunity, matching nonempty Generation ID and symbol; original Market Context ID matching the verified RS source; and closed-bar as-of geometry with causal boundary verified.

Existing comparator adds p6_entry_evidence_source_observational and p6_entry_evidence_exact_current_generation for available proof. When P6 entry evidence is exact but separately verified P6 flow/quote is absent, its alignment state is P6_ENTRY_OBSERVED_FLOW_UNVERIFIED. Source evidence remains observation-only; even a P6 ENTRYABLE_RESEARCH_CANDIDATE never grants READY, PAPER or LIVE authority.

Without exact proof, P6 entry projection is null. The comparator still protects the existing structural SL/RR gap, liquidity and immediate flow gaps, macro source completeness, best_coin_now=null, entry_plan_authorized=false, the exact READY predicate and original Primary4 order. Do not infer a risk/target plan from partial P6 entry telemetry.

## Tests and deployment requirements

Seven focused tests cover positive exact generation; wrong Generation, wrong MC, stale/future time, invalid authority/causality, missing causal geometry, and negative no-trade behavior. Run four prior P0/P2-A READY identity tests. Git docs sync and required governance must pass.

Deploy only as a new versioned Web presentation release with old immutable release retained, a verified diff of three intended source files, atomic current symlink, scoped service restart, natural Web read-model checks, root-only backup/receipt and rollback. A coherent natural P6 comparison must be observed before claiming natural source acceptance; otherwise explicitly HOLD that sub-gate. No change to Source READY, Signal Dev/PAPER, Telegram, BE, LIVE or exchange orders.

P2-A remains PARTIAL until complete comparable entry/structure/flow/risk evidence and operator Trade Decision Board are validated. Research Web A2 stale is not in scope.

## 2026-10-20 — Production read-model acceptance (18:40 WIB)

**Verified deployment: ACCEPTED_WEB_API, not P2-A full completion.** The source changes were merged in PR #1342, Git main commit `14b7edf58a6655ef63fcd14187e649799d2efd70`.

- Exact original Web presentation release: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/p0-p2-ready-explain-1e0a4d48-20261020`, preserved intact for rollback.
- New separate release: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/p2a-p6-exact-14b7edf5-20261020`; exactly three Python source files changed. They match the source-tested commit: `comparative_market_rs.py` SHA256 `2d56ecf016fe7daee0eaa47993a03bc0e3f830cf5219d6472cbfe92f6044a7e8`, `comparative_selection.py` SHA256 `ed8fc6d0a89df56da6978f2ac857094d48a78683bd832863b38f6e6d6cfa16ee`, `candidate_reconciliation.py` SHA256 `2718f507ae77c9a99e9cc7e93918bff847e86b11a356bf175cb39572492f6a89`.
- Switched only the existing Web `presentation/current` symlink atomically and restarted only the existing `fresh-rotation-web.service`. Automatic scoped old-pointer rollback was armed for any cutover/acceptance failure. No restart or manual cycle of Unified BS, Signal Dev or any other trading service; both timers remained active.
- Natural read-model acceptance as of **2026-10-20T11:40:52Z / 18:40:52 WIB**: `/health` HTTP 200 FRESH; `/api/latest` FRESH, 0 lifecycle errors, decision authority NONE, 71 observed protected candidates, 0 exact current READY, `best_coin_now=null`, Primary4 `CVXUSDT / KITEUSDT / OSMOUSDT / AVAUSDT` (time-variable discovery examples, not a ranked BUY list).
- Source-exact current-generation P6 evidence PASS on sampled real source records: CVXUSDT `WAIT_RETEST / WAIT_5M_BEARISH_STRUCTURE` and KITEUSDT `WAIT_RETEST / WAIT_15M_STRUCTURE_RESET`. Evidence remains RESEARCH_ONLY and `entry_plan_authorized=false`. Unverified P6 sources show null/UNAVAILABLE rather than stale cross-cycle entry facts. P0 exact READY claim guard remains enforced.
- Root-only audit evidence: `/mnt/spot/research/ops_audit_receipts/root/p2a_p6_exact_cutover_20261020T1140Z/acceptance.json` and `events.log`, old/new HTTP snapshots, source SHA attestation, exact three-file diff; previous immutable release remains available.
- Seven new source focused tests and four P0 READY regressions PASS (11 total); documentation sync PASS. No BE/LIVE/PAPER/Telegram authorizations changed.

**Remaining P2-A blocker:** No verified comparable structural SL/RR and genuine immediate flow/spot quote liquidity for all candidate decisions; macro source completeness remains degraded on sampled contexts. Consequently **no valid best-coin trading recommendation is produced**, and integration of full causal suitability into operator Trade Decision Board is still incomplete. P2-A remains `PARTIAL`; do not advance to canonical P2-B entry/SL changes or P3–P5 promotion solely on this release. Research Web A2 stale is out of scope.
