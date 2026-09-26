# Spot V4 H7 Temporal Validation V1 — Phase-A Closeout

Date: 2026-09-26

Status: **PASS_H7_TEMPORAL_VALIDATION / H7 COMPLETE / A3.2 SUPPORT-AWARE READY**

## Purpose

H7 establishes the time-ordered validation contract required before Expected
Move can leave PRECALIBRATION.

No random split is used.

```text
2024               = DEVELOPMENT
2025               = VALIDATION
2026-01-01..06-30  = HOLDOUT
2026-07-01..forward A2 start = OUT-OF-SAMPLE
current Forward A2 = NATURAL FORWARD VALIDATION
```

The current frozen Forward A2 snapshot begins:

```text
2026-09-24T02:44:10.996705Z
```

The last H6 historical decision is:

```text
2026-09-21T20:59:59.999000Z
```

Therefore historical OOS and natural Forward A2 have zero decision-time
overlap.

## Horizon-specific purge

A historical row is not automatically usable at every horizon merely because
its decision belongs to a split.

For horizon `H`, a row is usable only when:

```text
H.data_complete == true
AND
H.end_at <= temporal split end
```

This prevents a late-December development decision from using January
validation candles as its label, and similarly prevents leakage across the
2025/2026 and holdout/OOS boundaries.

Threshold statistics use only rows with a 7d mature-complete label whose 7d
window also remains inside the temporal split.

## Final partition

```text
DEVELOPMENT_2024       = 100
VALIDATION_2025        = 157
HOLDOUT_EARLY_2026     = 43
OOS_RECENT_2026        = 23
--------------------------------
TOTAL                  = 323
```

Integrity:

```text
random split used                     = false
chronological non-overlap              = true
historical rows assigned exactly once  = true
duplicate exact-generation rows        = 0
historical/forward overlap rows         = 0
horizon leakage violations              = 0
maturity-rule violations                = 0
```

## Seven-day descriptive evidence

These are raw temporal diagnostics, not calibrated targets.

| Split | Rows | 7d usable | MFE P50 | MAE P50 | +4% hit rate | +10% hit rate |
|---|---:|---:|---:|---:|---:|---:|
| Development 2024 | 100 | 95 | 8.18% | -5.43% | 72.63% | 45.26% |
| Validation 2025 | 157 | 155 | 7.87% | -7.65% | 76.13% | 36.77% |
| Holdout early-2026 | 43 | 41 | 7.14% | -6.52% | 73.17% | 21.95% |
| OOS recent-2026 | 23 | 21 | 11.26% | -2.92% | 85.71% | 57.14% |

The temporal variation is material, especially for +10% incidence. This is one
reason A3.2 must preserve temporal validation rather than fitting one pooled
global distribution and treating it as stationary.

Small OOS sample size also means the recent-2026 percentages must not be
treated as stable estimates by themselves.

## Strategy/Profile temporal support

H7 does not treat every observed H4 cell as equally calibratable.

| Lane / Strategy / Profile | 2024 Dev | 2025 Val | Early-26 Holdout | Recent-26 OOS | Support |
|---|---:|---:|---:|---:|---|
| FAST / PULLBACK / PULLBACK_EXPANSION | 78 | 120 | 33 | 19 | MULTI_SPLIT |
| MEDIUM / PULLBACK / PULLBACK_EXPANSION | 14 | 27 | 8 | 2 | MULTI_SPLIT |
| FAST / BREAKOUT / FAST_EXPLOSIVE | 4 | 8 | 2 | 1 | MULTI_SPLIT, LOW N |
| FAST / BREAKOUT / SWING_EXPANSION | 2 | 0 | 0 | 1 | LIMITED |
| MEDIUM / BREAKOUT / SWING_EXPANSION | 1 | 2 | 0 | 0 | LIMITED |
| SWING / MOMENTUM / SWING_EXPANSION | 1 | 0 | 0 | 0 | DEVELOPMENT_ONLY |

Consequences for A3.2:

