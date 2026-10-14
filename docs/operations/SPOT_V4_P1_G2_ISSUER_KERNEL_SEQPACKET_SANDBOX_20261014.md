# P1 G2 — Kernel-pinned AF_UNIX original Binance body transfer (sandbox only)

Date: 2026-10-14 WIB. Draft PR #1200. NOT root accepted. NO CUTOVER.

## Source and design boundary

Added `scripts/ops/spot_v4_p1_observation_issuer_seqpacket_sandbox_v1_20261014.py` with tests `tests/test_spot_v4_p1_observation_issuer_seqpacket_sandbox_20261014.py`.

This is an **unprivileged, isolated actual Linux AF_UNIX/SOCK_SEQPACKET IPC experiment**, not an issuer/root broker service, and not a signer. It consumes the already implemented exact ORIGINAL DECODED HTTP BODY frames from `scripts/ops/spot_v4_p1_observation_market_issuer_body_frames_v1_20261014.py` (Binance Spot public GET 1h/4h/1d, HTF limit+2, bounded original body plus challenge and exact request). It does NOT enlarge/reuse the older Stage T17 16KiB wire channel. Each canonical market response frame has an independent 200000-byte maximum and exactly three timeframe messages.

On an existing private nonroot 0700 directory, sandbox binds a single SO_REUSE-NOT-USED pathname SEQPACKET listener; connection client is a distinct OS process. Server obtains SO_PEERCRED and SO_PEERPIDFD from the ACCEPTED connection, pins /proc PID start ticks, cgroup, all Uid/Gid fields, and verifies actual /proc/<pid>/exe link against TEST-ONLY expected executable. It enables SO_PASSCRED then transmits `READY:<challenge_sha256>\n`, ensuring the sender does not queue data before kernel SCM_CREDENTIALS delivery is armed. Exactly three messages must each contain the **same connected process PID/UID/GID** via SCM_CREDENTIALS, under the same held socket-origin PIDFD and stable process generation. It rejects frame truncation/MSG_CTRUNC, oversize, duplicate JSON fields and nonfinite values, replayed nonce, wrong symbolic scope, altered original body and invalid Kline page structure. Parent socket is deleted only if it still has the original inode.

**Critical limits**: these expected identities, cgroup, executable path and challenge are supplied by the NONROOT TEST HARNESS, not a trusted root approval. /proc exe comparison does not attest that all Python imports, site-packages, code or process startup came from immutable reviewed release SHA. SO_PEERCRED/SCM_CREDENTIALS only authenticate the local process, not that its received public-market HTTP bytes originated from an approved independently isolated issuer with TLS controls. The socket PIDFD is held only through read and payload validation, NOT through a UID0 native append, fsync or HMAC. The module explicitly rejects root and has no privileged production entrypoint.

Output is ONLY `SANDBOX_KERNEL_ISSUER_FRAMES_CONTENT_MATCH_ONLY`, all `immutable_release_sha_authenticated`, `trusted_root_issuer_authenticated`, `root_native_htf_rebuilt`, `root_stage_fact_rebuilt`, `root_prior_ledger_verified`, `root_committed_receipt_signed`, and `runtime_acceptance_authorized` **FALSE**. Neither Stage nor BE nor PAPER nor Telegram nor LIVE was touched.

## Tests and public Binance real IPC

- Previous issuer HEAD `faf6fcaa7ff7eace8217fbc13949404ec3fa3708`: **1,420/1,420** changed-source regression PASS across 70 test files, 11 pre-existing NumPy warnings. This confirms the previous regression gap.
- Current source QA through `48a66e407c9db2f38ba0ea11107a677fda93c046`: **12/12** real-process kernel SEQPACKET focused tests PASS. Three earlier pre-race-fix runs of 10/10 PASS after establishing READY barrier. Negative cases: wrong cgroup/actual executable, mutated body, altered challenge, reordered frames, inherited already-connected parent FD sent by child (SCM_CREDENTIALS mismatched), oversized seqpacket >200KiB, symlinked/private listener violations and root refusal. **One initial run before READY barrier was flaky due queued sends ahead of SO_PASSCRED; now fixed and repeated.**
- Actual one-time **nonroot Binance public HTTPS → independently spawned child market fetcher → SOCK_SEQPACKET → separate receiver** successful **2026-10-14T13:52:00Z**, BTCUSDT. HTTP 200 for 1h/4h/1d; original decoded response bytes 28876 / 33082 / 33771; all three accepted and acknowledged with `THREE_FRAMES_ACK=OK`. `KERNEL_PEER_PINNED=True`, `TRUSTED_IMMUTABLE_ISSUER=False`, `ROOT_COMMIT=False`. Sandbox used `TemporaryDirectory` and cleaned UDS.
- Full selected regression on the newest SHA and documentation sync are recorded in PR/CHANGELOG after actual results; do not infer them from historical counts.

## G1 + root acceptance blockers (must remain HOLD)

1. Independent security G1 reviewer exact SHA approval (no current reviewers). Real `spotv4observe` NSS user and private state are absent; no operator-authorized immutable observer service or standalone credentialless immutable market issuer exists.
2. New production root-side listener must not accept TEST-ONLY UID/GID/cgroup/path/nonce inputs. Root must issue nonce + bounded reservation and pin its exact reviewed code SHA, checked release-local executable/interpreter/dependencies, new UID/GID, cgroup, socket FDs and peer PIDFD through commit.
3. Root must **independently recompute G2.11 raw Binance body closed-only Kline, G2.8 native HTF, G2.9 Stage Fact and G2.10 existing root-native prior** with authentic G2.7B independent owner state. A passed content hash from BS or sandbox is not authority.
4. Actual single UID0 writer and private ledger/lock/journal are absent. Need durable consume-before-append CAS/fsync, append+fsync, byte readback, sole writer and root-secret HMAC bound to committed evidence and actual still-pinned issuer/sender. Missing true prior, absent/ambiguous reservation or any process exit implies HOLD, not synthetic seed/retry.
5. Only an independently approved immutable merged release and new observational one-shot operator can run P1 WATCH-only acceptance and rollback. Existing S8 PAPER stays inactive and Legacy BS active, no marker activation, no shadow promotion or order execution.

References checked: Binance Spot /api/v3/klines official https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market ; Linux unix(7) SO_PEERCRED / SCM_CREDENTIALS https://man7.org/linux/man-pages/man7/unix.7.html.

STATUS: KERNEL_SEQPACKET_REAL_NONROOT_SANDBOX_CONTENT_PASS / ROOT_ISSUER_AUTH_MISSING / ROOT_NATIVE_RECOMPUTE_MISSING / UID0_COMMITTED_RECEIPT_MISSING / G1_REVIEW_PENDING / P1_RUNTIME_HOLD / NO_CUTOVER.
