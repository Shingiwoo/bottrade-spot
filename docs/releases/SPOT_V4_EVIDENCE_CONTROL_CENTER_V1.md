# Spot V4 Evidence Control Center V1

Status: **E1/E2/E3/E4/E5/E6 PRODUCTION ACTIVE · EXACT-SHA CUTOVER PASS**

Date: 2026-09-30

## Purpose

Create one read-only, server-side registry for active Spot V4 research/shadow
evidence so operators can answer:

1. what evidence exists;
2. whether its source is healthy and statistically mature enough to review;
3. what action is next.

This phase does **not** build the final Web UI yet. E1 freezes the registry
contract first so later \`/research\`, \`/sonar\`, \`/observation\`, and
\`/performance\` changes consume one interpretation instead of reimplementing
readiness in JavaScript.

## Verified runtime inventory before implementation

Production presentation runtime:

\`\`\`text
systemd unit/drop-in = fresh-rotation-web.service + 90-canonical-presentation.conf
WorkingDirectory     = /home/coin_screener_v4_0_0_rc1_1/presentation/current
current release      = 76e3a18cee697d8a8a5762a55dcd175d1cbf3692
ASGI                  = spot_v4_web.app:app
listen                = 127.0.0.1:8877
\`\`\`

Active research chain observed on VPS:

\`\`\`text
SGT3 = every 5m
R1   = every 5m
R2   = every 5m
R3   = every 5m
R4   = every 5m
R4.1 = every 15m
R5   = every 15m offset
A2   = systemd incremental refresh timer
FAST admission quality / false-negative = persisted from PAPER cycles
A3.2 = frozen support-aware calibration artifact
\`\`\`

No new scheduler is introduced by Evidence Registry V1.

## Contract

Implementation:

\`\`\`text
spot_v4_web/evidence_registry.py
docs/contracts/SPOT_V4_EVIDENCE_REGISTRY_V1.schema.json
\`\`\`

Registry separates three concepts:

\`\`\`text
technical_health:
  FRESH | STALE | BROKEN

maturity:
  NO_SAMPLE | COLLECTING | NEAR_REVIEW |
  READY_FOR_EVALUATION | REVIEWED_WAIT_MORE

governance_state:
  ACTIVE_REQUIRED | ACTIVE_COLLECTING | READY_FOR_REVIEW |
  WAIT_DEPENDENCY | SUPERSEDED | RETIRED
\`\`\`

\`READY_FOR_EVALUATION\` is explicitly **not** \`READY_FOR_PROMOTION\`.

Readiness is producer-specific. There is no universal \`sample >= N\` rule.

Examples:

\`\`\`text
FAST Admission Forward Quality
  initial evidence threshold = 10 decisive
  effect = review eligibility only

R5 Strategy Promotion Cohort
  minimum = 30 decisive exact-plan outcomes per exact cell
  automatic promotion = false

FAST False Negative
  maturity is horizon-specific: 2h / 6h / 12h

A3.2 Expected Move
  support-aware calibration remains PRECALIBRATION/WAIT_MORE
  when support is insufficient
\`\`\`

## Fail-closed behavior

The registry never upgrades authority. A source is surfaced as \`BROKEN\` when
it reports a decision authority other than \`NONE\`, automatic promotion,
forbidden mutation flags, or producer cycle errors.

Missing/invalid sources are surfaced as broken evidence rows instead of
silently disappearing from the queue.

## Authority

\`\`\`text
DECISION_AUTHORITY       = NONE
AUTOMATIC_PROMOTION      = false
MARKET_FETCH_BY_REGISTRY = false
TRADING_MUTATION         = false
READY_CHANGE             = NO
PAPER_CHANGE             = NO
TELEGRAM_CHANGE          = NO
BE_CHANGE                = NO
LIVE_ORDER_CHANGE        = NO
NEW_SCHEDULER            = NO
\`\`\`

## Binance compatibility check

The official Binance Spot REST market documentation was rechecked on
2026-09-30 before implementation. \`GET /api/v3/klines\` remains open-time
identified, exposes close time, supports the intervals used by the existing
research chain, has \`limit <= 1000\`, and request weight 2.

Evidence Registry V1 performs zero Binance requests, so it adds no API request
weight.

## Next phase

E2 should expose this registry through a read-only API. E3 may then make
\`/research\` the Evidence Control Center landing page. Browser JavaScript must
render server-provided state and must not independently decide review or
promotion status.

## E2 read-only Evidence API

E2 exposes the Registry V1 projection through:

```text
GET /api/v2/research/evidence
```

The endpoint uses a server-side fingerprint cache covering every registered
producer artifact. The cache is invalidated when any source mtime/size changes.
HTTP API responses remain `Cache-Control: no-store`.

The endpoint returns the registry state verbatim. It does not recalculate
maturity, review readiness, promotion readiness, or next action in the browser
or API layer.

Systemic API/registry errors fail closed with HTTP 503 while preserving:

```text
DECISION_AUTHORITY  = NONE
AUTOMATIC_PROMOTION = false
MARKET_FETCH        = false
TRADING_MUTATION    = false
```

Individual missing/invalid producer sources remain represented by Registry V1
as `BROKEN / WAIT_DEPENDENCY` evidence rather than disappearing silently.

E2 adds no scheduler and performs no Binance request. The production Web release
is intentionally unchanged in this phase; deployment and the `/research` UI
integration remain separate controlled phases.

## E3 `/research` Evidence Control Center UI

E3 preserves the existing A1/A2/A3 analytical research sections and adds a
read-only Evidence Control Center above them.

The new presentation includes:

- evidence overview counters;
- Needs Attention cards for BROKEN/STALE/WAIT_DEPENDENCY/READY_FOR_REVIEW;
- a filterable evidence queue;
- WHAT IS IT / IS IT READY / WHAT NEXT semantics;
- explicit `promotion_ready=false` visibility;
- server-derived health, maturity, governance and next-action states.

The browser does not compare sample counts to promotion thresholds and does not
derive promotion status. All readiness semantics come from
`GET /api/v2/research/evidence`.

Research refresh now uses a bounded `setTimeout` loop and pauses when the page
is hidden, matching the existing Observation/Performance resource policy.

Existing A1/A2/A3 and Predicted-vs-Actual views remain intact below the new
control-center sections.

Production deployment remains a separate controlled phase.

## Production activation closeout — 2026-09-30

Controlled presentation deployment completed successfully from exact merged Git SHA:

```text
DEPLOY_SHA=68daba91cd356f5cc57cad5cd62172f183ce17da
OLD_PRESENTATION=76e3a18cee697d8a8a5762a55dcd175d1cbf3692
NEW_PRESENTATION=68daba91cd356f5cc57cad5cd62172f183ce17da
STAGE_PARITY=16/16
RELEASE_PARITY=16/16
POST_CUTOVER_RELEASE_PARITY=16/16
FINAL_STATUS=PASS_EVIDENCE_CONTROL_CENTER_EXACT_SHA_CUTOVER
```

Only `fresh-rotation-web.service` was restarted. Unified BS and canonical
Signal Dev PAPER timers remained active and were not restarted.

Post-cutover HTTP acceptance:

```text
/health                     = 200
/api/latest                 = 200
/api/research/latest        = 200
/api/v2/research/evidence   = 200
/research                   = 200
fresh-rotation-web.service  = active
spot-v4-unified-bs-v1.timer = active
signal-dev-paper timer      = active
```

The production Evidence Registry remained presentation/research-only:

```text
model               = SPOT_V4_EVIDENCE_REGISTRY_V1
decision_authority  = NONE
automatic_promotion = false
market_fetch         = false
trading_mutation     = false
```

Evidence state at activation closeout was intentionally recorded as live
producer health, not as a deployment gate:

```text
total             = 13
fresh             = 10
stale             = 2
broken            = 1
ready_for_review  = 4
wait_dependency   = 2

