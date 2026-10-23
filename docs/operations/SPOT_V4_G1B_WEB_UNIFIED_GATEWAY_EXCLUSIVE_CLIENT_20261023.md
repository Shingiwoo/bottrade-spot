# G1B Web exclusive actual single-market gateway UDS client

Date 2026-10-23 WIB. Source and staged direct-mode release only.

## Verified issue and fix

Current Web transport governed_uds uses old governor-web/market.sock. Actual single Web/BS/PAPER egress listens at governor-all/market.sock. Switching old mode would NOT cut over Web to the shared ledger, even if Binance policy were valid.

New opt-in SPOT_V4_G1B_WEB_REST_TRANSPORT=governed_uds_unified targets ONLY gateway-all socket, verifies UID977/GID971 and exact active gateway systemd MainPID, preserves original URL/query public Spot GET allowlist and response bounds, and NEVER calls direct opener if socket is absent. Existing legacy governed_uds and default direct modes unchanged; WebSocket source untouched.

Three focused offline tests PASS for active exact PID, missing unified socket no-direct-fallback, original direct behavior. Only two source files touched.

Critical correction from root VPS audit: BS/PAPER kernel process UID977 already equals gateway socket UID977, so distinct primary GID973/GID972 does NOT block Unix connect. Unnecessary supplementary-group configuration was tested and reverted; both services restored original identity. Do not make false GID-blocker claims.

Deploy via reviewed immutable clone of current Web presentation and replace exactly two Git-pinned files. Preserve Macro historical ETF release, direct mode and original Web service. Verify Web health/macro/sonar and source SHA with rollback. Actual governed activation awaits legitimate full-IP owner attestation, real live network quota gateway and no-bypass coordinated cutover, then Micro and Sonar fresh. No real Binance market or trading changes in this source milestone.

Status: WEB_UNIFIED_SOURCE_CLIENT_PASS / LIVE_SHARED_IP_GOVERNOR_HOLD / SONAR_LIVE_HOLD.

## Actual Web presentation VPS closeout — 2026-10-23 19:32 WIB

PR #1552 merged source Git SHA 1f08573e050498a78659ed5deac38d36f66579fc, three narrow tests PASS. Actual current Web presentation previous release was etf-btc-historical-aba1bdb4-20261023, cloned into web-g1b-unified-client-1f08573e-20261023. Only two Web UDS client and REST sender telemetry source files were replaced from exact merged Git SHA, checked byte parity. All remaining files, including Macro historical ETF, were hash-identical. Atomically repointed current presentation symlink and restarted ONLY fresh-rotation-web.service in preserved direct mode.

Actual verification: Web /health, /macro, /sonar, /api/v2/sonar HTTP200; Sonar correctly STALE with 100 historical coins; Research Evidence unauthenticated HTTP401; BS/PAPER services remain active. No Binance gateway traffic, Sonar history changes, orders or trading. The new Web governed_uds_unified mode remains OFF pending actual gateway Internet and no-bypass acceptance.

Root-only 0600 rollback manifest /opt/bottrade-spot/rollback/g1b-web-unified-client-1f08573e050498a78659ed5deac38d36f66579fc/rollback_manifest.json includes the old pointer, two Git source hashes, and atomic pointer restore plus only-Web restart.

Correction: a temporary supplementary group test on BS/PAPER was reverted because same UID977 already owns the gateway socket, and final /proc process groups returned to exactly their original GID973/972. No permanent change to the BS/PAPER systemd units.

Actual verdict: WEB_EXCLUSIVE_SHARED_GATEWAY_CLIENT_SOURCE_DEPLOY_PASS / LIVE_GOVERNOR_HOLD / MICRO_AND_SONAR_FRESH_HOLD.
