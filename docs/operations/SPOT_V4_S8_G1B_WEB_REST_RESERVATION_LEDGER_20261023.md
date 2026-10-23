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

## Production acceptance and rollback — 13:08 WIB, 2026-10-23

- Source PR #1525 merged at SHA f45326820e5c52b7fa3df3e066eda0727de07f7c. Four new focused Web cases plus legacy G1B core regression: **39 PASS**.
- The isolated G1B core (not live market broker) deployed as root-owned immutable exact Git archive at /opt/bottrade-spot/releases/f45326820e5c52b7fa3df3e066eda0727de07f7c. Both the core source and the Web-specific endpoint weight source were verified SHA256-exact against merged Git.
- Only static/manual spot-v4-s8-global-ip-governor-readiness.service was repointed. It is not enabled/scheduled. The old unit was retained for rollback. Manual systemd run as UID977 spotv4market with PrivateNetwork=yes returned Result=success, HTTP requests=0, writes=0, and actual journal status HOLD_COMPLETE_OWNER_ATTESTATION_MISSING; live_ip_admission=false, all_senders_wired=false.
- Scratch-only UID977 real OS runtime acceptance tested one actual Web PID/cgroup/UID0 attestation and Web REST ticker/price weight2, plus a BS KLINES weight2 against **one lock-protected synthetic 6000/min ledger**. Both reservations and both fake response reconciliations completed, reserved_total=4 with WEB_REST=2 and BS=2, no live Binance request. The sandbox was automatically removed; this does not prove live IP quota admission.
- Web, BS, PAPER, inert UID980 Micro broker, BS/PAPER timers all continued ACTIVE. Protected Micro latest and legacy Attention Sonar latest size/mtime unchanged; Web Sonar HTTP200 with 100 historic coins and truthful STALE. No account/trading/READY/PAPER/BE/LIVE/Telegram mutation.
- Root-only rollback manifest mode0600: /opt/bottrade-spot/rollback/g1b-web-four-owner-ledger-f45326820e5c52b7fa3df3e066eda0727de07f7c/rollback_manifest.json. Core SHA256 49ad80b912ccd4344bc0b546478f92b3c7b78f92c5c46669294915b356ec32d9 and Web weight SHA256 bfc05dfd8aa5ef7cd27893ac35c0bc692acb6a7036d41ebec20b19a1d0c74140.
- Remaining explicit blocker: active Web REST still bypasses this core, and active BS/PAPER broker sends do not call reserve/observe; no trustworthy all-IP operator inventory or live dynamic bootstrap exists. No safe real Micro fetch or Sonar publication yet.

Runtime verdict: FOUR_OWNER_LEDGER_DEPLOY_VERIFY_PASS / LIVE_ALL_IP_GOVERNOR_HOLD / MICRO_AND_SONAR_PRODUCER_HOLD.
