# Global Invariants

Status: **CANONICAL_ACTIVE**
Version: **1.0.0**

The following rules survive every sector-level repair unless a dedicated governance-major change explicitly replaces them.

1. `PAPER_TRADING=true`.
2. `LIVE_TRADING=false`.
3. `BLOCK_LIVE_ORDER=true`.
4. Research/shadow output cannot directly create or mutate canonical READY.
5. Outcome/future data may not feed a point-in-time decision.
6. Crypto-only eligibility uses the canonical exact-membership gate; historical excluded artifacts may remain only as audit evidence.
7. One generation identity denotes one immutable generation episode identity.
8. A terminal signal generation does not by itself authorize mutation of lineage/opportunity history.
9. Telegram is presentation only and never decides READY.
10. BS decides symbol/opportunity, lane, strategy, profile, entry, invalidation, targets, exit profile and final qualification.
11. BE may execute an immutable BS plan but may not invent or alter BS thesis.
12. No plan becomes canonical merely because tests pass.
13. Promotion replaces/supersedes the old canonical rule; it must not silently stack duplicate owners.
14. Cross-sector semantic changes are promoted atomically with version compatibility declared.
15. Git merge is not deployment. Active behavior is established by exact deployed SHA + receipt + runtime parity.
16. Runtime code absent from Git is source drift; Git code not deployed is not active runtime.
17. Frozen cohorts, watermarks and historical evidence are immutable unless their own versioned contract explicitly permits transformation.
18. Binance symbol/order constraints must be read from current exchange metadata/filters at the execution boundary; BS must not hard-code exchange execution assumptions into trading thesis.
