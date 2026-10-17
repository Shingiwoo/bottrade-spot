# P2-A Market RS source-binding checkpoint — 18 October 2026

Status: SOURCE TEST PASS; PRODUCTION DEPLOYMENT PENDING.

Previous Web release stays at Git 66b1f9aeb8df3d9d6c3b21e4a3218b2b11e66999. This branch is based on c773adfa5f3fe4a313840b39600fc42a7cad0974.

The existing Unified Market Context producer provides Opportunity identity, source evaluated time, closed-bar cutoffs, market_context_id, RS versus BTC 1H/4H/24H and 1H RS slope. It does not supply the current canonical Generation or episode. The new optional Web read-model helper checks matching original Unified BS snapshot, unique Opportunity and symbol, positive episode from existing reconciliation, same first-seen instant, valid finite RS and closed-bar evidence, fresh observed time, producer safety flags and absence of future/retrospective joins. Invalid or missing source returns no RS. It never creates a score or best coin, and never authorizes entry or READY.

The existing candidate reconciliation gains only optional observational market RS; no new endpoint, scanner, panel or trading control. Primary-4 sorting is unchanged. Flow, structural invalidation/RR, BTC/USDT.D comparable binding and Generation/episode source proof remain pending per SOP ANALISIS CRYPTO v2.1; V2.2 entry timing remains shadow. Official Binance Spot REST documentation: https://developers.binance.com/en/docs/products/spot/rest-api . No exchange API is changed.

74 focused regression tests PASS on Git code and synthetic negative controls, including wrong snapshot, stale/future source, duplicate Opportunity or symbol, invalid candle cutoff, NaN RS, and false READY. Production packet parity was not verified: inspection of original BS research files via SentinelX was blocked by tool safety checks. Therefore the source change is not authorized for a Web cutover. Do not treat a source fixture as live proof.

Next acceptance: authorized current original BS Market Context/Opportunity identity inspection, read-only full adapter source test, immutable Git blob release, GET/API and four Chromium viewports, and rollback to previous Web on failure. Do not deploy this source merely to clear the hold.
