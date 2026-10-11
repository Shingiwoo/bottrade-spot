# S8 OS LIVE-order capability boundary and transactional rollback — 2026-10-11

**VERDICT: NO-GO / FAIL CLOSED.** Source-only safety assessment and recovery preparation. No service, timer, state, ledger, BE, READY, PAPER, LIVE or strategy mutations.

## Accepted checkpoint

- G1/G2 previous root release db63782bb5658ef19440df016475489493fd12c3 PASS; G3 controlled protected UID980 Micro to isolated FAST two natural samples PASS; frozen S7 PASS.
- Root runtime V2: the two LEGACY process identities verified, and Signal Dev required four FAST/PAPER flags MATCH. That was never a transitive signed-order capability attestation.
- PR #1081 merged exact source 3c4c972a3516df3ab2fba915e740165b1c2e3cd9. Its child credential-name filtering is defense in depth, not an OS-level sandbox. It is not installed into the former immutable db637 release.

## Read-only host evidence and critical blocker

At 2026-10-11 04:35:20 UTC, both existing root systemd services had User=root, NoNewPrivileges=yes, PrivateNetwork=no, empty IPAddressDeny and IPAddressAllow, RestrictAddressFamilies=~, ProtectHome=no, ProtectSystem=no, and no effective closed network/file sandbox. Secret-bearing root configuration is referenced through EnvironmentFiles. The legacy app .env was owner UID994, mode 0664 and UID994-readable. Contents and values were NOT read, logged or changed here. This metadata alone does not establish that file contains a usable exchange secret, but it creates an unacceptable trust boundary for root-owned services.

The Binance Spot REST specification identifies public endpoints as NONE and order endpoints as TRADE / SIGNED, requiring an authenticated trade-permissioned key: https://developers.binance.com/en/docs/products/spot/rest-api . Name-based environment filtering and static Python GET inspection do not rule out signed requests via credentials in files, arbitrary imports, children or local IPC.

## New fail-closed order/OS boundary

Git tool: scripts/ops/spot_v4_s8_os_live_order_and_rollback_preflight_v1.py. It reads systemd properties without mutating them and checks BOTH exact candidate service entrypoints, exact new SHA root release provenance, and:

- Dedicated non-root identity spotv4paper or spotv4bs; supplementary groups empty.
- NoNewPrivileges=yes; CapabilityBoundingSet and AmbientCapabilities empty; RestrictNamespaces=yes.
- PrivateNetwork=yes, IPAddressDeny=any, RestrictAddressFamilies=AF_UNIX.
- ProtectSystem=strict, ProtectHome=yes, PrivateDevices=yes, PrivateTmp=yes, ProtectProc=invisible, ProcSubset=pid.
- No service EnvironmentFiles or LoadCredential; no direct exchange credentials in the candidate services.
- Root-controlled systemd unit fragments, drop-ins, and inventory of tracked state/ledger roots.

A hypothetical matching sandbox blocks direct Internet traffic, **including required Binance market-data reads and Telegram messaging**. Therefore no unit is changed: an independently trusted, deliberately constrained public-data/Telegram broker is required before the natural S8 pipeline can run. An unrestricted HTTPS CONNECT proxy or accessible exchange trading credential is not an acceptable replacement. Unix IPC/transitive broker capability separately requires auditing; no broad claim of signed-order incapability follows from static flags.

Missing values, root user, inherited env files, capabilities or open network all yield negative controls. Script always emits cutover_authorized=false, live_order_hard_block=NOT_ATTESTED and exit 4; non-root returns 40. **Do not wire this read-only tool to a production cutover as though it were a sufficient positive approval.**

## Transactional rollback contract — inventory complete at defined boundary, restoration NOT tested

R0 baseline: Capture exact SHA of all four old systemd service/timer fragments, drop-ins, their ownership/modes, ExecStart, interpreter path, working directory, user, effective security property declarations, and timer active states. Preserve source/release identities, rollback binary and offline manifests. Never print secret env values.

R1 frozen recovery point: Hold an exclusive root transaction lock, pause only reviewed owner timers, wait for existing PAPER jobs to drain without killing; if they do not drain, abort and safely restore the previous timers. Enumerate EVERY actual sidecar state writer and all external scheduler owners. Snapshot, with ownership/ACL/xattr and hashes, at minimum full roots under legacy research for spot_v4_signal_dev_paper_v1, spot_v4_canonical_bs_plan_ready_v1, spot_v4_fast_strength_ingress_v1, spot_v4_sonar_entry_decision_v1, spot_v4_micro_sonar_observer_v1, and protected /opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1. Additionally discover all generation request/generation/qualification roots, other per-cycle mutable state, ledger events, Telegram dedup registry, database/storage and offsets via source ownership before claiming snapshot completeness. Protect root backup directory 0700, verify disk capacity and per-file archive integrity.

