# BS R11 — Semua Kandidat Base→Departure (Termasuk yang Sudah Invalid), Tanpa Survivor Bias R6

**Tanggal:** 19 Oktober 2026 WIB
**Change ID:** `BS_R11_ALL_ORIGINAL_BASE_DEPARTURES_NO_SURVIVOR_FILTER_20261019`
**Source Git base:** R10 draft PR #1289 exact `25498f64a708fe7f75e2306d984d8cb31a843fbe`.
**Owner:** `ENTRY_RESEARCH` **RESEARCH_ONLY**, additive, tanpa otoritas entry atau risk.

## Lingkup yang dikunci user

Mengevaluasi **Support/Demand/Basing** berkaitan dengan zona Entry–SL tanpa menyamakan risk band dengan Demand Zone, tanpa mengharuskan ranging, serta tanpa melebar ke strategi lain. R10 mengaudit retest 54 *selected active* departure yang **sudah dipilih R6** sehingga tak ada close di bawah dasar base sampai T0 (karena filter R6). R11 menjawab celah seleksi tersebut: jalankan kembali detektor **R6 MID yang sama** pada **seluruh window eligible** dan sertakan kandidat yang **terinvalidasi sebelum cutoff**, bukan hanya 54 selected active.

**Batas all:** *all* berarti **seluruh R6 MID departure base variants pada jendela 90 candle closed terakhir**, di kedua TF FAST child **5M dan 1M** untuk masing-masing sumber T0. Ini **bukan** seluruh candle sejarah, bukan semua kombinasi profil TIGHT/WIDE, dan bukan semua peluang entry pasar. `NO_VALID_RANGE`, `NO_BASE`, invalidasi salah satu varian base, dan `NO_RETEST` **netral terhadap keputusan entry original**.

## Integritas sumber dan algoritme

1. Mengunci ulang 62 exact cutoff observations: **34 original FAST READY** (`signal_id+generation_id+opportunity_id+plan_hash+ready_at`) dan **14 original FAST WAIT** (`generation_id+opportunity_id`) masing-masing dua T0 terpisah (`SOURCE_FROZEN_EVIDENCE` dan `WAIT_DECISION`). Total **48 identity asli, 62 snapshot**, bukan 62 trades.
2. Re-fetch public Binance Spot `GET /api/v3/klines` `https://data-api.binance.vision` original **5M dan 1M**, `endTime=T0`, hanya completed candle dengan `close_time<=T0`. Source REST: `https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market`. Semua **124 raw Spot kline responses** diverifikasi SHA-256 harus sama dengan sumber masing-masing TF dalam immutable R7/R8; gapped, stale, unknown generation dan future candle ditolak.
3. Memakai `research/bs_closed_base_departure_r6.py::_slice_research` **tanpa menambah, menurunkan atau mengoptimasi ambang** profil `HYPOTHESIS_MID_UNCALIBRATED` (3 candle base, 2 low separated, lebar maksimum 2× median true range 20-bar pra-base, close departure > base atas + 0,8× median true range, quote volume minimal 1,3× median pra-base, departure dalam 3 bar). Original selected R6 cross-check dengan timestamp/anchor sebagai **parity test**, tidak dipakai untuk memfilter variant.
4. Untuk setiap varian base, periksa first CLOSE di bawah `base_bottom` **setelah** departure dan **sebelum** T0. Bandingkan identitas/timestamp first invalidation dengan hasil `_slice_research`. Catat jumlah post-departure wick retest dan candle setelah retest yang close di atas base—keduanya observasi, bukan sertifikasi.
5. **Deduplikasi transparan:** `base_anchor_variant` = satu base window (dapat saling overlap), sedangkan `distinct_departure_candle_event` = satu candle departure `(TF, close_time)` yang dapat memiliki beberapa varian base. Bila semua varian invalid → `ALL_BASE_VARIANTS_INVALIDATED`; jika campuran status invalid dan valid → `MIXED_BY_BASE_ANCHOR`; lainnya `NO_BASE_VARIANT_INVALIDATED`. Deduplikasi lintas TF **belum** dilakukan; 1M dan 5M dapat mewakili gerakan yang sama dan **tidak** boleh ditotal sebagai jumlah trade independen.

## Hasil replay aktual 62 cutoff snapshots

| Source cohort (cutoff original) | Snapshot | Event candle departure per TF | Varian base total | Varian invalid sebelum T0 | Varian tidak invalid | Event semua varian invalid |
|---|---:|---:|---:|---:|---:|---:|
| Original FAST READY | 34 | **108** | **135** | **40** | 95 | **31** |
| Original FAST WAIT saat frozen evidence | 14 | **49** | **56** | **14** | 42 | **12** |
| Original FAST WAIT saat WAIT decision | 14 | **40** | **51** | **21** | 30 | **16** |
| **Jumlah observasi — bukan trade independen** | **62** | **197** | **242** | **75** | **167** | **59** |

