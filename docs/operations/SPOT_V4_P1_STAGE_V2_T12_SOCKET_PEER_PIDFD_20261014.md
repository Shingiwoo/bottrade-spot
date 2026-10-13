# P1.1 T12 — Socket-origin SO_PEERPIDFD for Stage V2 future root attestor

Date: 2026-10-14 WIB. Parent draft PR #1195, SHA 25a6b33bc22c67d3b4bdd3ecf4a7d709923795d4. Canonical main baseline aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6. Source-only / no runtime staging.

## Verified security gap
T11 verified SO_PEERCRED and subsequently called os.pidfd_open(pid, 0). A PID may exit and be reused after SO_PEERCRED but before pidfd_open, so that call may pin a different process and could falsely pair the original socket connection with an unrelated PID generation. Repeated /proc/pid/stat reads detect changes only around those later reads and are insufficient for this race. A future root supervisor may not treat that evidence as safe.

## Corrected narrow source path
- On Linux x86_64 or aarch64, read SO_PEERPIDFD directly from the already-connected AF_UNIX SOCK_STREAM socket via getsockopt(SOL_SOCKET, SO_PEERPIDFD, 4). Supported starting Linux 6.5, and the option integer 77 is present in Linux asm-generic even when Python does not expose socket.SO_PEERPIDFD.
- Require one four-byte signed native fd result, nonnegative and valid kernel /proc/self/fdinfo/Pid matching the SO_PEERCRED PID; use poll on the pidfd to detect an exited peer, preserve two Linux proc-stat process-starttime reads, exact UID and cgroup-v2 evidence and O_NOFOLLOW reads.
- NO os.pidfd_open(pid) fallback. Unsupported architecture/kernel, bad fdinfo, mismatched PID, unexpected length or exited pidfd must fail closed. Close the received fd on all verification errors and after peer inspection; no sign, receipt, root, service or trading action is introduced.
- The newer socket-bound pidfd reduces the connect-to-late-PID-lookup identity race, but is NOT proof that this process wrote a Stage V2 receipt. Inherited sockets and concurrent writers, root-signer trust, release SHA, fsynced receipt write ownership, native closed 1H bar/pattern/three lanes remain separate preconditions.
- The injected proc_root parameter in T11 remains a synthetic test interface: future production root signer must trust/pin actual procfs and verify its mount, rather than accept any arbitrary proc_root path.
- The original T9 one-shot remains UNATTRIBUTED_V2_TRANSITION_WATCH_ONLY / exit 3. T10 HMAC proof verifier remains standalone; root supervisor and signing key NOT implemented. Five S8 candidate units may not be activated using this evidence, and old exact-SHA immutable staging manifests remain frozen.

## Evidence / regression limits
T12 tests execute real non-network local UNIX socketpair using current VPS kernel (read-only inspection), test matching and mismatching PID and fdinfo, unsupported option, malformed negative/short fd and descriptor cleanup. T10/T11 synthetic tests remain included. This is NOT a real UID979 producer socket, protected Stage V2 packet read, root signing test, or Binance REST request.

Source references reviewed 2026-10-14:
- Linux socket-origin pidfd (kernel >=6.5): https://www.openwall.com/lists/musl/2026/04/09/3
- Linux pidfd/socket implementation rationale: https://lkml.iu.edu/2304.1/01900.html
- Linux SO_PEERCRED semantics: https://man7.org/linux/man-pages/man7/unix.7.html
- Official Binance Spot REST: https://developers.binance.com/en/docs/products/spot/rest-api and Market Data https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market . No API, rate limits, order endpoints, or credentials modified.

Next independent G1/G2 review needs a real privileged receipt writer attestation design and reviewed immutable merged-main release before any root authorization, 55s native Stage child, natural 1H closed-bar Stage, Pattern and FAST/MEDIUM/SWING lane acceptance.

STATUS: T12_SOURCE_PEERPIDFD_QA / G1_REVIEW_PENDING / G2_RECEIPT_ATTESTOR_MISSING / P1_RUNTIME_HOLD / P2-P5_PENDING / NO_CUTOVER.

## Committed source QA receipt — 2026-10-14 WIB

- Source SHA 4ab0f0ef8b889fe097fb8fd0ffbd1760da524b82, main baseline aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6; cumulative 85 changed paths / 2970 regular Git entries.
- 67/67 focused T10–T12 tests PASS including actual local kernel AF_UNIX SO_PEERPIDFD read and negative mismatches. Selected Stage/P1/SMC, Pattern/Lane, S8/UDS source-behavior regressions: 1370/1370 PASS (68 files, 11 warnings and 6 subtests; 21.85 seconds).
- Four frozen historical exact release immutable manifest test suites deliberately excluded from behavior QA. They were not modified, loosened or marked xfail; no exact release or runtime approval is implied.
- DOCUMENTATION_SYNC=PASS and CANONICAL_GOVERNANCE=PASS (BS/BE separation, research READY denial, LIVE hard block). No protected UID979 native market Stage packets or real root signer proof were used.
