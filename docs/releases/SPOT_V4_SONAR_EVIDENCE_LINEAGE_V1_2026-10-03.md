# Spot V4 — SONAR Evidence Lineage V1

Status: **DEPLOYED / RUNTIME CUTOVER PASS / FORWARD COLLECTION ACTIVE / OWNER NORMALIZATION COMPLETE**  
Date: **2026-10-03**

## Objective

Implement S2 from `SPOT_V4_SONAR_P1_5_MANUAL_REVIEW_AND_REPAIR_PLAN_2026-10-03.md`.

The repair preserves one forward-only evidence lineage across causal Unified-BS Opportunity and Generation identity changes without granting SONAR any trading authority.

```text
SONAR episode
  -> persistent_opportunity_lineage_id
  -> exact current opportunity_id
  -> exact current generation_id
```

## Baseline

Implementation base:

```text
BASE_SHA = b8cb20d95c415558c77e758fa3ab44cf9d12189f
```

P1.5 baseline remains frozen:

```text
cohort resolved             = 60 / 60
+4 within 6h                = 14 / 60
opportunity before +4       = 12 / 14
generation before +4        = 5 / 14
entryable before +4         = 4 / 14
qualified before +4         = 2 / 14
```

## New contract

```text
MODEL          = SPOT_V4_SONAR_EVIDENCE_LINEAGE_V1
SCHEMA_VERSION = 1.0.0
AUTHORITY      = NONE
EXECUTION      = NONE
MAX_LINEAGES   = 120
```

Identity:

```text
registration_identity
= episode_id + symbol

persistent_opportunity_lineage_id
= deterministic SEL-* hash of exact episode_id + symbol + schema version
```

This is deliberately not a symbol-only lineage. Two different SONAR episodes for the same symbol remain two distinct evidence lineages.

## Forward-only policy

First runtime execution freezes a new activation watermark.

An episode may register only when:

```text
bridge_first_seen_at >= activation_watermark
AND
qualifying SONAR evidence exists
```

No historical P1.5 episode is backfilled as S2 forward evidence.

Bridge binding history is retained only when its `ended_at` is at/after the S2 activation watermark.

## Evidence retained

Per lineage:

```text
episode_id
symbol
persistent_opportunity_lineage_id
registration_qualifying_sonar_state
current_sonar_state
previous_sonar_state
sonar_state_changed_at
sonar_states_seen
sonar_stage_first_seen_forward_at
current_opportunity_id
current_generation_id
current_generation_instance_id
opportunity_ids_seen
generation_ids_seen
opportunity_bindings
forward_bridge_binding_history
transitions
```

Transition events include:

```text
SONAR_STATE_CHANGED
OPPORTUNITY_BOUND
OPPORTUNITY_REBOUND
OPPORTUNITY_UNBOUND
GENERATION_BOUND
GENERATION_REBOUND
GENERATION_UNBOUND
```

## Exact causal binding gate

S2 accepts a current Opportunity binding only when the existing Early Evidence Bridge reports:

```text
status = JOINED_CURRENT_OPPORTUNITY
symbol_only_join = false
future_source_read = false
outcome_source_read = false
```

S2 does not recreate causal joining and does not use a symbol-only fallback.

## Existing scheduler reuse

No timer or cron is added.

The existing External Intelligence chain becomes:

```text
Early Evidence Bridge
  -> Early Evidence Forward Validation
  -> P1.5 SONAR->BS Conversion Attribution
  -> S2 SONAR Evidence Lineage
```

S2 is fail-open to its parent sidecar.

## Explicit non-actions

```text
market request             = NO
SONAR threshold change     = NO
Opportunity creation       = NO
Generation creation        = NO
Entry mutation             = NO
Qualification mutation     = NO
Canonical READY mutation   = NO
PAPER mutation             = NO
Telegram mutation          = NO
BE mutation                = NO
LIVE order mutation        = NO
automatic promotion        = NO
new scheduler              = NO
```

This is intentionally S2 only. Generation requalification remains S3.

## SOP v2.1 alignment

The design follows the SOP requirement that SONAR evidence be exposed losslessly and remain evidence-only, while state transitions and episode identity remain observable.

`Sonar detected != entry authority` is preserved.

## Binance documentation check

Official Binance Spot API changelog was rechecked on 2026-10-03.

The current Spot changelog reports `Last Updated: 2026-07-27`.

S2 performs no Binance REST/WebSocket request and changes no exchange or order semantics. No Binance API compatibility mutation is required for this repair.

## Predeploy validation

```text
py_compile = PASS

focused regression:
50 / 50 PASS
```

Covered:
- exact episode+symbol identity;
- forward-only activation and no historical backfill;
- Opportunity and Generation rebind continuity;
- unbind preserving prior identity history;
- same symbol/different episode separation;
- non-exact bridge binding rejection;
- forward-filtered bridge binding history;
- existing External Intelligence scheduler hook;
- P1.5, Early Evidence Bridge, Forward Validation, and External Intelligence regressions.

Isolated wrapper probe:

```text
first run:
LINEAGE_COUNT=0

second post-activation fixture:
LINEAGE_COUNT=1
CURRENT_OPPORTUNITY_BOUND=1

MARKET_REQUEST=FALSE
AUTOMATIC_PROMOTION=FALSE
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
READY_MUTATION=FALSE
```

## Runtime acceptance gate

After exact merged-SHA deployment require:

