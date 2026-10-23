# G1B Custom Signal 1m direct Binance sender: explicit cutover HOLD

Date 2026-10-23 WIB. Scope: preserve Custom Signal timer and its read-only lifecycle pipeline while preventing the source's direct Binance KLINES GET during a future governed Web/BS/PAPER maintenance cutover.

## Actual source and runtime audit

Active spot-v4-custom-signal-v1.timer starts original root oneshot spot_v4_custom_signal_tracker_v1.py. It can call scripts/spot_v4_g1b_custom_signal_sender_receipt_v1.py::observed_klines_get for api.binance.com/api/v3/klines (BTC/coin lifecycle interval 1m). The existing sender observes weight headers but explicitly does NOT reserve or enforce the shared IP ledger. A full 24-hour journal query of the existing sender telemetry contained zero recorded upstream Binance request receipts; this means dormant demand during that window, NOT a guarantee there can be no future requests. This source is an additional ungoverned potential IP tenant, so the trusted all-senders-admission flag cannot yet be asserted for normal operation.

Official Binance Spot docs https://developers.binance.com/en/docs/products/spot/rest-api : weights apply per IP and 429/418 require backoff.

## Scoped fix and operating mode

New optional environment SPOT_V4_G1B_CUSTOM_SIGNAL_BINANCE_EGRESS supports only direct (default: exact existing single synchronous requests.get with telemetry) and hold. When hold, only the direct Binance 1m KLINES sender declines BEFORE the requests.get operation, emits a bounded redacted CUTOVER_UNGOVERNED_DIRECT_HOLD receipt with no symbol, credentials or private data, then raises a requests.ConnectionError. No retry, alternate URL, direct fallback or dummy market candle is injected. Any invalid mode is rejected before HTTP.

This is a temporary fail-closed maintenance state, NOT fresh lifecycle market data, and does NOT mean the Custom Signal owner is governed. The main Custom Signal tracker can continue other work; if it needs 1m lifecycle follow-through, that specific operation may be unavailable while hold is active. Protect this tradeoff and verify the real one-shot timer result. Do NOT use this mode indefinitely as a substitute for moving the custom feed to the reviewed gateway.

Three synthetic, no-network tests PASS: hold rejects before HTTP with explicit receipt; default direct invokes original HTTP exactly once; invalid mode rejects.

Deploy as clone of the actual running Custom Signal release, change only the reviewed sender file, pin source hash and preserve all other files. Install only one opt-in service drop-in to activate hold, trigger one manually supervised Custom Signal run, ensure unit exits successfully, original timer remains active and no direct Binance request occurred. On failure remove opt-in, restore original pointer and restart only affected oneshot/timer. Document actual VPS receipt and root-only rollback in Git.

## Other remaining global prerequisites

Web ETF direct Binance REST bypass fixed and deployed via PR #1557. Web, BS, PAPER unified transports are source ready and prior Unix-only rehearsal was accepted; no actual global operator policy, initialized live shared-IP ledger or permanent no-bypass cutover exists. Distinguish other timers/third-party IP tenants from Binance senders before actual attestation. Then real Binance first-minute + subsequent-minute receipts, Micro UID980 fresh, and Sonar fresh must pass.

Predeploy verdict: CUSTOM_SIGNAL_DIRECT_BINANCE_EGRESS_HOLD_SOURCE_QA_PASS / LIVE_GLOBAL_IP_GOVERNOR_HOLD / SONAR_LIVE_HOLD.

## Actual VPS deployment and acceptance — 2026-10-23 20:53–20:57 WIB

- Source PR #1559 MERGED Git SHA 48c91f068061cebb38640f21c085a2637be5a84b. Exactly three new focused offline tests PASS.
- Actual current Custom Signal release /home/coin_screener_v4_0_0_rc1_1/custom_signal/releases/g1b-custom-sender-0c21b624-20261023 was cloned into immutable /home/coin_screener_v4_0_0_rc1_1/custom_signal/releases/g1b-customsignal-direct-hold-48c91f06-20261023. Only scripts/spot_v4_g1b_custom_signal_sender_receipt_v1.py replaced by exact merged Git source; full-tree hash comparison confirmed every other code file byte-identical.
- Installed one scoped systemd source opt-in /etc/systemd/system/spot-v4-custom-signal-v1.service.d/98-g1b-no-ungoverned-binance-rest-20261023.conf with SPOT_V4_G1B_CUSTOM_SIGNAL_BINANCE_EGRESS=hold. A first attempt failed because the service drop-in directory did not yet exist; verification confirmed no half-installed override or changed release and the timer remained active. Created missing directory, staged reviewed source, atomically switched the current symlink with the timer paused, daemon-reloaded and resumed the timer.
- Actual runtime under production Python/real pinned source invoked the original observed_klines_get with the flag and received explicit ConnectionError CUSTOM_SIGNAL_DIRECT_BINANCE_EGRESS_HOLD, with redacted CUTOVER_UNGOVERNED_DIRECT_HOLD telemetry and **zero outbound GET**. This was a deliberate negative test, not a real Binance header. The automatic one-shot Custom Signal service scheduled at 20:56 WIB completed Result=success, ExecMainStatus=0; Custom Signal timer remained active.
- Root-only mode0600 rollback manifest at /opt/bottrade-spot/rollback/g1b-customsignal-direct-hold-48c91f06-20261023/rollback_manifest.json contains current/previous release, exact source and drop-in hashes and reverse source pointer/opt-in steps. No extra live Telegram test was manually triggered, no trading execution, no historical Micro/Sonar mutation.
- Operational limitation: while the hold flag is active, any 1m lifecycle KLINES request is intentionally unavailable; this is a DEV cutover safety hold, not final Custom Signal integration or all-IP quota enforcement. After actual shared governor admission, Custom Signal market reads must be routed through a reviewed governed channel or an explicit operator release plan. Keep this limitation visible.
- Prior Web ETF direct Binance REST bypass also closed in current Web presentation via PR #1557, and recorded in PR #1558. Original BS/PAPER/Web remain in direct mode with full-IP operator attestation and live quota ledger absent.

POSTDEPLOY verdict: CUSTOM_SIGNAL_DIRECT_BINANCE_HOLD_DEPLOY_PASS / ACTUAL_NEXT_TIMER_SUCCESS_PASS / WEB_ETF_DIRECT_BYPASS_CLOSED_PASS / GLOBAL_IP_GOVERNOR_LIVE_HOLD / MICRO_SONAR_LIVE_HOLD.