STALE:
  SGT3_FORWARD_ORIGIN_STRATEGY      -> CONTINUE_FORWARD_COLLECTION
  R1_ORIGIN_STRATEGY_PRESERVATION  -> CONTINUE_FORWARD_COLLECTION

BROKEN:
  R4_FORWARD_OUTCOME
  reason      = PRODUCER_REPORTED_CYCLE_ERRORS
  next_action = REVIEW_PRODUCER_ERRORS
```

`BROKEN`/`STALE` evidence remains visible in the control center by design and
does not grant or remove trading authority.

Ready-for-review evidence at closeout:

```text
FAST_ADMISSION_FORWARD_QUALITY  sample=16 decisive=13
FAST_FALSE_NEGATIVE_2H          sample=702 mature=616
FAST_FALSE_NEGATIVE_6H          sample=702 mature=423
FAST_FALSE_NEGATIVE_12H         sample=702 mature=131
promotion_ready=false for every registry item
```

Rollback remains available at:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_EVIDENCE_CONTROL_CENTER-68daba91-20260930T002555Z/rollback.sh
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_EVIDENCE_CONTROL_CENTER-68daba91-20260930T002555Z/ui-cutover.receipt.txt
```

Next implementation phase is E4 `/sonar` evidence integration. E4 remains a
separate presentation-only change and is not part of this production closeout.

