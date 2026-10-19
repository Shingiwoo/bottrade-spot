# BS R6 — Closed-Candle Basing dan Kandidat Asal Demand pada Area Entry–SL

**Tanggal:** 19 Oktober 2026 WIB.
**Change ID:** `BS_R6_BASE_DEPARTURE_CLOSED_EVIDENCE_20261019`.
**Base:** draft R5 #1272 head `46003669b744c259821c118196f4b2d41bc399c8`.
**Owner:** `ENTRY_RESEARCH`, **research-only** dan tanpa otoritas trading.

## Batas tugas

User meminta mengevaluasi apakah area Entry–SL pada gambar GMX/AMP/EDU merupakan **Support/Demand/Basing**. R5 sudah menunjukkan rentang Entry–SL adalah risk band, bukan otomatis support/demand/base. R6 **hanya** memeriksa apakah pada candle *yang sudah closed* di T0 terdapat:

1. **Basing candidate:** beberapa candle dengan rentang sempit relatif volatility terdahulu dan pengulangan low setidaknya dua bar terpisah (bukti dasar, bukan jaminan orderbook).
2. **Price + quote-volume departure candidate:** harga menutup di atas batas atas base dan melampaui volatility reference, dengan peningkatan volume kutipan terhadap 20 candle sebelumnya, dalam maksimal 3 candle setelah base. Semua bukti tersedia **sebelum timestamp READY**.
3. **After-departure invalidation:** jika penutupan harga berikutnya, tetapi tetap sebelum READY, sudah di bawah dasar base, kandidat tidak lagi dianggap aktif pada T0.
4. **Relevansi terhadap Entry–SL:** posisi Entry dan SL di atas/di dalam/di bawah base, umur kandidat pada T0, keterkaitan dengan `accepted_support` sumber R5, dan TF asal. Ini **tidak** mengubah stop.

Jika tidak ada pola pada 5M, pemeriksaan dapat turun ke 1M; 1M adalah **lokal**, sedangkan 15M tetap owner struktur FAST. Tidak ada aturan harus ada ranging, base, atau demand untuk mempertahankan peluang entry; `NO_EVIDENCE` tidak berarti WAIT/SKIP.

## Metode eksplorasi dan sumber

Sumber utama SOP user `SOP-ANALISIS-CRYPTO-v2.1.md`: Technical + SMC membahas support/resistance, demand/supply, HH/HL, order block dan volume; **tidak memberikan ambang angka resmi untuk mensertifikasi basing/demand**. Karenanya semua ambang R6 adalah hipotesis sementara **yang belum divalidasi independen**. R6 tidak menyamakan volume quote pada candle dengan taker-buy flow, aggressor attribution, maupun bukti demand institusional.

**Candle source:** Binance **Spot public REST `GET /api/v3/klines`**, 5M→1M di `https://data-api.binance.vision`, parameter `endTime=original READY` dan `limit=1000`. Hanya candle `closeTime <= T0`, kontigu tanpa gap, generation yang cocok; `quote_volume` berasal dari elemen kline index 7 yang dibaca dari Binance, bukan angka buatan. Dokumentasi resmi: `https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market`. Tidak ada endpoint user-data/private atau order.

### Tiga hipotesis sensitivitas yang **belum dikalibrasi**

| Profil | Candle base | Lebar base maksimum / median TR 20 candle sebelumnya | Jarak close departure di atas base / median TR | Quote-volume departure / median 20 candle sebelumnya |
|---|---:|---:|---:|---:|
| TIGHT | 3 | 1.5x | 1.2x | 1.8x |
| MID | 3 | 2.0x | 0.8x | 1.3x |
| WIDE | 5 | 2.5x | 0.5x | 1.1x |

Syarat dua low yang terpisah minimal 2 candle, close departure maksimum 3 candle setelah base, dan scan terbatas pada 90 candle closed terakhir. **Ini bukan hasil kalibrasi training/holdout**. Hasil S8/S9 (SL_FIRST/TP1_FIRST) diketahui sebelum proyek R6, tetapi **tidak** dipakai sebagai fitur/label untuk memilih hipotesis; karena itu juga **tidak boleh** disebut uji outcome-blind independen atau peningkatan strategi. Multiple-candidate search dapat menghasilkan pola kebetulan; perlu validasi label grafik dan uji out-of-sample sebelum dipakai.

### Perbedaan status

- `RESEARCH_CLOSED_BASE_CANDIDATE`: pola bar memenuhi hipotesis lebar dan sentuhan low di sisi bawah; **bukan base tersertifikasi owner BS**.
- `UNVERIFIED_PRICE_VOLUME_DEPARTURE_ORIGIN_CANDIDATE`: pola base yang diikuti candle departure close dan quote-volume memenuhi ambang eksplorasi; **bukan Demand Zone tersertifikasi**.
- `NOT_ESTABLISHED...`: bukti belum terpenuhi dalam sumber/hipotesis ini; **bukan** bukti pasar tidak memiliki base atau demand.
- `source_support_zone_overlap`: hubungan dengan support BS asli, bukan kewenangan untuk mengubah support.
- `minutes_since_candidate_evidence_at_t0`: umur observasi saat READY agar base lama tidak diam-diam dianggap base segar.
- `entry_position_vs_base` / `sl_position_vs_base`: asesmen risiko dan lokasi secara deskriptif, **bukan** aturan hard veto atau perintah memindah SL.

