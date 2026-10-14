# BOTTRADE Spot P1.1 G2.1 — real AF_UNIX transport broker in isolated sandbox

Date 2026-10-14 WIB. Parent PR #1200 source 511e70a847002d3fe3409549db50001d2b49000b. Original main aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6. NO_CUTOVER.

## Scope
Stop creating standalone HMAC simulation contracts. G2.1 implements a REAL AF_UNIX pathname socket broker that accepts a T15 native transaction from a separately executed OS process. G2.2–G2.4 are NOT complete: there is no native append, root signer, root-only broker deployment, or genuine UID979 producer proof.

## G2.1 implementation
File: scripts/ops/spot_v4_s8_p1_g21_afunix_broker_20261014.py
- Creates actual AF_UNIX SOCK_STREAM bind/listen/accept/recvmsg and response, confined to a mode-0700 test directory with a mode-0600 filesystem socket. Refuses euid0, has no root executable entrypoint, no systemd unit, and is not installed on production.
- Uses T17–T19 actual Linux SO_PEERCRED, socket SO_PEERPIDFD, per-message SCM_CREDENTIALS, start ticks, UID/GID, procfs cgroup. Never accepts peer identity from client-supplied JSON; extra identity fields are rejected.
- Accepts the T15 native transaction model only after matching source release SHA, run and reservation against SERVER-SIDE test context and verifying the envelope transaction SHA. These are test fixture values, NOT root-issued durable approval. Rejects wrong UID/GID/cgroup, inherited sender FD, malformed/duplicate JSON keys, oversized frames, false run/release/reservation/authority/digest claims and nested READY/BE mutation flags.
- Positive response is KERNEL_PEER_VERIFIED_NATIVE_COMMIT_DISABLED and explicitly sets native_receipt_append_authorized=false, reservation_consumed=false, root_signer_enabled=false, root_provenance_verified=false, execution_effect=NONE. No ledger/journal writes, secret or exchange actions.
- Refuses symlink/regular-file-existing socket, nonprivate parent, unsafe names; removes only a socket with the exact original bound inode. Absolute AF_UNIX path length is checked.

## Live Linux socket test
A real socket listener receives T15-shaped JSON sent by a distinct subprocess. Kernel reported client PID differs from test-parent PID. Negative tests reject forged client metadata, run/source/token, wrong UID/GID/cgroup, inherited FD sent by child process, oversize frames and socket path attacks. Native test ledger bytes remain unchanged. Positive UID is the unprivileged sandbox user, NOT production UID979/GID973.

## Pending trusted G2 integration
- G2.2 implement reviewed root-owned broker service endpoint in controlled /run path, authenticated UID979/GID973 transient and approved immutable source/run reservation; prevent BS direct writes to the sole root ledger.
- G2.3 bind kernel peer PIDFD THROUGH root-native closed-1H validation, durable reservation consumption, CAS/fsync append, exact readback and root-private T22 HMAC. Handle crash as HOLD/no automatic retry.
- G2.4 independent crash/replay/rollback/source-candle negative controls and review. G1 security review, merged exact-SHA immutable release and protected natural Stage/Pattern/FAST-MEDIUM-SWING gating remain pending.

Do not provision root store or approval marker merely to pass sandbox QA; do not start services or send orders. Source-only transport is a prerequisite, not root production readiness.

References checked 2026-10-14: https://man7.org/linux/man-pages/man7/unix.7.html and https://developers.binance.com/en/docs/products/spot/rest-api . No Binance endpoint changes.

STATUS: G2_1_REAL_AFUNIX_SANDBOX_TRANSPORT_QA / G2_2_SOLE_ROOT_WRITER_PENDING / G2_3_ROOT_COMMIT_SIGNER_PENDING / G2_4_CRASH_SOURCE_PENDING / G1_REVIEW_PENDING / P1_RUNTIME_HOLD / NO_CUTOVER.

## Exact-source QA evidence (14 October 2026 WIB)

- Initial G2.1 source SHA 708ec5ed6f75f63cf8bafcc3f66b255fa45866d8: 17 focused tests PASS; selected 79-file Stage/P1/S8/SMC/Pattern/Lane behavior regression 1554/1554 PASS. Four historic immutable exact-release-SHA manifest suites excluded unchanged.
- Important security review find: the initial test harness briefly used the request-under-test to select trusted run/token context. It was corrected immediately to use pinned T15 server-side fixture constants before any final acceptance. Negative wrong-run and wrong-token tests now PASS. This weakness was in the TEST harness, not deployed runtime.
- Final source SHA 85cafa5dab59395e5bf9b5e2abee9cb3b0d20de6: 19/19 actual-socket focused tests PASS (including nested READY/BE native flags); 1556/1556 selected source-behavior regression PASS across 79 files in 22.99s, 11 warnings and 6 subtests. Four historic immutable manifest suites omitted unchanged; not full repo CI or protected UID979 natural Stage acceptance.
- DOCUMENTATION_SYNC=PASS and CANONICAL_GOVERNANCE=PASS against unchanged original main aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6, 116 cumulative changed paths. Existing LIVE hard block, BS/BE ownership and research READY deny preserved.
- Root broker G2.2, root signer G2.3, crash/source G2.4, independent G1 review and exact merged-main release remain pending. No root path or approval marker provisioned.