- no standalone calibration may be forced for a DEVELOPMENT_ONLY cell;
- LIMITED cells require broader hierarchical/fallback evidence or must remain
  PRECALIBRATION;
- even cells represented in multiple splits must retain support counts and
  temporal validation diagnostics;
- no result may be promoted solely because a development-period fit is strong.

## Frozen natural Forward A2 snapshot

Forward A2 is live and incrementally refreshed, so H7 freezes the exact bytes
used for this validation run:

```text
rows = 243

first decision =
2026-09-24T02:44:10.996705Z

last decision =
2026-09-26T04:10:45.774459Z

snapshot SHA256 =
0df92f9825a6391a256f108848c2620523fe61cb6498af3552f7c276c2a9cde3
```

Maturity at the frozen snapshot:

| Horizon | Mature complete | Partial | MFE P50 | MAE P50 |
|---|---:|---:|---:|---:|
| 1h | 238 | 5 | 1.69% | -0.37% |
| 3h | 233 | 10 | 2.64% | -0.65% |
| 6h | 211 | 32 | 3.30% | -1.16% |
| 12h | 191 | 52 | 4.55% | -1.61% |
| 24h | 123 | 120 | 5.66% | -2.39% |
| 48h | 10 | 233 | 7.64% | -2.20% |
| 72h | 0 | 243 | N/A | N/A |
| 5d | 0 | 243 | N/A | N/A |
| 7d | 0 | 243 | N/A | N/A |

Therefore natural Forward A2 can currently validate shorter horizons, but must
not be used yet to claim 72h/5d/7d forward validation.

## Reproducibility

H7 saves:

```text
assignment.jsonl
forward_a2_snapshot.jsonl
summary.json
manifest.json
H7_PHASE_A_CLOSEOUT_RECEIPT.txt
```

The Forward A2 snapshot is byte-exact and its saved hash matches the source
snapshot consumed by the H7 run.

Artifact provenance:

```text
SOURCE_GIT_SHA =
d0fe49479ba4f5a13fb4da886324fe95b638357d

H7 script SHA256 =
490bd06e252b5774dcf0d667bdf5c6fafd19b59cee6c0a8a0c2e25516313a8e5

H6 dataset SHA256 =
8b22e9362681c1f7268b9e956ddc83f567c98b246ebd9b80824e4a43c1e2c09d

Forward A2 frozen snapshot SHA256 =
0df92f9825a6391a256f108848c2620523fe61cb6498af3552f7c276c2a9cde3

summary SHA256 =
2ba6f588221da1212753a16f36f2639668c9b32ae9fff3994f801e6a4fe48293

manifest SHA256 =
b8b01b1c9584ab45cfa349ad6410fa81ebc83cc261d9427f28525c1ae0f8f2ec

assignment file SHA256 =
9f04ab9c69b6f60e3f05db701bfa31b60dd9c6937e8448017c27f66ff9ed7263

closeout receipt SHA256 =
39739e9dae9ea3f292d6b181e35b496baf8403dec92d8ca0e2b9569e62474435
```

Runtime research directory:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_h7_temporal_validation_v1
```

## Binance verification

The official Binance Spot API and Binance public-data repositories were
rechecked before H7. H7 itself does not fetch new market data; it consumes H6
and the active Forward A2 dataset, both of which use the previously verified
Binance Spot data contracts.

## Safety

```text
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
AUTOMATIC_PROMOTION=false
CALIBRATION_PERFORMED=false
READY_MUTATION=false
PAPER_MUTATION=false
TELEGRAM_MUTATION=false
BE_MUTATION=false
LIVE_ORDER_CHANGE=false
```

No scheduler is installed for H7.

## Next phase

H7 is closed.

```text
A3.2 CALIBRATED EXPECTED MOVE
= READY_WITH_SUPPORT_AWARE_CELL_POLICY
```

Expected Move remains `PRECALIBRATION` until A3.2 explicitly fits development
data, checks 2025 validation, early-2026 holdout, recent-2026 OOS, and then
monitors the natural Forward A2 cohort at horizons that are actually mature.