## E4 `/sonar` evidence integration

E4 extends the dedicated Sonar page with decision-forward evidence without
changing the Sonar producer, qualification scheduler, or trading authority.

The page now surfaces:

- FAST Decision Coverage from the existing `decision_forward` summary;
- registered episodes, actionable registrations, actionable 180m resolutions,
  and descriptive pending-180m count;
- the existing producer sample gate as `SAMPLE READY · MANUAL REVIEW` versus
  `COLLECTING`; this is not automatic promotion;
- action-distribution rows for DIRECT_ENTRY, BREAKOUT_CONFIRMATION,
  WAIT_RETEST, WAIT_RECLAIM, WAIT_PULLBACK, CHASE, and INVALID;
- FAST-scoped Evidence Registry cards with producer-supplied health, maturity,
  `review_ready`, `promotion_ready`, and `next_action`.

The UI intentionally does not invent `eligible/covered/missing` metrics because
the current persisted decision-forward contract does not expose those fields.
Where the source only supports registered/actionable/resolved counts, E4 labels
those exact concepts instead of deriving stronger semantics.

`Pending 180m` is descriptive cohort arithmetic only:

```text
max(0, actionable_registered - actionable_resolved_180m)
```

It is not a policy gate and does not affect promotion, READY, or execution.

FAST evidence readiness is rendered from `/api/v2/research/evidence`; browser
JavaScript does not compare sample/decisive/mature counts against thresholds.

Safety boundary:

```text
DECISION_AUTHORITY = NONE
AUTOMATIC_PROMOTION = false
NEW_MARKET_REQUEST = NO
SONAR_SCHEDULER_CHANGE = NO
BS_CHANGE = NO
READY_CHANGE = NO
PAPER_CHANGE = NO
TELEGRAM_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
```

E4 production deployment completed successfully through the exact-SHA controlled cutover documented below.

## E4 production activation closeout — 2026-09-30

Controlled presentation deployment completed successfully from exact merged Git SHA:

```text
DEPLOY_SHA=f22226b5260da6b1a9474f0af00a30be39c8110d
OLD_PRESENTATION=68daba91cd356f5cc57cad5cd62172f183ce17da
NEW_PRESENTATION=f22226b5260da6b1a9474f0af00a30be39c8110d
STAGE_PARITY=16/16
RELEASE_PARITY=16/16
POST_CUTOVER_RELEASE_PARITY=16/16
FINAL_STATUS=PASS_E4_SONAR_EVIDENCE_EXACT_SHA_CUTOVER
```

Post-cutover runtime acceptance:

```text
/health                       = 200
/api/v2/sonar                 = 200
/api/v2/research/evidence     = 200
/sonar                        = 200
fresh-rotation-web.service    = active
spot-v4-unified-bs-v1.timer   = active
signal-dev-paper timer        = active
```

Runtime safety remained unchanged:

```text
decision_authority  = NONE
presentation_only   = true
market_fetch         = false
automatic_promotion = false
trading_mutation     = false
```

Decision-forward state observed at closeout:

```text
registered_episodes       = 10671
actionable_registered     = 226
actionable_resolved_180m  = 209
promotion_status          = SAMPLE_READY_MANUAL_REVIEW
sample_gate.pass          = true
automatic_promotion       = false
```

`SAMPLE_READY_MANUAL_REVIEW` is producer review readiness only. It does not
promote Sonar, Strategy/Profile, READY, Paper, BE, or live-order authority.

Evidence Registry health at closeout:

```text
total             = 13
fresh             = 12
stale             = 0
broken            = 1
ready_for_review  = 4
wait_dependency   = 2
```

The one BROKEN producer remains visible through the Evidence Control Center
and is independent from E4 deployment health.

