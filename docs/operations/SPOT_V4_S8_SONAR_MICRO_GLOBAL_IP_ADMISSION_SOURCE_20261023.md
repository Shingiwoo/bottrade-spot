# S8 Sonar Micro UID980 market-only admission — source QA

Date: 2026-10-23 WIB. Scope: Micro one-minute source, UID980 market-only handoff; no production activation.

## Observations

- Active S8 PAPER Binance broker accepts SO_PEERCRED UID978; BS broker UID979. They are separate processes; neither currently exposes independently attested live whole-IP admission for a third sender UID980.
- The existing S8 shared IP ledger is explicitly SYNTHETIC/OFFLINE. It cannot authorize real Binance requests.
- Dedicated Micro market socket remains absent; the PR #1504 delegated worker remains not installed.
- Protected Micro snapshot evaluated at 2026-10-11T03:41:30Z had 407 eligible symbols and 5 rolling batches.
- Existing Micro runs Binance Spot exchangeInfo, all-symbol ticker/24hr, and 1m rolling ticker in <=100-symbol batches. According to Binance Spot docs, rolling ticker cost is 4 per symbol capped at 200 per request. One archived-size cycle estimates 20 exchangeInfo + 80 24h ticker + 828 rolling = 928 IP request weight. This is not a fresh global IP header.
- Official Binance reference: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market
- Binance IP-limit and 429/418 Retry-After documentation: https://developers.binance.com/en/docs/products/spot/rest-api

## New source-only contract

- screener_v33/spot_v4/s8_micro_market_admission_v1.py defines a separate offline-only Micro endpoint subset: minimal exchangeInfo, all-symbol 24h ticker and 1m FULL rolling ticker with validated unique symbols (maximum 100 per batch).
- Offline handler accepts a future verified kernel UID, requires exactly UID980, denies if shared-IP budget absent before fetch, reserves exact endpoint weight, and observes HTTP status and weight header through an injected quota backend. Unreconciled status, reservation mismatch, and request errors fail closed.
- The estimator has production_admitted=False by construction. Module has no real socket listener, Internet access, CLI, live coordinator, or production service activation. All test fetchers and quota backends are synthetic. In-process S8 weight gate and synthetic two-owner ledger cannot bootstrap this owner into live sending.

## Required production gates

1. Deploy independently reviewed real shared-IP quota coordination for the same public-IP traffic from BS, PAPER, Micro, and any other co-tenants. Atomic cross-process reserve must use Binance dynamic REQUEST_WEIGHT limit and trusted X-MBX-USED-WEIGHT-1M headers; uncertain network failures and 429/418 Retry-After must halt further sending. No static fictional remaining budget.
2. Provision separately reviewed nonroot UID977 Micro broker socket with exact kernel peer UID980 and restrictive DAC/ACL; leave PAPER UID978 and BS UID979 peer identities unchanged. Micro worker must remain private-network isolated.
3. Pin immutable reviewed UID980 worker release and install PAPER OnSuccess hook only after above gates. Prove several protected fresh Micro cycles and FAST handoff PASS.
4. Preserve original Sonar 954,546,364 bytes across nine canonical files, 74,081 v1 and 40,561 v2 registrations, exact watermarks and one writer. Only then allow S8 Sonar state migration and Web read-root cutover.

## Acceptance

Offline nonroot tests cover minimal path, peer rejection, quota deny before fetch, 407-symbol weight, 429/418/reconciliation poison, and no production activation. Follow with PR #1504 rootless worker and broker regression tests.

**Verdict: SOURCE_QA_ONLY / REAL_IP_QUOTA_UNAVAILABLE / MICRO_PRODUCER_HOLD / SONAR_LIVE_HOLD.**
