# L3.3 Native Ledger — Pinned Immutable Release and Recovery Candidate

Date: 2026-10-20. Decision: **CANDIDATE_STAGE_PASS / FAILCLOSED_ARCHIVE_RECOVERY_PASS / FULL_NATIVE_ROLLBACK_HOLD**. Existing Unified BS Native/Stage research writer only. Not a trading strategy, scheduler, new Spot API request, new IP or lifecycle implementation.

## Exact original owner / source correction

The live original parent scripts/spot_v4_strategy_matrix_shadow_v1.py invokes screener_v33/spot_v4/native_watch_active_bs_bridge_v1.py when the existing active Native watcher is enabled. This bridge attests a separately pinned and existing immutable source release under /opt/bottrade-spot/releases and executes its own versioned Python from the SAME original Unified BS owner/cycle. The older root app Opportunity writer (SHA256 a81c38a295b94064f283a9b147fb30f6072d8aaa7867b1f6f1c4677020) is **not** the actual active Native source and must not be overlaid.

Original trusted bridge SHA256: 12301a2d5722124d49b9712ef9c1122454f34277e45af4939c76a53402f9f23b. It attests the currently active Native immutable release /opt/bottrade-spot/releases/5fa1d5ee355d768b8b19e2865023fd224c0c8c87, whose writer SHA256 **352cbf86f909f9a6d5ad9cce2eb9472cf29a59ade25e47a864fdb2d32ab66057** exactly matches the Git source BEFORE PR #1334. The Unified Opportunity, Native Pattern/Lane source, parent thesis and Native HTF dependencies also match their exact corresponding Git parent hashes. This establishes the previously missing true source lineage.

## Verified full inactive release candidate

The original 205MB versioned release was root-copied to /opt/bottrade-spot/releases/ae933d84a15888a24151c02f83310042b1e15a3d, retaining its original pinned interpreter and dependencies. Only these two files changed WITHIN THIS INACTIVE RELEASE:
- app/scripts/spot_v4_unified_opportunity_v1.py — SHA256 0f02b1b9fa3f5fa00a173e72194988477bac4b4ec1e49723daa2759aa7a9f7b7
- app/screener_v33/spot_v4/native_watch_ledger_rotation_v1.py — SHA256 e12dfe7c2de257e07cdfaff0282151475a600b7f50a81be209b91f2a5c2c2f1c

Both correspond byte-for-byte to merged PR #1334 Git main ae933d84a15888a24151c02f83310042b1e15a3d. The active old release, active bridge and its pinned source remained unchanged. Candidate module imports with its own original release Python and dependencies PASS; candidate-path S2/Stage/Opportunity/native ledger focused regressions **270 PASS**.

Root-only inactive bridge artifacts are kept in /mnt/spot/research/ops_audit_receipts/root/staging/l3_r2_bridge_candidate_20261020, parent 0700 and artifacts 0600:
- candidate_native_bridge.py — SHA256 72bebdbc852b51958e7cc8bd8be845ed2552f3e3da476cadf62c494a260eb542. It preserves original root/UID/source verification, changes the target release to the exact new Git SHA, and adds an explicit fifth pinned hash for the new archive helper. Source trust exact_source_verified(original-root) PASS.
- fail_closed_archive_aware_recovery_bridge.py — SHA256 04a3a28c79ad1ef674417fa5c31a9ce8958e62ab99b2f187ea2f67d01efc1987. It uses the same verified pinned source, reads the entire signed archive plus active history, returns FAIL_CLOSED_STAGE_RESEARCH_ONLY and NEVER invokes the Native writer, makes no new market request and cannot alter trading.

The fail-closed bridge was exercised only on a private exact copy of the 287 original signed receipts, rotated plus one synthetic test receipt. All 288 records readable, zero writes by rescue, explicit corrupted archive DENIED. This is a safe **integrity fence**, NOT a functional return to the previous Native writer capability. Root-only inactive deployment manifest /mnt/spot/research/ops_audit_receipts/root/staging/l3_r2_bridge_candidate_20261020/MANIFEST.json SHA256 **93ece547827fc691461073b41fd0e6dd306b2a8b57db226be43511965515d52e**. It captures five pinned source hashes, original release/hash/bridge, candidate/fence hashes, 287 original production receipts, no archives, original timers active, Web FRESH, authority NONE, and zero runtime mutation. Original production Native ledger SHA256 431900396d192f202700d181fddbcffe8cd47cbbf1f7b6d32bdef43427bf7893 was unchanged.

## Mandatory rollback and source cutover gates — NOT YET APPROVED

The old active-file-only writer cannot read 287 archived receipts after the first rollover; code-only downgrade would lose historical dedup and break Native source lineage. Do not silently remove archives, flatten a >8MB ledger into legacy storage, raise an unchecked maximum, reset receipt IDs or invoke a manual producer. The staged archive-aware FAIL-CLOSED recovery fence can preserve all signed archival data if new candidate fails but would TEMPORARILY STOP Native collection. It does not provide full operational restoration.

**Before treating L3.3 as FULL PASS**, produce one separately versioned/tested **archive-aware functional rollback release** that can continue valid signed append/dedupe and normal source lineage after primary candidate fails, or obtain an explicit operator decision to accept only fail-closed Native pause as the rollback objective. No such operational approval is inferred here.

When eligible to cut over, change only the existing original active Native bridge, guarded by exact SHA/root security and the existing original timer/oneshot idle window; do not change the older original app writer. Preserve the exact old bridge backup, original current release, and archive-safe recovery fence. Restore existing timer immediately, observe one natural owner cycle, verify archive+active signed history/Stage and all Web/READY/PAPER/BE/LIVE invariants. If no genuinely eligible 288th receipt, report HOLD/DEPLOYED_UNVERIFIED, never fabricate one. After actual archive creation, never switch to the old active-only writer with Native enabled.

**L3.3 conclusion:** exact full immutable candidate + pinned bridge + fail-closed archive integrity recovery PASS in isolation; **functional after-archive rollback HOLD**. L3.4 real first production append NOT STARTED. G1B and all Canonical trading changes remain HOLD.

## 2026-10-20 — Independent functional rollback path now pinned and simulated

The prior FAILCLOSED_ONLY rescue remains staged as a last-resort integrity fence. A separate full versioned functional rollback release now exists using the original pre-L3 writer source with a different, independently tested archive-aware Native adapter. The primary and fallback successfully interchanged on private original-copy signed data across #287 -> #288 -> #289 -> #290, verifying all 290 and preserving old 287 archive bytes. Root-only separate rollback bridge SHA256 ca9930a90ae731a965eaad58b62f1313a65f0003231d52570f337f60f4492707; writer SHA 8c6d056321674f1650afb1bf36978e09a1edb36dd4afd8f5a3de05980ba14df3. Focused regression 278 PASS. This closes the functional SOURCE/INERT rollback design HOLD in L3.3, but NOT the distinct L3.4 original production cutover, live post-archive switch, or first natural eligible receipt. Full source/rollback plan: docs/operations/SPOT_V4_L3_FUNCTIONAL_ARCHIVE_ROLLBACK_RELEASE_20261020.md.
