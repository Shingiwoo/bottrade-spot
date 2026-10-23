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
