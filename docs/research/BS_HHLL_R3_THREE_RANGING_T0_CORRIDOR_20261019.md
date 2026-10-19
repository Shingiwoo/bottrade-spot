# R3 — Fokus hanya tiga jenis ranging 15M: horizontal, ascending, descending

**Tanggal:** 19 Oktober 2026 WIB
**CHANGE_ID:** `BS_HHLL_R3_THREE_RANGING_T0_CORRIDOR_VERIFICATION_20261019`
**Owner:** existing `ENTRY_RESEARCH` sektor Structure BS.
**Base:** R2 draft PR #1263 head `244f5b97556548e7ffefddf9194c6cd82693eb1d`; tidak ada perubahan produksi.
**Mandat user:** *Jangan melebar ke trend, triangle, BOS/CHoCH, TP/SL atau evaluasi win rate. Fokus horizontal ranging, ascending channel, descending channel.*

## Masalah spesifik S6 yang diperbaiki

S6 menyebut `HORIZONTAL_RANGE`, `ASCENDING_CHANNEL`, `DESCENDING_CHANNEL` jika dua garis regresi dari minimum **3 high confirmed dan 3 low confirmed** mempunyai kemiringan, residual dan width menurut profil eksperimen. Namun **S6 belum mengecek apakah candle penutupan terbaru tetap berada di antara batas kedua garis**, dan belum memeriksa apakah sejak **kedua garis paling akhir benar-benar diketahui (available_at)** harga pernah menutup di luar salah satu batas. Artinya S6 dapat memberi label *ranging* dari geometri pivot walau harga telah keluar koridor. Ini adalah kelemahan geometri, bukan pembuktian hasil trading.

SOP user `BS_STRUCTURE_REGIME_HHLL_EARLY_SNR_TRENDLINE_SL_FIRST_SPEC_20261017.md` §5.1–5.2 menetapkan: horizontal perlu batas datar + beberapa sentuhan independen + harga terikat, ascending channel memerlukan **dua** batas naik, descending channel memerlukan **dua** batas turun; masing-masing harus nondegenerate, tidak crossed, as-of T0 dan tidak sekadar dua garis trendline Pine. Threshold fit, flat dan jumlah sentuhan belum dikalibrasi empiris, sehingga penelitian memakai tiga profil S6 R1 yang **sudah ada** tanpa memilih threshold baru setelah melihat hasil.

## Perubahan riset R3 — hanya tiga kelas tersebut

`research/bs_three_ranging_t0_audit_r3.py` memanggil S6 original **tanpa memodifikasi S6** untuk menghitung kandidat bentuk pada frame 15M yang telah ditutup dan anchor 5x5 yang `available_at <= T0`. Hanya jika kandidat salah satu tiga ranging di atas:

1. Dapatkan upper/lower yang dinormalisasi slope % per 15m bar dan jumlah sentuhan independen dari S6.
2. Proyeksikan upper/lower ke candle penutupan terakhir (T0). Simpan `position_fraction_of_corridor=(close-lower)/(upper-lower)`, nilai kurang dari 0 berarti di bawah lower; di atas 1 berarti di atas upper. Ini **angka lokasi** tanpa toleransi near-support/upper baru yang arbitrer.
3. Hitung `last_both_boundaries_known_at = max(upper.last_anchor.available_at,lower.last_anchor.available_at)`. **Hanya candle tertutup setelah waktu tersebut** digunakan untuk menguji keterjagaan range. Jangan melabel kondisi historis sebelum garis sebenarnya konfirm.
4. Untuk setiap penutupan candle yang diamati setelah konfirmasi bersama, periksa apakah `close > upper_projection_at_bar` atau `close < lower_projection_at_bar`. Simpan `post_confirmation_close_breach_count`, first breach timestamp, last price position, source timeframe/generation dan snapshot cutoff.
5. Status `CLOSED_PRICE_CORRIDOR_CONSISTENT_ASOF_T0` hanya bila setidaknya satu candle telah ditutup setelah kedua garis diketahui, T0 close di dalam dan **tidak ada close di luar** dalam periode observasi itu. Jika T0 di luar → `LATEST_CLOSED_PRICE_OUTSIDE_CORRIDOR`; jika telah menembus kemudian kembali → `POST_CONFIRMATION_CLOSED_PRICE_BOUNDARY_BREACH`; jika belum ada bar → `NO_POST_CONFIRMATION_CLOSED_BAR`. Status terakhir **bukan** konfirmasi channel.
6. Triangles, trend directional, compression dan expansion ditandai `OTHER_SHAPE_OUT_OF_SCOPE` atau `S6_UNKNOWN`, **tidak ditafsirkan atau dites sebagai strategi lain**. Tidak ada event, flow, entry, TP/SL, macro, READY, atau aksi bursa di R3.

**Interpretasi:** `classifier_ranging_label` adalah bentuk regresi pivot S6; `range_label_at_t0` merupakan label yang konsisten terhadap candle *yang diamati setelah kedua batas terkonfirmasi*, **bukan** paritas TradingView, validasi penuh S/R, jaminan channel, atau BUY. Penutupan di luar koridor **tidak langsung** diberi label `BREAKOUT` karena acceptance event independent tidak diaudit pada R3. Bahkan label yang masih konsisten bukan sertifikasi ekonomi.

## Bukti 34 data asli BS (bukan fixture saja)

