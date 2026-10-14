# P1 G2.12 — Four-owner canonical source: runtime split and stale guard

Date: 2026-10-14. DRAFT research PR #1200, unmerged. **NO PRODUCTION CUTOVER, NO ROOT ACCEPTANCE.**

## Root cause of 67 stale records

Operator read-only snapshot audit of protected S8 owner files:

| Owner | UID:GID | Mode | Rows | Age at operator audit |
| --- | --- | --- | ---: | ---: |
| Opportunity | 979:973 | 0644 | 67 | 120474 seconds |
| Market Context | 979:973 | 0644 | 67 | 120471 seconds |
| Invalidation | 979:973 | 0644 | 67 | 120444 seconds |
| Generation | 979:973 | 0644 | 67 | 120415 seconds |

All four file models PASS and share 67 unique (symbol, opportunity_id) identities according to the operator's **metadata/read-only diagnostic**. No original root FD trust chain, protected market_context_id digest, Native HTF issuer, Stage Fact or prior Stage root ledger was attested. All four snapshots were **~33.5 hours stale** versus G2.7 15-minute cap.

**Verified source-of-truth split from actual systemd unit definitions and current files:**

- **Legacy ACTIVE**: systemd `spot-v4-unified-bs-v1.service`, 5-minute timer `spot-v4-unified-bs-v1.timer`; `Type=oneshot`, `User=root`, `ExecStart` points to `/home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_strategy_matrix_shadow_v1.py --app-root /home/coin_screener_v4_0_0_rc1_1`. Its child `_run_unified_opportunity_sidecar` and next canonical sidecars write **`app_root/research/<owner>/latest.json`**. During the 2026-10-14 13:05 CEST cycle (18:05 WIB), real legacy outputs had **71/71** unique identities across all four models; all 71 matched across sources, all 71 compatible with market_context_id, all 71 market_data_as_of values within 900 seconds, and snapshot ages 31–55 seconds. The 71 fresh records are **not** necessarily live trade-ready.
- **Protected S8 INACTIVE/DISABLED**: systemd `spot-s8-unified-bs-paper.service`, `User=spotv4bs` (UID979), `--app-root /var/lib/bottrade-spot-s8/bs`; its snapshots are `/var/lib/bottrade-spot-s8/bs/research/<owner>/latest.json` and are the **actual fixed G2.7 protected FD path**. Unit carries `ConditionPathExists=/etc/bottrade-spot-s8/APPROVED_FOR_PAPER_CUTOVER`, release pointer override to `1dfe2c311d9a24af351d9370028224529be1340f`. Market broker `spot-s8-public-market-bs.service` was previously inactive/disabled, `market.sock` absent.
- Consequently, a running legacy producer **cannot** refresh protected S8 snapshots. Staleness is expected given the S8 runtime currently inactive. It is **not evidence that the legacy canonical BS stopped or discovery is broken**.
- `bottrade-spot-maintenance-guard.service` reported failed, with last inactive timestamp 2026-09-23; this observation alone does not prove it blocked 2026-10-14 snapshots. Do not bypass it without a separate owner-reviewed maintenance audit.

**Never resolve this by copying 71 legacy root-owned records into UID979 S8 source, changing owner/mode/timestamps, symlinking directories, directly enabling S8 or creating the cutover marker to pass tests.** That destroys the independent owner / trusted code provenance boundary and may affect PAPER or REAL order safety.

## G2.12 scoped source fix (not root deployed)

- Previous untested G2.12 root-readonly inventory helper `scripts/ops/spot_v4_s8_p1_g212_owner_root_inventory_readonly_20261014.py` returned `ROOT_OWNER_INVENTORY_CANDIDATES_ONLY` when all source models were fresh but **no four-way candidate matched**. Added explicit `NO_FRESH_CROSS_OWNER_CANDIDATE` HOLD when no matching, context-compatible, market-fresh candidate remains. This is *necessary but not sufficient* for root trust.
- Existing reader remains root-only and fixed to UID979 path, using existing G2.7 read-only FD checks; no change to runtime unit, ledger, approval, BE, READY, execution, signing or orders.
- New test `tests/test_spot_v4_stage_v2_g212_owner_inventory_fail_closed_20261014.py` checks one valid diagnostic-only candidate, 120474-second stale inputs, mismatched opportunity identity, context mismatch, no rows, duplicate identity, and nonroot refusal.
- Exact **source QA SHA**: `5ef831d1c75ae3d9be40c1fb387dfcb1fce3150d`. **7/7 focused PASS**. **1,323/1,323 selected regression PASS** across 67 changed test files. 11 pre-existing NumPy deprecation warnings; four historical exact-SHA immutable manifest suites excluded. Not full repository/hosted CI. **No root execution of the G2.12 helper**; G1 external review missing.
- No claim that any protected root Stage V2 prior or real root HMAC receipt exists. This helper is diagnostic even if its `ROOT_OWNER_INVENTORY_CANDIDATES_ONLY` status appears.

## Gate sequence before root/cutover

1. Keep legacy working without disruption. Do not turn on S8/PAPER merely to freshen G2.7. Continue read-only comparison of runtime owners, authorized release and candidate sources as separate facts.
2. Independently review the exact merged immutable release SHA, S8 source and public market broker identity, user/group/cgroup/peer verification, systemd approvals and separation of mutable data from immutable code. G1 independent security sign-off is required.
3. Only after actual owner-approved S8 cutover, authenticate fresh G2.7 UID979 original packets, Binance issuer data, G2.8 native HTF, G2.9 Stage Fact, G2.10 protected previous root-native Stage, then a UID0 exclusive fsynced commit and private HMAC. Missing approved prior Stage must remain HOLD; do not seed from synthetic data.
4. G3 natural Stage/Pattern/FAST/MEDIUM/SWING WATCH-only acceptance and rollback verification before any production authority.

STATUS: `LEGACY_BS_71_FRESH_READONLY_VERIFIED / PROTECTED_S8_67_STALE / G212_FAIL_CLOSED_SOURCE_QA_PASS / ROOT_READ_NOT_DONE / G1_REVIEW_PENDING / P1_RUNTIME_HOLD / NO_CUTOVER`.
