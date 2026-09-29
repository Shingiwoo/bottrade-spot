# Spot V4 Evidence Control Center V1

Status: **E3 RESEARCH EVIDENCE CONTROL CENTER IMPLEMENTED IN GIT / DEPLOYMENT PENDING**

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
