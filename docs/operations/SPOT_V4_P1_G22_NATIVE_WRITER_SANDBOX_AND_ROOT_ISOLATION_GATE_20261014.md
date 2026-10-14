# BOTTRADE Spot P1.1 G2.2 — real AF_UNIX to native V2 fsync, sandbox-only

Date 2026-10-14 WIB. Base PR #1200 HEAD 6981e84003724b54c142c72d1ba28dd190a51a15; original main aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6.

## Real integrated result
- Source scripts/ops/spot_v4_s8_p1_g22_sandbox_native_writer_20261014.py consumes a genuine AF_UNIX frame from a separate OS client. The T17–T19 kernel identity gate checks SO_PEERCRED, SO_PEERPIDFD, SCM_CREDENTIALS, kernel process generation, UID/GID and actual proc cgroup.
- While original socket PIDFD remains pinned, a controlled TEST callback verifies existing T15 native envelope against SERVER-SIDE synthetic run/source/token, then invokes the existing T16 consumed-reservation journal and native V2 append under an exclusive flock, CAS and real file/dir fsync.
- In source-only T15/T16 trial APIs, additional explicitly test-only expected UID/cgroup controls permit positive validation using real sandbox UID994 and its actual proc cgroup. DEFAULT remains UID979 and exact transient systemd cgroup; no root authority is conferred.
- Positive real Linux test proves a temporary native Stage ledger advances from one seed row to two, consumed token journal records one reservation, and on-disk fsync witness is emitted. Response remains TEST_ONLY_NATIVE_FSYNC_COMMITTED_HOLD; root_writer_verified=false, root_signer_enabled=false, runtime_acceptance_authorized=false, automatic_retry_authorized=false.
- Negative tests: replay/new connection refused, crash after durable token consumption irrevocably burns token, untrusted run rejected, writer lock conflict denied, wrong ledger mode/symlink rejected, owner UID/client-UID override denied.
- CRITICAL NEGATIVE: a separately executed OS process of the SAME UID can obtain a WRITABLE FD on the mode-0600 ledger. A sandbox same-UID owner does not establish sole writer security against BS. This is expressly recorded as same_uid_isolation_unproven=true. Root-only UID0 store vs BS UID979 denial cannot be proven using the current unprivileged SentinelX UID994 session.

## Root review and next stages
- G2.2 protected acceptance requires a reviewed UID0-owned 0700 store and 0600 ledger/journal with separate UID979/GID973 producer denied direct path, inherited-FD, ACL and bind-mount access; production root-only reader/writer through approved AF_UNIX broker only.
- G2.3 still needs independent approved exact SHA/root reservation issuer, real source candle validation, kernel peer pin across commit, fsync readback and root-private signed T22 receipt. G2.4 crash/replay/restart/rollback/source-negative tests. G1 independent review and merged-main immutable release required before natural closed-1H Stage/Pattern/FAST/MEDIUM/SWING.
- No root store or approval marker created; no production unit, READY/PAPER/BE/LIVE/Telegram/order, Binance API or BE changes.

Checked public documentation: Linux unix(7) https://man7.org/linux/man-pages/man7/unix.7.html ; openat2(2) https://man7.org/linux/man-pages/man2/openat2.2.html ; Binance Spot REST https://developers.binance.com/en/docs/products/spot/rest-api . No Binance endpoint change.

STATUS: G2_2_SANDBOX_NATIVE_FSYNC_PATH_PASS / G2_2_ROOT_DIFFERENT_UID_ISOLATION_HOLD / G2_3_SIGNER_PENDING / G2_4_PENDING / G1_REVIEW_PENDING / P1_RUNTIME_HOLD / NO_CUTOVER.

## Verified source QA checkpoint — 2026-10-14 WIB

- Exact tested source SHA bfa36094c0f113d143455b6f913f5c101e3c85b7; 11/11 focused G2.2 real AF_UNIX native-writer tests PASS.
- Selected integrated Stage/P1/S8/SMC/Pattern/Lane regression 1567/1567 PASS across 80 files in 23.91 seconds (11 warnings and 6 subtests). Four historic immutable exact-SHA manifest suites excluded unchanged; full repository CI and protected natural Stage are NOT claimed.
- Documentation Sync PASS, Canonical Governance PASS, LIVE order hard block PASS, research READY deny PASS and BS/BE ownership PASS vs original unchanged main aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6; 119 cumulative changed paths.
- Other process with SAME UID obtains O_WRONLY despite mode0600, so only the TEST same-UID backend writes to the temporary private ledger; cross-UID root exclusivity unverified. No protected root store was provisioned.

## Optional root-run DAC smoke probe (separate from P1 acceptance)

If operator authorizes a strictly ephemeral root test, the following command exercises Linux DAC on a temporary file; it does NOT run repository Python as root and does NOT touch production services:

    sudo bash -euo pipefail <<'SH'
    d=$(mktemp -d -p /tmp bs-g22-dac-XXXXXX)
    trap 'rm -rf -- "$d"' EXIT
    chmod 0700 "$d"
    printf 'WATCH_ONLY
' > "$d/ledger"
    chmod 0600 "$d/ledger"
    stat -c 'root_test_store owner=%u:%g mode=%a' "$d" "$d/ledger"
    if runuser -u spotv4bs -- python3 -c 'import os,sys
    try: fd=os.open(sys.argv[1],os.O_WRONLY|os.O_APPEND)
    except PermissionError: sys.exit(0)
    else: os.close(fd); sys.exit(7)' "$d/ledger"; then
      echo 'G22_EPHEMERAL_ROOT_DAC_DENY=PASS'
    else
      echo 'G22_EPHEMERAL_ROOT_DAC_DENY=FAIL'; exit 1
    fi
    SH

This optional DAC smoke test proves only the OS permission boundary for THAT ephemeral path; it does NOT prove an approved root-only broker owns the native Stage ledger, deny inherited FD access, or validate any production signer/approval.


## Operator disposable root DAC execution receipt (2026-10-14 WIB)

User returned G22_ROOT_DAC_DENY=PASS. This supports distinct UID979 cannot O_WRONLY-open the tested UID0-owned /tmp path with 0700 directory and 0600 ledger. It is USER-REPORTED, not an independent test of privileged production Stage store or inherited-FD/mount/ACL paths. No production deployment or approval was made. Root writer remains HOLD.