Tidak ada `MIXED_BY_BASE_ANCHOR` pada sampel ini, tetapi model mendukungnya dan tidak boleh diasumsikan selamanya nol. Jumlah **raw base-only windows** yang belum memiliki departure juga tinggi (READY 689, WAIT frozen 304, WAIT decision 324). Satu window bukan satu peluang trade. Frekuensi pola yang mudah terbentuk semakin menegaskan bahwa R6/R7 bukan detektor demand yang sudah dikalibrasi.

Empat kontrol original fixed-ID dalam READY (cakupan dua TF):
- **GMX** `BSP-47384c0a662558797f5c88c8`: 5M 3 event, 2 varian invalid dan 1 tidak invalid; 1M tidak ada event. R10 previously selected survivor menunjukkan retest, tetapi 2 alternatif base historis yang sudah invalid **tetap diperlihatkan**.
- **GTC** `BSP-d300b5f8c744c2858d2b5b99`: 5M 1 event/1 varian invalid; 1M 2 event, 1 invalid + 1 tidak invalid. Zona 1M lokal tidak otomatis menopang original Entry–SL.
- **AMP** `BSP-a5d12c5d728e2790c3c5620d`: 5M 3 departure events, 4 varian tidak invalid, 0 invalid; 1M nihil. Tidak menyatakan semua base adalah original BS support.
- **EDU** `BSP-a8463610be2db89b46e48f7b`: 5M 4 events, 3 varian invalid dan 5 tidak invalid; 1M 2 events/2 tidak invalid. R10 original selected base belum retest saat READY, jangan salah klaim seluruh alternatif base juga tidak diuji.

**Ketidaksebandingan READY vs WAIT tetap berlaku.** WAIT bukan rugi atau true-negative. Window 90 candle berbeda dalam posisi waktu/owner/entry STOP. Ratio invalidasi tidak dapat dipakai untuk menghitung *false-positive rate*, return/lift, win rate atau menetapkan syarat wajib retest/demand.

## Artefak riset, QA, batasan

- `research/bs_r11_all_departure_survivor_audit.py`: pure classifier untuk semua raw variants, 5M/1M dan first invalidation, raw SHA/kline causal checks, selected R6 parity, grouped departure events.
- `research/bs_r11_verified_receipt.py`: loader 62 source IDs, hash-bound 31+31, dua TF, original R7/R8/R9/R10 SHA/index/READY/WAIT exact lineage, `T0`/invalidation anti-future serta rekalkulasi hitungan event/varian. Menolak perubahan identitas atau data sumber.
- `research/run_bs_r11_all_departure_asof.py`: reproduksi publik **124 source requests** 62 ×2 TF secara read-only; tidak ada akses akun/private order atau data first-hit.
- `research/fixtures/bs_r11_all_base_variants_index_20261019.json` dan 2 bagian `...part1/part2...` masing-masing **31 observations**; audit per-event menyimpan seluruh varian anchor dan SHA-256 masing-masing file. Index SHA output replay pertama: `20506ebaf6bd9d0fb1e90b21c4bb2a34fe570735d8c034db7ccd93b612554041`.
- `tests/test_bs_r11_all_departures_20261019.py`: synthetic survivor/invalidated, event-vs-variant, source SHA, original selected parity, future/gap, original 62 source ID, empat kontrol, tampering dan invalidasi after-cutoff, negative no-veto. **16 focused PASS** sebelum Git QA; regresi penuh + governance/docsync wajib pada exact PR commit.
- `CHANGELOG.md` harus sync.

**Yang belum:** *True* independent market-pattern labels (chart owner yang dinilai as-of), matched non-READY control dengan Entry/SL provenance, dedup lintas TF dan overlap market episode yang sah, kualitas orderbook/support retention, trade economics/holdout/forward, TradingView Pine tie export parity. R11 menghilangkan **satu bias pemilihan survivor**, tetapi tidak membuktikan reliabilitas causal demand atau memperbaiki indikator RSI/SMC/HHLL lainnya.

**Hard safety & rollback:** `CANONICAL_BEHAVIOR_CHANGE=NO`, `READY_MUTATION=NO`, `PAPER/TELEGRAM/BE/LIVE/SLTP_MUTATION=NO`, tidak ada gate BUY/WAIT/SKIP, timer, service atau deployment. VPS production `/home/coin_screener_v4_0_0_rc1_1` read-only. S10 production **NO-GO**. Rollback cukup tutup draft PR R11 tanpa menyentuh produksi.
