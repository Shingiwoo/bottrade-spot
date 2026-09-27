# Spot V4 H6 Historical A2 V1 — Phase-A Closeout

Date: 2026-09-26

Status: **PASS_H6_PHASE_A / H6 COMPLETE / H7 READY TO START**

## Purpose

H6 is the historical equivalent of the existing A2 Forward market-path
dataset.

The causal boundary is:

```text
H4 immutable HISTORICAL_CAUSAL_ANCHOR
↓
only candles after the frozen decision
↓
A2 Forward outcome semantics
↓
MFE / MAE / close return
↓
1h / 3h / 6h / 12h / 24h / 48h / 72h / 5d / 7d
↓
time-to +4 / +10 / +20 / +30 / +50 / +80 / +100 / +150 / +300 / +500%
```

Future values are evaluation evidence only. They do not feed back into H4.

## Forward A2 semantic reuse

H6 imports the current:

```text
scripts/spot_v4_multi_horizon_outcome_dataset_v1.py
```

and directly reuses:

```text
compute_outcome_row()
```

Therefore H6 preserves the Forward A2 definitions for:

- first full 1m candle after the decision;
- closed-bar-only measurement;
- MFE;
- MAE;
- close return;
- horizon maturity and coverage;
- threshold levels;
- threshold first-hit timing.

The current Forward A2 schema is `1.0.0`. H6 keeps the same core row fields,
all nine horizon keys, and all ten threshold keys, adding only historical
provenance and research-boundary fields.

## Historical anchor mapping

Each of the 323 frozen H4 anchors maps:

```text
anchor_id              -> identity.signal_id
opportunity_id         -> identity.opportunity_id
generation_id          -> identity.generation_id
anchor_sha256          -> plan_hash / historical anchor provenance
symbol / side          -> decision identity
Lane / Strategy/Profile -> frozen H4 research evidence
decision_at            -> ready_at / decision_at
candidate_entry_reference -> entry_reference
```

Entry is the immutable H4 plan entry reference, not PAPER fill.

## Market-path source

```text
Binance Spot public archive
→ H2.3 normalized local Parquet
→ interval 1m
→ canonical millisecond timestamps
```

Each provider read is bounded to the exact individual anchor:

```text
start = first full minute after anchor
end   = min(anchor + 7d, common H2.3 data end)
```

This avoids loading multi-year price paths into memory and prevents any
pre-anchor candle from entering H6.

## Initial implementation defect

The first full H6 attempt failed closed:

```text
eligible anchors = 323
provider reads   = 323
dataset rows     = 1
status           = FAIL
```

Cause: during the memory-bounding refactor, `dataset.append(base)` was
accidentally de-indented outside the per-anchor loop.

No failed dataset was accepted.

The append was moved back inside the anchor loop and a regression test was
added to ensure the dataset append remains structurally nested under that loop.

The second full run is the accepted result below.

## Accepted full Phase-A result

```text
FINAL_STATUS                    = PASS_H6_PHASE_A

SOURCE_H4_ANCHORS               = 323
ELIGIBLE_ANCHORS                = 323
DATASET_ROWS                    = 323
UNIQUE_EXACT_GENERATION         = 323
DUPLICATE_EXACT_GENERATION      = 0
UNIQUE_SYMBOLS                  = 9

PROVIDER_READS                  = 323
FETCH_ERROR_ANCHORS             = 0
PRE_ANCHOR_BAR_VIOLATIONS       = 0
REQUESTED_END_VIOLATIONS        = 0
ROW_HASH_FAILURES               = 0

EVALUATED_AT                    = 2026-09-25T00:00:00Z
```

The 9-symbol outcome set is expected: H6 follows the actual 323 H4 anchors;
BTCUSDT did not appear as a frozen H4 trade anchor.

## Horizon maturity and global raw-path medians

These are dataset-integrity/descriptive statistics only. They are **not**
calibrated targets.

| Horizon | Mature complete | Partial | Median MFE | Median MAE |
|---|---:|---:|---:|---:|
| 1h | 323 | 0 | 1.59176030% | 0.00000000% |
| 3h | 323 | 0 | 2.12589271% | -0.35571365% |
| 6h | 323 | 0 | 2.40487818% | -0.52010402% |
| 12h | 323 | 0 | 2.97790586% | -0.91102386% |
| 24h | 323 | 0 | 3.54869562% | -1.42857143% |
| 48h | 323 | 0 | 4.45714286% | -2.52310767% |
| 72h | 323 | 0 | 5.16129032% | -3.36364949% |
| 5d | 321 | 2 | 6.68653212% | -5.25746430% |
| 7d | 321 | 2 | 8.20993604% | -6.07305936% |