Fixed cohort: **34 exact immutable FAST READY** sebelumnya (4 S8 dan 30 S9), cocok `signal_id + generation_id + opportunity_id + plan_hash + ready_at`, dengan 15M Binance Spot `GET /api/v3/klines` public **hanya close_time <= original READY**. Referensi resmi API Spot: `https://developers.binance.com/en/docs/products/spot/rest-api` dan `https://data-api.binance.vision/api/v3/klines`. R3 tidak mengakses futures/private/order API. S3 HHLL 5/5 masih memakai asumsi tie/plateau belum tersertifikasi TV, sehingga seluruh hasil **riset observasional**.

Tiga profil lama R1 pada data *yang sama*:

| Profil S6 | Horizontal kandidat | Ascending kandidat | Descending kandidat | Konsisten as-of T0 |
|---|---:|---:|---:|---:|
| TIGHT | 2 | 0 | 0 | 0 |
| MID | 4 | 1 | 1 | **2** |
| WIDE | 5 | 1 | 3 | **2** |

**Enam kandidat MID (bukan semua range final):**

| Symbol dan exact S9 source | Label geometri MID | Setelah cek candle terhadap koridor | Posisi fraksional T0 | Post-confirmation closed bars | Close breaches |
|---|---|---|---:|---:|---:|
| AMPUSDT (`BSP-342a204a2e4b55bba9ecac8f`) | Horizontal | **T0 DI ATAS UPPER** | 1.2150 | 3 | 1 |
| LDOUSDT (`BSP-5857cf536022b4eac71d1af7`) | Horizontal | **CORRIDOR CONSISTENT** | 0.9272 | 4 | 0 |
| GLMUSDT (`BSP-6c1e432b59d81b9a480795d1`) | Horizontal | **T0 DI ATAS UPPER** | 2.3212 | 11 | 5 |
| PDDBUSDT (`BSP-5c1dabd97bd877ec985adea5`) | Horizontal | **T0 DI ATAS UPPER** | 1.7876 | 8 | 4 |
| ZROUSDT (`BSP-bfb934c87d34cc34dc43aba0`) | Descending channel | **CORRIDOR CONSISTENT** | 0.7067 | 6 | 0 |
| KITEUSDT (`BSP-e8c31931d9a42266f0448b21`) | Ascending channel | **SUDAH PERNAH CLOSE BREACH**, sekarang kembali di koridor | 0.6271 | 6 | 1 |

**Penting:** AMPUSDT pada baris ini menggunakan **ID berbeda** dengan AMPUSDT SL-first dalam empat kasus S8. Jangan melakukan join outcome dengan nama coin, jangan menghubungkan dua signal ID.

Interpretasi tepat: pada profil MID, **6 kandidat bentuk** tetapi hanya **2 koridor tertahan** dalam periode yang benar-benar dapat diamati setelah kedua garis confirmed; 3 sudah keluar koridor saat T0 dan 1 pernah breach lalu masuk lagi. Label yang tampak flat/parallel **tidak cukup** untuk menyatakan harga masih ranging. Pada profil TIGHT 2 kandidat semua di luar, WIDE 9 kandidat hanya 2 tertahan. Ini menunjukkan threshold-sensitivity; jangan memilih WIDE hanya karena kandidat lebih banyak.

## Pengujian dan keterbatasan

R3 focused tests `tests/test_bs_three_ranging_t0_r3_20261019.py` memeriksa **persis ketiga bentuk ranging** dengan synthetic 3 independent HIGH/LOW anchors, garis miring positif/negatif, breach upper dan lower, breach→re-entry, T0 tanpa candle setelah fifth-right confirmation, tidak memakai candle masa depan, penolakan anchor yang belum confirm, no label dari compression, keutuhan 34 original IDs dan digest SHA part, serta tidak ada perubahan canonical owner. **16 focused PASS** sebelum Git commit.

Data real audit `research/fixtures/bs_three_ranging_t0_audit_r3_20261019.json` adalah index SHA-256 dengan dua bagian 17-row agar Git review auditabel. Row memuat hash raw public source 15m, profil eksperimental dan angka lokasi/penutupan; raw OHLC penuh tidak disertakan sehingga reproduksi exact memerlukan re-fetch data publik.

**Belum tersertifikasi:** TradingView 5/5 plateau/tie parity, penentuan support/resistance aktual, upper/lower rebound/breakout evidence, hitungan sentuhan wick vs source swing, forward stability, kinerja trading. **Jangan menaikkan classifier penelitian menjadi veto entry hanya karena 4 kandidat gagal pengujian koridor.** Periode setelah dua swing confirmed bisa singkat; no unseen future evidence. R3 tidak menghitung hasil SL/TP1.

**Status:** `THREE_RANGING_GEOMETRY_REPLAY_34_REAL_DONE / 2_CORRIDOR_CONSISTENT_MID / ASCENDING_NEEDS_MORE_EVIDENCE / TV_PARITY_PENDING / NO_CANONICAL_PROMOTION`.

**Rollback:** tutup draft R3, tidak ada rollback runtime. S10 tetap NO-GO. Langkah berikut untuk masalah yang sama (tidak melebar): tambahkan indikator kualitas geometri yang sah untuk *ketiga channel* dari original source pivot dan dataset independen; validasi dengan label/plot nyata operator, bukan memilih threshold dari outcome yang sudah diketahui.
