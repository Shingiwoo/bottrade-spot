# P1.1 T3 — New immutable staging manifest (source-only, NOT executed)

**Date:** 2026-10-13 WIB. **Scope:** P1 Stage V2 natural BS-only source, **NO ROOT STAGING**, no activation. This is a distinct NEW staging operator, not a rewrite of Phase78 or the P1/T2 historical manifests.

## Git source identities and immutable candidates

- Baseline current Git `main`: `aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6`, 2898 Git files.
- PR #1153 P1 integration: `2748d767650b23ac066686e9d56daba4580c8bf1`; 45 paths / 2930 Git blobs.
- PR #1183 separate V2 source: `1e6323eb48b57711967f5dfa0cbf3c462de96f0e`.
- PR #1184 existing owner wiring: `b7232c6c508ae55e51405fde3916734958539af4`, 11 paths/2939 blobs relative P1.
- PR #1185 inert preview: `435662fac7c4d96b8dbd7164d162ea784eb1d6d8`; 57 cumulative changed paths, 2942 files.
- PR #1186 T2 natural operator: `65ab3c612e242d1d4cd5d90cdae817cd8ce80b4d`; 61 cumulative changed paths, 2946 files.
- T3 adds exactly three paths: `scripts/ops/spot_v4_s8_p1_v2_t3_immutable_stage_inert_20261013.py`, `tests/ops/test_spot_v4_s8_p1_v2_t3_immutable_manifest_20261013.py`, and this runbook. CHANGLEOG and Master Plan existing paths are updated. **Cumulative candidate = 64 changed paths and 2949 Git blobs** against main. Recheck exact values on HEAD, never extrapolate to a later merged commit.

## New source-level release policy

1. The **new** operator `scripts/ops/spot_v4_s8_p1_v2_t3_immutable_stage_inert_20261013.py` has an exact **64-path** allowlist and full **2949-blob** Git archive SHA-1/tree verification. Unexpected additions, edits, removals or symlinks fail closed. All **nine** reviewed T2 source/test blob IDs must match PR #1186's exact source, including `spot_v4_strategy_matrix_shadow_v1.py`, existing Opportunity V1+V2 writers, and once operator. All **ten** frozen sensitive S8/broker/credential/Phase78 blob IDs must match prior immutable release `0e90dfb0889684d185f97d5e8097c054d04e7258`. Five Social Radar SHA-1 pins must match baseline main. No broad prefix-matching.
2. Root staging requirements remain **exact final independently reviewed merged-main SHA**, not any of the five draft/branch SHA values; `HEAD == origin/main == GitHub remote main`, clean Git worktree, trusted root-owned operator SHA256 pinned externally in root-only invocation, verified previous release and trusted venv, exactly five candidate services disabled, three legacy timers enabled, fixed BS/PAPER/broker effective pointers, absent PAPER cutover marker. Any requirement failure => deny, no final path.
3. Operator publishes only immutable source and relocated venv plus BS/PAPER `--help` tests into its **own new release directory**, without starting scheduler, broker, Stage writer, or trades. It does NOT create a Stage V2 approval marker, activate the T2 one-shot, restart a unit, create READY, send Telegram, or change PAPER/BE/LIVE. If staging fails, only new staging/target path may be cleaned, never previous release.
4. Historical Phase78 one-shot/operator and old 45-path P1 operator stay byte-identical. Old 57-path/2942 preview remains unchanged and must **not** be reused to stage the 64-path candidate. Do not edit old operator limits to make T3 pass.
5. Source passing only makes this a review **candidate**. Independent human approval from #1153, #1183, #1184, #1185, #1186 and T3, final SHA/source tree recheck after any merge, separate explicit root staging authorization, fresh unique receipt, root-private marker issuance under approved scope, approved isolated market broker, UDS/55s real timing, and genuine one-time BS-only natural acceptance remain mandatory. An untouched root receipt or new Stage row cannot be inferred from source tests.

## QA procedure (read-only)

- Test `tests/ops/test_spot_v4_s8_p1_v2_t3_immutable_manifest_20261013.py` in a nonroot isolated research checkout. Verify exact 64-file and 2949-blob manifest, T2 nine hash pins, S8 ten protected pins, five Social Radar pins, denial for PR head/old SHA/nonroot/forged remote, and no natural execution or service mutation.
- Rerun selected Stage V2, native Stage/Pattern/Lane, owner lock/crash/duplicate, S8 UDS broker/credential-boundary and rollback suites. Run `scripts/check_documentation_sync_v1.py` and `ops/governance/check_canonical_governance_v1` against baseline main. No paid CI.
- Check root-owned `/opt/bottrade-spot/releases/0e90df.../{app,venv}`, service statuses, effective pointers, and absent V2 approval marker **read-only**. Never invoke this operator or a prior once-only operator in research QA.
- Source pass != GitHub review approval != inert root stage != natural T1/T2. If market conditions yield no confirmed closed-bar transition, mark **UNOBSERVED**, never fabricate Stage evidence. No READY/PAPER/Telegram/BE/LIVE/Futures/UI modifications.

**Status:** `P0_PASS / P1.1_T2_SOURCE_PASS / T3_NEW_MANIFEST_SOURCE_QA_PENDING / G1_REVIEW_PENDING / P1_RUNTIME_HOLD / NO_CUTOVER`.
