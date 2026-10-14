# BOTTRADE Spot P1.1 G2.3 — real AF_UNIX to native fsync to HMAC, sandbox only

Date 2026-10-14 WIB. Parent PR #1200 source e9dc8864251b0332eece6fc99cea9d5b14c0d9b9, main aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6. NO_CUTOVER.

## User-reported root DAC result and limitations
User executed the previously documented disposable UID0-owned 0700 directory / mode0600 ledger test in /tmp and reported G22_ROOT_DAC_DENY=PASS. This is strong evidence of Linux access separation on that one test pathname, but NOT proof that any production root-owned Stage ledger/store exists or is exclusive. Inherited file descriptors, ACL, bind mounts and approved privileged writer remain untested.

## Real socket native write and same-lock HMAC
G2.3 does NOT introduce another standalone proof contract. It extends the existing G2.2 real AF_UNIX accepted subprocess -> T17/T19 kernel sender PIDFD scope -> T16 consumed journal fsync -> native CAS/ledger fsync.
- T16 test harness now has an optional post-fsync callback executed while the SAME exclusive ledger lock remains held. The parent kernel peer PIDFD remains pinned through the callback, because it runs inside the T17 socket-held test scope.
- New source scripts/ops/spot_v4_s8_p1_g23_sandbox_commit_signer_20261014.py opens the native ledger read-only after fsync, validates actual file device/inode/canonical payload byte range against T21, and builds a T22 proof binding the consumed journal hash and fsynced native receipt.
- It HMAC-signs with a separate SERVER-side synthetic test key, re-verifies T22 under the same lock, and returns a clearly labeled TEST-ONLY packet and HOLD response. Test key is never accepted from AF_UNIX client JSON.
- T22 trial verifier accepts explicit test UID/GID/cgroup context in this isolated harness so a real UID994 client can be used. Defaults remain 979/973/exact transient cgroup.
- G2.3 sandbox signer REFUSES root execution, does not read a root key, does not create a daemon, root service, approval marker or production socket. Returns root_signer_verified=false, runtime_acceptance_authorized=false, automatic_retry_authorized=false, authority=NONE, execution_effect=NONE.

## Failure, replay, negative evidence
Real socket tests assert a separate process sends a frame, native committed ledger/journal bytes are present, and T22 proof matches actual readback. A wrong HMAC verification key fails. A missing server key produces no signature. Simulated failure AFTER native fsync BEFORE signature leaves receipt committed but unsigned, returns FAIL_CLOSED_HOLD, and a second socket request cannot reuse the consumed reservation. Short server key also fails closed. These are actual temporary filesystem writes, not a production UID0-owned service.

## What is still required
G2.2 root production writer cannot be declared complete from disposable DAC: a privileged root-owned sole ledger and separate real UID979 client socket need an authorized staged install and review. G2.3 root-issued reservation and root-held signer do not exist. Original candle/Stage producer source independent attestation and crash/restart/rollback controls G2.4 remain pending. Independent G1 security review, exact immutable merged-main release, protected 1H Stage/Pattern/FAST/MEDIUM/SWING and P2–P5 remain HOLD. No BE or exchange action.

Official docs checked 2026-10-14: https://man7.org/linux/man-pages/man7/unix.7.html and https://developers.binance.com/en/docs/products/spot/rest-api . No Binance endpoint modification.

STATUS: G2_2_EPHEMERAL_ROOT_DAC_PASS / G2_2_PROTECTED_WRITER_HOLD / G2_3_SANDBOX_SIGNER_QA / G2_3_ROOT_ISSUER_PENDING / G2_4_PENDING / G1_REVIEW_PENDING / P1_RUNTIME_HOLD / NO_CUTOVER.


## Committed-source QA evidence (2026-10-14 WIB)

- Exact tested source SHA: 357ea9e7e430dbad0814a691246283f0b023ae4c; base main aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6.
- 73/73 focused G2.1 + G2.2 + G2.3 + T16 + T22 tests PASS, including 5/5 G2.3 real-socket-to-fsync-to-test-MAC controls.
- Selected 81-file Stage/P1/S8/SMC/Pattern/Lane source regression 1572/1572 PASS in 23.92 seconds (11 warnings, 6 subtests). Four historical immutable exact-SHA manifest suites excluded unchanged. This is NOT full-repo CI or root/protected runtime acceptance.
- Documentation Sync PASS; Canonical Governance PASS (including research READY deny, LIVE order hard block and BS/BE ownership) against unchanged main; 122 cumulative changed paths.
- Root DAC PASS is **operator-reported** from disposable test. No production store/marker/secret created, no root service or signer activated. Source test keys MUST NEVER be used as production credentials.
