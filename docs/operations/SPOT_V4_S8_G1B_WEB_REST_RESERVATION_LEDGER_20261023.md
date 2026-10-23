# G1B four-owner ledger — authenticated Web REST reservation lane

Date: 2026-10-23 WIB. Scope: S8 public Binance REST only, no trading.

## Audit

- PR #1523 required WEB_REST in the root owner inventory, but durable quota state and reservations still covered only PAPER UID978, BS UID979 and MICRO UID980. This was a critical gap before any future live admission.
- Web root process has a parallel WebSocket price stream and direct public REST exchangeInfo, klines and ticker/price. Web currently uses local 429/418 backoff only.
- Official Binance Spot market REST reference: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market . KLINES IP weight 2; ticker/price weight 2 for one symbol or 4 for multiple/all.
- No real operator-attested global-IP policy or live ledger was found on this VPS. Never forge complete-owner attestation.

## Repair

- New screener_v33/spot_v4/s8_web_rest_ip_weight_v1.py validates exact approved Spot hosts, Web endpoint paths and query shapes. Rejects signed/private requests, unknown paths, duplicate params, malformed symbols and unsupported options. Existing BS/PAPER public UDS allowlist is UNCHANGED.
- LockedIPGovernor now tracks WEB_REST alongside PAPER/BS/MICRO in the same flock/atomic-fsync ledger, including reserved budget and inflight receipts. Web gets its own operator-set cap; all owners together remain limited to 70% of actual dynamic IP quota. Existing authorized kernel UDS peer UIDs remain 978,979,980; root UID0 is not added to those peers.
- A future Web-specific reserve_web entrypoint requires UID0 AND exact systemd MainPID/UID/cgroup for the currently running fresh-rotation-web.service. The future adapter must pass kernel SO_PEERCRED PID/UID rather than user-supplied JSON. The helper alone creates no UDS/server and does not allow new Binance requests.
- Web direct REST still bypasses this quota until separately redirected through a reviewed, authenticated, credentialless adapter. This is a SOURCE/LEDGER readiness repair, not a live four-owner cutover.

## Acceptance and remaining gates

- Four focused Web weight/identity/accounting tests and existing core tests: 39 PASS total. Separate live read-only check as UID977 correctly attested the current root Web service MainPID/cgroup, and rejected unrelated PID1.
- Deploy exact Git source-pinned immutable governor core, replace ONLY the static manual governor readiness unit. Require explicit HOLD_COMPLETE_OWNER_ATTESTATION_MISSING with zero requests/writes. Existing Web, BS/PAPER, Micro and Sonar services must remain unchanged; rollback manifest and post-deploy Git documentation mandatory.
- Next separately reviewed stages: Web REST credentialless adapter + no direct HTTP bypass; simultaneous BS/PAPER broker atomic quota cutover with attested real IP headers and safe 429/418 response handling; then live Micro UID980 market broker and fresh worker cycles; then consistent nine-file historical Attention Sonar cohort migration with single-writer/provenance and registration watermark checks.

Predeploy verdict: WEB_REST_FOUR_OWNER_LEDGER_QA_PASS / LIVE_IP_ENFORCEMENT_HOLD / SONAR_PRODUCER_HOLD.
