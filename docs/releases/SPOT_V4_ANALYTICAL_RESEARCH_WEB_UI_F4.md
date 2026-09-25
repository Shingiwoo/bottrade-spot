# SPOT V4 — F4 Analytical Research Web UI V1

Date: 2026-09-25

Status: **DEPLOYED_PRESENTATION_ONLY / PRODUCTION_HTTP_PASS**

## Purpose

Expose A1/A2/A3 analytical evidence in the existing canonical presentation
service without mixing research evidence into the trading decision path.

New routes:

```text
/research
/api/research/latest
```

Existing pages remain:

```text
/
-> Live Monitor

/observation
-> Observation

/performance
-> Signal Performance
```

The new navigation adds:

```text
Analytical Research
```

## Data ownership

The research API reads only persisted producer artifacts:

```text
A1 horizon contract
  <- A2 horizon_contract copy of the frozen A1 semantics

A2 actual market path
  <- spot_v4_multi_horizon_outcome_dataset_v1

A3/F2 PRECALIBRATION
  <- spot_v4_expected_move_research_v1/frozen/*/expected_move.jsonl
```

No Binance request, discovery, qualification, lifecycle, PAPER execution, BE,
or live-order action is performed by the Web adapter.

## A1 section

Displays:

```text
FAST   0-6h   research objective ~20-50%
MEDIUM ~1-2d  research objective ~80-150%
SWING  <=7d   research objective ~300-500%
```

The UI explicitly labels these as research objectives, not fixed targets or hard
qualification gates.

## A2 section

Displays current incremental outcome evidence:

```text
1h / 3h / 6h / 12h / 24h / 48h / 72h / 5d / 7d
mature-complete count
partial count
mature-incomplete count
median MFE
median MAE
threshold hit/pending counts
refresh status
```

If the latest F3 refresh attempt fails or the A2 dataset becomes older than the
presentation freshness allowance, the API returns the preserved dataset with
`ui.status=STALE`. It does not invent a new dataset or fall back to legacy
research.

## A3 section

Displays frozen F2 PRECALIBRATION evidence:

```text
median base
median primary
median stretch
evidence quality
continuation-state counts
magnitude-candidate counts
```

The page explicitly reports:

```text
historically_calibrated = false
same_cohort_retuning_allowed = false
evidence_quality_cap = MEDIUM_UNTIL_H7_CALIBRATION
```

## Predicted vs Actual

Join key:

```text
exact signal_id
```

Lane endpoint:

```text
FAST   -> 6h
MEDIUM -> 48h
SWING  -> 7d
```

Prediction error and base/primary/stretch hit flags are computed only when the
corresponding A2 endpoint is `MATURE_COMPLETE`.

For partial endpoints:

```text
prediction_error_pp = null
case_hit = null
```

This prevents partial future paths from being presented as final calibration
evidence.

## Causality / integrity guards

The research adapter fail-closes on:

- A2 row-count mismatch;
- A2 raw-file or canonical digest mismatch;
- invalid A2 trading authority/mutation flags;
- invalid F2 model/mode;
- F2 dataset digest mismatch;
- F2 row with future-data or outcome-source contamination;
- F2 decision authority other than NONE;
- duplicate or missing A2 signal identity.

A very short bounded retry exists only for the atomic A2 publish window. No
older Web payload is replayed.

## Verification

Deterministic adapter tests:

```text
5 / 5 PASS
```

Covered:

- maturity-aware comparison;
- STALE state while preserving readable A2;
- age-based stale state;
- A2 hash mismatch fail-close;
- future-tainted F2 fail-close.

Production-source adapter replay:

```text
status = FRESH
A2 rows = 161
A3 predictions = 153
exact overlap = 153

FAST 6h MATURE_COMPLETE = 104
FAST 6h PARTIAL = 34
MEDIUM 48h PARTIAL = 11
SWING 7d PARTIAL = 4

median primary error on currently mature rows ~= -9.70656 pp
```

The error number is descriptive observability only. F4 does not retune F2.

Temporary loopback uvicorn HTTP smoke:

```text
/research             = HTTP 200
/api/research/latest  = HTTP 200
/health               = HTTP 200

TEMP_HTTP_SMOKE = PASS
```

The production UI virtualenv lacks the optional `httpx2` dependency required
by Starlette TestClient. No new package was installed; real loopback HTTP was
used instead.

## Safety

```text
CHANGE_TYPE             = PRESENTATION_ONLY
DECISION_AUTHORITY      = NONE
EXECUTION_EFFECT        = NONE
MARKET_FETCH_BY_UI      = NO
LEGACY_FALLBACK         = NO
CANONICAL_READY_CHANGE  = NO
PAPER_CHANGE            = NO
TELEGRAM_CHANGE         = NO
BE_MUTATION             = NO
LIVE_ORDER_CHANGE       = NO
A2_CALIBRATION_CHANGE   = NO
F2_RETUNING              = NO
```

## Deployment boundary

Deployment must use an exact merged Git SHA into the existing immutable
presentation release directory, switch the `presentation/current` symlink,
restart only `fresh-rotation-web.service`, verify A2/F3 and Unified BS remain
healthy, and preserve an immediate rollback symlink.

The release switch requires root because the presentation release tree and
systemd service are root-owned.


## Production activation closeout — 2026-09-25

Operator deployment completed successfully with:

```text
FINAL_STATUS=PASS_F4_ANALYTICAL_RESEARCH_UI
DEPLOY_SHA=c255909c384fe3b23a57d09630366861e6778d16
```

Post-activation verification from SentinelX:

```text
/research              = HTTP 200
/api/research/latest   = HTTP 200
/health                = HTTP 200

current presentation =
/home/coin_screener_v4_0_0_rc1_1/presentation/releases/c255909c384fe3b23a57d09630366861e6778d16

research status = FRESH
A2 rows = 161
A3 rows = 153
exact overlap = 153
decision authority = NONE
fresh-rotation-web.service = active
A2 incremental timer = active
```

F4 is therefore production-active as presentation-only observability.
