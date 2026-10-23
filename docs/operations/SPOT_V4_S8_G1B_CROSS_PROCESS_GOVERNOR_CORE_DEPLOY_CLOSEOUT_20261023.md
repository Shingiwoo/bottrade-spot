# S8 G1B — cross-process IP governor core deployment closeout

Date: 2026-10-23, 09:50–09:54 WIB. Original source PR #1512; merged Git commit 196113f6ad2056ad46983f0132d5546d99b0b971.
Scope: a standalone **manually invoked, readonly** UID977 audit of the cross-process governor core. Not a live broker or Binance quota cutover.

## Audit -> Repair -> Test -> Deploy -> Verify

| Milestone | Result | Evidence |
| --- | --- | --- |
| Audit | PASS | PAPER broker UID977 -> peer UID978 and BS broker UID977 -> peer UID979 were active and independent. No real whole-IP quota enforcement or Micro peer UID980 socket. Official Binance Spot API rate limiting: IP-weight header, 429/418/Retry-After. |
| Repair | PASS | A durable root-attested, fail-closed three-owner cross-process quota core with POSIX flock, atomic fsync state, unique send IDs, 70% global 70% cap and root-attested per-owner percentages (offline fixture: PAPER 25%, BS 30%, Micro 15%; policy-specific caps may differ but their sum may not exceed 70%), stale-header denial, uncertain/429/418 poisoning. Independent readonly owner preflight and static systemd unit. No direct HTTP transport. |
| Test | PASS | 40 core tests with synthetic root-controlled policy; 148 existing nonroot Micro, broker, shared ledger and BS singleflight regression tests: total 188 PASS. |
| Deploy | PASS, limited | Exact root-owned Git archive at /opt/bottrade-spot/releases/196113f6ad2056ad46983f0132d5546d99b0b971; immutable app code and existing Python venv copy. A single isolated static unit spot-v4-s8-global-ip-governor-readiness.service was installed, not enabled or scheduled; triggered once manually. No BS, PAPER or Web unit/pointer changes. |
| Verify | PASS for scoped unit | Actual systemd Result=success, ExecMainStatus=0, UID977 spotv4market, PrivateNetwork=yes, AF_UNIX-only, NoNewPrivileges=yes. Journald at 2026-10-23T02:52:10.787212Z emitted HOLD_COMPLETE_OWNER_ATTESTATION_MISSING, live_ip_admission=false, all_senders_wired=false, market_requests=0, state_mutations=0, trading_mutations=0. |
| UID977 cross-process rehearsal | PASS, synthetic only | Eight real OS processes as UID977 reserved cost 8 each using source-pinned code and a root-controlled **synthetic** attestation in a disposable /tmp sandbox; global reserved weight 64, all eight completed with no Binance traffic. Sandbox cleaned after test. |
| Live IP enforcement | HOLD | No operator-authenticated complete same-IP sender inventory or dynamic live quota bootstrap. The currently sending BS and PAPER brokers do NOT import this code or atomically reserve; no UID980 broker or Micro producer. |

## Source parity and operational scope

- Core SHA256 a92bd701bf3773c1065d80429bd55cdd5bd96de9774866970a8a02639bef718a matches merged Git file.
- Readiness probe SHA256 086e7185fd49193b3627e519dd2c39020d999d04a44886669a2eeab18f006a97 matches Git.
- Unit SHA256 89a54ba01bb9fde396b388fead0ca54c64d43582ce4a1a50b58cc9f9c5297021, root-owned static and disabled.
- Root-only 0600 rollback manifest /opt/bottrade-spot/rollback/g1b-global-ip-core-196113f6ad2056ad46983f0132d5546d99b0b971/rollback_manifest.json contains real journal, deployed hashes and unit-specific removal instructions.
- Existing PAPER and BS market brokers and timers all active. Micro protected latest remained size=380927 and legacy Sonar latest size=273989 with original timestamps; no Micro market socket created.
- Public /api/v2/sonar remained HTTP200 with truthful STALE; private Research Evidence unauthenticated HTTP401. No READY/PAPER/BE/LIVE, trading, price, Telegram, USDT.D or Sonar history mutation.
- A preflight Result=success certifies that the **fail-closed HOLD** was truthfully observed, NOT that the shared-IP quota is controlling live traffic.

## Exact next milestone

Inventory **all** public Binance requests from every process using the shared outbound IP, including external co-tenants; attest those identities and code SHA with root-held complete owner policy; construct a trusted real Binance exchangeInfo dynamic REQUEST_WEIGHT + response header bootstrap; and migrate BS/PAPER to **one** atomic admission point without a bypass or interruption. Test and deploy that separately, including rollback and 429/418 handling, before admitting third sender UID980.

Micro producer and Attention Sonar remain HOLD; original Sonar 954,546,364-byte nine-file historical backup, 74,081 forward-v1 and 40,561 forward-v2 registration identities require separate single-writer restore acceptance.

**Verdict: CORE_QA_PASS / CORE_DEPLOY_VERIFY_PASS / LIVE_GLOBAL_IP_GOVERNOR_NOT_WIRED / MICRO_PRODUCER_HOLD / SONAR_LIVE_HOLD.**
