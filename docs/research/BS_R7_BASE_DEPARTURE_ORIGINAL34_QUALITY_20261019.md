# R7 — Audit 34 Sinyal READY: Kualitas Bukti Basing → Departure (Tanpa Sertifikasi Demand)

**Tanggal:** 19 Oktober 2026 WIB
**Change ID:** `BS_R7_ORIGINAL34_BASE_DEPARTURE_QUALITY_AUDIT_20261019`
**Stacked base:** R6 draft PR #1276, SHA `1ab4461a337fa1a5a7bd5629817c78a020dacc02`.
**Scope lock:** Melanjutkan kekurangan R6 **hanya** mengenai Basing Area, asal kandidat Demand Zone, sumber support BS dan Entry–SL. Tiga jenis ranging R4 tetap opsional dan `NO_VALID_RANGE` tidak menjadi bloker. Tidak mengubah strategi/macro/SL/TP, tidak membuat owner baru.

## Definisi bukti (SOP dan sumber)

SOP utama user `SOP-ANALISIS-CRYPTO-v2.1.md` mengharuskan Technical/SMC dan source Binance yang valid; istilah demand/supply dan base tidak boleh disimpulkan hanya dari batas Entry–SL. R6 membentuk **hipotesis** base 5m→1m dengan minimal dua low separated, base-width relatif 20 prior true range, closed bullish departure maksimum tiga bar kemudian, quote-volume relatif 20 bar terdahulu, serta menguji invalidasi close di bawah base sebelum READY. **OHLCV + quote volume bukan bukti agresor-buy flow, absorption atau institutional demand**. Dokumentasi Binance Spot General REST API `https://developers.binance.com/en/docs/products/spot/rest-api` memuat public market data base `data-api.binance.vision`, `endTime` dan urutan timestamp. R7 memakai endpoint publik `GET /api/v3/klines`, **bukan futures/private user data**.

R7 mempertahankan persis tiga hipotesis R6 yang **belum dikalibrasi**: TIGHT (3 base bars; 1.5× range/TR; 1.2× price departure/TR; 1.8× quote vol), MID (3; 2.0×; 0.8×; 1.3×), WIDE (5; 2.5×; 0.5×; 1.1×). R7 tidak memilih profil yang memberi kandidat tertinggi. Tidak ada ambang umur `stale` baru. Tiga profil *sensitivity* bukan final strategi.

## Pembekuan input, kausalitas, dan keutuhan sumber

- Cohort **tetap 34 exact immutable FAST READY** dari manifest R5: 4 sumber S8 (GMX/GTC/AMP/EDU) + 30 locked S9. Tidak mengganti anggota, waktu READY, generation, opportunity, plan hash, Entry atau SL, dan **tidak mengakses hasil first-hit, realized PnL atau stop/target di masa depan**.
- Setiap sinyal meminta **Spot 5m dan 1m** Binance public OHLCV `endTime = original READY`, `limit=1000`, hanya candle `closeTime<=READY` yang dihitung. Source baru diverifikasi `generation_id`, kontinuitas timestamp, closed candle, kuantitas `quote_volume`, last closed time dan SHA-256 exact raw public response.
- **Empat sumber R6** diuji SHA-256: GMX/GTC/AMP/EDU payload 5m/1m **identik** dengan R6; tidak ada drift. Dua set receipt 17-row dipin hash per-part; loader independen menolak tampering hash, kolom siap-trading, perubahan exact Entry/SL dan candle masa depan.
- R7 memakai paket R5 lama bukan ulang membaca mutable registry VPS; produksi tetap **read-only**. Tidak memakai 34 hasil S9 yang sudah dikenal sebagai label training. Cohort ini **BUKAN holdout independen outcome-blind**, karena anggota dan trade outcomes telah dikenal dari pekerjaan terdahulu. Hasil hanya *audit prevalensi kandidat yang muncul oleh metode R6*.

## Hasil real-data 34/34

| Bukti hipotesis | TIGHT | MID | WIDE |
|---|---:|---:|---:|
| Kandidat **base → bullish departure** | **22** | **32** | **33** |
| Base tanpa departure memenuhi hipotesis | 2 | 1 | 1 |
| Tidak ada kandidat base | **10** | **1** | **0** |
| Kandidat base yang overlap support owner BS | 4 | **9** | 10 |
| Kandidat base **tidak** overlap support owner BS | 17 | **21** | 21 |
| Tanpa support pembanding | 3 | 3 | 3 |
| Overlap support **dan** Entry di atas base **dan** SL di bawah base | 2 | **5** | 2 |
| Stop berada **di dalam** base kandidat | 2 | 2 | 6 |
| Kandidat departure lain yang terinvalidasi sebelum T0 (jumlah observasi, bisa lebih dari 1/sinyal) | 10 | 30 | 40 |
| Sinyal dengan sekurangnya satu invalidasi sebelumnya | 7 | **13** | 19 |
| Median umur bukti pada READY, menit | 39,44 | **27,60** | 21,88 |
| Demand Zone *certified* | **0** | **0** | **0** |

