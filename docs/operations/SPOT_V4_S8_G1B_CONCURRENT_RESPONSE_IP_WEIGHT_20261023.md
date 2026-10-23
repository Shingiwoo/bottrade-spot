# G1B concurrent response receipt reconciliation

Date: 2026-10-23 WIB. Scope: isolated governor source correctness, not live broker cutover.

## Audit

- Two-minute real live journal sampling near 13:17 WIB observed BS public REST 705 HTTP200 responses (KLINES 680, TICKER_24H 25), PAPER 18 HTTP200 KLINES, Web 10 HTTP200 REST (KLINES 6, TICKER_PRICE 4). Upstream X-MBX-USED-WEIGHT-1M appears in all sources. No observed 429/418 in this sample.
- Binance Spot requests and X-MBX-USED-WEIGHT have shared IP weight semantics but do not guarantee strict response ordering among concurrent clients. Existing G1B core treated a valid smaller 1m header on later-arriving HTTP200 as an untrusted response, poisoning the whole IP even when the observation reflected an older upstream sample.
- Official Spot REST docs: https://developers.binance.com/en/docs/products/spot/rest-api

## Repair

- For previously reserved in-flight request ID with valid timely HTTP200 and current-minute header, used IP weight is reconciled conservatively as the maximum of previously recorded used weight and the new upstream observation.
- No reserved weight is refunded by the smaller header: reserved_total remains spent and existing per-owner and global 70% caps remain strict. Missing/invalid 1m header, stale/unknown request ID, wrong minute, failed 418/429 and other status still block requests until explicit recovery.
- No new Binance request, market transport, rate-limit policy attestation or Web/PAPER/BS/Micro sender cutover. Existing S8 trading and Sonar snapshots remain untouched.

## Targeted acceptance and deployment

Two new targeted tests cover parallel reversed response headers and global 429 poison; four relevant prior core tests: 6 PASS. Exact merged Git source goes into an isolated new immutable governor release, repointing only the manual readonly static G1B readiness unit. Require actual VPS HOLD_COMPLETE_OWNER_ATTESTATION_MISSING, zero market sends/state writes, original broker services active, no Sonar state mutation, and root-only rollback manifest. Document runtime result in Git.

Current verdict: CONCURRENT_IP_RECEIPT_QA_PASS / LIVE_GLOBAL_IP_GOVERNOR_HOLD / SONAR_PRODUCER_HOLD.

## Verified VPS deployment — 2026-10-23 13:25 WIB

- Source PR #1527 merged at cf7c0e5ffff16351358ace94ba88fb3fb61b0111.
- No large blanket suite: two focused tests and four existing relevant regressions: six PASS. The tests simulate out-of-order HTTP200 used-weight snapshots (retain conservative max, no refund) and real failed/429 response protection.
- Deployed source-pinned root-owned isolated G1B release /opt/bottrade-spot/releases/cf7c0e5ffff16351358ace94ba88fb3fb61b0111 with byte-for-byte Git SHA256 parity of s8_real_ip_governor_core_v1.py, SHA256 cba25038b882e73c5114bba30a1bd7402609d6d8e80b199e2a27e69d786cf2e6.
- Repointed ONLY static and manually invoked spot-v4-s8-global-ip-governor-readiness.service to new source; no existing Web, BS/PAPER, Micro or Sonar service release/cron altered. Old unit backed up; no new timers or market requests.
- Actual rootless UID977/PrivateNetwork=yes systemd invocation returned Result=success, ExecMainStatus=0, and journal HOLD_COMPLETE_OWNER_ATTESTATION_MISSING, market_requests=0, state_mutations=0, trading_mutations=0, live_ip_admission=false.
- Web, two existing active BS/PAPER broker services, deny-only Micro market socket and both S8 timers remain active. Micro historical latest and legacy Sonar latest sizes/mtime unchanged. Web Sonar HTTP200 and STALE with 100 historic coins; private Research unauthenticated HTTP401.
- Root-only rollback manifest: /opt/bottrade-spot/rollback/g1b-parallel-IP-receipts-cf7c0e5ffff16351358ace94ba88fb3fb61b0111/rollback_manifest.json, mode0600, preserving prior static unit, deployed source hash and negative readiness journal.
- **Still HOLD:** No real all-IP quota attestation, no trusted actual 1m bootstrap, and Web/BS/PAPER have not been moved to authenticated reserve-send-observe. Micro UID980 cannot fetch real data and Attention Sonar production still uses historical STALE Web source. Completing true shared-IP transport requires separate coordinated acceptance, not forcing the existing source-only governor to be treated as live.

Final: G1B_PARALLEL_RECEIPT_DEPLOY_VERIFY_PASS / LIVE_GOVERNOR_HOLD / SONAR_HOLD.
