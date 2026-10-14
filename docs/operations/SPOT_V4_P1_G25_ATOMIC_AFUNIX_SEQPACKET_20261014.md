# BOTTRADE Spot P1.1 G2.5 — atomic AF_UNIX SOCK_SEQPACKET sender framing

Date 2026-10-14 WIB. Parent PR #1200 SHA c80afba70b1269c2fb5146da6409e6051929ed52, baseline main aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6.

## Risk and implementation
T17 historically used AF_UNIX SOCK_STREAM and one recvmsg. Unlike SOCK_SEQPACKET, a stream has no application message boundaries, so root provenance must not rely on a newline-delimited JSON frame as proof of a single sender. SO_PEERCRED pins connect-time peer, SO_PASSCRED delivers per-message SCM_CREDENTIALS; using atomic packet boundaries closes an additional message assembly ambiguity.

- Existing G2.1 test-only AF_UNIX listener now binds SOCK_SEQPACKET, not SOCK_STREAM. G2.2 native fsync, G2.3 test HMAC and G2.4 real-process hard-crash flows use exactly that listener, not another independent mock. Each accepted transaction is one bounded atomic packet.
- T17 _read_verified_frame now validates the socket base type with (socket.type & 0xF) rather than the erroneous old bit-test (SOCK_SEQPACKET type 5 shares bit 1 with SOCK_STREAM type 1). Added inspect_trial_seqpacket_frame, and fixed Stage preflight require_stage_wire_sender refuses SOCK_STREAM. Old stream-only unit helpers remain explicitly for historical tests, not for production.
- G2.1–G2.4 real client subprocess test fixtures send SOCK_SEQPACKET. A mismatched UID/GID/cgroup may return ECONNRESET if rejected before payload read; authoritative result is server rejection and no ledger effect.
- Real Linux kernel negative tests: mixed-parent/child FD writes are separate packets and cannot be combined into one valid JSON receipt; SOCK_STREAM is rejected; two packets cannot concatenate into one message. T17 retains per-message creds, pidfd and process generation checks.

## Unresolved protected root gate
The broker remains unprivileged sandbox-only, and no production root-owned ledger, approved signer or single-use root reservation issuer has been installed. UID979/GID973 natural client and authentic independent closed-1H source are not proven. G1 review absent; no merge/cutover, READY/PAPER/BE/LIVE/Telegram/order changes.

Docs checked 2026-10-14: https://man7.org/linux/man-pages/man7/unix.7.html and https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market .

STATUS: G2_5_ATOMIC_SEQPACKET_SANDBOX_QA / G2_ROOT_WRITER_SIGNER_PENDING / G1_REVIEW_PENDING / P1_RUNTIME_HOLD / NO_CUTOVER.

## Exact-source QA — 2026-10-14 WIB

- Exact source tested SHA 022e622a7e69c3a94df3dc8c2f2fd4193bd25315. G2.1–G2.4 + T17 focus 65 PASS; added 5 actual kernel seqpacket boundary tests PASS. Combined selected Stage/P1/S8/SMC/Pattern/Lane regression 1590/1590 PASS across 83 files in 28.44 seconds (11 warnings, 6 subtests). Four historic exact-SHA immutable manifest suites excluded unchanged. This is not full repository or root production QA.
- Documentation Sync PASS, Canonical Governance PASS vs unchanged main. Stream sockets rejected in fixed Stage wrapper, runtime candidate units stay disabled and root signer absent.
- Initial migration tests failed because G2.2/G2.4 test clients defaulted to SOCK_STREAM and clients rejected before reading payload sometimes saw ECONNRESET. Updated real client code and result assertions; final 70 focus/1590 integrated PASS. No production broker deployment.

## Optional root cross-UID ephemeral probe (NOT EXECUTED via SentinelX)
Added a standalone, root-operated Python probe using only standard-library modules (no repository imports). It requires explicit operator sudo and uses an automatically removed /tmp test directory; it NEVER references production stores or creates a persistent service/approval. A root broker listens with SOCK_SEQPACKET on a UID0/GID973 group-connectable test socket, forks a child, closes the inherited listener FD in the child, drops the child to UID979/GID973, and verifies that UID979 cannot O_WRONLY open a separate root-owned mode0600 ledger. The child then sends exactly one watch-only packet; parent verifies connect-time SO_PEERCRED, per-message SCM_CREDENTIALS, peer PIDFD and process liveness, then replies. No exchange requests, signer, or native Stage transactions.