Pada MID ada **32 kandidat departure, namun hanya lima yang memenuhi ketiga hubungan spasial sekaligus** (overlap support existing, Entry di atas dan SL di bawah base). Ini bukan lima “lulus” atau sinyal BUY: kriteria spasial tersebut bukan syarat SOP normatif dan tidak menjamin flow/age relevan. Jumlah 32/34 memperlihatkan banyaknya pola yang bisa muncul ketika memindai banyak window; jangan memakai rasio tinggi sebagai akurasi/keunggulan strategi.

**Negative real controls dan false claims:** pada MID, `PDDBUSDT` exact `BSP-5c1dabd97bd877ec985adea5` tidak mempunyai kandidat base; satu kasus lain hanya ongoing base tanpa departure. Profile TIGHT **10 no-base** vs MID **1** membuktikan sensitivitas definisi. MID juga mengobservasi **30 kandidat departure historis** yang sudah tertolak karena harga closed kemudian melewati base low pada **13 sinyal**. Kandidat yang terinvalidasi **tidak dipromosikan** menjadi *active candidate*. Bukti ini menunjukkan kualitas base/departure R6 masih lemah dan bahwa **tidak adanya base bukan blokir entry**.

## Implikasi terhadap empat contoh gambar

- **GMX:** kandidat 5m departure R6 ±143 menit sebelum READY, original gate tidak mempunyai accepted-support yang dapat dibandingkan; sekalipun Entry di atas dan SL di bawah base historis, itu **tidak** mengubah risk band menjadi Demand Zone valid.
- **GTC:** kandidat lokal 1m ±0.6 menit sebelum READY, tetapi harga Entry dan SL **keduanya di bawah** base kandidat; overlap dengan original support tidak memperbaiki hubungan risiko tersebut.
- **AMP:** kandidat 5m ±57 menit, Entry di atas dan SL di bawah base, **tidak overlap** dengan original BS accepted support; tidak disamakan dengan demand owner.
- **EDU:** kandidat 5m ±18 menit, original SL berada **di dalam** base, tetapi sumber BS accepted support tidak overlap; hanya status diagnostik, **bukan rekomendasi pelebaran SL**.

## Artefak dan tes

- `research/run_bs_34_closed_base_r7.py` melakukan replay tetap 34 kasus dan menyimpan per-profile kandidat, evidence age, bar yang terinvalidasi, posisi risiko, hash publik dan kebijakan tanpa otoritas.
- `research/bs_r7_base_quality_audit.py` membaca dua bagian immutable receipt, melakukan validasi exact ID / stop / generation / T0 / sha256 / source, dan menghasilkan **jumlah bukti** per profil tanpa outcome.
- `research/fixtures/bs_r7_original34_base_departure_index_20261019.json` manifest source hash, ringkasan sensitivitas, dan pointer ke dua chunk tetap 17+17, masing-masing di-hash.
- `tests/test_bs_34_base_quality_r7_20261019.py` menguji kontrak 34 sumber, konsistensi empat kontrol R6, profile sensitivity, support mismatch, negative example, invalidation, age, tamper hash, freeze stop, future source leak, dan ketiadaan trade authority.
- Tests R6 dan stack riset sebelumnya diregresi pada exact final Git SHA PR ini.

## Belum selesai, jangan lakukan premature promotion

1. **Belum demand terbukti:** candle OHLCV dan quote volume tidak membuktikan origin pembelian agresif, demand absorption, order flow atau kualitas demand institusional.
2. **Belum basing disertifikasi:** threshold 3/5 candle dan window 90 candle masih arbitrer. Banyak window diuji per sinyal; perlu negative controls lebih besar dan label operator *as-of* independen.
3. **Belum sampel pembanding non-READY:** cohort hanya READY, tidak mengukur false positive di WAIT/SKIP atau missed winners.
4. **Belum pengaruh ekonomi:** tidak mengoptimasi hasil berdasarkan SL_FIRST/TP1_FIRST, belum uji cost/fees/fill, atau kemampuan menjaga kasus positif GMX.
5. **Belum forward validation:** tidak ada bukti out-of-sample dan belum ada persetujuan mengubah canonical entry/stop.

**Governance:** `CANONICAL_BEHAVIOR_CHANGE=NO`, `READY/PAPER/TELEGRAM/BE/LIVE_ORDER_CHANGE=NO`, tidak mengubah SL/TP, tidak memasang timer/service, tidak menulis/deploy produksi. Close draft R7 untuk rollback. S10 production remains **NO-GO**. Lanjutkan spesifik kualitas definisi base/demand, bukan lompat ke perubahan strategi.