Rollback remains available at:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_E4_SONAR_EVIDENCE-f22226b5-20260930T020629Z/rollback.sh
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_E4_SONAR_EVIDENCE-f22226b5-20260930T020629Z/ui-cutover.receipt.txt
```

Next implementation phase is E5 `/observation` evidence integration. E5 is
not part of this activation closeout.

## E5 `/observation` evidence integration

E5 splits Observation into two read-only evidence planes:

```text
POST-EXIT OBSERVATION
  = already-closed Signal Dev economic positions that remain under observation

FAST FALSE-NEGATIVE OBSERVATION
  = suppressed/rejected FAST candidates measured forward at frozen horizons
```

The existing Post-Exit Observation contract remains unchanged and continues to
use `/api/v2/observation`.

E5 adds a new read-only projection:

```text
GET /api/v2/observation/false-negative
model = SPOT_V4_WEB_FALSE_NEGATIVE_OBSERVATION_V1
```

The endpoint reads only the persisted producer:

```text
research/spot_v4_fast_market_mover_false_negative_v1/latest.json
```

It adds no Binance request and does not invoke the false-negative producer.

Supported false-negative filters:

- lane: ALL / FAST;
- classification: ACTIONABLE_BUT_SUPPRESSED, DECISION_MISSING, WAIT_RETEST,
  WAIT_RECLAIM, WAIT_PULLBACK, CHASE, INVALID;
- horizon: 120m / 360m / 720m;
- outcome: HIT_10 / HIT_8 / HIT_6 / HIT_4 / NO_4_HIT / PENDING;
- BTC regime provenance: ALL / NOT_RECORDED_IN_SOURCE_V1.

Outcome classification is derived only from the frozen MFE snapshot for the
selected horizon. Later price movement cannot upgrade an earlier horizon.

### BTC regime provenance gap

The current False-Negative V1 producer does not persist a causal BTC regime at
registration. E5 therefore does **not** join a historical row to the current BTC
regime and does not infer one from price returns.

Every projected row exposes:

```text
btc_regime = null
btc_regime_status = NOT_RECORDED_IN_SOURCE_V1
```

This is an explicit data-contract gap for a future producer revision, not a UI
error. Filling it requires causal producer evidence at registration time.

### Fail-closed source validation

The presentation endpoint rejects a source that changes any of:

```text
decision_authority != NONE
automatic_promotion != false
outcome_feedback_to_selection != false
execution_effect != NONE
quality_threshold_change != false
sonar_capacity_change != false
READY/PAPER/Telegram/BE/live mutation flags != false
```

### Point-in-time validation

Live source replay during E5 implementation:

```text
POST-EXIT:
  observation_active       = 21
  monitoring_rows          = 18
  closed_tp1               = 11
  closed_pre_tp1           = 6
  reconciled               = 1
  counterfactual_tp2_plus  = 10

FALSE-NEGATIVE:
  registered               = 758
  2h resolved              = 659
  2h +4%                   = 13.0501%
  6h resolved              = 483
  6h +4%                   = 24.2236%
  12h resolved             = 190
  12h +4%                  = 28.9474%
