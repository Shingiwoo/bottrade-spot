# G1B real shared gateway: next-minute Binance rollover

2026-10-23 WIB. Close actual shared gateway code bug before any live-IP quota activation.

## Actual blocker and fix

Unified gateway already had a real first-minute Binance exchangeInfo intent and completion, but it did not invoke the previously implemented durable NEXT-minute methods. As a result, a future LIVE cutover would admit data only until the first minute boundary, then fail closed indefinitely.

Modify ONLY scripts/ops/spot_v4_s8_g1b_unified_market_egress_gateway_v1.py. On ordinary reserve denial, ONLY fixed peer BS UID979 unfiltered public exchangeInfo may request begin_minute_probe. The core verifies that clock minute truly advanced, no inflight/ban/probe, correct owner cap, unique ID, and writes intent under flock/fsync BEFORE original single market GET. After original 200 response complete JSON decode, same upstream response rateLimits and real X-MBX-USED-WEIGHT-1M are committed via complete_minute_probe. A 429/418 poisons first and returns bounded Retry-After without a retry. PAPER, Web or other endpoints cannot bootstrap. First-minute path unchanged. Official Binance Spot docs: https://developers.binance.com/en/docs/products/spot/rest-api .

Three new focused no-network gateway tests PASS: valid next-minute intent -> exactly one GET -> matching completion; real 429 poisoning and never committing; PAPER rejected before HTTP. Four previous first-minute tests PASS: total seven targeted.

Runtime installation must create immutable source-pinned gateway app without altering other reviewed files, then update ONLY its systemd ExecStart/WorkingDirectory/PYTHONPATH using one scoped drop-in. Preserve network-ready 98 drop-in, UID977/GID971 socket, protected ledger directory and absent unverified all-IP policy. Verify no user service regression, source SHA, actual negative owner gate and root-only rollback. No global-IP policy invented or Web/BS/PAPER live modes changed.

Remaining production acceptance: independent complete same-public-IP Binance REST inventory, no-bypass including Web while preserving WebSocket, real root-attested policy and first-minute Binance exchangeInfo bootstrap, two successive minute rollovers under genuine shared headers, then UID980 Micro fresh and Sonar writer/fresh Web. Original nine Sonar history files already verified intact.

Predeploy: UNIFIED_FIRST_AND_NEXT_MINUTE_SOURCE_QA_PASS / LIVE_GOVERNOR_HOLD / SONAR_HOLD.