## Replay empat original READY yang diminta

Empat kasus diambil dari **source-locked 34 R5**, bukan dipilih ulang berdasarkan hasil target, dengan exact `signal_id+generation_id+opportunity_id+plan_hash+ready_at`. Data 5M/1M berasal dari candle Spot Binance yang **ditutup sebelum T0**. Original entry dan stop tidak dihitung ulang atau diubah. Semua 3 profil mendeteksi setidaknya satu kandidat departure, tetapi **keempatnya tetap demand `UNVERIFIED`**.

| Original signal | Kandidat MID TF | Usia departure saat READY | Posisi Entry terhadap base | Posisi SL | Implikasi yang boleh disebut |
|---|---|---:|---|---|---|
| GMX `BSP-47384c0a662558797f5c88c8` | 5M | ±143 menit | Above | Below | Ada base/impuls lampau; **umur lama** dan source gate tidak memiliki `accepted_support`, jadi belum dapat disebut zona demand entry yang berlaku saat T0 |
| GTC `BSP-d300b5f8c744c2858d2b5b99` | 1M | ±0.6 menit | **Below** | Below | Base lokal yang baru muncul **berada di atas Entry dan SL**; tidak otomatis menopang risk band tersebut |
| AMP `BSP-a5d12c5d728e2790c3c5620d` | 5M | ±57 menit | Above | Below | Entry–SL melintasi rentang base kandidat; overlap dengan accepted support R5 tidak ada, sehingga tidak sama dengan support owner |
| EDU `BSP-a8463610be2db89b46e48f7b` | 5M | ±18 menit | Above | **Inside** | SL berada dalam rentang base kandidat; ini hanyalah *scope warning/diagnostic*, bukan perintah melebar stop atau bukti stop salah |

Sangat penting: **GMX TP1-first dan GTC/AMP/EDU SL-first diketahui dari audit sebelumnya**, tetapi status tersebut **tidak dimasukkan** ke fungsi R6, dan hasil empat kasus di atas tidak mengukur efektivitas entry atau win rate. Tiap source payload memiliki SHA-256 raw market-array untuk reproduksi; raw array lengkap tidak dikomit. Foto pengguna adalah referensi visual, bukan ekuivalen otomatis dengan seluruh candle historis pada READY.

## Artefak dan validasi

- `research/bs_closed_base_departure_r6.py`: pure read-only detector, tiga hipotesis eksplorasi, true-range 20 candle pra-base, two separated lows, close-above-base + quote-volume, invalidasi tertutup, timestamp/generation checks, umur evidence dan posisi Entry–SL.
- `research/run_bs_base_departure_r6.py`: runner reproducible fixed 4 original R5 IDs; permintaan publik spot 5m+1m, tidak membaca hasil future/outcome.
- `research/fixtures/bs_r6_base_departure_four_original_ready_20261019.json`: empat original exact source identity, public market raw response hash, cutoff source 5m/1m, tiga profil dan evidence/detail.
- `tests/test_bs_closed_base_departure_r6_20261019.py`: negative/positive synthetic source fixture, volume/price departure, lack of separated low, bar after cutoff, malformed volume, generation mismatch, stale/gapped data, fallthrough 5M→1M, support optional, Entry–SL relevance, frozen four case receipt, and safety invariants.
- `CHANGELOG.md` dan dokumen ini wajib sync dengan SHA Git PR final.

## Yang belum — tidak boleh di-overclaim

1. **Belum demand tervalidasi:** deteksi asal tekanan beli membutuhkan validasi order flow dan quality of displacement lebih dalam, atau label operasional independen yang dibuktikan causal; OHLCV saja adalah proxy.
2. **Belum basing tersertifikasi:** definisi lebar/low touches masih hipotesis, perlu pengujian sample yang lebih besar, label visual nyata/negative controls, calibrasi tanpa hindsight.
3. **Belum seluruh 34 sample:** sesi R6 hanya empat source original yang diminta dan diuji mendalam; jangan mengklaim prevalensi demand pada seluruh READY.
4. **Belum mengukur dampak pada entry:** S2 Pine parity/SL/TP/READY dan produksi tidak disentuh, economic/R:R tidak direkomputasi, no canonical rule/veto.
5. **Belum age applicability threshold:** umur 143/57/18 menit disimpan sebagai angka, **bukan** memutuskan threshold kadaluarsa tanpa dataset independen.

**Pengamanan:** `CANONICAL_BEHAVIOR_CHANGE=NO`, `READY_MUTATION=NO`, `SL_WIDENING=NO`, `PAPER/TELEGRAM/BE/LIVE=NO`, tidak deploy/restart services/timers, read-only VPS production. Rollback dengan menutup PR draft R6 tanpa tindakan runtime.

**Kesimpulan:** R6 membuktikan ada **kandidat** base dan departure dalam data closed, bukan bahwa area Entry–SL adalah Demand Zone valid. Jika ranging tidak ada, review struktur masih berlanjut. Jangan mengubah algoritme entry sampai validasi sumber dan ekonomi selesai.
