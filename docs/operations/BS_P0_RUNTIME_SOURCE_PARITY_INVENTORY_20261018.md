# P0 — Original BS source/runtime parity inventory and per-sector promotion hold

**Read-only VPS audit:** 2026-10-17 22:03–22:08 UTC / 18 October WIB. Reviewed Git `main=09e08918a6faae68997198bee314a7a48d9fcf57` (merged P0 lineage runtime attestation PR #1240). **This audit did not change any VPS source, systemd service, timer, parameter, stage ledger, Ready/Signal Dev state, Telegram, PAPER, BE or LIVE.** The previous P0 FAST gate 1.4.0 cutover remains in production.

## Current actual source owner and provenance

- Existing original BS workdir `/home/coin_screener_v4_0_0_rc1_1/app`, systemd existing original `spot-v4-unified-bs-v1.timer` + `spot-v4-canonical-signal-dev-paper-v1.timer` both **active**. The original Unified BS invokes `scripts/spot_v4_strategy_matrix_shadow_v1.py`, which subsequently invokes the existing Opportunity Stage writer with `--stage-receipts-only`. Do not introduce a second Stage writer or a new scanner.
- Web current immutable `presentation/releases/659715e4a4b0c05b105dc624245ffaac47712e9c`; `/health` FRESH and `decision_authority=NONE`. WebAnalisa inactive. The five S8 candidate service units are inactive. The two active original systemd units do **not** declare `SPOT_V4_S8_TRUSTED_CODE_ROOT` in their Environment properties; inspected original BS and Signal Dev EnvironmentFile **variable names** likewise contain no `SPOT_V4_S8_*`. This is a supported configuration observation, not proof that uninspected future worker environments could never change.
- Root marker `/home/coin_screener_v4_0_0_rc1_1/SOURCE_GIT_SHA` remains `851e6ed825f59e2dd470e81956a220a84fe9269d` (baseline prior to controlled one-file FAST hotfix). It is **not the full current main** and must not be updated simply to silence a drift count. Last verified active FAST admission source is the **exact Git blob** `014cbf46478d4ab997b99eaaee30a38e7d350c16` (schema 1.4.0), while the remaining original services retain their own deployed source paths.
- Official public Binance Spot REST API reference last modified June 26, 2026: `https://developers.binance.com/en/docs/products/spot/rest-api`; original public data GET behavior not changed, no credential or order paths touched.

## Deterministic on-host source truth

New repo tool `scripts/ops/spot_v4_p0_runtime_source_inventory_v1.py` is a **read-only** explicit 8-file allowlist using immutable Git object IDs and `git hash-object` against existing runtime files. Reports baseline, exact compare and scoped sector label; no module imports, runtime writes, state mutations, external API calls, private data, permission changes, or automatic source promotion. It refuses symlinked/missing inputs; `--require-parity` returns nonzero if any file differs. It does not call an old SHA a newer full release.

Verified against the live VPS and pinned Git source at audit time:

| Module | Active Git blob prefix | Main Git blob prefix | Result and classification |
| --- | --- | --- | --- |
| `scripts/spot_v4_unified_opportunity_v1.py` | `6225096cec5e` | `ab28f8c1dda2` | **HOLD**: main adds Native WATCH/FAST 15M path and changes original Stage handoff + rollover; not purely inert. Needs explicit causal Stage owner/state cutover, test and rollback. |
| `scripts/spot_v4_canonical_signal_dev_paper_v1.py` | `0a6032995084` | `734d18075e31` | **HOLD**: candidate opt-in S8 environment, child process principal and Telegram broker routing, plus legacy branch refactor. Current Signal Dev wrapper and service keep older code with `--telegram-mode disabled`; evaluate separately, do not switch active consumer. |
| `scripts/spot_v4_unified_market_context_v1.py` | `628987b0c06a` | `c4058a482380` | **HOLD**: new `SPOT_V4_S8_TRUSTED_CODE_ROOT`-gated Market Mover fallback paths for isolated S8 state; original current context refresh uses legacy paths without S8 opt-in. No need to promote S8 paths into original runtime. |
| `screener_v33/spot_v4/native_htf_structure_v1.py` | `025e165b6087` | `86dddaa293f2` | **HOLD**: additive optional 15m FAST Pattern evidence builder for Stage Native WATCH. Existing HTF function not itself modified; deployed only when the original owner/source trust and context receipt contract are separately accepted. |
| `screener_v33/spot_v4/fast_strength_first_admission_v1.py` | `014cbf46478d` | `014cbf46478d` | **EXACT PARITY**: reviewed Sonar Opportunity/Generation/episode v1.4 guard deployed at prior P0 session. |
| `screener_v33/spot_v4/fast_admission_lifecycle_v1.py` | `93050e52ce3f` | `93050e52ce3f` | **EXACT PARITY**. |
| `screener_v33/spot_v4/native_watch_active_bs_bridge_v1.py` | `8f190ae87ddd` | `8f190ae87ddd` | **EXACT PARITY**. |
| `scripts/spot_v4_canonical_bs_plan_ready_v1.py` | `6efb75629694` | `6efb75629694` | **EXACT PARITY**: original READY writer unchanged. |

**Result: 4/8 EXACT PARITY, 4/8 SOURCE_DRIFT_REVIEW_REQUIRED, 0 missing and 0 symlink.** This is **not** a failure that should be solved by bulk Git deploy. The differences represent code paths with independent S8/provenance and Stage owner risk; do not treat them as silently authorized in the original runtime.

Tested in exact main worktree using immutable BS validation Python with sandboxed unit tests: **64/64 PASS** for existing Stage source writer, Native HTF, Native Pattern/Lane, Market Mover fallback and S8 hotpath opt-in. New read-only inventory tool negative contract: **5/5 PASS** (all-equal, drift fail-closed, symlink/missing, old marker honesty, invalid/symlink marker). These source tests do NOT attest that unpromoted newer files are safe in a running original BS process.

## Operator command — no runtime changes

Use an exact existing verified Git commit, not a mutable branch alias, and run:

```bash
python3 -B scripts/ops/spot_v4_p0_runtime_source_inventory_v1.py \
  --source-repo /home/sentinelx-bot-worktrees/bottrade-spot-p0-source-runtime-audit-20261018 \
  --git-ref 09e08918a6faae68997198bee314a7a48d9fcf57 \
  --runtime-app /home/coin_screener_v4_0_0_rc1_1/app \
  --baseline-marker /home/coin_screener_v4_0_0_rc1_1/SOURCE_GIT_SHA
```

To enforce *full eight-file parity* in a separately reviewed future release, add `--require-parity`: it exits **2** for any drift, without modifying anything. Only claim a new full runtime release if each production source, dependencies, provenance, service flag, state/backup and post-cycle behavior is verified under a dedicated cutover. Preserve the baseline marker until that work is complete.

## Source promotion decisions and next priority

1. **Complete for this audit**: exact old/new inventory, intentional source divergence identified and categorized with code evidence, original operational status and tests recorded. No blind source promotion.
2. **Outstanding P0:** separate deep acceptance of the **original Stage owner rollover** before any source cutover; separate S8 code/state/principal/Telegram opt-in cutover only if specifically authorized. Neither blocks correct current original BS Signal Dev fail-closed admission. Old SOURCE_GIT_SHA remains a baseline marker, **not** a full-source parity claim.
3. Current READY → Signal Dev issue was already traced in the preceding P0 session to the valid `SONAR_DECISION_MISSING` gate; 1.4 exact-lineage hotfix already live, `telegram=disabled`, no admission promotion.
4. **P2 Comparative Coin Selection may start in read-only analysis mode** using existing original BS evidence while these source holdouts remain isolated. No promotion of the 4 unreviewed modules, new scan, new READY or trade execution.

**Audit checkpoint:** `P0_EIGHT_SOURCE_INVENTORY_PASS / FOUR_EXACT_PARITY / FOUR_REVIEWED_HOLD / STAGE_SOURCE_DEPLOY_NOT_AUTHORIZED / MAIN_MARKER_UNCHANGED / BS_AND_WEB_STAY_LIVE / P2_OBSERVATIONAL_ELIGIBLE`.
