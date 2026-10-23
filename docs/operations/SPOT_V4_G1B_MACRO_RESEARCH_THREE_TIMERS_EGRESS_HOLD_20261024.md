# G1B: three independent research timers can bypass shared Binance IP admission

Date: 2026-10-24 WIB. Scope: a single staged no-network-bypass source overlay for three actual Macro/Research Binance REST owners, not Web presentation source.

## Root VPS evidence
Current running timer services use PYTHONPATH=/home/coin_screener_v4_0_0_rc1_1/app rather than presentation/current. Exact direct public Binance urllib callers:
- spot-v4-etf-btc-reaction-v1.service imports spot_v4_web.etf_btc_reaction_v1::_binance for klines/ticker.
- spot-v4-macro-daily-0700-v1.service imports spot_v4_web.macro_daily::_http_get for closed BTC candles.
- spot-v4-btc-wallstreet-session-v1.service imports spot_v4_web.btc_wallstreet_session_v1::_request(source=BINANCE) for BTC 5m; source YAHOO is distinct and must not be blocked.
The three legacy live module hashes differ from the Web presentation source; BTC Wallstreet module is not present in the current Git Web package. Replacing legacy modules with new Web source would change non-egress business logic. App root is a directory with env files, so do not copy entire app or app/.env into an immutable public release. Binance Spot IP request-weight and 429/418 reference: https://developers.binance.com/en/docs/products/spot/rest-api .

## Focused repair
- Pure helper spot_v4_web/g1b_research_binance_rest_hold_v1.py accepts only SPOT_V4_G1B_RESEARCH_BINANCE_REST=direct (default unchanged) or hold; hold raises before direct Binance REST, unknown modes reject. It does not create fake data or retry. No external HTTP in helper.
- Deterministic staging helper scripts/ops/spot_v4_s8_g1b_macro_three_timer_overlay_v1.py edits only the three reviewed exact source patterns in a cloned original 192 KB spot_v4_web package, never in place. Wallstreet checks source == BINANCE so Yahoo remains available. ETF vendor/Farside and unrelated research modules are unmodified.
- Six focused no-network test cases PASS. In actual VPS under user sentinelx the three staged modules all rejected before urllib, with deliberately forbidden HTTP opener and zero network GET. Whole-package hash comparison confirmed exactly three existing files changed and one new helper file added.
- Reviewed deployment: pin standalone package clone under root-owned /opt release and set only the three systemd oneshot services to load it with PYTHONPATH=overlay:original-app and explicit research Binance hold. Pause corresponding three timers while the shared governor owner mapping is unfinished to avoid repeated failed runs. This deliberately makes ETF Reaction, Macro Daily 0700 and BTC Wallstreet fresh snapshots unavailable; consumers must treat as HOLD. No live trading. Leave all other timers and original BS/PAPER/Web intact.
- Verify actual UID sentinelx source import, restricted Binance caller denial, effective systemd unit and timer pause, and protected root 0600 rollback. No real all-IP attestation/ledger or fake governor flag.

Remaining LIVE: attest all public-IP co-tenants/other intermittent REST owners, enforce root Web no-direct bypass while preserving WebSocket, coordinate governed gateway first-minute/rollover with real Binance receipts, admit Micro UID980, certify Sonar fresh with original nine historic files intact.

PREDEPLOY: THREE_INDEPENDENT_MACRO_DIRECT_BINANCE_OWNERS_GUARD_QA_PASS / GLOBAL_IP_GOVERNOR_LIVE_HOLD / SONAR_LIVE_HOLD.
