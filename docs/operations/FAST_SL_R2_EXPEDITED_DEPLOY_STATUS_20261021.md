# FAST/SL R2 PAPER expedited deployment status — 2026-10-21

User directs expedited PAPER-only deployment, no redundant Telegram/PAPER backup. Legacy Signal Dev status checked current active_position_count=0, active_signal_count=0, Telegram=disabled. Prior 31-root, 4479-file backup + isolated restore PASS is reused. No LIVE orders authorized.

## Deployed component
Nonroot GET-only Binance public broker spot-s8-public-market-bs.service was started on VPS and verified active/running UID977, socket /run/bottrade-spot-public-market/bs/market.sock (0660). Real BTCUSDT public ticker e2e via UDS UID979 PASS without API credentials.

## Source fix and staging
Actual Git client blob 2df74dc44a212f4da05dcacb6e6af69379ec031f mismatched stale S8 Fresh Rotation pin acb3edd.... PR #1444 https://github.com/Shingiwoo/bottrade-spot/pull/1444 corrected S8-only pin (legacy unchanged); 141/141 targeted tests PASS; merged Git SHA 6ce3367c1463a19e3c4885303850c918fa3fe86b. Immutable root-owned new release assembled at /opt/bottrade-spot/releases/6ce3367c1463a19e3c4885303850c918fa3fe86b with verified code hashes and reused root-owned venv. Executed isolated BS test under UID979 with scrubbed env and dedicated broker socket/UID; no Binance API keys.

## Blocking functional smoke
New candidate BS CLI exited RC0 but essential stages FAILED: BS_PURE_DISCOVERY_SIDECAR=FAIL_CLOSED_NATIVE_DISCOVERY_REFRESH (RC2), BS_FRESH_ROTATION_SIDECAR=FAIL_CLOSED_REFRESH (RC1). Fresh native scanner stack showed s8_public_market_uds_client_v1.py sock.recv -> TimeoutError timed out during GET /api/v3/exchangeInfo. Unified Opportunity, Final Qualification and Canonical READY all SKIP_UPSTREAM_NOT_PASS. A tiny broker ticker request succeeds, but full exchangeInfo does not finish before response timeout. RC0 of orchestrator is NOT successful signal readiness.

## Exact deployment boundary
PUBLIC BROKER DEPLOYED. New FAST/SL R2 BS and Signal Dev PAPER primary services NOT CUT OVER because discovery fails. Legacy production timers and source continue operating, no source hotpatch, historical data reset, new scheduler, Telegram sends or LIVE orders. Next single action: repair/verify bounded exchangeInfo broker response handling (latency/size/upstream), without removing GET-only/nonroot/network isolation. Test real Pure+Fresh+READY then do scoped service cutover with rollback. Do not repeat backup/cron audits. One session timebox observed.
