# S8 G1B authentic exchangeInfo IP quota evidence

Date: 2026-10-23 WIB. Scope: passive, sanitized observation in existing BS public Binance market broker. No added market requests or exchange-order changes.

## Audit

Existing BS naturally requests Binance Spot public exchangeInfo, besides klines/ticker, and already logs current used-weight headers. That broker does not yet record dynamic REQUEST_WEIGHT/MINUTE/1 quota from the same upstream TLS response body. The global governor must not bootstrap from a stale assumed quota. Binance official Spot REST documentation https://developers.binance.com/en/docs/products/spot/rest-api defines request limits in exchangeInfo rateLimits, and used-weight per IP in response headers. Limits apply to same public IP independent of API keys. Whole-IP Web/BS/PAPER owner attestation is not complete.

## Repair

- New scripts/ops/spot_v4_s8_g1b_real_quota_evidence_v1.py extracts exactly one well-formed dynamic REQUEST_WEIGHT/MINUTE/1 limit and one current X-MBX-USED-WEIGHT-1M from the SAME existing successful exchangeInfo response. Rejects absent, ambiguous and over-limit observations. The receipt omits symbols, market prices, keys, URLs, and full response bodies.
- Existing BS bounded singleflight market broker preserves the exact original exchangeInfo response and its authorized GET; hooks its already present response-header callback, correlates status and decoded exchangeInfo body and only emits a sanitized stderr receipt. Ordinary klines/ticker outcomes unchanged; ZERO additional upstream requests.
- Receipt explicitly has operator_all_ip_attestation=false, global_ip_enforcement_live=false, new_market_requests=0, state_mutations=0, execution_effect=NONE. No self-authorization, private API, writes to governor quota state, new timer or Web/PAPER/Micro/Sonar activity.
- Deployed code must keep current existing BS socket UID977 and GID973; direct sender mode remains active. PAPER frozen broker SHA and Web Macro source are protected.

## Test/deploy/acceptance

Four focused tests cover same-response body/header proof, negative/missing evidence, one original GET and no new fetches, and unchanged KLINES; original BS singleflight and receipt tests included: 15 PASS. Install exact merged Git source overlay only over the currently running BS tree, with only two source files changed. Validate byte parity, systemd unit, manual single BS restart, natural HTTP200 market receipts with real used-weight, and at least one actual fresh exchangeInfo dynamic limit receipt from new PID. If no real receipt or service regression, HOLD and restore only new BS unit drop-in. Root-only rollback and Git closeout required.

Next: independent full same-IP sender inventory, actual dynamic quota bootstrap and coordinated reserve-send-observe cutover of Web, BS, PAPER with no direct bypass and safe rollover/429/418 handling. Only then activate UID980 Micro and original nine-file Sonar history restore, writer continuity and fresh Web signal verification.

Predeploy: SOURCE_TEST_PASS / VPS_DYNAMIC_RATE_PROOF_PENDING / LIVE_GOVERNOR_HOLD / SONAR_HOLD.

## Follow-up source correction: explicit negative evidence (15:04 WIB)

The initial BS source-only probe was deployed and produced normal HTTP200 Binance market receipts after restart. However, one exchangeInfo HTTP200 observation did not result in a valid quota proof. A read-only BS UDS request attempted for diagnosis timed out after 12 seconds; the response body and its rateLimits cannot be independently confirmed from this attempt. No additional repeated probes authorized.

The sanitizing emitter now produces a fixed negative-only HOLD_REAL_IP_QUOTA_EVIDENCE_UNTRUSTED receipt when the body is missing rateLimits, minute REQUEST_WEIGHT rule is ambiguous, header is malformed, used-weight exceeds the limit or HTTP is not 200. It must never print raw exchangeInfo symbols, a request URL, credential or header contents; even a HOLD does not authorize policy or live governor. Four focused negative/success tests PASS. Deploy source correction as an isolated immutable BS source overlay and inspect actual natural journal evidence; if no valid fresh limit receipt, retain LIVE GOVERNOR HOLD and do not claim bootstrap acceptance.

The original Web, PAPER, Micro and historic Sonar services/ACLs must remain unchanged; complete per-IP sender attestation and protected live ledger absent until independently approved.