```

These counts are forward-moving runtime evidence and are not frozen acceptance
thresholds.

Safety boundary:

```text
DECISION_AUTHORITY = NONE
AUTOMATIC_PROMOTION = false
OUTCOME_FEEDBACK_TO_SELECTION = false
NEW_BINANCE_REQUEST = NO
FALSE_NEGATIVE_PRODUCER_CHANGE = NO
BS_CHANGE = NO
READY_CHANGE = NO
PAPER_CHANGE = NO
TELEGRAM_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
```

E5 production deployment completed successfully through the exact-SHA controlled
cutover documented below. E6 `/performance` is not part of E5.

## E5 production activation closeout — 2026-09-30

Controlled presentation deployment completed successfully from exact merged Git SHA:

```text
DEPLOY_SHA=c944eee494ca41fce9ce539ca6ebbe822007d056
OLD_PRESENTATION=f22226b5260da6b1a9474f0af00a30be39c8110d
NEW_PRESENTATION=c944eee494ca41fce9ce539ca6ebbe822007d056
STAGE_PARITY=16/16
RELEASE_PARITY=16/16
POST_CUTOVER_RELEASE_PARITY=16/16
FINAL_STATUS=PASS_E5_OBSERVATION_EVIDENCE_EXACT_SHA_CUTOVER
```

Post-cutover runtime acceptance:

```text
/health                               = 200
/api/v2/observation                   = 200
/api/v2/observation/false-negative    = 200
/api/v2/research/evidence             = 200
/observation                          = 200
/sonar                                = 200
/performance                          = 200
fresh-rotation-web.service            = active
spot-v4-unified-bs-v1.timer           = active
signal-dev-paper timer                = active
```

Runtime safety remained unchanged:

```text
decision_authority             = NONE
presentation_only              = true
market_fetch                    = false
automatic_promotion            = false
outcome_feedback_to_selection  = false
btc_regime_available           = false
btc_regime_status              = NOT_RECORDED_IN_SOURCE_V1
```

Point-in-time Post-Exit state at closeout:

```text
observation_active       = 20
monitoring_rows          = 18
closed_tp1               = 11
closed_pre_tp1           = 6
reconciled               = 1
counterfactual_tp2_plus  = 10
```

Point-in-time FAST False-Negative 6h state:

```text
registered               = 766
resolved_6h              = 489
hit_4pct_rate            = 24.3354%
hit_10pct_rate           = 8.5890%
btc_regime_status        = NOT_RECORDED_IN_SOURCE_V1
```

These values are forward-moving evidence, not fixed promotion thresholds.

Evidence Registry health at closeout:

```text
total             = 13
fresh             = 12
stale             = 0
broken            = 1
ready_for_review  = 4
wait_dependency   = 2
```

The one BROKEN producer remains visible by design and is independent from E5
deployment health.

Rollback:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_E5_OBSERVATION_EVIDENCE-c944eee4-20260930T030721Z/rollback.sh
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_E5_OBSERVATION_EVIDENCE-c944eee4-20260930T030721Z/ui-cutover.receipt.txt
```

Next implementation phase is E6 `/performance` evidence integration. E6 is
not part of this activation closeout.

## E6 `/performance` evidence integration

E6 adds read-only performance evidence while preserving the existing canonical
Signal Dev history table and detail view.

New read model:

```text
GET /api/v2/performance/evidence
model = SPOT_V4_WEB_PERFORMANCE_EVIDENCE_V1
```

E6 intentionally keeps two evidence cohorts separate:

```text
POST_ACTIVATION_CANONICAL_SIGNAL_DEV
  -> lane metrics + persisted macro/BTC regime breakdown

A2_CANONICAL_READY_RESEARCH_OUTCOME_INDEPENDENT_OF_EXIT
  -> frozen multi-horizon MFE/MAE research evidence
```

`cohort_mixing=false` is explicit in the API. A2 is not presented as realized
Signal Dev performance or PnL.

### Signal Dev lane metrics

For FAST / MEDIUM / SWING, E6 reports:

- signals;
- filled;
- decisive;
- TP1+;
- invalidation before TP1;
- PRE_TP1 failure exits;
- TP1 / decisive rate.

Signal Dev decisive is defined from persisted lifecycle state only:

```text
decisive = TP1+ + CLOSED_INVALID before TP1
```

`CLOSED_PRE_TP1_FAILURE` remains a separate metric and is not silently counted
as invalidation/decisive.

Point-in-time live-source replay during E6 implementation:

```text
FAST   signals=377  decisive=248  TP1+=163  invalid<tp1=85  pre_tp1=197
MEDIUM signals=40   decisive=27   TP1+=15   invalid<tp1=12  pre_tp1=15
SWING  signals=17   decisive=15   TP1+=9    invalid<tp1=6   pre_tp1=3
```

These are observational counts, not promotion decisions.

### Persisted BTC / USDT.D regime breakdown

E6 groups Signal Dev performance by the existing persisted `macro_regime` field.
No current-market join or retroactive regime inference is introduced.

### A2 multi-horizon evidence

E6 displays A2 validated horizon summaries separately. Live replay:

```text
dataset rows = 818
lane counts  = FAST 753 / MEDIUM 48 / SWING 17

6h mature_complete = 758
6h partial         = 60
6h median MFE      = 2.76356699%
6h median MAE      = -1.69991377%
```

The A2 source is already validated by `research_adapter` against its published
dataset file/canonical hashes. E6 reuses that validated research projection.

### Performance Evidence Registry

The page also surfaces Registry state for:

