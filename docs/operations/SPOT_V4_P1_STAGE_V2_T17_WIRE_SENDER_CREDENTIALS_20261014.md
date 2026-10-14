# Stage V2 P1.1 T17 — verify actual AF_UNIX sender credentials (SOURCE-ONLY)

Date 2026-10-14 WIB. Parent consolidated draft PR #1200 source head 045103b0223d60b54410c1c6cd58f0cfd7cb9104, baseline main aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6.

## Proven gap in T10–T16
SO_PEERCRED proves the process that established AF_UNIX stream connection, but does not prove it sent a particular request: socket descriptors may be inherited by a child or passed to another process. T12 obtains kernel socket-bound SO_PEERPIDFD and T11 checks /proc process generation but neither reads per-frame sender credentials. Root cannot sign a receiver/connected peer's receipt merely because a request arrived on that socket.

## T17 security preflight
New read-only module scripts/ops/spot_v4_s8_p1_v2_t17_wire_sender_peer_attestation_20261014.py:
- For each bounded <=16 KB newline-terminated JSON frame on connected AF_UNIX SOCK_STREAM: checks SO_PEERCRED connect-time PID/UID/GID; pins socket-origin pidfd via SO_PEERPIDFD; verifies trusted Linux proc start ticks, all UID fields and exact unified cgroup.
- Enables SO_PASSCRED, obtains kernel SCM_CREDENTIALS from recvmsg, and requires the actual message-sender (PID/UID/GID) to match connect-time peer credentials. Any inherited/passed socket sent from a different process PID is rejected. Missing/truncated ancillary credentials, extra cmsg, truncation, wrong UID/cgroup, dead PIDFD, changed stat ticks, invalid bounded one-frame JSON, duplicate keys and NaN/Infinity are denied.
- Caps request receive to at most 2 seconds (or an existing shorter socket deadline), restores original timeout, closes temporary kernel descriptors on all exit paths.
- Production-oriented require_stage_wire_sender(socket,run_id=...) has fixed UID979 and exact /system.slice/spot-p1-stage-v2-<run>.service path and actual /proc, with no injected owner/UID/path arguments. Unprivileged inspect_trial_socket_frame has explicit test_* expected context and cannot authorize a real root service.
- Linux kernel socket credentials are read-only observations; the helper DOES NOT sign, open root-ledger or validate independently the native Stage source. Returned pidfd_held_through_commit=false; it is closed before the caller can commit the native receipt. Future root sole-writer broker must keep socket-bound identity generation pinned *through* fsync, independently validate approved executable SHA and source packets, consume root-held token and sign the actual fsynced receipt. T17 is necessary but insufficient.
- No new socket listener, daemon, timer, key, root marker, root store, READY/PAPER/BE/LIVE/Telegram or Binance API/order changes; T9 fail-closed unattributed transition still returns exit 3.

## Live kernel test evidence
Unprivileged SentinelX VPS actual Linux AF_UNIX SOCK_STREAM gets SO_PEERCRED/SO_PEERPIDFD and SCM_CREDENTIALS (not mocked). Tests use socketpair, a separately executed AF_UNIX client process, and a child process inheriting the sender FD (different SCM sender vs connected peer). Test runner UID994, not real production UID979; no claims about actual future transient or Stage 1H packets.

Official references checked 2026-10-14:
- Linux unix(7): https://man7.org/linux/man-pages/man7/unix.7.html (SO_PEERCRED connect-time semantics, SO_PASSCRED SCM_CREDENTIALS)
- Linux kernel SO_PEERPIDFD selftest: https://lists.openwall.net/linux-kernel/2023/03/16/871
- Official Binance Spot Market: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market
- Official Binance Spot REST general: https://developers.binance.com/en/docs/products/spot/rest-api

Gates remain: independent security/code review of consolidated draft PR #1200; create root-owned single writer + replay-safe fsynced append + root-held signer; production exact merged-main immutable release; approved root marker; natural closed 1H Stage/Pattern/FAST-MEDIUM-SWING and bounded UDS validation. No cutover authorized.

STATUS: T17_WIRE_SENDER_SOURCE_QA / G1_REVIEW_PENDING / G2_ROOT_BROKER_AND_COMMIT_PIN_MISSING / P1_RUNTIME_HOLD / P2-P5_PENDING / NO_CUTOVER.

## Committed T17 source QA receipt — 2026-10-14 WIB

- Tested source SHA f7c0ad6d8c1d0c28e625db80faa645179e1dc26a, main baseline aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6; cumulative main delta 100 paths.
- T17 17/17 focused tests PASS on real Linux AF_UNIX socketpair and independent accepted client process, plus negative inherited child, UID/cgroup, bounded JSON duplicates/nonstandard values and deadlines.
- 73-file combined Stage/P1, S8 broker UDS, native Pattern/Lane, SMC source-behavior suite: initial 1459 PASS / 1 FAIL for pre-existing bounded-concurrency broker fixture (BrokenPipeError after fake upstream 3-second timeout); isolated broker module rerun 7/7 PASS; unchanged combined rerun 1460/1460 PASS in 22.35s (11 warnings, 6 subtests). Both results retained: cannot claim the UDS broker timing test is non-flaky.
- Four historic SHA-frozen immutable manifest suites intentionally excluded, not modified. Full repo CI and immutable release acceptance NOT claimed.
- DOCUMENTATION_SYNC=PASS, CANONICAL_GOVERNANCE=PASS against main, including research READY deny, BS/BE separation, LIVE order hard block. No root runtime proof.
