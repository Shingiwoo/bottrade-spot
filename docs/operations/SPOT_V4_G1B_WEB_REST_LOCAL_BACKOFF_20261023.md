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

## Verified production closeout — 2026-10-23 12:27 WIB

- Source PR #1521 MERGED, Git commit 6468890bf37867f198d3eb833d93caec50c678b7.
- Audit, repair and tests PASS: 3 new focused tests plus 13 existing source telemetry tests, total 16 PASS.
- Deploy PASS: immutable Web-only release at /home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-g1b-rest-backoff-6468890b-20261023. The prior active Sonar/BTC-preserving release was cloned and ALL OTHER Web files remained byte-identical; only spot_v4_web/g1b_spot_rest_sender_telemetry_v1.py was replaced with exact Git SHA content. New source SHA256 dd7dbf49d3c580422adcb9fa0a5bc953ae6dd92f3492db63fe863af13e1a7ac3.
- One systemd drop-in at /etc/systemd/system/fresh-rotation-web.service.d/99-g1b-web-rest-local-backoff-20261023.conf sets SPOT_V4_G1B_WEB_REST_BACKOFF=1. After atomic presentation/current cutover, daemon-reload and fresh-rotation-web.service restart, the running PID environment was independently verified to include this exact flag.
- HTTP runtime Verify PASS: /health=200, /sonar=200, /api/v2/sonar=200, historical coin total 100 and truthful ui.status=STALE, FAST total 5; unauthenticated private /api/v2/research/evidence=401.
- Actual post-restart Web service journald captured 10 natural public REST responses (6 KLINES, 4 TICKER_PRICE) all status HTTP200 and all with real X-MBX-USED-WEIGHT headers. NO REAL 429/418 WAS TRIGGERED. The fake 429/418 backoff contract is accepted by the focused no-network tests only.
- The BS and PAPER market broker services, inert UID980 Micro HOLD broker, existing BS/PAPER timers all remained ACTIVE. Protected Micro latest size 380927 mtime epoch 1791690090 and legacy Sonar latest size 273989 mtime epoch 1792623103 unchanged. No Micro worker activation, market route cutover, READY/PAPER/BE/LIVE mutation or Sonar history migration.
- Root-only rollback manifest mode 0600: /opt/bottrade-spot/rollback/web-g1b-rest-backoff-6468890b-20261023/rollback_manifest.json. It stores old/new Web pointer and source hashes, one drop-in, 200/401 receipts and restore procedure. Original immutable Web release remains available. The rollback is limited to presentation/current and the new drop-in, followed by Web restart; no trading-service restore.
- Limitation: the backoff is IN-PROCESS Web only, resets on process restart, and does not govern BS/PAPER/Micro or independently inventory all public IP senders. Root-attested ALL-SENDER shared-IP admission remains HOLD.

Final milestone verdict: WEB_LOCAL_429_418_BACKOFF_DEPLOY_VERIFY_PASS / GLOBAL_IP_GOVERNOR_NOT_WIRED / MICRO_PRODUCER_HOLD / SONAR_PRODUCER_HOLD.
