# Spot V4 TP1 Causal Observability V1 — Deploy Receipt

Date: 2026-09-08
Status: DEPLOYED / FORWARD OBSERVABILITY / WAIT_SAMPLE
Execution effect: NONE

## Git provenance

- Branch: `research/spot-v4-tp1-causal-observability-v1-20260908`
- SOURCE_SHA: `0a891a830d89e6f37c6876322c8d98bf1791ae8e`
- SOURCE_TREE_SHA: `1ca928832ab87e295a076d868ffe3e6aae8e2940`
- Source commit message: `research(spot-v4): freeze exact TP1 causal observability source tree`

## Controlled runtime deployment

- Runtime: `/home/coin_screener_v4_0_0_rc1_1/app`
- Deployed at: `2026-09-08T15:46:46Z`
- Backup root: `/home/spot-v4-hotfix-backups/tp1-causal-observability-20260908T154646Z`
- Files deployed: 9
- Post-deploy Git-blob parity: PASS 9/9
- No service restart was required; the affected collectors are oneshot/timer/cron paths and load source on the next invocation.

Runtime SHA256 manifest captured at `2026-09-08T15:56:07.342235Z`:

- `screener_v33/spot_v4/structure_provenance_observability_v1.py` — `fdbfb6e449c83b2ef9d6b27e98a6fc2d6678fb5cdc3f153c8a4c5117fbbb5644`
- `screener_v33/spot_v4/multi_strategy_paper.py` — `8837a8d232dd6aea6472834974ef85d5e15a676aabfd8b90d50c63d2038ae1c7`
- `screener_v33/spot_v4/tp1_causal_feature_snapshot_v1.py` — `5def7069a913675e0fdf3ee94fdf47320cd03511475c09b11371deb890f4d03d`
- `scripts/spot_continuation_rearm_research_v6.py` — `1a047f9d0ed681d795e0be85572b274d7a93f66a7686e806d9cfa250c3abf5d3`
- `scripts/spot_continuation_rearm_research_v6_r4.py` — `7e2b9b7ecc3a3f77e8bc0520a767545c3089d7acd8b86297c154a29433c481c4`
- `scripts/spot_v4_live_rearm_shadow_v1.py` — `c0ea2c473e47f6ca74a3216c8d8e7cd57a9e65cd4904db47ab8c77f98bf7266c`
- `scripts/spot_v4_tp1_causal_feature_snapshot_v1.py` — `9ff8231fc09cffdf1e8f545ea49e5f3d6fb234b74ed2a6860e95ddc1cef1cec8`
- `tests/test_spot_v4_tp1_causal_observability_v1.py` — `44d29df96919dc38519a007baa7dda2537484088a1eb33a0ef7437b925d1c087`
- `docs/SPOT_V4_TP1_CAUSAL_OBSERVABILITY_V1.md` — `61c0b5e1008cff18c701671f28ca600def225212648600f9e2b57285f10c6b86`

## Post-deploy regression

The active runtime venv does not contain `pytest`; no package was installed. Targeted tests were loaded and each `test_*` function was invoked directly with the runtime Python.

- TP1 causal observability: 9/9 PASS
- Entry structure confirmation/rearm: 10/10 PASS
- Continuation V6 R4: 4/4 PASS
- Live rearm shadow: 6/6 PASS
- Total: 29/29 PASS

## Forward collector verification

Forward activation watermark:

`2026-09-08T07:59:03Z`

The scheduled collector executed after deployment. A confirmed post-deploy scheduler summary was generated at `2026-09-08T15:55:42.147731Z`:

- model: `SPOT_V4_TP1_CAUSAL_FEATURE_SIDECAR_V1`
- snapshot_mode: `NATIVE_FORWARD`
- created: 0
- reused: 1
- skipped_no_tp1: 49
- skipped_pre_forward_start: 21
- errors: 0
- execution_effect: NONE
- READY mutation: NO
- paper execution mutation: NO
- Telegram mutation: NO
- live order change: NO

A separate manual observability-only scan using the same watermark also returned `CREATED=0`, `REUSED=1`, `ERROR_COUNT=0` with all mutation guards NO.

## Native-forward causal audit

Current accepted native-forward TP1 cohort:

- native-forward TP1 snapshots: 1
- future leakage detected: 0/1
- core causal complete: 1/1
- structure provenance complete: 1/1
- TP1-time USDT.D complete: 0/1
- rich feature complete: 0/1

The single accepted snapshot is `MSP-5601678ea8c56262458ee3ba` / `VTHOUSDT` / `MACRO_SCALP_V1`, TP1 at `2026-09-08T11:29:00Z`.

It was created before this deployment and is intentionally immutable. It therefore remains missing `ENTRY_TYPE` and `LANE`; those fields must not be retrospectively backfilled. Its `future_leakage_detected` flag is false and its core causal + structure provenance checks are complete.

There were zero signal fills at or after the deployment timestamp when this receipt was captured. Therefore the new forward identity contract for newly produced CONTINUATION_V4 / MACRO_SCALP_V1 signals is not yet empirically measurable from a genuinely post-deploy signal. This is a sample-availability condition, not a deployment failure.

## P2 readiness decision

The documented P2 readiness gates remain unmet:

1. Native-forward TP1 snapshots >= 60 — FAIL: 1
2. At least 3 chronological windows with >= 15 TP1 each — FAIL
3. Future leakage false for 100% accepted snapshots — PASS: 1/1
4. Core causal completeness >= 98% — PASS on current n=1, sample insufficient
5. Structure provenance completeness >= 95% — PASS on current n=1, sample insufficient
6. Lane + entry type present for 100% newly produced eligible signals — NOT YET MEASURABLE; no post-deploy fills yet
7. TP1-time USDT.D availability >= 95% — FAIL: 0/1
8. Walk-forward comparison versus A=100/0/0 and B=60/20/20 — BLOCKED until sufficient forward cohort exists

Decision: `HOLD_TP1_EXIT_POLICY_SELECTOR_V2` / `WAIT_SAMPLE`.

No A/B/C/D/E/G exit policy is promoted from this deployment.

## Runtime receipt

- Runtime receipt: `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_tp1_causal_feature_snapshot_v1/deploy_receipt_20260908T1556Z.json`
- Runtime receipt SHA256: `5d7995ad54dbdbfda5a90f8daac0ec5aae5690cdb432d67da61819975ed9f4ba`
- Latest alias: `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_tp1_causal_feature_snapshot_v1/latest_deploy_receipt.json`

## Safety invariants

- Strategy mutation: NO
- READY mutation: NO
- Paper execution mutation: NO
- Telegram mutation: NO
- Live order change: NO
- Exit policy mutation: NO
- Market Intelligence restart: NO
- Futures mutation: NO

This receipt closes deployment provenance only. The research remains in passive forward evidence accumulation until the documented readiness gates are met.
