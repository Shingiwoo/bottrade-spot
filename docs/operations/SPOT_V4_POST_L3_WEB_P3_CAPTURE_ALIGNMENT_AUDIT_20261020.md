# Post-L3.4 Web read-model verification and P3 capture alignment audit — 2026-10-20

**Scope:** Read-only operational verification after L3.4 and isolated, same-input replay of the existing P3 Expected Move / Realistic Capture research. No trading-policy change, no additional market-data request, no independent scheduler/owner, no canonical READY/PAPER/BE/LIVE mutation.

## Exact provenance and operational evidence

- Previous L3.4 deployment source/receipt: `docs/operations/SPOT_V4_L3_4_NATIVE_LEDGER_CONTROLLED_CUTOVER_20261020.md` (merged via PR #1338, Git `14aeb7c08d2338c84eeff3178e6f7fb54878b468`).
- Verification host: `vmi3305168`; read-only audit approximately **2026-10-20 09:45 UTC (16:45 WIB)**.
- Canonical presentation: existing loopback `http://127.0.0.1:8877` (`spot-v4-canonical-presentation`; no new public listener).
- Protected VPS audit receipt: `/mnt/spot/research/ops_audit_receipts/root/post_l3_web_p3_audit_20261020.json` (mode 0600).
- Existing isolated replay: `/mnt/spot/research/ops_audit_receipts/root/p3_capture_alignment_replay_20261020/`. Pre-existing P3 research output was **not overwritten**.

## Web evidence, not just process liveness

All probes below returned HTTP 200, but their data freshness **must not be conflated**:

| Route | Result | Meaning |
|---|---|---|
| `/health` | `ok=true, status=FRESH, decision_authority=NONE` | Presentation service healthy |
| `/api/latest` | `ui.status=FRESH` | Canonical source current; source timestamp within approximately one minute during audit; `lifecycle_error_count=0`, `legacy_fallback=false`, `decision_authority=NONE` |
| `/api/v3/live-root` | `ui.status=FRESH` | Current compact canonical read model healthy |
| `/api/v2/research/evidence` | HTTP 200; registry `total=14, fresh=6, stale=8, broken=0` | Research evidence not universally fresh |
| `/api/research/latest` | HTTP 200, **`ui.status=STALE`** | Analytical A2 research snapshot stale: age around 383,000 seconds at audit; not proof of canonical failure |

**Verdict:** `CANONICAL_WEB_READ_MODEL_PASS`, `ANALYTICAL_RESEARCH_FRESHNESS_OPEN`. The previous L3.4 `WEB_CHECK_OPEN` is closed for the canonical Web/READY presentation health, but **not** for the research-only A2 refresh path. Do not publish a blanket `ALL_WEB_FRESH` claim.

## P3 existing research replay, isolated

Replay uses only **existing** source artifacts and the existing script:

- `scripts/spot_v4_p3_expected_move_capture_alignment_v1.py`.
- Exact source A4 overlay: `research/spot_v4_a4_exact_strategy_profile_integration_v2/overlay.jsonl`, **25 records** (source last updated 2026-10-02).
- Exact R4.1 dataset: `research/spot_v4_r4_1_target_depth_profile_evidence_v1/evaluation_dataset.jsonl`, **29 records**, plus 29 registration files (dataset last updated 2026-10-03).
- Output written exclusively to protected `p3_capture_alignment_replay_20261020/`, not to active P3 research files or a canonical contract.
- Replay exit code **0**, `integrity_failure_count=0`, `integrated_row_count=25`, `exact_case_contract_row_count=20`.
- Maturity rises from **23/25** in previous P3 snapshot (2026-10-02) to **25/25**; two rows' realized-maturity evidence changed. This is not a new prospective cohort.
- **Lane floor reached by 3/25 mature observations (12.0%)**. This is an observed target-horizon rate, **not** live trading win rate.
- FAST_PULLBACK has 19 total records, **18 exact mature**, **2 primary-case hits** (2/18), below the preregistered **30 exact mature per cell** review gate.
- FAST_BREAKOUT: 3 rows, 0 exact mature contracts; MEDIUM_BREAKOUT: 1 row, 0 exact; MEDIUM_PULLBACK: 2 exact mature. All four cells remain below review gate.
- `review_gate.production_promotion_allowed=false`; `same_cohort_threshold_tuning_allowed=false`.

**P3 decision: `KEEP_RESEARCH / WAIT_INDEPENDENT_SAMPLE`**, not PROMOTE. Never widen TP/SL, loosen minimum edge, or tune threshold on this 25-row cohort. The P3 replay only matures existing observations; it does not provide unseen holdout/forward validation or refreshed market inputs.

## Outstanding work and safety

1. Diagnose why the **analytical research A2** snapshot in `/api/research/latest` remains `STALE`, distinguishing intentionally frozen historical data from a broken refresh workflow; do not modify the canonical Web path merely to hide the stale indicator.
2. Acquire **new independent causal P3 sample** per lane/strategy/profile, preserve frozen inputs and matching point-in-time outcomes, and reach the existing per-cell minimum 30 exact mature before any calibration/promotion proposal.
3. Preserve L3.4 archive-aware rollback and signed research ledger; do not revert to the old active-only reader. Native/Stage timers and canonical READY remain untouched by this read-only audit.
4. Separate unrelated Unified Attention Sonar `FAIL_OPEN` timeout from both ledger integrity and P3 research.

SOP ANALISIS CRYPTO V2.1 (canonical) remains relevant for evidence hierarchy, multi-timeframe structure, and the distinction between directional thesis, entry quality and target magnitude. This audit does not claim a fresh, full-market SOP analysis or a live price forecast.

**Final session verdict: `CANONICAL_WEB_PASS; RESEARCH_WEB_STALE; P3_REPLAY_PASS; P3_NO_PROMOTION`.**
