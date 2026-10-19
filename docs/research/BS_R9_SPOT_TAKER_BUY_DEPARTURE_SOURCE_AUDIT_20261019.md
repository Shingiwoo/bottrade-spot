# BS R9 — Spot Taker-Buy Share untuk Bukti Departure Basing/Demand (Riset, bukan Gate)

**Tanggal:** 19 Oktober 2026 WIB.
**Change ID:** `BS_R9_SPOT_TAKER_BUY_QUOTE_SHARE_SOURCE_AUDIT_20261019`
**Base:** R8 Draft PR #1281, SHA `7a79b14e8120c46e1e1c9018d68dfc9e5ce8ae74`.
**Owner:** `ENTRY_RESEARCH`, `RESEARCH_ONLY`, tidak mengganti owner kanonis/READY/SL/TP.

## 1. Koreksi yang dibahas dalam satu sesi

R6–R8 membuktikan **kandidat basing → bullish departure** pada candle tertutup 5M/1M banyak sekali muncul, bahkan pada **WAIT**. Volume keseluruhan candle belum menjelaskan apakah dorongan itu memiliki inisiatif pembelian. R9 memeriksa bukti yang lebih spesifik namun tetap terbatas: **taker-buy quote asset volume Binance Spot**, ditambatkan pada **candle departure pilihan R6** yang sudah tersedia sebelum cutoff T0 masing-masing.

Tidak memperbaiki BOS/CHoCH, tidak membuat additional ranging, tidak menerapkan threshold baru, tidak mengevaluasi profit, tidak mengganti entry atau posisi SL. Ranging horizontal/ascending/descending R4 tetap opsional. **NO_VALID_RANGE dan NO_BASE tidak menjadi bloker**.

### Sumber otoritatif Binance

Dokumentasi resmi Binance Spot `GET /api/v3/klines`: `https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market` menjelaskan tuple yang relevan:
- `[0]` open time; `[6]` close time, interval 1M/5M;
- `[5]` base asset volume;
- `[7]` **quote asset volume** total;
- `[8]` number of trades;
- `[9]` taker buy base asset volume;
- `[10]` **taker buy quote asset volume**.

**Pengukuran:** `taker_buy_quote_share = kline[10] / kline[7]`, `0 <= taker_buy_quote <= total_quote`. Juga hitung quote-weighted share 20 candle **sebelum** base, selama base, perubahan proporsinya pada departure, dan rasio quote volume departure terhadap rerata 20 candle sebelum base. Semua merupakan observasi *aggressor buy executed volume* pada Spot, **bukan** resting bid absorption, signed order-flow penuh, level-2 historis, order book imbalance, ataupun bukti Demand Zone kanonis. **Share di atas 50% hanya pemotongan deskriptif, bukan threshold trading/validasi demand**.

## 2. Source/causality lock

Paket data asli yang **sudah dibekukan**:
- R7 `research/fixtures/bs_r7_original34_base_departure_index_20261019.json`: 34 FAST canonical original READY, identitas `signal_id+generation_id+opportunity_id+plan_hash`, entry/SL tetap frozen, T0 READY asli.
- R8 `research/fixtures/bs_r8_nonready_fast_wait_base_index_20261019.json`: 14 exact FAST WAIT asli `generation_id+opportunity_id`, status 13 WAIT_ENTRY_POLICY dan 1 WAIT_EXECUTION_READINESS. Memiliki **dua cutoff berbeda**: `SOURCE_FROZEN_EVIDENCE` dan `WAIT_DECISION`; bukan plan READY dan **tidak memiliki Entry–SL sumber R5**.
- `HYPOTHESIS_MID_UNCALIBRATED` adalah **profil R6 yang sudah dibekukan sebelum pemeriksaan taker-volume R9**. R9 tidak memilih ulang kandidiat berdasarkan persentase taker-buy atau trade outcome. TIGHT/WIDE tetap sensitivitas R7/R8, **R9 tidak mengubah ketiganya**.
- Untuk kandidat MID yang mempunyai `departure_closed_at`, R9 mengambil **hanya TF sumber yang dipilih sebelumnya (5M/1M)**, publik Spot `https://data-api.binance.vision/api/v3/klines?symbol=...&interval=...&endTime=T0&limit=1000`. Tiap raw response wajib identik SHA-256 dengan sumber yang telah disimpan R7/R8; **jika drift, fail closed**. Candle after cutoff tidak dipakai, candle tepat departure harus ada, dan 20 bar sebelum base harus tersedia. Tidak mengambil harga sesudah READY/WAIT untuk hasil trade.
- Dua bagian source receipt 31+31 row dan SHA-256 index; loader independen mencocokkan semua 62 referen dengan R7/R8 original IDs/cutoff/source hashes. Ini adalah **62 observasi cutoff**, bukan 62 sinyal independen. Hanya **48 ID unik** (34 READY + 14 WAIT); 14 WAIT memiliki dua observasi waktu berbeda.

## 3. Hasil source-based (tidak dibenarkan untuk threshold gate)

