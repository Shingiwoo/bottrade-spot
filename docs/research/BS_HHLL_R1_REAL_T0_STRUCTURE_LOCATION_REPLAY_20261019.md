# R1 — Perbaikan Urutan S6–S9: Replay Struktur Real-Market pada T0 READY

**Tanggal:** 19 Oktober 2026 WIB
**Status:** *R1_RESEARCH_DIAGNOSTIC_ONLY / S6_S7_REAL_MARKET_REPLAY_DONE / EVENT_PRODUCER_PARITY_PENDING / NO_GO_PRODUCTION*.
**Change ID:** `BS_HHLL_R1_REAL_T0_GEOMETRY_LOCATION_GAP_REPAIR_20261019`.
**Branch base:** Draft PR #1257 S9 HEAD `a87f6045c331144aaa6edfc72a6d2d0eef6d6758`. This correction deliberately does **not** start S10, does not change the main production branch, and is stacked on the earlier draft research PRs S2–S9.

## Kesalahan urutan yang dikoreksi

S6 geometry classifier sudah ada tetapi baru lolos fixture sintetis. S7 lokasi dan event juga hanya diuji sintetis. S8 empat sinyal dan S9 30 sinyal mengukur first-hit harga **tanpa lebih dahulu menerapkan S6/S7 pada T0 yang sebenarnya**. Karena itu S9 tidak pernah mengukur efektivitas struktur horizontal/ascending/descending dan tidak boleh dianggap validasi penyebab SL-first.

**Perbaikan R1** menjalankan urutan sumber yang seharusnya: `immutable BS READY identity → Binance Spot 15m/5m fully CLOSED as-of T0 → S3 Pine HHLL5x5 (partial parity) → S6 observed coin geometry with three explicit research profiles → original BS active ATR-zone from the plan's existing qualification receipt → S7 read-only location WITHOUT invented event receipt → diagnostic status`.

Tidak ada perbandingan hasil SL/TP1 di dalam fungsi R1. Hasil S8/S9 hanya dipakai untuk **mengunci identitas cohort**, bukan sebagai fitur, parameter, label regime, atau masukan klasifikasi. Macro BTC/USDT.D tetap referensi pemilik existing. Tidak ada BACKFILL READY.

## Sumber dan kontrak kausal

- Sumber plan: registry asli **read-only** VPS `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_canonical_bs_plan_ready_v1/latest.json`. Semua 4 ID kontrol S8 dan 30 ID manifest pra-outcome S9 exact `signal_id + generation_id + opportunity_id + plan_hash` cocok; bukan join berdasar simbol atau outcome.
- Input publik: official Binance Spot `GET /api/v3/klines`, `https://data-api.binance.vision` sesuai dokumentasi `https://developers.binance.com/en/docs/products/spot/rest-api`. Timeframe 15m+5m, `endTime` original READY, `limit=1000`; **hanya `close_time <= READY`**, bar berurutan dan tidak berlubang. Future or unclosed candle excluded sebelum HHLL. Dalam receipt setiap bar sumber dipin dengan SHA256 payload.
- HHLL: `research/tv_hhll_5x5_pine_state_comparator_v2.py` S3. Pivot `pivot_time` terikat candle wick dan `available_at` pada **fifth-right bar close**. Comparator masih menggunakan `ASSUMED_LAST_IN_PLATEAU_NOT_TV_VERIFIED`; **bukan** parity-certified terhadap ekspor Pine TradingView operator, sebagaimana XFAIL S2.
- Geometry: `research/bs_coin_structure_regime_s6.py`. Upper/lower lines least-squares dari tiga pivot terkonfirmasi terbaru per sisi; min 3 independent per boundary. Tiga **profil sensitivitas eksperimental**, tidak dikalibrasi pada outcome atau diotorisasi pada produksi:

