# BS R8 — Exact FAST WAIT Source: Basing/Departure Negative-Control Feasibility

**Tanggal:** 19 Oktober 2026 WIB
**Change ID:** `BS_R8_EXACT_FAST_WAIT_TWO_CUTOFF_BASE_20261019`
**Stack:** R7 draft #1278 head `bab59e71a189859e2d31943999a94980e7713729`.
**Scope:** HANYA kualitas **Basing Area / kemungkinan asal Demand Zone** sekitar struktur Entry–SL, menggunakan pembanding non-READY FAST yang benar-benar ada. Horizontal, ascending, descending ranging adalah konteks opsional; `NO_VALID_RANGE` dan `NO_BASE_CANDIDATE` tidak dapat menjadi veto entry.

## Sumber dan batas pembanding

R7 telah menunjukkan R6 membuat kandidat base+departure pada **32/34** original READY (profil MID), tetapi ada sensitivitas besar dan hanya 9 overlap dengan source support asli. Kekurangan paling dekat adalah tidak ada **kontrol non-READY**. R8 tidak boleh menggunakan symbol yang kebetulan sama untuk menganggap setiap WAIT sebagai pembanding generasi atau mengarang historis SKIP.

VPS original `/home/coin_screener_v4_0_0_rc1_1` dibaca **read-only**:
- `research/spot_v4_final_qualification_inputs_v1/latest.json` memuat **16 frozen identities**, di antaranya **14 `lane=FAST`** (2 sisanya MEDIUM/SWING tidak boleh dipakai).
- `research/spot_v4_unified_final_qualification_v1/latest.json` mencatat status WAIT yang **dicocokkan tepat** atas `(symbol,generation_id,opportunity_id)`: **13 WAIT_ENTRY_POLICY** (`PHASE5_NOT_ENTRYABLE`) dan **1 WAIT_EXECUTION_READINESS** (`WAIT_5M_BEARISH_STRUCTURE`). Setiap frozen record memiliki `identity_frozen=true`, `causal_identity_verified=true`, `feature_status.status=PASS`.
- Dua source snapshot memiliki SHA-256 terpisah dan 14 row yang menyimpan original `identity_evidence_as_of`, `identity_frozen_at`, `qualification_evaluated_at`, status & reason codes. Baris WAIT bukan READY, tidak punya canonical Entry–SL & R5 plan hash, **tidak pernah diberikan dummy STOP/entry**.
- Arsip Sonar FAST berisi WAIT/INVALID, tetapi beberapa record **tidak memiliki exact generation+opportunity ID terverifikasi**; label SKIP juga tidak ditemukan sebagai original exact-ID set setara. Dengan demikian R8 **bukan** evaluasi SKIP penuh, dan tidak membuat label `true_negative` untuk WAIT atau INVALID.

**Dua cutoff terpisah, tidak boleh dicampur:** `SOURCE_FROZEN_EVIDENCE` adalah cutoff saat bukti generasi asli dibekukan. `WAIT_DECISION` adalah cutoff lebih baru saat original status WAIT tercatat. Pada 14 kasus, jarak antara keduanya sekitar 22–353 menit. R8 menghitung hipotesis R6 ulang pada setiap cutoff menggunakan historical Binance Spot public `GET /api/v3/klines` 5m/1m `endTime = cutoff` (bukan market terbaru). Hanya candle **fully closed <= cutoff** yang dipakai. Field `quote_volume` diambil dari original Spot tuple index 7. Sumber resmi: `https://developers.binance.com/en/docs/products/spot/rest-api`, petunjuk public-only `https://data-api.binance.vision`. Bukti pada cutoff pertama **belum boleh disebut status WAIT pada waktu itu**—WAIT baru tercatat saat cutoff kedua.

## Hasil aktual 14 original FAST WAIT pada tiga sensitivitas R6

Semua **14/14** replay public source lengkap. Belum ada klaim canonical demand / keberhasilan trading.

| Original R6 hypothesis | Candidate departure saat sumber generasi | Candidate departure saat keputusan WAIT | Base-only saat WAIT | No-base saat WAIT |
|---|---:|---:|---:|---:|
| TIGHT (3-bar, price/volume paling ketat) | **9/14** | **8/14** | 2 | 4 |
| MID (3-bar) | **12/14** | **10/14** | 2 | 2 |
| WIDE (5-bar) | **13/14** | **13/14** | 0 | 1 |