- A2 Multi-Horizon Outcome;
- R4 Forward Outcome;
- R4.1 Target Profile;
- R5 Forward Promotion Cohort.

Registry health/readiness is rendered as provided. Browser JavaScript does not
calculate promotion thresholds, and a BROKEN producer remains visibly BROKEN.

Safety boundary:

```text
DECISION_AUTHORITY = NONE
AUTOMATIC_PROMOTION = false
COHORT_MIXING = false
NEW_BINANCE_REQUEST = NO
BS_CHANGE = NO
READY_CHANGE = NO
PAPER_CHANGE = NO
TELEGRAM_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
```

E6 production deployment completed successfully through the exact-SHA controlled
cutover documented below.

## E6 production activation closeout — 2026-09-30

Controlled presentation deployment completed successfully from exact merged Git SHA:

```text
DEPLOY_SHA=15c9d675171b4e09c20563805f28c91c5669b7a1
OLD_PRESENTATION=c944eee494ca41fce9ce539ca6ebbe822007d056
NEW_PRESENTATION=15c9d675171b4e09c20563805f28c91c5669b7a1
STAGE_PARITY=16/16
RELEASE_PARITY=16/16
POST_CUTOVER_RELEASE_PARITY=16/16
FINAL_STATUS=PASS_E6_PERFORMANCE_EVIDENCE_EXACT_SHA_CUTOVER
```

Post-cutover runtime acceptance:

```text
/health                         = 200
/api/v2/performance             = 200
/api/v2/performance/evidence    = 200
/api/v2/research/evidence       = 200
/performance                    = 200
/observation                    = 200
/sonar                          = 200
/research                       = 200
fresh-rotation-web.service      = active
spot-v4-unified-bs-v1.timer     = active
signal-dev-paper timer          = active
```

Runtime safety remained unchanged:

```text
decision_authority  = NONE
execution_effect    = NONE
presentation_only   = true
market_fetch         = false
automatic_promotion = false
cohort_mixing        = false
```

Point-in-time Signal Dev lane state:

```text
FAST   signals=377 decisive=248 tp1+=163 invalid<tp1=85 pre_tp1=197
MEDIUM signals=40  decisive=27  tp1+=15  invalid<tp1=12 pre_tp1=15
SWING  signals=17  decisive=15  tp1+=9   invalid<tp1=6  pre_tp1=3
```

Point-in-time A2 research state:

```text
dataset_rows=818
FAST=753
MEDIUM=48
SWING=17
6h_mature_complete=758
6h_partial=60
6h_median_MFE=2.76356699%
6h_median_MAE=-1.69991377%
```

Small regime cells remain observational only and are not interpreted as
promotion evidence by the presentation layer.

Evidence Registry health at closeout:

```text
total             = 13
fresh             = 12
stale             = 0
broken            = 1
ready_for_review  = 4
wait_dependency   = 2
```

The BROKEN evidence producer remains visible by design and is independent from
E6 deployment health.

Rollback:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_E6_PERFORMANCE_EVIDENCE-15c9d675-20260930T040108Z/rollback.sh
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_E6_PERFORMANCE_EVIDENCE-15c9d675-20260930T040108Z/ui-cutover.receipt.txt
```

E6 closes the planned Evidence Control Center presentation integration through
`/research`, `/sonar`, `/observation`, and `/performance`. The separate
`R4_FORWARD_OUTCOME` producer error investigation is not part of this closeout.

## R4 producer error repair note — 2026-09-30

The Evidence Registry `R4_FORWARD_OUTCOME` BROKEN state was traced to R4
misclassifying valid R3 `WAIT_EXACT_LANE_ORIGIN` rows as cycle errors.

Current R3 source: 11 resolved owners + 2 valid wait rows. The repair keeps the
wait rows visible as non-error upstream dependency while preserving fail-closed
behavior for unknown owner states and all exact-plan identity/geometry checks.

The repair is now production-active from exact SHA `7807dd40c809bedf2c2a9b2d1e1898f70a987533`. The first natural R4 cycle passed with `cycle_error_count=0`, two `WAIT_EXACT_LANE_ORIGIN` rows surfaced as non-error waiting owners, and the Evidence Registry automatically moved `R4_FORWARD_OUTCOME` from BROKEN to FRESH / ACTIVE_COLLECTING. Aggregate Registry health became 11 fresh / 2 stale / 0 broken.