| Profile | Flat slope % per 15m bar | Parallel slope delta | Max fit residual % | Min width % |
|---|---:|---:|---:|---:|
| TIGHT | 0.02 | 0.02 | 0.50 | 0.50 |
| MID | 0.03 | 0.04 | 0.80 | 0.40 |
| WIDE | 0.04 | 0.06 | 1.20 | 0.25 |

Semua thresholds adalah **hipotesis riset**, bukan ambang optimal atau default investasi. Hasil label yang berubah sesuai profile merupakan ketidakstabilan yang wajib diukur, bukan kesempatan memilih parameter post hoc.

- Zona kanonis **bukan** label S1/R1 comparator: `plan.qualification.active_resistance_gate.nearest_resistance` dan `accepted_support` (jika ada); `market_data_as_of`, `policy`, zone `available_at/origin_at`, ACTIVE status, dan generation dari plan diperiksa agar tidak dipakai jika future. Jangan menyamakan supported role-reversal **state string** dengan event BOS/CHoCH yang bukti parent/child closed-bar-nya sudah direkonstruksi.
- S7 `evaluate_location_setup` dipanggil dengan **`event_receipts=[]`** secara sengaja; original event owner receipts belum didapat/dirakit menjadi kronologi independen yang dapat diuji. Output S7 `WAIT_SOURCE_EVIDENCE_RESEARCH_ONLY` tidak sama dengan sinyal historis seharusnya WAIT. Ini *missing-evidence tag*, bukan analisis perubahan keputusan atau hard-block.

## Hasil nyata pada 34 sinyal (4 S8 + 30 S9)

Semua **34/34 source as-of replay berhasil**, original BS active-zone receipt memiliki timestamp causal dan generation exact. Tidak ada forward first-hit, realized PnL atau lookahead yang digunakan dalam classifier. S6 MID memberikan:

| Regime 15m | Count |
|---|---:|
| HORIZONTAL_RANGE | 4 |
| ASCENDING_CHANNEL | 1 |
| DESCENDING_CHANNEL | 1 |
| DESCENDING_TREND | 3 |
| DESCENDING_TRIANGLE | 1 |
| UNKNOWN | **24** |

Tidak ada ASCENDING_TREND, ASCENDING_TRIANGLE, SYMMETRICAL_COMPRESSION atau EXPANDING_STRUCTURE yang lulus profil MID pada cohort ini; **ini tidak berarti pola-pola tersebut tidak ada di pasar**, hanya tidak terbukti oleh model, sampling, dan asumsi ini. Dari 24 UNKNOWN: **17 POOR_ANCHOR_FIT**, **5 INVALID_CROSSED_OR_DEGENERATE_GEOMETRY**, **2 VALID_ANCHORS_UNRESOLVED_GEOMETRIC_CLASS**. Hasil profil TIGHT: 31 UNKNOWN, WIDE: 19 UNKNOWN; **22/34** stabil identik di ketiga profil, tidak semuanya merupakan label valid. Jangan mengoptimalkan threshold memakai S9 outcome yang sudah diketahui.

**Lokasi terhadap zona BS asli, menggunakan harga 5m closed pada T0:** AT_RESISTANCE 13, MID_RANGE 7, AT_SUPPORT 5, NEAR_SUPPORT 4, BREAKOUT_BELOW 1, UNCONFIRMED 4. **29/34 TP1** lebih tinggi dari resistance terdekat yang ada pada receipt zona BS ketika harga masih di bawahnya; **3** tidak memiliki resistance finite di atas, dan **2** TP1 berada pada/di bawah resistance. Ini diagnostik jarak/rintangan target—**bukan 29 sinyal buruk atau veto**. GMX TP1-first juga termasuk kasus barrier-before-TP1; menambah blanket room hard gate akan berisiko menyingkirkan kontrol positif.

