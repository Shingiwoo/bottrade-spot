# S8 P0.3 — Root-only writer / FD / scheduler read-only preflight (2026-10-11)

Status: SOURCE AND SYNTHETIC TESTS ONLY / ROOT RUN PENDING / REAL QUARANTINE BLOCKED / S8 NO-GO.

## Starting provenance
- Verified starting main 32b71161d159f35478d40d2502daea82bce2c95c. P0.1 72266b1e6b727f6e64bc326bfe2d9cb8648421aa and P0.2 b96f9c540d5c9aebbbb2d659bd7169a8aa3d63ca merged. Installed immutable root release still 044de338988050e0f7628f5c7be5e564e1ae98b1, not activated.
- Last P0.2 production read-only receipt observed 201 legacy Sonar temp files, 10,624,339,097 bytes; 148 age/PID/UID candidate entries covering 7,025,971,719 bytes. These are NOT authorized for movement. Private receipt SHA256 9aabd7e89a2b5f55b07e2419263d6c3aef72120d97672cbc1641d0e25e1f52a0.
- The verified script call graph: scripts/spot_v4_strategy_matrix_shadow_v1.py::_run_unified_attention_sonar_sidecar invokes the Sonar writer subprocess. Checking only PID names of historic files misses parent, descendant and newly-opened file descriptors.
- Unified BS, Signal Dev and storage-housekeeping timer units active at 08:59 UTC. Root/user cron ownership and complete process FD inventory not attested.

## New strict root-only read-only diagnostic
File: scripts/ops/spot_v4_s8_p03_writer_fd_scheduler_root_readonly_gate_v1.py
1. UID0 is required, any CLI argument is rejected. The code has NO quarantine, rename, delete, chmod, chown, service stop/restart, or snapshot behavior. It never reads Sonar file payloads, process environ or process cmdline.
2. Performs two bounded lstat-only scans of the exact Sonar state root, classifying known legacy .json.<pid>.tmp names (UID, age, links, inode/device) and hashing sorted temp metadata, including unexpected names.
3. Surveys /proc process FD link targets and inode/dev metadata, including files renamed/unlinked while still open. Records an incomplete flag if entries are unreadable or race. Process cwd is metadata only.
4. Enumerates spot-v4 timer names and active states, root-owned unit fragment hashes for six relevant units, and hashes/reference counts for /etc/crontab, /etc/cron.d and root crontab. It does NOT claim complete coverage of all user crontabs or third-party orchestrators.
5. The result intentionally denies all remediation even for stable metadata and zero currently observed FDs. Exit 4 is EXPECTED; nonroot exit 40; CLI options exit 42. This preflight can never set WRITERS_FROZEN, SNAPSHOT_IS_ATOMIC, REAL_ROLLBACK_ATTESTED or S8_CUTOVER.

## Safety and test scope
New isolated tests use synthetic proc and state fixtures for PID age, symlink/hardlink, metadata mutation, open FD inode evidence, inaccessible FD, root gate and NO-GO behavior. Run exact merged Git source and local canonical governance with actual PR body; do not use paid GitHub Actions.
Any root execution MUST use a root-private copy of the exact source whose SHA256 is verified AFTER copy. Do not run source directly from UID994-writable staging. No production file quarantine occurs in this session.

## Acceptance and follow-up
Production quarantine remains BLOCKED until all writers and scheduler owners are identified, safely frozen, and proven not to have active FDs. A separate SHA-pinned immutable-root quarantine and content-hash/restore receipt procedure plus an approved state recovery plan must be reviewed. No deletion of old tmp, active JSON state, event ledger, Telegram dedup or any source/runtime modification.
PRODUCTION_QUARANTINE=NO; WRITERS_FROZEN=NO; SNAPSHOT_IS_ATOMIC=NO; RESTORE_TESTED=NO; S8_PAPER_CUTOVER=NO_GO.
NEXT: Operator runs pinned root-only diagnostic; review its receipt, then design freeze and rollback as a separate controlled session.

## Postmerge exact-SHA audit — 2026-10-11

- PR [#1092](https://github.com/Shingiwoo/bottrade-spot/pull/1092) merged application source SHA cae607c5a840b18e2b933777f2012fc3acdd5069; Git tree 9ee269724bbb93a511ef5f49e4f465951f0d15c2; tracked blobs 2755.
- Local QA at exact PR head: 498/498 scoped regression PASS with installed trusted 044de Python interpreter and isolated new source checkout; verified genuine canonical governance with PR body PASS, documentation sync PASS, zero-paid hosted CI policy PASS, git diff check PASS.
- Exact merged SHA: 54/54 impacted tests PASS; genuine canonical governance and documentation sync PASS. No GitHub Actions dispatched.
- Operator root-only **metadata** gate source from exact merged Git staged privately at /mnt/spot/ext/tmp/spot-s8-g3-next-release-20261011/s8_p03_writer_fd_scheduler_root_readonly_operator.py; SHA256 f8ee03d4a5e86ef0fa29dcf39a253a3074df0d8a4c1788566e6118490c69e85e. Byte parity against merged Git checkout PASS.
- Executing that source as nonroot (UID994) produced BLOCKED_ROOT_REQUIRED, intentional exit 40; NOT executed as root by the assistant. Root-only production diagnostic operator receipt remains PENDING.
- Operator must make a root-private copy BEFORE verifying the pinned SHA256 and running as UID0; production origin is UID994-writable. Root run must capture a private JSON receipt and accept intentional exit 4; no production file, service or timer change is authorized.
- This postmerge documentation-only update does not alter the reviewed application/source SHA. Installed immutable release 044de338... remains inert; legacy timers unchanged.

FINAL_STATUS=PREPARED_ROOT_READONLY_FD_SCHEDULER_GATE__TESTS_PASS__OPERATOR_ROOT_ATTESTATION_PENDING__QUARANTINE_NOT_PERFORMED__S8_NO_GO