| Kelompok T0 | Record | Departure MID terverifikasi | Taker-buy share > 50% | Median taker-buy share | Median delta terhadap 20 candle pra-base |
|---|---:|---:|---:|---:|---:|
| Original READY T0 | 34 | **32** | **26/32** | **74,4629%** | +16,2892 poin persentase |
| Original FAST WAIT pada frozen-evidence T0 | 14 | **12** | **11/12** | **80,9297%** | +12,9167 poin persentase |
| Original FAST WAIT pada WAIT decision T0 | 14 | **10** | **9/10** | **74,4386%** | +23,9356 poin persentase |

**Total:** 62 snapshot/cutoff observations, 54 verified taker-volume departure candles, 8 snapshot tidak mempunyai selected departure candle (jangan disebut volume turun atau nol). **Tidak ada source drift**: semua 54 response SHA sama dengan R7/R8.

**Empat original READY (exact locked IDs):**
- GMX `BSP-47384c0a662558797f5c88c8`: **75,519546%** pada departure (R7 candidate sekitar 143 menit sebelum READY).
- GTC `BSP-d300b5f8c744c2858d2b5b99`: **86,941929%** pada departure; posisi base di atas original Entry–SL menurut R6.
- AMP `BSP-a5d12c5d728e2790c3c5620d`: **64,585602%**; base R6 berbeda/tidak overlap original support receipt R5.
- EDU `BSP-a8463610be2db89b46e48f7b`: **47,214453%**; original SL berada **dalam** base kandidat R6. Tidak boleh otomatis melebarkan SL.

## 4. Batasan dan keputusan

1. **R9 bukan uji akurasi atau demand certification.** Candle dengan taker-buy besar dapat muncul pada READY maupun WAIT dan masih tidak membuktikan resting bid absorption, retest yang bertahan, konsumsi liquidity, continuation hold, premium/discount atau room ke resistance.
2. **Seleksi bersyarat:** R9 hanya menghitung taker share untuk candle yang sudah dipilih sebagai bullish departure R6/R7/R8. Angka 74–81% adalah median **kondisional pada pola tersebut**, bukan rata-rata pasar dan tidak membuktikan kemampuan mendiskriminasi trade bagus.
3. **READY/WAIT tak comparable sebagai pasangan:** hari, generasi, status, strategi, timing, provenance STOP dan alasan WAIT berbeda; source WAIT bukan outcome rugi, siap entry maupun true negative. Tidak menghitung false-positive rate, recall, lift, profitability, real fills atau biaya.
4. **Kedekatan timestamp:** departure dapat jauh dari T0 (misalnya GMX), sehingga share taker-buy yang dahulu tinggi tidak berarti demand pada zona itu aktif ketika READY.
5. **Keterbatasan source:** Spot candle taker-buy quote volume merepresentasikan transaksi market-buy yang terisi di bursa saat itu, **tidak** menyediakan historical full order-book dan bid absorption. Flow yang sungguh sertifikatif memerlukan data independen/aggregate trades context/retained zone evidence, dan definisi operasional yang dinilai terpisah.
6. **Tidak ada gate baru:** jika `departure_taker_buy_quote_share<=0.5` atau `NO_BASE_CANDIDATE`, output hanya observasi yang bisa di-review bersama struktur lain. **Tidak otomatis BUY, WAIT, SKIP ataupun STOP adjustment.** Owner, TF 15M bias dan execution-candidate 5M/1M tetap existing; tiga ranging tidak diubah.

## 5. Artefak dan tes

- `research/bs_r9_spot_taker_buy_departure.py`: kalkulasi taker share Spot strict 12-field, quote ratio, 20-bar pra-base, as-of cutoff, source SHA match, stop/ready safety, dan loader receipt exact-source.
- `research/run_bs_r9_spot_taker_flow_audit.py`: runner 54 permintaan public Binance historical Kline saja, dua original cutoff WAIT dan READY original, reproducible hash; **tidak** mengakses user orders atau melakukan trade.
- `research/fixtures/bs_r9_source_matched_taker_flow_index_20261019.json`: manifest/source hashes/ringkasan.
- `research/fixtures/bs_r9_source_matched_taker_flow_part1_20261019.json`, `...part2...`: 31+31 original exact source observations, SHA-bound.
- `tests/test_bs_r9_spot_taker_departure_20261019.py`: positive/negative valid quote ratio, 1M/5M parity, quote bounds/NaN/malformed, gap/timeframe errors, fake source SHA, future cutoff, no selected closed departure, 62 packet real original IDs/cutoffs, four exact trades, no STOP/READY mutations, tamper hash.
- `CHANGELOG.md` wajib diperbarui sesuai kebijakan repo.

**Belum:** Demand Zone sah dengan orderbook/absorption atau support hold yang ditelaah independen; *genuine* matched FAST non-READY vs READY comparator, entry/SL economics, actual certified Pine/TradingView label parity, holdout/forward, audit keunikan price events tanpa kelebihan deteksi. R9 **NO-GO** produksi; rollback = tutup draft R9. Tidak deployment/restart VPS atau modifikasi READY/PAPER/Telegram/BE/LIVE.