**Empat kasus wajib pada profil MID:** GMX UNKNOWN (crossed/degenerate, lokasi UNCONFIRMED); GTC UNKNOWN (poor anchor fit, AT_SUPPORT); AMP UNKNOWN (crossed geometry, NEAR_SUPPORT); EDU UNKNOWN (crossed geometry, NEAR_SUPPORT). Tidak boleh diberi paksa label horizontal/ascending/descending hanya agar analisis tampak selesai. Pada 34 observasi, hasil S7 adalah **29 WAIT_SOURCE_EVIDENCE_RESEARCH_ONLY** dan **5 LONG_COUNTERTREND_NOT_AUTHORIZED** sebagai *label observasional*, **tidak** menimpa READY historis. Karena event receipts tidak tersedia, seluruh 34 `setup_family_observed=None`, `event_receipt_count=0`.

## Bukti yang tersedia dan belum

**Dilakukan saat sesi koreksi:** real 15m/5m closed market source replay untuk 34 exact plans; 5-right pivot confirmation; 3-profile sensitivity; geometri slope/width/residual; candle T0; original active S/R zone with availability clock and source policy; per-coin location plus TP1 relation to real BS resistance, committed compact source digests, failing/no-lookahead tests; dokumentasi. Original S8/S9 level-price outcomes tetap tidak disentuh.

**BELUM:** exact TradingView Pine export label/price/tie/timing parity, reconstruct independent owner `BOS/CHOCH/RECLAIM/RETEST_HOLD` receipt chain from archived original BS producer at T0, S4 1h provisional parent source across 5m/15m, role reversal timeline proof, S5 exact TV HiLo20/tick and TL20 parity, full non-READY opportunity universe and recall/missed leaders, counterfactual S7 vs original and fee/fill economic benefit, forward PAPER. Tidak menghitung jumlah UNKNOWN sebagai FAIL trading. Jangan menurunkan 29 missing-event “WAIT” dari fungsi S7 menjadi target ekonomi (itu akan menciptakan false rejects tanpa bukti).

## Artefak, pengujian, reproduksi, rollback

- `research/bs_real_market_structure_t0_replay_r1.py`: pure as-of HHLL→S6→S7 adapter with strict provenance; never reads future outcome JSON.
- `research/run_real_market_structure_t0_replay_r1.py`: one-time public-market read-only reproducible runner for exact 34 original IDs; **jalankan hanya di checkout riset terisolasi**, tidak menulis root produksi.
- `research/fixtures/bs_t0_real_market_structure_replay_r1_20261019.json`: SHA-protected index with two fixed 17-row chunks, `...part1...` and `...part2...`; each row includes exact ID, last closed 15m/5m timestamp, S3 parity status, S6 sensitivity category and MID slopes/width/residual/anchor timestamps, owner-zone location, barrier observation, source kline SHA256. Raw full kline arrays not committed: use public API to reproduce. No first-hit/outcome or private exchange data embedded.
- `tests/test_bs_real_market_structure_replay_r1_20261019.py`: real data 34 exact IDs, 3-profiles, no future prices, event missing, archived zone clock, S7 no READY authority, split part SHA-tamper checks.
- CLI reproduce: from isolated research repo root, `PYTHONPATH=/home/coin_screener_v4_0_0_rc1_1/.venv/lib/python3.14/site-packages:. /home/sentinelx-bot-worktrees/.venv-pr121/bin/python research/run_real_market_structure_t0_replay_r1.py all`. This performs fresh Binance public read and regenerates as-of receipt/checksums, but source data revisions may change digests.
- Required validation `pytest` focused S2–S9 plus R1, `git diff --check`, canonical governance/mandatory PR manifest, documentation sync. Exact final PR QA recorded separately.

**Safeguard:** Original S9 baseline 19 SL-first / 10 TP1-first / 1 neither remains baseline only. No S10 GO, no PROD patch/qualification/READY/SL/TP, PAPER, Telegram, BE, LIVE order, service, timer, macro mutation or root access. Rollback: close draft R1 stacked PR; runtime unchanged. Next remediation stage must **complete exact original BS event source receipts and Pine tie parity** at the 34 T0 points, *then* run defensible challenger/positive-winner-retention holdout. Do not shortcut to production promotion.
