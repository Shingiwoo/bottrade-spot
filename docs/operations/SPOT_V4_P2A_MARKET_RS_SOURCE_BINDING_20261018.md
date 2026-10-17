# P2-A Market RS source-binding checkpoint — 18 October 2026

Status: SOURCE TEST PASS; PRODUCTION DEPLOYMENT PENDING.

Previous Web release stays at Git 66b1f9aeb8df3d9d6c3b21e4a3218b2b11e66999. This branch is based on c773adfa5f3fe4a313840b39600fc42a7cad0974.

The existing Unified Market Context producer provides Opportunity identity, source evaluated time, closed-bar cutoffs, market_context_id, RS versus BTC 1H/4H/24H and 1H RS slope. It does not supply the current canonical Generation or episode. The new optional Web read-model helper checks matching original Unified BS snapshot, unique Opportunity and symbol, positive episode from existing reconciliation, same first-seen instant, valid finite RS and closed-bar evidence, fresh observed time, producer safety flags and absence of future/retrospective joins. Invalid or missing source returns no RS. It never creates a score or best coin, and never authorizes entry or READY.

The existing candidate reconciliation gains only optional observational market RS; no new endpoint, scanner, panel or trading control. Primary-4 sorting is unchanged. Flow, structural invalidation/RR, BTC/USDT.D comparable binding and Generation/episode source proof remain pending per SOP ANALISIS CRYPTO v2.1; V2.2 entry timing remains shadow. Official Binance Spot REST documentation: https://developers.binance.com/en/docs/products/spot/rest-api . No exchange API is changed.

74 focused regression tests PASS on Git code and synthetic negative controls, including wrong snapshot, stale/future source, duplicate Opportunity or symbol, invalid candle cutoff, NaN RS, and false READY. Production packet parity was not verified: inspection of original BS research files via SentinelX was blocked by tool safety checks. Therefore the source change is not authorized for a Web cutover. Do not treat a source fixture as live proof.

Next acceptance: authorized current original BS Market Context/Opportunity identity inspection, read-only full adapter source test, immutable Git blob release, GET/API and four Chromium viewports, and rollback to previous Web on failure. Do not deploy this source merely to clear the hold.

## Follow-up: Deterministic Market Context ID must match original producer

**Date:** 18 October 2026 WIB. This is a source-only hardening of the existing P2-A projection; it does not authorize the withheld production deployment.

The original producer `screener_v33/spot_v4/unified_market_context_v1.py::_snapshot_id(opportunity_id, observed_at)` computes `MC-` followed by the first 20 hexadecimal SHA-256 digits of `SPOT_V4_UNIFIED_MARKET_CONTEXT_V1|<opportunity_id>|<normalized UTC observed_at>`. The previously merged P2-A helper checked only that a nonempty `market_context_id` existed. That permitted a packet with the correct other fields but a forged/out-of-cycle context ID to appear as observational RS.

The helper now reconstructs this **same original deterministic ID** from the validated Opportunity ID and observed UTC instant, and rejects any mismatch. Equivalent valid `Z` / `+00:00` timestamps compute the same original instant and ID. No new SHA of an input packet is invented: the producer does not attach a source packet hash or canonical Generation/episode to this model, so these still **cannot** be claimed. This is an integrity guard, not an authorization to rank or trade.

Current tests **76/76 PASS** across existing P2-A, K1/K2, Native/P1 and new invalid-ID/UTC form cases. No runtime source, service, paper, Telegram, BE or LIVE action was modified. The unchanged original Web remains on immutable release `66b1f9aeb8df3d9d6c3b21e4a3218b2b11e66999` with `/health=FRESH` at the start of this session. Direct live original BS research packet acceptance remains blocked by the prior SentinelX tool safety controls; do not retry through a substitute tool or force a positive. **Production acceptance remains HOLD until authorized exact-current Market Context and Opportunity evidence can be reviewed**, followed by a Web-only immutable cutover with rollback and four viewport browser QA.
