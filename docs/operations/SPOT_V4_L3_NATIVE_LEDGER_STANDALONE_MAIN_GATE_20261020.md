# L3 Native Pattern/Lane Ledger — Standalone Release Gate

Date: 2026-10-20. Status: **SOURCE_READY / HOLD_PRODUCTION_CUTOVER**.
Owner: existing Unified BS/Unified Opportunity research writer. Scope: operational ledger receipt integrity, NOT development of new 8 stages x 14 patterns or any canonical trading rule.

## Branch and change boundary

PR #1331 is still draft and stacked upon R0-R3. This standalone fix/bs-l3-ledger-standalone-main-20261020 branch starts from current main and imports only the existing native ledger helper, the native append/read wiring within the existing Opportunity flock, read-only archive-aware preflight and their tests. It does not cherry-pick R0 target/room, R1 lifecycle, R2 S6/S7, strategy upgrades, new source/scheduler/IP/trading execution, or Binance HTTP requests.

Enhancement over old PR: the signed active JSONL is staged as a **complete private 0600 file** before atomic replacement, so partial writes, ENOSPC and failed file fsync do not tear the authoritative active ledger. Archives retain exact signed bytes and are never truncated or re-signed. A directory-fsync failure after a visible atomic replace is treated as uncertain commit: verify whole signed history and retry idempotently.

## Production evidence — READ-ONLY

Protected original VPS receipt: /mnt/spot/research/ops_audit_receipts/root/l3_native_ledger_standalone_gate_20261020T063820Z.json, SHA256 269fd87eaa5208f6960d70186dc3b83eaeb8c6c416d0597d2fd1356356a1b211.

- Original Stage ledger: **82** verified receipts at this audit (81 in an earlier snapshot). It is still advancing with the existing producer.
- Original Native Pattern/Lane: **287** verified receipts; 7,976,305 bytes of 8,000,000, 23,695 bytes remain, less than the smallest existing receipt. SHA256 431900396d192f202700d181fddbcffe8cd47cbbf1f7b6d32bdef43427bf7893. The owner diagnostics/preflight still HOLD for capacity/cycle reasons; no evidence that signed receipt history is corrupt.
- A **temporary exact copy** of the 287 original receipts was rotated. A synthetic copy-only receipt #288 was appended. One archive contains all 287 original receipts with IDENTICAL SHA256, one active receipt is new, and the archive-aware reader validates all **288**, with retry dedupe across archive and active. Production source and data unchanged.
- **Unsafe downgrade proven:** the old active-only reader would see only the one new active receipt after this rollover, not 287 archived receipts. Therefore a code-only rollback to the old active-only writer with native watch enabled is **forbidden after first rotation**. Preserve all archival segments and use only a tested archive-aware rollback or controlled fail-closed forward repair.
- Exact active production Opportunity writer SHA256 a81c38a295b94064f283a9b147fb30f6072d8aaa7867b1f6f1c4677020 **differs** from Git main SHA256 352cbf86f909f9a6d5ad9cce2eb9472cf29a59ade25e47a864fdb2d32ab66057. Git-main source patch application alone is NOT original release compatibility.

## Fault injection and archive-aware preflight

- Synthetic ENOSPC after a partial staged write keeps the old active file intact; simulated file-fsync ENOSPC does likewise.
- If directory fsync fails after atomic publication, neither duplicate nor unsigned partial receipt is allowed. A retry validates and preserves signed receipt IDs.
- Interrupted archive link/empty-active replacement produces a PENDING_ARCHIVE_SPLIT_OWNER_RECOVERY_REQUIRED preflight HOLD, and the same trusted writer can recover with full signed history intact.
- Tampered segment, duplicate across segments, broken sequence, untrusted path or oversized record fail closed. The read-only preflight validates complete archive plus active and reports active/archive counts, capacity, pending split and reason. It never equates capacity exhaustion to corrupt signed receipts.

## Exact immutable release and rollback gates — NOT YET PASSED

1. Resolve complete original executable/source/venv and writer subprocess parity, caller lock, environment, root-owned state, and S8 immutable release dependencies. Stage an exact complete signed, versioned release and previous state/source rollback target. Do not overlay the Git writer file into the different original live app.
2. Validate archive-aware native reader **and original Stage writer** in the exact candidate. Replay private copied real receipts, ENOSPC/short-write/fsync/crash recovery, and preserve source/episode/receipt dedupe and trading guardrails. No Binance requests in tests.
3. Before first archive creation, previous writer rollback is possible only when no archives exist and old source identity matches. After rotation, the old active-only writer **cannot safely resume Native writes**. Require a separately accepted rotation-aware rollback release/recovery plan before ANY real archive is created. No deletion of signed archives, flattened >8MB history, MAX_BYTES relaxation or silent fallthrough.
4. Deploy through the existing original owner release process and lock. Accept only on one naturally eligible new signed receipt (no fabricated observations), archive+active count and all SHA validations, a successful Stage chain and healthy original BS/READY/PAPER/BE/LIVE/Web invariant. Restore exact approved release or fail closed on mismatch.
5. If no natural receipt appears during bounded validation, report DEPLOYED_UNVERIFIED or HOLD, not deployed-accepted.

**Current decision:** helper/preflight + existing writer source integration tested; original running source parity and post-rotation rollback strategy still HOLD. No deployment, permission, service, live ledger, IP or trading modification. PR #1331 and stacked R0-R3 remain separate.

## 2026-10-20 — L3.3 actual original Native immutable release discovered and staged

The actual original Unified BS Native owner runs through the SHA-pinned active-native bridge against release 5fa1d5ee355d768b8b19e2865023fd224c0c8c87, not the older root app Opportunity writer. Its source is exactly pre-PR1334 Git, resolving the earlier mismatch. Entire 205MB release and pinned dependencies were staged inertly into versioned candidate ae933d84a15888a24151c02f83310042b1e15a3d, replacing only its Native writer and adding the archive helper, both byte-matched merged Git. Inert candidate bridge exact SHA attestation including helper, original-release Python import, 270 tests PASS. A separately staged archive-aware FAIL-CLOSED recovery bridge can verify 288 original-copy signed receipts and reject corruption without Native append, preserving history but **not** restoring native writer functionality. Manifest protected SHA256 93ece547827fc691461073b41fd0e6dd306b2a8b57db226be43511965515d52e; full provenance and rollback rules in docs/operations/SPOT_V4_L3_R2_IMMUTABLE_RELEASE_AND_RECOVERY_CANDIDATE_20261020.md. No original bridge/timer/state/production data changed. Full post-archive functional rollback and L3.4 remain HOLD.
