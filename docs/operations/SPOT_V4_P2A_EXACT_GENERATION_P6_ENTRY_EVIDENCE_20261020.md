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