**Contoh perubahan kausal:** DUSK dan EDU punya kandidat departure pada cutoff source-frozen tetapi `NO_BASE_CANDIDATE` pada WAIT keputusan (MID). HBAR sebaliknya berubah dari base-only menjadi departure kandidat; AXL dari departure ke base-only. Karena label pola dapat berbeda antarwaktu, **jangan memakai candle pada `WAIT_DECISION` untuk menjelaskan apa yang sudah ada pada `SOURCE_FROZEN_EVIDENCE`**.

### Interpretasi yang boleh dan tidak boleh dibuat

- Basing/departure terlalu sering muncul baik di existing READY maupun **status WAIT** dalam sampel eksplorasi. Contoh WAIT yang punya kandidat base **bukan** otomatis kesalahan original qualification, karena banyak WAIT akibat `PHASE5_NOT_ENTRYABLE`, bukan gagal deteksi base.
- **Jangan hitung false-positive rate, precision/recall, missed winners, atau economic benefit**: cohort 34 READY dan 14 WAIT berbeda hari, time cutoff, alasan selection, kelengkapan STOP/support, serta beberapa original source features sebelum WAIT sudah lebih lama. R8 bukan independent matched cohort atau outcome-blind holdout.
- Pembacaan OHLCV historis + quote volume hanya **proksi** untuk displacement; taker buy flow, absorption, order book dan *Demand Zone* yang benar-benar valid **belum tersertifikasi**.
- R8 **tidak mengubah aturan tiga ranging** dan tidak menambahkan mandatory base/demand. Ketiadaan area range/basing/demand tetap memicu kelanjutan evaluasi struktur existing, bukan SKIP/WAIT baru.
- Source 5m/1m FAST bersifat konfirmasi/telemetri lokal, owner struktur 15m dan konteks parent existing tidak diganti.

## Artefak R8

1. `research/fixtures/bs_r8_nonready_fast_wait_frozen_source_20261019.json`: 14 row original FAST exact `(symbol,generation,opportunity)`, source policy/status dan kedua SHA-256 snapshots; tidak memuat akses akun/API key/plan entry-stop palsu.
2. `research/bs_r8_original_fast_wait_base_diagnostic.py`: pure read-only wrapper R6 `_slice_research` **tanpa membuat objek R5 palsu**; as-of/generation/TF checks, kandidat base, invalidasi sebelumnya, ages, status WAIT asli serta absence of true-negative/trade authority.
3. `research/run_bs_r8_fast_wait_two_cutoff_base.py`: reproduksi public Spot dua cutoff; 5m+1m, persis tiga profil R6 existing, no manual outcome use. Tidak membaca VPS production saat re-run (menggunakan source freeze Git), sehingga reproduksi tidak dipengaruhi perubahan registry.
4. `research/fixtures/bs_r8_nonready_fast_wait_base_index_20261019.json` + dua `...part1/part2...` 7-row, source original & raw market digest SHA-256; 14/14 replay.
5. `tests/test_bs_r8_exact_fast_wait_base_20261019.py`: batas generasi/dua cutoff, source status, exact WAIT rows, non-READY safety, tamper hash, fake generation, future base exclusion, tidak ada dummy risk-band, synthetic negative no-base, dan sensitivity counts.
6. `CHANGELOG.md` mencatat perubahan riset; QA versi Git SHA, canonical governance & documentation sync harus lulus sebelum R8 ditutup.

**Tidak dilakukan:** tidak membuat SKIP controls palsu, tidak menyebut 14 WAIT sebagai true negatives, tidak mempromosikan model R6/R7/R8 menjadi owner demand/entry, tidak mengedit READY/WAIT/SL/TP/PAPER/Telegram/BE/LIVE/services/timers. VPS produksi dibaca saja. R8 rollback cukup close draft PR.

**Tahap yang masih terbuka:** memperoleh **matched non-READY controls** dengan lengkap original FAST generation, source bar cutoff, entry-risk comparison dan independent chart/original flow labels, plus outcome-matched evaluation yang dinyatakan sejak awal. **S10 produksi tetap NO-GO**.
