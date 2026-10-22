# G1B BS broker — authenticated public sender response receipts (2026-10-22)

## Why this is a bounded integration milestone

Gate A source mapping already identified multiple direct public Spot senders: BS, PAPER, and Web, with additional conditional same-IP tenants still unverified. Existing Web actual sender telemetry was deployed in PR #1483 and naturally observed X-MBX-USED-WEIGHT-1M responses. The BS public-only broker, however, had no active actual-sender header reconciliation. The Git shared-IP ledger is explicitly synthetic and owner-2 only; enabling it as a live global admission governor before all tenants are attributable is FORBIDDEN.

Authoritative source: docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md and docs/operations/SPOT_V4_P2A_G1B_SINGLE_IP_ARCHITECTURE_INTEGRATION_BLUEPRINT_20261019.md. Official Binance Spot limit: https://developers.binance.com/en/docs/products/spot/rest-api#limits; IP-based REQUEST_WEIGHT, X-MBX-USED-WEIGHT-*, 429/418 and Retry-After. No additional Binance requests may be made for acceptance.

## Scoped repair

- Existing S8 BS market-only Unix broker script scripts/ops/spot_v4_s8_public_market_bs_singleflight_v1.py adds an on_response callback to the **existing** fetch_public_json transport. No changes to the method, URL, params, 45-second exchangeInfo singleflight, socket path, SO_PEERCRED trusted client UID979, concurrency bound 16, UDS return payload, or fail-closed deny rules.
- New pure bounded metadata formatter screener_v33/spot_v4/s8_public_market_sender_receipts_v1.py emits records model SPOT_V4_G1B_S8_BS_ACTUAL_SENDER_RESPONSE_V1 to the existing broker journal. Trust is the **service identity** (UID977 broker serving UID979-only socket), never a label provided over UDS. Endpoint enum is from already-validated public path, integer HTTP status, validated numeric used-weight intervals, Retry-After when status is 403/418/429, timestamp and bool of absent global governor. No symbol, endpoint query, arbitrary hostname/IP/header, exception text, response body, private key, credentials or payload. Best-effort logger failure cannot interrupt an otherwise valid market response. SPOT_V4_G1B_BS_SENDER_TELEMETRY=0 disables messages.
- The callback runs on actual completed HTTP response **before** the source checks non-200; 429/418 may be recorded without modifying upstream retry/backoff (still outside this milestone). ExchangeInfo cache hits do not cause extra HTTP and do not create fake sender events.
- This milestone does NOT coordinate admission, reserve shared-IP weight, grant new P2-A budget, add a second scanner/broker, change canonical READY, PAPER, BE, LIVE or Binance authentication, or claim missing same-IP tenants are absent.

## Audit / Test / Deploy / Verify gate

1. Audit real immutable BS broker source SHA256 4f3ed3755e7959cf9da7a99745f1edbacdafd805c94cdb70b5e51d294d9a00f8 and egress-contract SHA256 721925af234b1cd33bd7a55931dbdf347db8830e52cde862913d4fde25113dc4 matched Git. Existing broker UID977 group spotv4bs, socket mode 0660, BS peer UID979, current separate PAPER broker untouched.
2. Isolated fake session callbacks: successful GET with x-mbx header, rejected status 429 and Retry-After, unknown/secret response headers sanitized, logger failure, disabled behavior, 8-client exchangeInfo singleflight and the existing market-only/routing/bounded concurrency tests. No network Binance access. Existing privileged test run: 40 PASS; legacy mock fetch signature updated to allow new on_response kwarg.
3. The older UDS broker suite contains tests requiring non-root test process identity; when run as root, those tests fail on the **existing** dedicated-nonroot-UID guard. Do NOT treat them as a new regression or mark PASS unless rerun under an actual non-root principal; no disabling this guard.
4. For production, **copy current immutable broker release** into a new read-only versioned release; overlay only two audited source files. Use same pinned Python venv, same UID/GID, unchanged socket/permissions. Test process import with current interpreter, do not use network test calls. Before switching, BS oneshot MUST be inactive; never stop/restart broker mid-Unified-BS cycle. Keep old unit drop-in and immutable release for exact rollback; apply one new later-sorting systemd drop-in to change only broker source root to new immutable version, and restart ONLY spot-s8-public-market-bs.service when safe. Fail = rollback original drop-in, daemon reload/restart, verify.
5. Verify actual live broker process source path, UID, socket permission, both BS/PAPER timers and stages; observe headers from naturally occurring BS cycles only, no extra Binance probes. Git receipt only after acceptance.

## Gate status

This change can PASS independently as bounded actual-sender telemetry but full Gate A and Gate B remain HOLD until complete shared-IP tenant coverage and an atomic, source-trusted, observed-header-conservative governor for **all** live Spot market senders exists. No future source pilot/extra Binance acquisitions allowed merely because this logging change passes.

SOP v2.1 remains the trading SOP and v2.2 the entry timing addendum; this is purely infrastructure.

### Additional real-principal isolated acceptance

Root-run broker structural/regression suites: 40 PASS. The Unix public-market client suite (21 cases) was run independently under the actual nonroot UID979 spotv4bs using a disposable standalone copy of repository modules under /tmp and the existing pinned production BS-broker venv: **21/21 PASS** (2026-10-22). No service/socket changes and zero exchange API calls were made for these test cases. The temporary nonroot QA directory was removed after the run. Total scoped tests: **61 PASS**.
