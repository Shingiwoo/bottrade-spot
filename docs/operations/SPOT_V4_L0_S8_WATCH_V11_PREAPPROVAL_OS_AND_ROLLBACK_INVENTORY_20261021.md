# L0/S8 WATCH v1.1 — source preapproval OS security and rollback inventory

Date: 2026-10-21 WIB. **Verdict: SOURCE VERIFIED, OS BOUNDARY HOLD, ROLLBACK REHEARSAL HOLD, NO CUTOVER.**

This review follows #1415, the fail-closed immutable source admission operator, and the existing 2958-file complete original-preserving native WATCH v1.1 private snapshot. Original BS Stage is still immutable release ae933d84a15888a24151c02f83310042b1e15a3d, producing WATCH schema 1.0.0. Proposed new source release b6834f67acda092a53fa57bb9180762a8ad8f3fa has NOT been created in /opt and independent source approval has NOT been issued.

## New source-only read-only gate

scripts/ops/spot_v4_l0_s8_watch_v11_preapproval_runtime_rollback_gate_v1.py invokes the previous exact source verifier to reattest all 2958 original and private-source SHA records and the sole WATCH v1.1 source delta; it rejects unexpected approval or new candidate release presence. It reads allowlisted systemctl show metadata ONLY for five units: Unified BS timer and service, Signal Dev timer, Bottrade Web 8877 service, and disabled Webanalisa 8866. Requires both legacy timers active/enabled, Web active/enabled, Webanalisa inactive/disabled, original writer service static.

It verifies root-owned nonwritable unit fragments and Bottrade Web drop-ins and records their SHA256 without opening EnvironmentFile contents. It verifies old bridge SHA256 72bebdbc852b51958e7cc8bd8be845ed2552f3e3da476cadf62c494a260eb542, original writer SHA256 cd01a7bc1840d77dcbad3eeff99fa3e0689dfa056e5abc8e1e148112d6c36c20, original native Web reader SHA256 84c4b9d0d097120f73edcaafe58c8c07d20f89839f6917ad9f836c852283d1c8 and existing original venv/python configuration. It hashes the ROOT PRIVATE original WATCH native v1.0 ledger and checks its latest complete JSON receipt retains schema 1.0.0 and single canonical owner. This is not a cryptographic signature verification, backup or rollback test.

The gate always records deployment_authorized=false, s8_security_approved=false, source_stage_executed=false, rollback_executed=false, service_mutated=false, venv_created=false, orders_created=false. Missing/drifted sources/units/ledger hold closed. A source-safe inventory also HOLDS because isolated OS signed-order inability and transactional recovery were not rehearsed. Outputs exclusive private mode 0600 JSON with no secrets, credentials, order actions, Binance requests or systemctl modification. **17 hermetic focused unit tests PASS**, including missing source approval, untrusted ledger symlink/schema, original timers/Web/Webanalisa state changes, hypothetical isolated writer still un-rehearsed, and no installation path.

## Real VPS protected evidence

Root-only JSON:
 /mnt/spot/research/ops_audit_receipts/root/l0_s8_watch_v11_preapproval_rollback_inventory_20261021T1241Z.json
Result HOLD_OS_TRUST_BOUNDARY_AND_UNREHEARSED_ROLLBACK, source_integrity_verified=true, recovery_inventory_verified=true, 2958 source files verified and 2957 original-identical. Five effective systemd fragments and five Web 8877 drop-ins have SHA inventory entries; original bridge, v1.0 WATCH writer, Web native reader and legacy venv remain present. No independent root source approval.

The original writer spot-v4-unified-bs-v1.service is User=root, PrivateNetwork=no, NoNewPrivileges=yes, IPAddressDeny empty, RestrictAddressFamilies=~. BLOCKERS:
- ACTIVE_WRITER_HAS_NO_NONROOT_NETWORK_CAPABILITY_BOUNDARY
- ACTIVE_WRITER_IP_EGRESS_NOT_DENIED
- ACTIVE_WRITER_AF_UNIX_ONLY_NOT_ENFORCED

These properties prevent a positive S8 signed-order inability claim; they do NOT prove exchange credentials exist, a live order is possible, or a trade occurred.

The schema v1.0 original append-only WATCH ledger had 7,860,691 bytes at snapshot, SHA256 65eefd3827b04c4bbbb1ec06289bafadf6e3977fd81e5432fa480674afb41bd3, latest timestamp 2026-10-21T12:34:59.147029+00:00. This is an EVOLVING FILE hash at one instant. It is NOT an atomic consistent backup or a rehearsed ledger restore. Recovery blockers:
- ACTIVE_SERVICE_POINTER_RESTORE_NOT_REHEARSED
- SIGNED_NATIVE_WATCH_LEDGER_RESTORE_NOT_REHEARSED
- EXCHANGE_LIVE_ORDER_OS_CAPABILITY_NOT_ATTESTED

## Required future owner gates

1. Independent review of complete source hash, exact future stage code SHA, source approval scope and original rollback continuity before any real source-only /opt promotion. No root approval is generated or requested here. The source admission operator from #1415 remains HOLD.
2. Design an atomic rollback checkpoint: effective unit fragment/drop-in hashes and modes, active source/bridge/writer/reader references, original signed native WATCH ledger at a properly quiesced or otherwise consistency-verified boundary, and rehearsal of restore plus failure compensation. Simply preserving the live release directory or SHA of an actively growing ledger does NOT prove transactional recovery. Never rehearse on the active timer without separate owner authority.
3. Design nonroot isolated Unified BS worker with PrivateNetwork=yes, IPAddressDeny=any, RestrictAddressFamilies=AF_UNIX and credentialless public-market broker; independently review signed order/AF_UNIX capabilities. No current service networking or credentials are changed here.
4. Separately approve new immutable FULL app admission, then separate VENV-only install/ELF validation. Governed native Bottrade Web 8877 v1.0/v1.1 reader FIRST, prior to any writer v1.1 switch. Webanalisa 8866 remains disabled. L2 natural CUP_AND_HANDLE/SYMMETRICAL_PENNANT reasons, L3 stages and L4 lanes remain future.

Reviewed runbooks: docs/operations/SPOT_V4_S8_LIVE_ORDER_OS_BOUNDARY_AND_TRANSACTIONAL_ROLLBACK_20261011.md, docs/operations/SPOT_V4_L0_S8_NATIVE_WATCH_VENV_RELOCATION_AND_ROLLBACK_GATE_20261021.md, docs/operations/SPOT_V4_L0_S8_WATCH_V11_INERT_FULL_APP_RELEASE_ADMISSION_20261021.md. Official Binance Spot REST docs checked 2026-10-21 https://developers.binance.com/en/docs/products/spot/rest-api ; no API or signed TRADE behavior is changed.

**Terminal: L0/S8 SOURCE INTEGRITY PASS; OS/ROLLBACK/APPROVAL HOLD; L2 PARTIAL.**
