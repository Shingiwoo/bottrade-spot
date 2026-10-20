# L3.3 — Independent Functional Native Rollback (inert pinned release)

Date: 2026-10-20. Scope: existing original Unified BS Native Pattern/Lane research writer, not R0–R3 lifecycle expansion, extra market-data API, independent scheduler, or Canonical READY/PAPER/BE/LIVE authority.

## Decision and exact source

**Functional rollback SOURCE/INERT_RELEASE PASS. L3.4 production cutover NOT STARTED.** The independent pinned rollback is derived from the original existing immutable release and its known-good writer, not by copying the primary L3.2 writer:
- Previous live Native release: /opt/bottrade-spot/releases/5fa1d5ee355d768b8b19e2865023fd224c0c8c87; old writer SHA256 352cbf86f909f9a6d5ad9cce2eb9472cf29a59ade25e47a864fdb2d32ab66057.
- Primary inactive release: /opt/bottrade-spot/releases/ae933d84a15888a24151c02f83310042b1e15a3d; writer SHA256 0f02b1b9fa3f5fa00a173e72194988477bac4b4ec1e49723daa2759aa7a9f7b7.
- Independent functional rollback: /opt/bottrade-spot/releases/l3-native-functional-rollback-8c6d056321674f16, complete copy of the former 205MB release and its original venv/source dependencies, with only original writer Native read/append minimally adapted and a separate archive adapter added.
- Functional fallback writer SHA256 8c6d056321674f1650afb1bf36978e09a1edb36dd4afd8f5a3de05980ba14df3, Git source scripts/ops/spot_v4_l3_native_functional_rollback_writer_v1.py.
- Independent Native archive adapter SHA256 36d6048248fae0ae2e3ba6c11334316606aaf3a51108e9ab639d1ad3ffcb2e6e, Git source screener_v33/spot_v4/native_watch_rollback_v1.py. This module does not import or invoke the primary rotation helper, and implements independent signed archive verification, atomic append, rotation, and recovery.
- Inactive root-only pinned functional bridge /mnt/spot/research/ops_audit_receipts/root/staging/l3_functional_rollback_20261020/functional_rollback_bridge.py SHA256 ca9930a90ae731a965eaad58b62f1313a65f0003231d52570f337f60f4492707. Derived from the original trusted existing-owner bridge; only the immutable release identifier, writer hash pin, and new fifth helper pin differ. Exact five-source attestation on the original app root PASS; active bridge remains unchanged.

This independent fallback shares signed receipt/archive data format with the primary but NOT its writer append algorithm. The backup would run only IN PLACE of the original one BS child under the existing owner flock, never in parallel.

## Interoperability and crash fault proof

Eight new focused tests plus existing Stage/Opportunity/ledger source tests: **278 PASS, 0 FAIL**.

On a temporary private exact copy of the 287 already-signed production Native receipts: original copy SHA identical, primary source triggered archive creation and synthetic copy-only receipt #288, fallback writer next appended #289, and primary re-entered for #290. Both independent readers verified 290 unique valid receipt IDs; original 287-byte-for-byte archive remained unchanged; duplicate replays across segments were rejected. No production receipt was synthesized or submitted.

Separate negative tests verified failure safety for partial write ENOSPC, staged-file fsync failure, interrupted archive hardlink split, invalid archives, and duplicate signatures. Complete fallback release imports and its original CLI help path run with its own immutable Python environment. All source SHA pins were verified without calling the live writer. The pre-existing fail-closed read-only bridge remains the emergency option if both writers are unable to safely continue.

## Original production cutoff and rollback contract (still NOT executed)

Old active-only Native writer MUST NOT be restored once archive segments exist: it cannot see the 287 archived receipt IDs. The independent archive-aware functional rollback release is the proposed continuing writer after a primary post-rotation fault.

Before any real activation: verify precise Git/source/bridge pins, root permissions, live original root and Native/Stage receipt state hashes; protect old bridge and state copies; stage both primary and fallback exact bridge switch artifacts; coordinate only existing Unified BS timer/oneshot idle window; atomically switch original bridge to primary and restore timer; accept only natural original-owner Native receipt(s) with full archive+active verification, Stage chain, source lineage, no trading mutation and Web health. If primary later fails, switch at idle to pinned functional fallback and verify a naturally eligible signed Native append; if neither source proves healthy, apply previously tested fail-closed Native suspension preserving all evidence. No manual trigger, new market-data request, Binance public IP, timer or logical owner.

**Current limit:** This is SOURCE/INERT RELEASE PASS and provides a tested functional alternative to the prior fail-closed-only bridge. It is NOT proof of a real production failover or natural 288th receipt. L3.4 controlled deployment and first real receipt acceptance remain a separate operational gate.
