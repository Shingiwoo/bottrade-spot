# Spot V4 Weekly Macro — MACRO-M8 Accuracy Audit V1

Status: SOURCE IMPLEMENTED / PREDEPLOY VALIDATION PASS
Date: 2026-10-04
Planning base: PR #740
Git base at implementation start: 281e1cf45fc434a32604d0e34a8213f41763f00a

## Scope

M8 implements the mandatory separated post-week audit. It does not score Weekly Macro only by BTC up/down and does not collapse metrics into one score.

Metric families:
- DATA: forecast point, direction, range, surprise class;
- TRANSMISSION: rates, DXY, oil override;
- BTC_REACTION: direction, immediate, 1H, 4H, timing, turning window, magnitude;
- TECHNICAL_PATH: technical level, S/R reaction, absorption classification, BTC path, reforecast decision.

Each metric is coverage-aware: HIT / PARTIAL / MISS / INVALIDATED / UNAVAILABLE. UNAVAILABLE evidence is not counted as a miss.

## No-hindsight contract

Audit inputs bind the frozen baseline content hash, optional immutable revision hashes, verified M2 event state, and a post-week realized evidence packet whose observed_at must be after baseline valid_until.

The audit refuses:
- pre-week-end execution;
- future realized evidence relative to the packet cutoff;
- realized actual conflicting with verified official actual;
- combined overall accuracy score;
- baseline/revision mutation flags;
- non-NONE trading authority.

Per-event root_cause is evidence supplied by the post-week review. The audit does not invent causal explanations for misses.

## Persistence

Published audits are immutable and idempotent under:
research/spot_v4_weekly_macro_context_v1/accuracy_audits/

Latest pointer:
research/spot_v4_weekly_macro_context_v1/latest_accuracy_audit.json

No existing weekly evidence is modified.

## Source verification

SOP-ANALISIS-CRYPTO-v2.1 was rechecked for no-hindsight and missing-data rules. Missing evidence stays explicit rather than being backfilled from future outcome.

Current Binance developer documentation was rechecked. M8 adds no endpoint/collector. Any BTC market outcome evidence is expected to come from existing causal data collection or an explicitly sourced post-week realized packet.

## Predeploy validation

M8 targeted: 14/14 PASS.
M1–M8 + Unified Market Context relevant regression: 108/108 PASS.
Python compile: PASS.
git diff --check: PASS.

No real production accuracy audit can be published yet because there is no active real Weekly Macro baseline/week to settle.

decision_authority=NONE
ready_effect=NONE
execution_effect=NONE
READY_MUTATION=NO
PAPER_MUTATION=NO
CANONICAL_TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO

## Final controlled-deploy closeout

M8 capability deployed from exact SHA 61164a8d89b56ef2d03f57a1222ab00fd5e32f23.

STAGE_PARITY=2/2 PASS
RUNTIME_PARITY=2/2 PASS
PY_COMPILE=PASS
ISOLATED_ACCURACY_AUDIT=PASS
PRODUCTION_BASELINE_ACTIVE=NO
PRODUCTION_ACCURACY_AUDIT_PUBLISHED=NO
SEPARATED_METRICS=YES
COMBINED_OVERALL_ACCURACY_SCORE=FORBIDDEN
HINDSIGHT_REWRITING=0
NEW_SERVICE=NO
NEW_TIMER=NO
SERVICE_RESTART=NO
NEW_ALERT_ENGINE=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
CANONICAL_TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
LEGACY_MACRO_SHADOW_ACTIVE=NO
FINAL_STATUS=PASS_MACRO_M8_CONTROLLED_DEPLOY

No production audit was fabricated. A real accuracy audit requires a real frozen
Weekly Macro baseline, mature week-end evidence, and an explicitly sourced
post-week realized packet.

Runtime receipt:
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_WEEKLY_MACRO_M8-61164a8d-20261004T012925Z/deploy.receipt.txt

MACRO_M8=COMPLETE
