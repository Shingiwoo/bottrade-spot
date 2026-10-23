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

## Actual production verification — 2026-10-23 15:08–15:09 WIB

- Initial passive capture source PR #1536 MERGED SHA 5ad2d36bb53669554be07f1334207058472f57a2, four new focused tests plus 11 existing BS regressions = 15 PASS. Root-owned new BS app cloned from its active reviewed source tree at /opt/bottrade-spot/releases/g1b-bs-real-ip-evidence-5ad2d36b-20261023/app; only original BS wrapper plus the new evidence module changed. Source SHA parity checked with merged Git, and other files untouched. Original BS restarted in direct mode only.
- On that release, normal BS real Binance HTTP200 market responses continued but the first natural exchangeInfo observation did not create an accepted evidence receipt. One normal read-only exchangeInfo over existing BS UDS timed out at 12 seconds; no repeated probing.
- Corrective source PR #1537 MERGED SHA 5ff3177bb41f225709adc50e42ffd99f8de62520, four focused tests PASS: the sanitized observer now emits a fixed HOLD reason when market metadata is insufficient, instead of silently skipping; it never logs raw symbols/credentials/header contents.
- A source-pinned root-owned BS release /opt/bottrade-spot/releases/g1b-bs-real-ip-diagnostic-5ff3177b-20261023/app was cloned from the initial source deployment, with ONLY scripts/ops/spot_v4_s8_g1b_real_quota_evidence_v1.py replaced. Git SHA256 for this module: 02af7392e51875f9277981c9999f04beb20d27c70c0225aae67f1b8d3ba79d5a. Installed only BS systemd drop-in 95-g1b-real-ip-quota-hold-diagnostic-20261023.conf, existing BS restarted successfully with PID1790056 and mode SPOT_V4_G1B_PUBLIC_SENDER_MODE=direct; PAPER/Web/Micro remained unchanged.
- Actual runtime acceptance: existing BS UDS was used once for one **explicit, read-only GET exchangeInfo filtered to BTCUSDT**, returning normal public Binance response with top-level exchangeFilters, rateLimits, serverTime, symbols and timezone. Its authentic REQUEST_WEIGHT/MINUTE/1 limit was **6000**. No new independent Binance networking implementation, no account, signed endpoint or order. This manual validation request is distinct from the observer code, which itself creates zero additional upstream calls.
- At 2026-10-23T08:08:39.351949+00:00 and 08:08:41.633963+00:00, the **actual BS broker PID1790056 journal produced TWO accepted same-response dynamic-limit receipts**: limit6000, real upstream X-MBX-USED-WEIGHT-1M=72 and 52 respectively; both have same_response_verified=true, operator_all_ip_attestation=false, global_ip_enforcement_live=false, new_market_requests=0, state_mutations=0 and execution_effect=NONE. The non-monotonic 1m header values are not proof of a single fully coordinated global egress ledger; they are distinct actual upstream snapshots. Existing G1B response-order reconciliation retains the larger counter conservatively.
- After deploy, BS and PAPER brokers, separate governed-Web HOLD broker, inert UID980 Micro broker, active Web and original S8 timers all remained ACTIVE. /health, /macro and /sonar HTTP200; /api/v2/sonar HTTP200, ui.status STALE and 100 historical coins; Research Evidence unauthenticated HTTP401. Protected Micro latest size380927 mtime1791690090 and original Sonar latest size273989 mtime1792623103 remained unchanged.
- Root-only rollback mode0600: /opt/bottrade-spot/rollback/g1b-real-ip-diagnostic-5ff3177bb41f225709adc50e42ffd99f8de62520/rollback_manifest.json. Restore ONLY the new BS drop-in and restart the previous reviewed source if a regression occurs.
- **ACCEPTANCE SPLIT:** REAL_BINANCE_DYNAMIC_REQUEST_WEIGHT_EVIDENCE_PASS / LIVE_ALL_SENDER_IP_GOVERNOR_HOLD / MICRO_MARKET_PRODUCER_HOLD / ATTENTION_SONAR_HOLD. The root-authenticated all-owner IP policy and active fsync ledger are not present, so no BS/PAPER/Web governed cutover or Micro real market fetch is permitted.

Next: independently identify shared-public-IP Binance REST tenants, implement protected fresh-minute quota rollover/bootstrap using real status and 1m header, then coordinate strict no-bypass reserve-send-observe Web/BS/PAPER activation with practical rollback. Only after LIVE GOVERNOR PASSES may UID980 Micro produce fresh data and nine-file original Sonar history be restored with registration watermarks.
