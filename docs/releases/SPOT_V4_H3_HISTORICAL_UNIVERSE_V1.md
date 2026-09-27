# Spot V4 H3 Historical Universe Reconstruction V1

Status: **PHASE_A_COMPLETE — full reconstruction PASS**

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


## Phase-A closeout evidence

Full reconstruction was executed from the Git branch implementation and passed:

```text
snapshots                  = 23,952
symbols                    = 10
rows                       = 239,520
unique (timestamp,symbol)  = 239,520
duplicates                 = 0
future cutoff violations   = 0
market_data_available      = 239,520
symbol_existed             = 239,520
USDT.D policy violations   = 0
Fresh Rotation eligible    = 63,430
full_market_parity=true    = 0
```

Timeline:

```text
2024-01-01T00:59:59.999Z
→ 2026-09-24T23:59:59.999Z
```

Frozen artifacts:

```text
2024 rows 87,840
sha256 4640ae0b614d8ffe4eae9ed3709ddd2bd51177164cc33b3d8b2225c886dfbc9b

2025 rows 87,600
sha256 cc6d0f60da14cd3c826c4b026e2d57493f278eaf00754d820dc0fcdd9c628c92

2026 rows 64,080
sha256 59e8da003ef4f3e61a4e8e9f42780408b67a55a628cc85888c7fe1cadedd2636
```

Runtime evidence directory:

```text
/home/coin_screener_v4_0_0_rc1_1/research/
spot_v4_h3_historical_universe_v1/full_phase_a/
```

The result is explicitly **Phase-A causal reconstruction**, not full-market
production parity. Phase B remains deferred. H4 is now the next roadmap step.


## Runtime deployment closeout

Exact Git-first research deployment:

```text
DEPLOYED_GIT_SHA=
7e60937c6b1b969ef9ba0fbe8b64c6decba17023

SOURCE_SHA256=
4a8476c0a38af389a01ed876c62fc7e5c9e3993db89f2af67b9999d5817074ac

RUNTIME_SHA256=
4a8476c0a38af389a01ed876c62fc7e5c9e3993db89f2af67b9999d5817074ac

RUNTIME_HASH_PARITY=PASS
POSTDEPLOY_SMOKE=PASS
SCHEDULER_INSTALLED=false
```

Runtime source:

```text
/home/coin_screener_v4_0_0_rc1_1/app/scripts/
spot_v4_h3_historical_universe_v1.py
```

Receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/
spot_v4_h3_historical_universe_v1/deployment_receipt.txt
```

No canonical service restart was required. H3 remains research-only and has no
decision or execution authority.


---

## Phase-B 40 extension — 2026-09-27

H3 V1 now accepts the exact frozen Phase-B 40 cohort while retaining the
legacy Phase-A Top-10 behavior.

Phase-B contract:

```text
phase = PHASE_B_TOTAL40
symbol_count = 40
BTC = reference asset
ranked alt universe = 39 symbols
full_market_parity = false
current_pairlist_used = false
current_exchangeinfo_used = false
Fresh Rotation = CLOSED_BAR_PHASE_B_40_APPROXIMATION_V1
```

The 40-symbol universe remains a frozen research cohort, not a claim of full
historical Binance Spot market parity.

A 1-week Phase-B pilot passed with 6,720 unique rows and zero future-cutoff
violations.

Full reconstruction is executed as yearly shards. 2025 and 2026 begin one
closed 1H snapshot before their target year so the first target snapshot keeps
causal prior-rank continuity. Overlap rows are never included in the final
merged target-year artifacts.

Expected final shape:

```text
snapshots = 23,952
symbols = 40
rows = 958,080
years = 2024, 2025, 2026
```

H3 remains research-only and does not auto-start H4.


---

## Phase-B 40 terminal closeout — 2026-09-27

Phase-B H3 is complete.

```text
status = PASS_PHASE_B_H3_COMPLETE
snapshot_count = 23,952
symbol_count = 40
row_count = 958,080
unique_snapshot_symbol_rows = 958,080
future_cutoff_violations = 0
```

Final artifact hashes:

```text
2024 26fc5a18ff48604d4713f0ce4457f00b33ddb4cf0cfd1e6793d63207809effa4
2025 22fcec76822f4b37716c2225f677bd260551d6b462a1eb56d3967cdb78f63299
2026 89bf78f2be96259ccda6010b78a2c5e91cbbfa26e682a16e421cf94ed1f0a883
manifest 769e2f5dd74d10e5577bb3b6ea6aa194c8815993361cf57d2c278633d59063ce
```

The 2025 and 2026 target-year first snapshots each retained prior 1H rank
evidence for all 39 alt symbols, proving the one-hour overlap preserved
rank-delta continuity across calendar boundaries.

The daemon/reboot continuation was retired after terminal validation. H4 may
now be adapted for the frozen Phase-B 40 universe, but is not started by H3.
