# Spot V4 Unified Attention Sonar V1

Status: **RESEARCH / SHADOW-ONLY**
Date: 2026-09-26

## Purpose

This model is distinct from `Signal Dev Trigger Sonar`.

- Signal Dev Trigger Sonar counts repeat Canonical READY confirmations on an already-active Signal Dev owner.
- Unified Attention Sonar observes pre-READY discovery/attention evidence and is intended to identify symbols whose attention velocity is increasing before they become mature gainers.

Canonical inputs are reused; no new Binance request is introduced.

## Sources

Current architecture evidence:

- Unified Opportunity episode identity and source provenance;
- Market Mover Rotation V2 1H/4H/24H telemetry;
- Early Spot Expansion (`EARLY_HYPER_WATCH`, `HYPER_ARMED`);
- Pure BS / Fresh Rotation rank changes;
- Fresh Rotation reasons such as volume acceleration and taker-buy dominance.

Historical supplemental evidence:

- legacy `V4_WATCH` / `V4_ARMED` monitoring recurrence;
- Market Mover forward registrations and later Signal outcomes.

Legacy monitoring is explicitly `LEGACY_EVIDENCE_ONLY`. The old stage event ledger does not contain forward +10%/+20% magnitude fields, so it is not used to claim magnitude conversion.

## Trigger semantics

A browser/server refresh is not a trigger.

The first activation freezes all evidence already present as baseline. After activation, `attention_trigger_count` increases only when a mechanical evidence key transitions from false to true. Persistent evidence across repeated cycles does not increment xN.

Examples of meaningful evidence keys:

- `EARLY_RANK_ACCELERATION`;
- `GAINER_RANK_ACCEL_1H`;
- `GAINER_RANK_ACCEL_4H`;
- `VOLUME_ACCELERATION`;
- `TAKER_BUY_DOMINANT`;
- `RS_1H_STRONG`;
- `BREAKOUT_VOLUME_GTE_3X`;
- `BREAKOUT_HOLD`;
- `EARLY_HYPER_WATCH`;
- `HYPER_ARMED`;
- source overlap / opportunity reappearance.

## Research V0 score

The score is bounded to 0..100 and is **not canonical ranking authority**.

- `<15` NORMAL
- `15..29` WATCH
- `30..49` BUILDING
- `50..69` ARMED
- `>=70` IGNITION

The weights are calibration candidates only. They must be validated against forward outcomes before any attention/admission promotion.

## Safety boundary

decision_authority = NONE
execution_effect = NONE
changes_admission = false
changes_score = false
ready_mutation = false
paper_mutation = false
be_mutation = false
live_order_change = false
automatic_promotion = false
new_binance_request = false

## Initial production-data smoke

One-shot execution against live persisted evidence:

rows = 71
WATCH = 3
BUILDING = 5
ARMED = 0
IGNITION = 0
new trigger events = 0

Top Research V0 attention rows at activation included:

BIGTIMEUSDT 46 BUILDING
ADXUSDT 41 BUILDING
HMSTRUSDT 41 BUILDING
TLMUSDT 41 BUILDING
TRUMPUSDT 31 BUILDING

The zero trigger-event count is expected because activation freezes existing evidence rather than retroactively fabricating trigger history.

Legacy monitoring audit:

V4_WATCH = 7189
V4_ARMED = 773
V4_SHADOW_READY = 312
V4_POSITION_ACTIVE_SHADOW = 495
symbols with monitoring evidence = 442

Current Market Mover forward evidence at smoke time:

EARLY_RANK_ACCELERATION: sample=3 decisive=1 TP1_FIRST=1
WINDOW_ALIGNED_UP: sample=15 decisive=12 TP1_FIRST=6
WINDOW_MIXED: sample=4 decisive=3 TP1_FIRST=0

Sample sizes are still too small for promotion conclusions.

## Runtime integration status

No scheduler or production mutation is installed by this release. The smoke artifacts are written only under `/mnt/spot/ext/tmp/unified-attention-sonar-v1-smoke`.

Next gate:

1. forward shadow scheduler/observer;
2. accumulate evidence-transition events;
3. calibrate Research V0 score against MFE/MAE and +5/+10/+20 movement;
4. only then expose read-only Sonar Web API/UI.

## Forward-shadow Unified BS integration — 2026-09-26

Integration owner: existing `spot-v4-unified-bs-v1.timer` (5-minute cadence).

The Sonar observer is appended at the end of the existing Unified BS sidecar chain, after Market Mover forward evidence. It is fail-open and cannot change the exit status or authority of discovery, READY, PAPER, BE, or LIVE paths.

Runtime inputs per cycle:

- `research/spot_v4_unified_opportunity_v1/latest.json`;
- optional `research/spot_v4_market_mover_forward_evidence_v1/registrations.json`.

Runtime outputs:

- `research/spot_v4_unified_attention_sonar_v1/latest.json`;
- `state.json`;
- append-only `events.jsonl`;
- `audit.json`.

The legacy `/paper/events.jsonl` ledger is deliberately excluded from the recurring 5-minute path because it is large historical evidence. Its recurrence audit remains one-shot/forensic only.

Operational bounds:

- subprocess timeout = 15 seconds;
- new Binance requests = 0;
- scheduler/unit addition = 0;
- service restart required = NO;
- failure mode = FAIL_OPEN / decision authority NONE.

Predeploy validation:

- Sonar targeted tests: 6/6 PASS;
- Python compile: PASS;
- git diff check: PASS;
- active runtime Unified BS runner matched origin/main before this change.

