# S8 Attention Sonar — UID980 delegated Micro worker (source-only)

Date: 2026-10-23 WIB. Owner: existing Micro Sonar and S8 Attention Sonar pipeline.

## Verified runtime blockers

- PAPER canonical systemd process is User=spotv4paper UID978, rootless and NoNewPrivileges=yes. The original Micro child requires geteuid()==0 to drop to UID980; live PAPER emits SKIP_S8_MICRO_PARENT_NOT_ROOT.
- Protected Micro state belongs to UID980 under root-controlled ACL, with UID979 read-only access after prior audited ACL repair. This PR does not alter file permissions.
- Production PAPER public-market socket is UID977 spotv4market, with group UID978 PAPER access. Its server is configured --allowed-peer-uid 978 and uses kernel SO_PEERCRED. Extending socket ACL alone does not authorize UID980. No changes to the production broker are made here.
- Micro uses public GET exchangeInfo, /api/v3/ticker/24hr and /api/v3/ticker windowSize=1m; these paths are in the existing allowlist, but adding a real caller consumes shared-IP quota, so a quota-admission review is mandatory.

## Candidate source design

1. scripts/ops/spot_v4_s8_micro_delegated_worker_v1.py is an inert executable wrapper of the existing Micro observer (not a new strategy). It runs only as UID980/GID974, rejects other supplementary groups, checks exact 40-character root-owned release SHA, root-controlled state, and a dedicated owner-attested Micro market-only socket at /run/bottrade-spot-public-market/micro/market.sock.
2. It reconstructs a credentialless environment, runs the existing observer against the existing protected state via the public Unix broker client, blocks direct HTTP by S8 opt-in, and does not accept a browser password.
3. An O_NOFOLLOW-protected lock and flock(LOCK_EX|LOCK_NB) prevent overlapping workers. The lock is not created until identity, source/state and market socket tests pass.
4. Candidate systemd unit is rootless User=spotv4micro, PrivateNetwork=yes, AF_UNIX-only, NoNewPrivileges=yes, no capabilities, read/write scope restricted to protected Micro state. Template intentionally contains REVIEWED_RELEASE_SHA; it is not installable as-is.
5. Candidate OnSuccess hook from existing PAPER service starts this oneshot only after PAPER success. This is not a new timer or root escalation. Systemd and flock jointly prevent overlapping starts.
6. Existing PAPER Micro, READY/PAPER/BE/LIVE, Telegram, BS, Web and G1B transport are unchanged by this source-only patch.

## Production gates (not yet fulfilled)

- The existing PAPER broker allows UID978 only. Before service activation, a reviewed Micro-specific credentialless market-only transport must accept verified UID980 and provide shared-IP weight admission, per-route accounting, 429/418 backoff and no second unrestricted sender. Socket owner UID977 and restrictive DAC/ACL must be attested. No direct-network opening or blanket chmod.
- Pin an immutable reviewed release SHA and dependencies. Prove UID980 protected natural Micro writes are fresh and schema valid, then FAST producer handoff and BS UID979 protected reads PASS.
- Protect canonical Sonar history using the 954,546,364-byte nine-file hash backup. Establish one-writer freeze, consistent checkpoint, forward identity/watermark verification and rollback before migration.
- Observe several natural cycles for Micro, FAST and Sonar PASS and advancing timestamps. Web STALE is correct until then.
- Offline tests must cover wrong process identity, missing broker no publication, allowlisted environment, child failure, no extra timer and related existing S8 regression.

No service, timer, socket, ACL, historic data, strategy, Web or trading state modified by source-only QA.

**Verdict: UID980_DELEGATED_WORKER_SOURCE_CANDIDATE / MARKET_BROKER_ADMISSION_HOLD / SONAR_LIVE_HOLD.**

## Live access reconciliation and owner-scoped test QA

At approximately 2026-10-23 08:33 WIB, the protected Micro directory ACL explicitly retained a named traverse-only UID979 spotv4bs entry, and latest.json retained its named read-only UID979 entry. The initial shell test -r yielded an inconsistent negative, but the decisive effective-principal Python checks (os.access R_OK and open binary read) directly under UID979 **both PASS**. No ACL correction was needed or applied. UID980 remained read/write, UID978 remained denied.

Production original PAPER market socket remained owner UID977 and single-peer UID978; UID980 cannot use it. The dedicated Micro socket named in the template does not exist, so candidate execution fails before creating any lock or writing state. The source-only release explicitly requires owner-approved quota-safe market admission before installing OnSuccess and its worker.

Offline nonroot regression run as existing sentinelx UID994: **92 PASS** across nine new worker tests plus Micro observer, G3 protected handoff, hotpath and public UDS broker regression. A preliminary root-run suite failed five old UDS fixtures because their fake broker peer UID derives from geteuid=0, which the hardened production client deliberately rejects; the same suite as nonroot UID994 passed without modifying older tests or relaxing the broker.
