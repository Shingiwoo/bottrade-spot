# P1.1 T11 — kernel peer identity evidence for future root supervisor (SOURCE ONLY)

**Date:** 2026-10-14 WIB. **Parent:** T10 draft PR #1194 (head cd2c253e281f5c08a25d1623c96f542cfec833a1). **Main unchanged:** aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6. **Scope:** BS-only synthetic and ephemeral local AF_UNIX socket tests; NO root signer, live writer, release unit activation, market requests, orders or service mutation.

## Why T11 is needed
T9 appropriately rejects an un-attributed native V2 ledger suffix as a successful natural once run (UNATTRIBUTED_V2_TRANSITION_WATCH_ONLY / exit 3). T10 defined a root-HMAC proof verification contract, but its signer is NOT implemented; future attested peer UID/PID/starttime/cgroup must not be accepted if simply asserted in environment or JSON. Linux SO_PEERCRED returns credentials of a connected UNIX socket's peer as of connection time, not proof of who wrote a specific filesystem receipt; the stat starttime from /proc/pid/stat field 22 identifies a process generation (subject to a process-race), and /proc/pid/cgroup provides cgroup membership only.

## T11 implementation
New inert library: scripts/ops/spot_v4_s8_p1_v2_t11_peer_identity_20261014.py.

- Reads kernel SO_PEERCRED from an already-connected AF_UNIX SOCK_STREAM socket; requires the expected BS UID979 in the future production call, nontrivial PID, and valid constrained one-shot run ID.
- Requires Linux pidfd_open for the process and checks pidfd has not signaled exit by the time proc reads end. Missing pidfd or missing /proc denies.
- Uses O_DIRECTORY | O_NOFOLLOW for the pid proc directory and O_NOFOLLOW for the stat, cgroup, status files, with length limits and bounded reads. Rejects symlinks, missing files, malformed proc records and oversized data.
- Parses Linux /proc/pid/stat safely even if the comm field contains spaces and close parentheses; validates field 22 positive start ticks and repeats the proc stat read around cgroup/UID observations. Rejects changed start ticks and zombie/dead states.
- Requires **exact single cgroup-v2 entry** for /system.slice/spot-p1-stage-v2-<run_id>.service, not substring, parent directory, child or legacy cgroup-v1 line. Requires four UID entries (real/effective/saved/filesystem) to be the expected UID.
- Returns only observed uid/pid/start_ticks/cgroup/unit metadata; does NOT claim receipt hashes, source SHA, root authority, signed proof or READY. No HMAC key, root action, service action or network client in this file. Neither T9 operator nor T10 verifier are changed, and natural exit 0 remains blocked.

## Security limitations and next review
- The library's proc_root parameter is injectable for fixtures. Any future root caller MUST pin and verify the actual kernel procfs mount at /proc, not a caller-supplied path, and ensure the signer is root-owned, independently reviewed and isolated from the BS/BE runtime.
- Kernel SO_PEERCRED is snapshot at connect and pidfd_open happens later: a future signer MUST address process-exit/PID-reuse and handle inherited sockets or cgroup migration. Merely matching PID/UID/cgroup cannot authenticate an unrelated Stage V2 ledger receipt. Prefer a kernel-supported peer-pidfd mechanism if available and reviewed; refuse otherwise, rather than claim unjustified attribution.
- A production signer must independently bind the exact published V2 receipt IDs and fsynced ledger read to its producer (e.g. brokered append, exclusive writer or separately reviewed trusted kernel provenance), and verify exact reviewed release identity. Do not sign arbitrary client-supplied receipt_id lists or run_id flags. This is NOT implemented here.
- No root credentials generated or installed. Do not enable candidate services, change canonical READY/PAPER/BE/LIVE/Telegram, issue Binance requests, or present fixture results as natural trading evidence.

Sources checked 2026-10-14:
- Linux AF_UNIX SO_PEERCRED: https://man7.org/linux/man-pages/man7/unix.7.html
- Linux /proc/pid/stat field 22: https://man7.org/linux/man-pages/man5/proc_pid_stat.5.html
- Binance Spot REST General/Market: https://developers.binance.com/en/docs/products/spot/rest-api and https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market . No Binance API code changed.

## Review gates
Independent PR review/merge and new immutable exact release SHA still missing. Future privileged signer not written or enabled. Protected UID979 native Stage/Pattern/three-Lane and <=55s market UDS runtime tests NOT executed. Historical frozen release manifests remain stale; source QA alone cannot override them.

**STATUS:** T11_KERNEL_PEER_SOURCE_QA / G1_REVIEW_PENDING / G2_SIGNER_AND_RECEIPT_PROVENANCE_PENDING / P1_RUNTIME_HOLD / P2-P5_PENDING / NO_CUTOVER.

## Verified committed-source QA receipt — 2026-10-14 WIB

- Source tested at exact Git SHA **1cae91f3be9d570ca0c5ce2764b0453fc8560ca7** against unchanged main **aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6**. Cumulative main-to-T11 delta **83 changed paths / 2968 regular Git files**.
- Focused T10+T11: **58/58 PASS** after correcting synthetic test socketpair lifecycle. Full selected Stage/Pattern/Lane, native 1H/UDS and S8 source-behavior suite: **1361/1361 PASS** from 67 files in 23.85 seconds (11 warnings; 6 subtests).
- Four older exact immutable 45/57/64/69-path source-release manifest test suites deliberately omitted from this behavioral regression, since they are pinned to historical release SHAs and are NOT authority for the T11 tree. They were neither altered nor marked xfail. This is not a full-repository test result.
- DOCUMENTATION_SYNC=PASS; CANONICAL_GOVERNANCE=PASS, including research READY ban, BS/BE separation, LIVE hard-block. No natural protected UID979 1H Stage, Pattern, lane outcome, root signature, one-shot launch or actual 55s broker UDS timing tested.
- A matching kernel peer credential and synthetic proc cgroup alone **must never authorize signing native V2 receipt IDs**. Future root supervisor must supply independent actual producer-to-receipt proof and separately reviewed exact main SHA + immutable manifest.