The two latest anchors are intentionally still partial at 5d/7d because H2.3
ends at the historical cutoff. H6 does not fabricate maturity.

## Threshold observations

Again, these are raw H6 labels, not calibration conclusions.

| Threshold | HIT | NOT_HIT_7D | PENDING_7D | Median time to hit |
|---|---:|---:|---:|---:|
| +4% | 245 | 77 | 1 | 767 min |
| +10% | 128 | 194 | 1 | 2,693 min |
| +20% | 48 | 273 | 2 | 5,593 min |
| +30% | 25 | 296 | 2 | 6,601 min |
| +50% | 7 | 314 | 2 | 6,946 min |
| +80% | 2 | 319 | 2 | 8,577 min |
| +100% | 2 | 319 | 2 | 9,237 min |
| +150% | 0 | 321 | 2 | N/A |
| +300% | 0 | 321 | 2 | N/A |
| +500% | 0 | 321 | 2 | N/A |

H7 must apply temporal separation and horizon-specific maturity before these
labels can be used for any calibration.

## H4 population preservation

H6 preserves the H4 anchor distribution exactly:

```text
Lane:
FAST   = 268
MEDIUM = 54
SWING  = 1

Strategy:
PULLBACK = 301
BREAKOUT = 21
MOMENTUM = 1

Profile:
PULLBACK_EXPANSION = 301
FAST_EXPLOSIVE     = 15
SWING_EXPANSION    = 7
```

## Artifact provenance

```text
SOURCE_GIT_SHA =
181daf83f076e9aa7c325bc344da7ad9e106292f

H6 script SHA256 =
9921b0c7f032841a77d78e3c68eeb53e4ecd998db18fdb7692a6fac60f99bcb0

source H4 anchors SHA256 =
24f213c5d7d13bea98abe714fd25753ae7e371602734c122a58740c9659bbb44

dataset semantic SHA256 =
50109a22ba6b6783707f340650870a83c6ca6313c5c5144b88006dab796527b3

dataset file SHA256 =
8b22e9362681c1f7268b9e956ddc83f567c98b246ebd9b80824e4a43c1e2c09d

summary SHA256 =
f424e74bdfc81d4c9f90ba503104575922dce6fe392675b9ba641aaf66cbfc5f

provider audit SHA256 =
39877c2300848f032933fbf569f33697cda5b08b0476f3e8be05a54ea7a3854f

closeout receipt SHA256 =
e6addbc0cd97e0759618d2065eb00e7a2fada59ebaad5c6128e5044fbe68e700
```

Runtime research directory:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_h6_historical_a2_v1
```

## Binance verification

Before H6, the current official Binance Spot API repository and Binance public
data repository were rechecked. The historical source remains the H2.3
normalized representation derived from the official Binance Spot public
archive. Spot archive timestamps from 2025-01-01 onward remain documented as
microseconds upstream; H2.3 provides the canonical millisecond representation
used by H4/H5/H6.

## Safety

```text
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
AUTOMATIC_PROMOTION=false
READY_MUTATION=false
PAPER_MUTATION=false
TELEGRAM_MUTATION=false
BE_MUTATION=false
LIVE_ORDER_CHANGE=false
FEEDS_BACK_INTO_H4=false
```

No scheduler is installed for H6.

## Next phase

H6 is closed.

```text
H7 TEMPORAL VALIDATION = READY_TO_START
```

H7 must use time-based splits, never random split, and must only use labels that
are mature-complete for the horizon being evaluated.


---

## Phase-B 40 adaptation — 2026-09-27

H6 V1 now supports the frozen Phase-B 40 research scope while retaining the
legacy Phase-A default.

Phase-B adds mandatory provenance gates before any post-anchor future candles
may be read:

```text
H4 final status = PASS
H4 phase = PHASE_B_TOTAL40
H4 checkpoint chain = VERIFIED
H4 duplicate decisions = 0
H4 future-cutoff violations = 0
H4 H5-ready = true

H5 closeout status = LOOKAHEAD_PASS_PHASE_B
H5 h6_gate = READY_TO_START
H5 decision/anchor/stage mismatches = 0
H5 physical future rows = 0
H5 missing combos/years = 0
```

The accepted source provenance is frozen to the current Phase-B artifacts:

```text
H4 anchors = 2,140
H4 manifest SHA256 =
3447e4c4994a6b24acdf845c575a0c15a57b488d398937fc129e5f7708503795

