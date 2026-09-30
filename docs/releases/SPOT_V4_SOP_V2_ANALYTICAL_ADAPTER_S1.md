# S1 — SOP V2 Analytical Adapter V1

Date: 2026-09-25

Status: **DEPLOYED_READ_ONLY / RUNTIME_PARITY_PASS / REAL_PACKET_PASS**

## Purpose

S1 completes the analytical-plane bridge defined in the roadmap:

```text
A3 Research Output
       ↓
SOP_ANALYSIS_DATA_PACKET_V2
       ↓
assistant reasoning
       ↓
FORMAT ANALISIS STANDARD V2
```

The adapter is not a decision engine. It adds bounded research/provenance
evidence to the existing SOP V2 data packet while preserving all live/public
market evidence and all SOP reasoning authority.

## Parent contracts

```text
SOP_ANALYSIS_DATA_PACKET_V2
schema_version = 2.1.0

SPOT_V4_EXPECTED_MOVE_RESEARCH_V1
mode = PRECALIBRATION
```

S1 model:

```text
SOP_V2_ANALYTICAL_ADAPTER_V1
schema_version = 1.0.0
```

The packet version remains `SOP_ANALYSIS_DATA_PACKET_V2 / 2.1.0` because S1
adds optional evidence fields inside existing sections; it does not replace the
packet contract.

## Exact enrichment scope

Per roadmap, S1 enriches only:

1. `candidate_stage_inputs`
2. `magnitude_inputs`
3. `target_inputs`
4. `hyper_pump_inputs`
5. `invalidation_inputs`

Each receives:

```text
analytical_research:
  adapter_model
  adapter_schema_version
  status
  source_model
  source_mode
  role = RESEARCH_EVIDENCE_ONLY
  exact identity/provenance
  decision_authority = NONE
  execution_effect = NONE
  reasoning_required = true
```

All pre-existing fields in those sections remain unchanged.

All other SOP sections remain byte/value-equivalent to the base packet.

## Selection policy

S1 selects:

```text
LATEST_EXACT_SYMBOL_MATCH_BY_DECISION_AT
```

from the frozen A3/F2 PRECALIBRATION dataset.

If no exact symbol match exists:

```text
status = UNAVAILABLE
reason = NO_EXACT_SYMBOL_MATCH_IN_FROZEN_A3_PRECALIBRATION
```

No research value is fabricated.

## Candidate-stage evidence

A3 may provide:

- lane;
- expected window;
- evidence quality;
- mechanical continuation state;
- decision timestamp;
- F1 feature cutoff.

S1 does **not** fill final SOP stage.

```text
final_stage = null
stage_override_allowed = false
```

Final BASE / EARLY EXPANSION / CONTINUATION / VERTICAL / EXHAUSTION
classification remains assistant reasoning.

## Magnitude evidence

S1 may add frozen A3:

- minimum edge;
- base case;
- primary case;
- stretch case;
- magnitude candidates;
- D1 historical extreme context when present.

Hard boundary:

```text
historically_calibrated = false
final_magnitude_bucket = null
magnitude_override_allowed = false
```

Expected Move PRECALIBRATION is hypothesis evidence, not probability and not a
canonical target.

## Target evidence

S1 may expose:

- base / primary / stretch expected-move cases;
- structural target evidence from A3/F1;
- expected window.

Hard boundary:

```text
these_are_not_tp_levels = true
canonical_tp_override_allowed = false
```

The existing SOP target reasoning and canonical BS target construction remain
separate.

## Hyper-pump evidence

S1 may expose A3 magnitude candidates and whether the frozen candidate list
contains a HYPER/LSK-class label.

It does not determine:

- OI reservoir;
- price/OI phase;
- squeeze phase;
- final hyper status.

```text
final_hyper_phase = null
final_hyper_status = null
hyper_override_allowed = false
```

Those remain SOP reasoning from live flow/positioning evidence.

## Invalidation evidence

A3 PRECALIBRATION does not own structural invalidation.

Therefore S1 explicitly records:

```text
a3_invalidation_evidence = NOT_PROVIDED_BY_A3_PRECALIBRATION
selected_invalidation = null
invalidation_override_allowed = false
```

The live packet's micro / 15M / 1H / 4H invalidation evidence remains the
source for reasoning.

## Outcome leakage boundary

S1 does not read A2.

```text
a2_outcome_read = false
same_cohort_retuning = false
decision_feedback_allowed = false
```

A3 rows are rejected if their provenance indicates:

- `future_data_read != false`;
- `outcome_source_read != false`;
- `paper_lifecycle_read != false`;
- decision authority other than NONE.

This preserves:

```text
causal A3 prediction evidence
        ↓
SOP data evidence
        ↓
reasoning

A2 actual path
        X
not an input to current packet reasoning
```

## Binance boundary

S1 introduces no new Binance endpoint.

The existing base packet still uses public Spot/USD-M endpoints. Official
Binance documentation was rechecked on 2026-09-25: public `/api/v3/*` market
endpoints remain IP request-weight governed; clients must back off on HTTP 429
and heed Retry-After. S1 itself adds no request.

