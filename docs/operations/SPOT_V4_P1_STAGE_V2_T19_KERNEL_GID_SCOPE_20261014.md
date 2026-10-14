# Spot V4 P1.1 T19 — exact Stage service GID and /proc process group scope

Date 2026-10-14 WIB. Parent source PR #1200 HEAD 77620f19029c3a00e6b3f21e3e4a1b6f19949e51; unchanged main baseline aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6. SOURCE-ONLY / NO_CUTOVER.

## Confirmed gap
T11/T12 checked peer UID979 and PIDFD/cgroup. T17/T18 also compare per-message SCM_CREDENTIALS PID/UID/GID against SO_PEERCRED but only required GID to be nonnegative. They did not enforce a fixed expected Stage service GID, nor the four Linux process status Gid fields before and after a trial commit.

Read-only control-plane NSS inspection on 2026-10-14:
- spotv4bs account UID 979
- spotv4bs group GID 973
- unprivileged SentinelX QA UID 994, GID 982
- kernel 7.0.0-31-generic

## Source-only repair
- Stage receiver requires exact expected kernel GID at SO_PEERCRED connect time and exact SCM_CREDENTIALS sender tuple. Validates all four Linux /proc/PID/status Gid fields match the expected kernel group both before/after frame and after the T18 trial callback; wrong/changed/missing/non-ASCII/duplicated status fails closed.
- Fixed production-oriented require_stage_wire_sender AF_UNIX wrapper resolves the reviewed system group spotv4bs via local NSS grp.getgrnam, with no caller-supplied override for UID/GID/cgroup. Missing group is a denial.
- Synthetic test-only API requires explicitly passed test_expected_gid to exercise unprivileged local kernel peer; this is NOT production broker authentication.
- Tests run actual AF_UNIX socket, inspect live /proc Gid, reject wrong expected GID, and simulate changed process status during callback.
- No root signer, executable release attestation, root-owned sole writer, producer-to-fsynced-Stage native receipt proof, or root approval marker. No broker socket service or trading runtime altered. T9 no-success remains.

## Remaining release and runtime gates
PR #1200 still requires independent review, final merged exact SHA, new immutable release manifest, reviewed root-only broker that independently validates raw native source packets, binds real socket sender through fsync and signs exact committed receipt with root secret, and separate root deployment authorization. Only after that may natural closed-1H Stage/Pattern/FAST-MEDIUM-SWING and bounded UDS acceptance be run. BS chooses plans; BE executes; no READY/PAPER/BE/LIVE/Telegram mutation in T19.

Relevant public documentation: Linux unix(7) https://man7.org/linux/man-pages/man7/unix.7.html and Linux process status https://man7.org/linux/man-pages/man5/proc_pid_status.5.html ; Binance Spot REST https://developers.binance.com/en/docs/products/spot/rest-api ; Spot Market https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market . No Binance calls or API updates made.

STATUS: T19_GID_SOURCE_QA / G1_REVIEW_PENDING / G2_ROOT_ONLY_NATIVE_WRITER_MISSING / P1_RUNTIME_HOLD / P2–P5_PENDING / NO_CUTOVER.

## Committed source QA — 2026-10-14 WIB

- Tested source SHA d733f35e53c1311ea1545024cad4edac954397f3; original main aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6. 104 cumulative changed paths.
- T17/T18/T19 real-kernel focused 34/34 PASS; actual SO_PEERCRED, SO_PEERPIDFD, SCM_CREDENTIALS, Gid process fields and callback-lifetime checks tested using unprivileged UID994/GID982, not production UID979/GID973.
- Selected integrated Stage/P1, S8 UDS, SMC, Pattern/Lane/native source-behavior suite: 1477/1477 PASS (75 files, 11 warnings, 6 subtests) in 20.68s. Four fixed historical exact-release-SHA immutable manifest suites deliberately excluded unchanged; this is neither full CI nor runtime acceptance.
- DOCUMENTATION_SYNC=PASS, CANONICAL_GOVERNANCE=PASS against unchanged main. No root sole-writer receipt proof, no signed run proof, no natural 1H Stage/Pattern/3-Lane and no cutover.