H4 anchors SHA256 =
d97f7c612f4633c74ce1546709a48e6dc7aac3e64654ac7c23a5be6f08345e4c

H5 closeout SHA256 =
a12315b43b07a7e28c982e302ae7513f31af81ab68016c3bc0c03c6638aa6020
```

### Scale hardening

The Phase-A provider retained every loaded symbol-month Parquet table forever.
That was acceptable for the smaller Phase-A population but is unsafe for the
Phase-B 39-symbol outcome population across multiple years.

The provider now uses a bounded LRU cache:

```text
max cached symbol-month tables = 128
eviction = oldest least-recently-used table
outcome semantics = unchanged
```

A 25-anchor Phase-B pilot passed:

```text
dataset rows = 25
provider reads = 25
fetch errors = 0
provider boundary violations = 0
unique exact generation = 25
duplicate exact generation = 0
source H5 audits = 7
source H5 covered combos = 9
```

The pilot semantic dataset hash remained identical before and after the bounded
cache hardening:

```text
083f1fc3fe9b4ac93f76e6f112dd6c81d41212340d57e7af77381467d1b7b696
```

This proves the cache change did not alter the outcome rows for the pilot.

Full Phase-B execution must still run from an exact merged Git SHA, with
`nice/ionice`, no scheduler, no auto H7, and no production mutations.


---

## Phase-B 40 terminal closeout — 2026-09-27

Phase-B H6 is complete.

```text
status = PASS
phase = PHASE_B_TOTAL40
source H4 anchors = 2,140
eligible anchors = 2,140
dataset rows = 2,140
unique exact generations = 2,140
duplicate exact generations = 0
unique symbols = 39

provider reads = 2,140
fetch error anchors = 0
provider boundary violations = 0
pre-anchor row violations = 0
requested-end violations = 0

future values used for evaluation only = true
feeds back into H4 = false
H7 gate = READY_TO_START
```

The accepted run used:

```text
implementation PR = #432
manifest-phase hotfix PR = #433
accepted source Git SHA =
ba705626e45d29c908d6a846617971bc991c47a2
```

The first full Phase-B dataset run was rejected for closeout because
`manifest.json` still wrote the legacy `PHASE_A_TOP10` constant even though
the dataset rows and summary carried `PHASE_B_TOTAL40`. No such artifact was
accepted as final. PR #433 changed the manifest to use the runtime phase and
added a regression test preventing the legacy hard-code.

The full 2,140-anchor dataset was then regenerated from the exact hotfix SHA and
independently revalidated.

### Accepted artifact hashes

```text
dataset semantic SHA256 =
1c2ca8381a8997853f537c598b62a1f5365ea15f56e20abc49b93ea60ff96998

dataset file SHA256 =
500e5e13ce40d4681c7cac1ca5509f6cad9a117800a0a1f300bd0a2f44b6e8b4

summary SHA256 =
d8afc603ba3ce35dc2659c56c45ddd084763c884bf18692020ae3100452f4ed2

manifest SHA256 =
5ba7224a68eb17ddc0c4ae8b0eb4bbdbaca4ea390ba2550fb401224c3593da22

provider read audit SHA256 =
197812123e721b02538277f450b06ab8c069393c77c1e05ac141e057ab113ca7
```

Runtime output:

```text
/mnt/spot/ext/research/spot_v4_h6_phase_b_40_v1
```

### Population preservation

```text
Lane:
FAST = 1,685
MEDIUM = 443
SWING = 12

Strategy:
PULLBACK = 1,965
BREAKOUT = 162
MOMENTUM = 13

Profile:
PULLBACK_EXPANSION = 1,965
FAST_EXPLOSIVE = 115
SWING_EXPANSION = 53
MAJOR_MOVER_CANDIDATE = 7
```

These are descriptive H6 outcome-population counts, not promotion conclusions.

### Raw outcome examples

At 24h:

```text
mature complete = 2,137
partial = 3
median MFE = 4.06330541%
median MAE = -2.11069418%
```

At 7d:

```text
mature complete = 2,133
partial = 7
median MFE = 8.84608525%
median MAE = -7.67676768%
```

Threshold raw labels:

```text
+4%  HIT = 1,678 / NOT_HIT_7D = 458 / PENDING_7D = 4
+10% HIT = 944   / NOT_HIT_7D = 1,192 / PENDING_7D = 4
+20% HIT = 364   / NOT_HIT_7D = 1,771 / PENDING_7D = 5
```

These remain raw evaluation labels. H7 must apply temporal validation and
horizon-specific maturity before any calibration or strategy conclusion.

No scheduler was installed and no H7 auto-start occurred.