## V1.1 — meaningful pulse + forward outcome tracker — 2026-09-26

V1.1 separates two counters that must not be conflated:

- `raw_evidence_transition_count`: every false→true evidence transition, forensic only;
- `sonar_pulse_count`: user-facing Sonar xN candidate, only when momentum/structure and fuel jointly qualify.

A meaningful pulse requires score >=30 plus at least one dynamic evidence flag and at least one fuel evidence flag. Repeated refreshes do not increment xN. A new pulse is emitted only when a qualifying episode enters qualification, escalates into a higher Sonar state, or adds a high-impact escalation evidence key.

Existing V1 state is migrated with a fresh `pulse_tracking_activation_watermark`. Evidence already active at migration is frozen as baseline so deployment cannot fabricate retroactive Sonar pulses.

Forward outcome tracking is anchored only on meaningful pulse price. It reuses existing Unified Opportunity provenance prices and records current return, MFE, MAE, first +5%, first +10%, and first +20% timestamps. It performs zero additional Binance requests and outcome data never feeds selection or canonical scoring.

Artifacts added under the existing state root:

- `pulse_events.jsonl`
- `forward_state.json`
- `forward_latest.json`

Migration smoke against current production state:

- schema 1.1.0;
- one currently qualified row (ALGOUSDT, score 46) frozen without a fake pulse;
- migration cycle new pulse events = 0;
- identical second cycle new pulse events = 0;
- forward registrations = 0 until the first genuinely new meaningful pulse.

Validation: targeted tests 9/9 PASS; Python compile PASS; git diff check PASS.

## Read-only Web API source — 2026-09-26

Source-only API contract prepared for the lightweight Web foundation:

- `GET /api/v2/sonar` — server-side pagination/filtering, projected fields only;
- `GET /api/v2/sonar/{symbol}` — lazy-load full detail + forward registrations.

The list endpoint does not return the full evidence blob. It reuses a stat-fingerprinted in-process cache of `latest.json` and `forward_latest.json`; there is no market fetch.

Production-data benchmark from isolated source:

- 25-row list payload: ~19 KB uncompressed;
- first read: ~1.0 ms;
- same-generation cache hits: ~0.12–0.15 ms;
- symbol detail: ~2 KB / ~0.02 ms;
- Web Sonar targeted tests: 2/2 PASS.

This API is source-ready but not production-cut-over while `fresh-rotation-web.service` remains outside current SentinelX lifecycle policy.

## Lightweight Sonar Web UI source — 2026-09-26

Source UI adds `/sonar` with:

- server-side paginated Sonar list;
- default minimum score 30;
- explicit Sonar pulse xN vs raw evidence xN;
- lazy-loaded per-symbol detail;
- no chart or full history at initial load;
- one bounded 30-second timer while visible;
- timer cancelled while the browser tab is hidden;
- timer cancelled on pagehide;
- maximum 25 rows by default and DOM replaced per refresh.

Staged HTTP smoke against production research state:

- `/sonar`: 200, ~1.6 KB gzip;
- default `/api/v2/sonar` response with four score>=30 rows: ~1.15 KB gzip;
- lazy TRUMPUSDT detail: ~1.11 KB gzip;
- Observation and Performance pages: 200;
- sonar.js and app.css: immutable static cache;
- Web Sonar targeted tests: 4/4 PASS;
- JavaScript syntax: PASS.

First genuine V1.1 pulse cohort appeared at 2026-09-26T03:34:01Z:

- TRUMPUSDT BUILDING x1, anchor 2.138;
- HMSTRUSDT BUILDING x1, anchor 0.0001788;
- RUNEUSDT BUILDING x1, anchor 0.672;
- 币安人生USDT BUILDING x1, anchor 0.5059.

All four are newly registered forward samples; no +5/+10/+20 outcome was available at registration time. No calibration or threshold change is authorized from this sample.

## V1.2 — current-price forward milestones — 2026-09-26

V1.2 fixes a forensic issue found during the first pulse cohort: `Unified Opportunity.source_provenance.price` is the episode/detection price and can remain frozen while an opportunity persists. It is valid as the pulse anchor, but not as a forward observation price.

Forward observation price now comes from the already-refreshed Fresh Rotation Market Mover V2 `market_movers.rank_index`. This source is produced by the existing Unified BS discovery refresh and therefore adds zero Binance requests.

Price roles are now explicit:

- anchor price: Unified Opportunity provenance at meaningful pulse;
- forward current price: Fresh Rotation `market_movers.rank_index`;
- forward tracking can continue after the opportunity leaves the current Unified Opportunity set as long as the market mover board still contains the symbol.

V1.2 also records:

- `time_to_5pct_min`, `time_to_10pct_min`, `time_to_20pct_min`;
- immutable first-observation milestones at 15m, 30m, 60m, and 180m;
- milestone return, MFE, MAE, threshold-hit flags, and capture lateness.

Milestones are captured at the first existing five-minute observation at or after the target horizon. `late_by_min` makes scheduler granularity explicit; no interpolation is fabricated.

Migration smoke against the four first genuine pulses produced zero new pulse events and 276 market-price rows. At about 22 minutes after pulse, current returns were no longer falsely flat:

- TRUMPUSDT: -0.140318%;
- RUNEUSDT: -0.446429%;
- 币安人生USDT: -0.296501%;
- HMSTRUSDT: -0.447427%.

All four had a 15m milestone by the smoke run; no +5/+10/+20 hit was observed. This cohort is far too small for threshold/weight calibration.
