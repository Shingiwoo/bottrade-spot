# P4/P8 Web Git Merge Closure — 2026-10-11

**Scope:** Git-only closure. **Web production redeployment:** NO. **Trading authority mutation:** NO.

## Accepted chain and main provenance

The previously root-deployed and browser-accepted Historical Timeline + Current Manual Entry Review + Sonar modal polish Web executable source is `cee42cc16e7e41e54b0a9df23cf5c53f38c09354`. It remains live at `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/cee42cc16e7e41e54b0a9df23cf5c53f38c09354`.

All five stacked PRs were reconciled onto current main in order, reviewed with merge-base aware three-way merges and exact expected GitHub head SHA:

| Web scope | PR | Merge commit |
|---|---|---|
| P1 Navigation/three-panel operator UI | #1057 | `f5a5b176a4cfe3457f2050690d0b308ed0e5c963` |
| P2 Read-only canonical Lane | #1058 | `ca909c5fe8edf23ae4cab2da04f6e4adb3f4ecab` |
| P3 Fail-closed Decision Board | #1060 | `dcd9bd5a5f46e39ecad030db7fc419a41b8c6786` |
| P4 Historical Sonar/Workspace | #1063 | `49bb0b1956f434008d29a5f0b7d5de47a34fce7b` |
| P4/P8 M1B Current Manual Review and modal/STEP polish | #1065 | `ad9576080a1eaf2d2590208fcb490cc8a71b8405` |

**Main after Web integration:** `ad9576080a1eaf2d2590208fcb490cc8a71b8405` (before this documentation-only closure commit).

## Conflict resolution and protection of concurrent work

- The original #1057 conflict was confined to `CHANGELOG.md` and `spot_v4_web/static/index.html`, rather than blindly overwriting Macro Web changes. The resolution preserved the current-main S8/Macro changelog entries and P1 source changes; final stacked Web index/source became byte-identical to the deployed source.
- Later stacked PRs introduced changelog/manifest conflicts; records from BOTH sides were preserved. The S7 causal replay test conflicting in #1060 was explicitly resolved to the version already in `main`, **not rebased, skipped, xfailed or silently waived**.
- Main advanced concurrently during review from `67fbbd878141e90156cc3a7a8e80124f6facea80` to `39b300227ae4717c457c1789a149f106f4b4ce16` for S8 G3 protected Micro/FAST work. Before any branch push, merged-tree source parity and the four changed S8 script byte hashes were checked against updated main; **S8 main changes remained intact**.
- Actual GitHub merges retained ancestry and exact expected heads; no force-push, main reset, destructive checkout of Chat C changes, new backend engine or deployment performed.

## Final code and documentation gates

- Independent full Web tree compare `main:spot_v4_web` vs the **active root-owned production Web source**: **53/53 matching paths and SHA256 bytes**, **zero executable differences**.
- In particular, Web `app.py` and candidate reconciliation read-model are byte-identical to the exact deployed revision. No postmerge Web regression/redeployment was required because there was NO code delta.
- Four concurrently updated S8 script paths were byte-identical to pre-Web-merge main:
  `scripts/spot_v4_canonical_signal_dev_paper_v1.py`,
  `scripts/spot_v4_micro_sonar_observer_v1.py`,
  `scripts/spot_v4_s8_hotpath_opt_in_v1.py`,
  `scripts/spot_v4_strategy_matrix_shadow_v1.py`.
- `tests/test_spot_v4_ready_starvation_s7_causal_replay_v1.py` is byte-identical to premerge main, not waived.
- Existing `CHANGELOG.md`, `RELEASE_MANIFEST.md` and `docs/operations/P4_P8_M1B_PRODUCTION_POSTCUTOVER_FINAL_VERIFIED_20261011.md` all exist in merged main and have no conflict markers.
- Git-local exact workflow invocation was run for each PR pair: **5/5 canonical-governance PASS and 5/5 documentation-sync PASS** with complete PR change manifests. GitHub Actions displayed **FAIL** for those checks; independent API examination showed empty `runner_name` and empty `steps=[]` (failure before any workflow step began). This is recorded as CI infrastructure execution failure **not** CI green, not failing source assertions, and not a waiver of a failed test. Local scripts and provenance were used as fallback acceptance for this Git-only merge; new code was not deployed.
- Last observed production Web service: `fresh-rotation-web.service active/running` PID `1495469`, `NRestarts=0`, `/health FRESH`, `decision_authority=NONE`. Root rollback S6 `d664c3428b4a3a5be096d33f5d6ea4ae2ae645be` remains present. NO restart or Web cutover from Git merge closure.

## Boundaries and final disposition

`FINAL_STATUS=PASS_P4_P8_WEB_GIT_MERGE_CLOSURE`: all five targeted stacked Web PRs merged, full executable parity PASS, git docs closed, Web-only runtime unchanged.

This does **not** certify trading profits, canonical current READY decisions, Sonar producer changes, S7 trading release, or S8/Chat C protected Micro deployment. Continue those under their separate authority; **Chat A Web Git merge closure is closed**. No UI follow-up or Web deployment implied.
