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
