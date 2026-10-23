# G1B Web ETF Binance REST bypass closure

Date 2026-10-23 WIB. Scope: one real unintended Web outbound Binance REST owner, without touching the separately scheduled ETF tracker or Farside data provider.

## Audit

Current production Web presentation already routes chart_data, alert_data, market_stream, macro_daily and quick_radar Spot GET calls through observed_public_urlopen. But spot_v4_web/etf_btc_reaction_v1.py directly called urllib.request.urlopen for Binance REST /api/v3/klines and /api/v3/ticker/price. This bypassed the Web owner UDS flag and shared global ledger while all other reviewed Web Binance callers could be switched to the governor. The same Web UI includes a separate Farside ETF source; it is not a Binance request and stays unchanged. The independent ETF scheduler uses its own frozen source and is not modified.

The root VPS also runs timer spot-v4-custom-signal-v1.timer with the actually deployed source pointing directly at api.binance.com/api/v3/klines. This is an ADDITIONAL active potential shared-IP tenant, not part of the three-owner gateway and not covered by this PR. Other active external research timers need source/egress inspection. Do not claim full IP attestation on the basis of fixing the Web module.

Official Binance Spot REST documentation: https://developers.binance.com/en/docs/products/spot/rest-api . Request-weight is IP-based; approved market data-only hostname data-api.binance.vision supports klines and ticker/price.

## Repair

Replace only the ETF Web _binance GET with observed_public_urlopen(request,timeout=9,opener=urlopen), retaining exact URL, GET, caller URL final validation, source 250KB response bound, parser, output and REST user-agent. On mode=direct this calls the original urllib opener unchanged. On explicit governed_uds_unified it uses the same reviewed exclusive, kernel UID977/GID971 active gateway MainPID-verified Unix-only client as other Web modules; no direct fallback when peer/socket/policy is absent.

Three offline focused tests PASS: ETF klines uses common Web wrapper and retains upstream schema; missing unified socket denies without any real urllib call; disallowed private ETF paths rejected before transport.

Deploy only the single exact Git-pinned source file into a hash-verified immutable clone of the currently running Web presentation. Preserve ETF Macro other files byte identical; Web mode remains direct until complete-IP owner policy and coordinated network enforcement. Verify /health /macro /sonar /api/v2/sonar 200 and private Research Evidence 401, rollback root0600. No data/research/trading state mutation. Postdeploy docs required.

Remaining global-IP LIVE blockers: active custom-signal timer direct Binance klines, any other not-yet-attested intermittent owners, and root Web ability to create unreviewed outbound HTTP outside these guarded modules. Need explicit systemd/source freeze/egress controls and operator evidence before attesting all_senders_admission_enforced. Then real gateway bootstrap+rollover, Micro UID980 and Sonar freshness. Do not certify LIVE prematurely.

Predeploy: WEB_ETF_BINANCE_UNIFIED_REST_SOURCE_QA_PASS / COMPLETE_IP_OWNER_ATTESTATION_HOLD / MICRO_SONAR_LIVE_HOLD.