Review exact script and check worktree SHA before executing as privileged operator:

    cd /mnt/spot/ext/tmp/bs-p1-g25-seqpacket-boundary-20261014
    git rev-parse HEAD
    sed -n '1,220p' scripts/ops/spot_v4_s8_p1_g25_root_uid_socket_probe_20261014.py
    sudo /usr/bin/python3 -I scripts/ops/spot_v4_s8_p1_g25_root_uid_socket_probe_20261014.py

Expected success output:
- G25_EPHEMERAL_ROOT_UID979_SEQPACKET=PASS
- G25_PRODUCTION_ROOT_BROKER_ATTESTED=NO

This optional probe is NOT permission to create the actual protected Stage root ledger or approval marker. Its result will establish only disposable kernel socket and DAC separation. Source QA of script confirms it refuses to run as UID994 and does not touch production paths. Actual root execution remains OPERATOR-PENDING; never report PASS before user returns output.

## Final combined source regression — 2026-10-14 WIB

- Source SHA 28500c06e8d8cc23bc2fbb53e91418a877957fcd: selected 84-file Stage/P1/S8/SMC/Pattern/Lane behavior 1592/1592 PASS in 26.18 seconds, 11 warnings and 6 subtests. Five atomic kernel sender tests and two root probe source/unprivileged-denial tests passed. Four historical immutable exact-SHA manifests excluded unchanged. NOT full repo CI/approved root runtime.
- Documentation Sync PASS, Canonical Governance PASS, including research READY reject and LIVE order hard block, compared with unchanged original main aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6.
- Probe root execution status: NOT EXECUTED; UID994 SentinelX cannot perform authorized privileged test. No root-only store/key/signature or approval marker created. The user should review exact script and run only the /tmp ephemeral probe if they wish; success would still NOT establish production root broker authority.

## G25 root probe race hardening — 2026-10-14 WIB

- Standalone ephemeral UID0/UID979 probe now uses an explicit root READY packet after accepted socket has SO_PASSCRED enabled, before child transmits watch-only frame. This prevents a race in credential ancillary delivery. It still never starts or attests the real protected Stage root daemon and remains UNEXECUTED as root.

## Post-probe-readiness final exact SHA evidence — 2026-10-14 WIB

- SHA 704c96aeb224ae5bb952a9dbfb18593a7a05b457: 1592/1592 selected Stage/P1/S8/SMC/Pattern/Lane regression PASS (84 files; 11 warnings, 6 subtests), 26.05s. Four historical exact-SHA manifest suites excluded unmodified; not full repository CI or protected natural Stage/Pattern/Lane test.
- Documentation Sync PASS and Canonical Governance PASS against original unchanged main. Root UID0-to-UID979 disposable probe remains NOT EXECUTED; default root denial test as UID994 PASSED. No root Stage store/approval/HMAC key has been created.

## Operator-reported G25 execution receipt — 2026-10-14 WIB (latest)

The operator returned the following exact stdout after running the independently authorized disposable root probe:

```text
G25_EPHEMERAL_ROOT_UID979_SEQPACKET=PASS
G25_PRODUCTION_ROOT_BROKER_ATTESTED=NO
```

**Assessment:** Operator-reported PASS for one isolated UID0-owned AF_UNIX SOCK_SEQPACKET listener + UID979/GID973 child test. Per probe source, this includes SO_PEERCRED, per-message SCM_CREDENTIALS, SO_PEERPIDFD and denial of O_WRONLY on a temporary root-owned ledger. The result is operator evidence, **not a second direct SentinelX root execution**. Probe's explicit `PRODUCTION_ROOT_BROKER_ATTESTED=NO` is authoritative for production gating. All prior historical “not executed” statements refer to their earlier checkpoints and are superseded by this operator receipt only for the *ephemeral* test.

Production root-only native V2 store and approval marker remain ABSENT in the latest SentinelX read-only audit (UID994). There is no independently reviewed root broker daemon, protected HMAC key, root-issued admission/reservation, independent canonical closed-1H candle provenance or natural acceptance. G1/G2 production/Stage remain HOLD; no root-path provisioning, unit activation, trading-state changes or cutover. Follow-up: independently review the protected writer implementation and source ownership before any root provisioning.
