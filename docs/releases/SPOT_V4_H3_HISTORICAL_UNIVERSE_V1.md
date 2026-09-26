# Spot V4 H3 Historical Universe Reconstruction V1

Status: **IMPLEMENTED — Phase-A validation pending runtime full reconstruction**

Date: 2026-09-26

## Scope

H3 reconstructs the historical Phase-A universe strictly from H2.3 derived
Binance Spot Parquet. It does **not** query or reuse the current Spot pair list
for historical timestamps.

Frozen cohort:

- BTCUSDT
- ETHUSDT
- SOLUSDT
- XRPUSDT
- BNBUSDT
- DOGEUSDT
- PEPEUSDT
- ADAUSDT
- TRXUSDT
- AVAXUSDT

Phase B / 40-symbol expansion remains deferred.

## Causal boundary

The unit of reconstruction is one **closed 1H timestamp**. For every timestamp
and Phase-A symbol the artifact records:

- whether historical market data existed at that timestamp;
- exact 1H source cutoff;
- 1H / 4H / 24H return;
- 1H and rolling 24H quote volume;
- 1H rVol against the prior 20 completed 1H bars;
- BTC 1H / 4H / 24H returns and a return-only historical regime;
- coin relative strength versus BTC at 1H / 4H / 24H;
- Phase-A breadth;
- historical gainer/loser ranks and old-rank-minus-new-rank deltas;
- a Phase-A historical Fresh Rotation reconstruction.

All source candles satisfy:

```text
source close_time <= snapshot_at
```

Future candles and outcome data are not read.

## Universe and rank semantics

BTC is a reference asset and is excluded from alt gainer/loser ranks, matching
the current Market Mover role of BTC as reference.

Historical ranks are explicitly labelled:

```text
universe_scope     = PHASE_A_TOP10
full_market_parity = false
```

Therefore these ranks are suitable for Phase-A causal replay/calibration only.
They are not claims about the historical rank across every Binance Spot pair.

Rank-delta semantics remain:

```text
OLD_RANK - NEW_RANK
positive = strengthened
negative = weakened
```

## Fresh Rotation reconstruction

H3 uses the current Fresh Rotation threshold/score semantics where those inputs
exist in H2.3: 24H freshness/liquidity, D1/4H structure, BTC-relative strength,
1H flow, volume acceleration, taker-buy ratio and structural score.

Historical reconstruction uses only completed local candles and is labelled:

```text
CLOSED_BAR_PHASE_A_APPROXIMATION_V1
fresh_rotation_full_market_parity = false
```

It must not be confused with a full historical recreation of the live
hundreds-symbol Binance universe.

## USDT.D

Historical Phase A has no trusted point-in-time USDT.D archive.

Contract:

```text
usdt_d_state        = NOT_AVAILABLE
usdt_d_available    = false
usdt_d_gate_applied = false
```

Missing USDT.D never blocks H3.

## Output

Default output:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_h3_historical_universe_v1/
├── h3_phase_a_2024.parquet
├── h3_phase_a_2025.parquet
├── h3_phase_a_2026.parquet
└── manifest.json
```

The manifest freezes source scope, artifact hashes, timeline, counts, safety
flags and the explicit Phase-A-only limitation.

## Safety

```text
decision_authority = NONE
execution_effect   = NONE
ready_mutation     = false
paper_mutation     = false
telegram_mutation  = false
be_mutation        = false
live_order_change  = false
```

No scheduler is installed by H3 V1. It is a manual/bounded historical research
job.

## Validation sequence

1. Pure unit tests.
2. Dry-run against the frozen cohort.
3. Bounded one-week runtime reconstruction.
4. Inspect Parquet/manifest and verify no future cutoff.
5. Full Phase-A reconstruction.
6. Freeze receipt and only then mark H3 **COMPLETE**.
7. H4 may start only after H3 closeout.

## Relationship to H4/H5

H3 provides historical universe/context evidence only. It does not create
historical trade decisions. H4 will consume data no newer than timestamp t to
build HISTORICAL_CAUSAL_ANCHOR. H5 must still prove logical truncation and
physical truncation produce identical decisions before historical A2 outcomes
are trusted.