## Verification

Dependency-free equivalent assertions:

```text
6 / 6 PASS
```

Verified:

- latest exact-symbol A3 selection;
- only five target sections enriched;
- original live/SOP values preserved;
- no-match explicit UNAVAILABLE;
- future-contaminated A3 fails closed;
- outcome-contaminated A3 fails closed;
- A3 dataset hash mismatch fails closed;
- adapted packet hash self-consistency;
- no A2 read / no decision feedback.

The VPS does not have pytest installed in system Python. No package was added;
equivalent assertions were run with file-path imports to match the production
runner dependency model.

## Real DYMUSDT acceptance

The end-to-end S1 runner built a live/public packet and enriched it with the
actual frozen A3 row:

```text
symbol = DYMUSDT
packet = SOP_ANALYSIS_DATA_PACKET_V2 / 2.1.0
analysis_ready = true
complete sections = 10 / 13
A3 exact match = true
selected signal = BSP-4d0587b0dbf03c4a1087ee02
lane = FAST
expected window = 0-6H
evidence quality = MEDIUM

minimum edge = 4.0%
base case = 9.66110268%
primary case = 10.84977238%
stretch case = 20.81687309%

magnitude candidates = NORMAL, STRONG
source errors = 0
A2 outcome read = false
decision authority = NONE
```

The three intentionally non-complete base sections remain unchanged:

- market regime may require macro/public enrichment;
- fundamental catalyst requires external verification;
- Astro/BaZi requires external verification.

S1 does not alter those semantics.

## Runtime command

After deployment:

```bash
python3 scripts/spot_v4_sop_v2_analytical_adapter_v1.py symbol \
  --symbol DYMUSDT \
  --output research/sop_v2_analytical_adapter_v1/DYMUSDT.json
```

The producer remains on-demand only. No scheduler is required.

## Safety

```text
READ_ONLY                  = YES
DATA_ONLY                  = YES
REASONING_AUTHORITY        = ASSISTANT
DECISION_AUTHORITY         = NONE
EXECUTION_EFFECT           = NONE
A2_OUTCOME_READ            = NO
SAME_COHORT_RETUNING       = NO
SECTION_STATUS_CHANGE      = NO
FINAL_STAGE_CHANGE         = NO
MAGNITUDE_OVERRIDE         = NO
CANONICAL_TP_OVERRIDE      = NO
INVALIDATION_OVERRIDE      = NO
CANONICAL_READY_CHANGE     = NO
PAPER_CHANGE               = NO
TELEGRAM_CHANGE            = NO
BE_MUTATION                = NO
LIVE_ORDER_CHANGE          = NO
NEW_SCHEDULER              = NO
```


## Exact-SHA deployment closeout — 2026-09-25

Merged and deployed Git SHA:

```text
593d5a7db9846282f8565f457260d08a97ac7257
```

Runtime files:

```text
/home/coin_screener_v4_0_0_rc1_1/app/screener_v33/spot_v4/sop_v2_analytical_adapter_v1.py
/home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_sop_v2_analytical_adapter_v1.py
```

Runtime SHA256 parity:

```text
adapter core =
5c5b88485e3da767ed446b55b16e7c943e6a00b640ac11325a7d44fc7f5c3522

adapter runner =
870abdcf8f25befb3be14b71d8b5647654b71e6a6af02a97c91ad2b4b21bc69b

base packet runtime parity = PASS
```

Production acceptance:

```text
symbol = DYMUSDT
status = PASS
analysis_ready = true
complete sections = 10 / 13
A3 exact match = true
A3 selected signal = BSP-4d0587b0dbf03c4a1087ee02
A2 outcome read = false
same-cohort retuning = false
decision authority = NONE
execution effect = NONE
source errors = 0
```

Acceptance output:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sop_v2_analytical_adapter_v1/DYMUSDT.latest.json
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sop_v2_analytical_adapter_v1/deployment_receipt.json
```

Receipt output-file SHA256:

```text
27010628e76b5356438460f4558226a2b05d57facf3f0f383b6c4b75364f822f
```

Runtime checks after deployment:

```text
F4 research UI = FRESH
A2 incremental timer = active
fresh-rotation-web.service = active
service restart = NO
scheduler added = NO
READY/PAPER/Telegram/BE/live mutation = NO
```

S1 is now active as an on-demand read-only analytical adapter. It remains a
data/evidence bridge only; assistant reasoning still owns the final SOP V2
analysis and FORMAT ANALISIS STANDARD V2.


## Data Packet V2.2 compatibility — 2026-09-30

S1 now accepts either historical SOP_ANALYSIS_DATA_PACKET_V2 / 2.1.0 or
current 2.2.0.

For a V2.2 packet, S1 keeps sonar_context and sonar_transition unchanged.
Its enrichment scope remains exactly the same five analytical sections. This
compatibility update grants no Sonar, READY, target, entry or execution
authority.