R2 candidate: Verify exact merged Git source, root ownership, pinned interpreter dependencies and import origins, dedicated service credentials, non-root principal, OS/network broker, single-producer and rollback inventory; only then stage atomic unit/drop-in changes, daemon reload, and bounded natural PAPER-only cycles. All present gates fail, so **R2 is forbidden**.

R3 rollback trigger: Stop candidate timers before services; drain any in-flight candidate writer. If any producer survives, do NOT restart the old writer concurrently. Restore old unit/timer bytes and reload with exact hash parity. Restore state/ledger only from the same frozen epoch and after reconciling append-only events, external Telegram sends and dedup identities; never rewind remote messages or double-emit PAPER. Re-enable only the originally active timers after old identity and source integrity prove PASS; observe two sequential FRESH legacy cycles. Keep a root-only incident receipt with source, unit, ledger and timing hashes.

R4 acceptance: A genuine rollback PASS requires a tested **actual** backup-and-restore rehearsal with exact owner drain, byte hash parity, data/ledger idempotency, timer lifecycle, and no double producer. This session only provides a read-only inventory of unit files and state root names. It deliberately reports consistent_atomic_snapshot=false and rollback_restoration_tested=false. Hence full rollback readiness is **PENDING**, not claimed complete. Unknown sidecar writers or storage roots block cutover.

## Exact-source staging, not installation

New target SHA 3c4c972a3516df3ab2fba915e740165b1c2e3cd9:
- Git tree 2e790836fec0c3696a6ee58540e2abe19d7ec158.
- Deterministic Git archive SHA256 1d427106e46e3a9ab77711f2e0d9038effa407073ce8502ebc627766f9709ba3.
- 2719 Git blobs, extracted under /mnt/spot/ext/tmp/spot-s8-g3-next-release-20261011/qa_3c4_exact_merged_sha/app. Two additional gate QA files are NOT part of the pinned original SHA.
- Existing G2 Python interpreter was used only for QA. Focused exact-source regression 68/68 PASS. Full 20-suite candidate source + new safety gate cohort 305/305 PASS. Synthetic positive/negative OS controls 28/28 PASS; UID994 caller rejected code 40.
- The reviewed root read-only gate staged at /mnt/spot/ext/tmp/spot-s8-g3-next-release-20261011/s8_os_order_gate_root_readonly_v1.py has SHA256 8941237f1626aa74c6aa6f2a4bded072f5b60d2db3fd2a434f48c772761664e1.
- New rooted release directory for 3c4c972... remains ABSENT; prior db637... untouched.

## DONE / PENDING

DONE: Real OS security gap identified; new fail-closed gate, rollback contract, exact-SHA source QA preparation; 305/305 tests.
PENDING: root-owned gate receipt, restricted public-data/message IPC design, non-root service identity/credentials, complete freeze-and-restore rehearsal, new source/deps root install, scheduled protected producer, new natural Sonar actionable to Generation Request to Generation to Qualification to READY to PAPER with WAIT correctness. Historical CHIP is forensic only.

**FINAL: S8_OS_NETWORK_ORDER_CAPABILITY_BLOCKED / QA_305_PASS / CANDIDATE_NO_GO.**

## Postmerge verification and no-deploy closure

PR [#1082](https://github.com/Shingiwoo/bottrade-spot/pull/1082) merged as **50cd5b077fb7014c0abe2bd51c361f954eba63f5**. This merge adds ONLY the OS gate script, 28 synthetic tests, and this operations documentation. It is NOT the new source release installation. Candidate application source remains frozen at exact earlier reviewed PR #1081 SHA 3c4c972a3516df3ab2fba915e740165b1c2e3cd9; this script is an external operator preflight committed subsequently.

SentinelX inspection at **2026-10-11 04:42:48 UTC** reconfirmed both legacy timers active; both service ExecStart paths continue to refer to the legacy interpreter; no new 3c4c972 release exists at the trusted root. VPS staged script SHA256 matches the Git-reviewed script **8941237f1626aa74c6aa6f2a4bded072f5b60d2db3fd2a434f48c772761664e1**. UID994 rejection was verified; root execution of this new gate is STILL PENDING.

Mandatory next outcome is NOT cutover approval but a root-private read-only report of real OS/credential/rollback blockers. Do not install or switch to a 3c4c972 trusted release unless a separately reviewed network/data-availability boundary and tested transactional rollback exist.