```text
source/runtime hash parity = PASS
runtime py_compile         = PASS
existing Unified BS timer  = preserved
External Intelligence      = PASS
P1.5 attribution           = PASS
S2 lineage hook            = PASS

first activation:
historical backfill        = 0
market request             = false
automatic promotion        = false
READY/PAPER/Telegram/BE/LIVE mutation = false
```

Natural forward evidence is expected to start at zero if no genuinely post-watermark SONAR episode exists yet.


## Runtime cutover closeout — 2026-10-03

Exact merged deployment:

```text
IMPLEMENTATION_PR   = 683
DEPLOY_SHA          = 6b2d297e88954f9488bf8a8633c364e2a1f50cfd
RUNTIME_COMPILE     = PASS
RUNTIME_HASH_PARITY = 3/3 PASS
SERVICE_RESTART     = NO
NEW_TIMER           = NO
```

Canonical deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_S2_SONAR_EVIDENCE_LINEAGE-6b2d297e-20261003T014045Z/deploy.receipt.txt
```

The normal file copy path could not overwrite the pre-existing root-owned External Intelligence hook. Deployment stopped at that boundary. The two new S2 files had already been staged into the runtime.

Recovery used SentinelX atomic safe-edit on the root-owned hook. Exact merged-SHA source parity was then revalidated across all three runtime files.

```text
ATOMIC_HOOK_REPLACEMENT = PASS
PARTIAL_INSTALL_RECOVERED = YES
RUNTIME_HASH_PARITY = 3/3 PASS
```

Manual post-cutover sidecar smoke:

```text
Early Evidence Bridge             = PASS
Early Evidence Forward Validation = PASS
P1.5 Conversion Attribution       = PASS
S2 Evidence Lineage               = PASS

S2 activation watermark = 2026-10-03T01:42:42.887100Z
S2 lineage count        = 0
S2 verdict              = COLLECT_FORWARD_LINEAGE_EVIDENCE

NO_HISTORICAL_BACKFILL = PASS
MARKET_REQUEST         = FALSE
AUTOMATIC_PROMOTION    = FALSE
READY_MUTATION         = FALSE
PAPER_MUTATION         = FALSE
TELEGRAM_MUTATION      = FALSE
BE_MUTATION            = FALSE
LIVE_ORDER_CHANGE      = FALSE
```

`LINEAGE_COUNT=0` is the correct first-activation result because S2 is forward-only and no pre-watermark P1.5 episode is backfilled.

The existing Unified BS timer remained active and enabled. No service restart or new scheduler was introduced.

### Runtime ownership hygiene

The three installed files are functionally valid and have exact source hashes, but the non-root SentinelX replacement leaves their owner as `sentinelx:sentinelx`. Runtime modes are valid:

```text
screener_v33/spot_v4/sonar_evidence_lineage_v1.py = 0644
scripts/spot_v4_sonar_evidence_lineage_v1.py       = 0755
scripts/spot_v4_external_intelligence_shadow_v1.py = 0755
```

To restore conventional runtime ownership parity, run once as root:

```bash
sudo chown root:root \
  /home/coin_screener_v4_0_0_rc1_1/app/screener_v33/spot_v4/sonar_evidence_lineage_v1.py \
  /home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_sonar_evidence_lineage_v1.py \
  /home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_external_intelligence_shadow_v1.py
```

This ownership normalization does not alter file contents, hashes, runtime logic, or scheduler state.

### S2 engineering status

```text
S2 source implementation        = DONE
S2 focused regression           = 50/50 PASS
S2 exact-SHA runtime deployment = DONE
S2 functional smoke             = PASS
S2 activation                   = DONE
S2 forward evidence collection  = ACTIVE
S2 owner normalization          = PASS
S3 generation requalification   = NOT STARTED
```

S2 must collect genuine post-watermark evidence before S3 uses the lineage contract for generation requalification.


## Root ownership normalization closeout

User-applied root normalization was verified on VPS.

```text
root:root 0644 screener_v33/spot_v4/sonar_evidence_lineage_v1.py
root:root 0755 scripts/spot_v4_sonar_evidence_lineage_v1.py
root:root 0755 scripts/spot_v4_external_intelligence_shadow_v1.py

POST_CHOWN_HASH_PARITY = 3/3 PASS
```

A natural Unified BS cycle was subsequently observed:

```text
LAST_TRIGGER   = Sat 2026-10-03 03:50:01 CEST
TIMER_ACTIVE   = active
TIMER_ENABLED  = enabled
SERVICE_RESULT = success
SERVICE_EXIT   = 0
```

Canonical final runtime status:

```text
FINAL_STATUS = PASS_S2_RUNTIME_CUTOVER_COMPLETE
S2_STATUS    = DEPLOYED_COLLECTING
S3_STATUS    = NOT_STARTED
```


## R1 forward-boundary repair

A post-activation review found that the original S2 registration boundary was too narrow for external episodes that began immediately before S2 activation but were first detected by internal SONAR after activation.

R1 was deployed from:

```text
PR         = 690
DEPLOY_SHA = 2983638a004c7f0b9d5ad2574643d0a93e98cc2d
```

The repaired boundary accepts a lineage when either the bridge episode itself is post-activation or the causal `internal_bridge_first_seen_at` is post-activation.

Purely historical episodes and future evidence remain rejected.

Runtime proof:

```text
DYDXUSDT admitted via INTERNAL_BRIDGE_FIRST_SEEN_POST_ACTIVATION
LINEAGE_COUNT = 1
activation watermark preserved
historical cohort reset = NO
```

See `SPOT_V4_SONAR_EVIDENCE_LINEAGE_R1_FORWARD_BOUNDARY_2026-10-03.md` for the forensic and deployment receipt.
