# G1B Web REST local Binance backoff — 2026-10-23

Scope: existing Web presentation REST only, not BS/PAPER/Micro or trading.

## Audit
WebSocket stream and direct Binance REST coexist. Active Web public REST calls cover exchangeInfo, klines, ticker/price. Journald showed 5,417 successful REST responses in a 24-hour sample, plus 102 in a 20-minute sample, with Binance IP weight headers. The original three-owner shared-IP governor omits Web. Reference: https://developers.binance.com/en/docs/products/spot/rest-api .

## Repair
Added feature-flagged in-process cooldown to the existing Web REST sender wrapper. With SPOT_V4_G1B_WEB_REST_BACKOFF=1, HTTP 429/418/403 arms a monotonic hold for all subsequent Web REST calls using that wrapper. A numeric Retry-After is respected; missing/unparseable values use 120/3600/300 seconds respectively, capped at three days. Blocked callers fail before HTTP. Original Binance HTTPError, sanitized telemetry, endpoint allowlist and WebSocket code remain unchanged.

## Acceptance and limitations
Three focused tests plus 13 existing telemetry tests: 16 PASS, with simulated HTTP responses only. Deploy by cloning the current immutable Web release, modifying only the tested source file and adding an environment flag to Web. Verify production API, private route and real response telemetry. Rollback restores previous Web release and service drop-in.

This is a local protection, NOT an atomic whole-IP governor. Other processes still bypass it; pre-existing in-flight requests and restart-local state are not covered. No new Micro requests or Sonar writes authorized.

Status: WEB_LOCAL_BACKOFF_QA_PASS; ALL_IP_GOVERNOR_HOLD; SONAR_LIVE_HOLD.
