# BS R10 — Retest Base Setelah Departure pada Original READY dan FAST WAIT (As-of T0)

**Tanggal:** 19 Oktober 2026 WIB
**Change ID:** `BS_R10_POST_DEPARTURE_BASE_RETEST_ASOF_20261019`
**Base Git:** R9 Draft PR #1287, SHA `987c3351a8756e5c7f787b8179ff354cfe9a27eb`.
**Owner:** ENTRY_RESEARCH, **RESEARCH_ONLY**. Tidak ada canonical owner, service, timer, deployment atau izin mengubah READY, WAIT, Entry, SL, TP, PAPER, Telegram, BE, LIVE.

## Fokus tepat: Demand/Basing memerlukan retest yang benar-benar diamati

User meminta mempertimbangkan bahwa zona di antara Entry–SL dapat bersifat **Support/Demand/Basing**, tetapi tidak setiap rentang risiko adalah area struktur. R6–R9 menunjukkan kandidat base dan departure sangat sering ditemukan, termasuk FAST WAIT; taker-buy share tinggi bukan demand certification. R10 mengaudit **apakah setelah departure tersebut harga benar-benar kembali menguji rentang base (retest)**, dan apakah candle berikutnya sudah tertutup di atas base sebelum original T0.

**Kesalahan logika yang sengaja dihindari:** R6 `audit_base_demand_at_t0` *memilih hanya kandidat `not invalidated_after_departure`*, yakni secara definisi tidak punya candle close di bawah `base_bottom` sampai T0. Mengklaim semua 54 kandidat "bertahan" hanya karena tak ada close di bawah adalah tautologi seleksi, **BUKAN** bukti independent demand atau support. R10 memisahkan **UNTESTED** dari **RETEST** dari **NEXT CLOSED ABOVE BASE**, tanpa mengubah seleksi R6 itu.

## Definisi observasional tanpa ambang pasca-hoc

Semua definisi memakai **hanya candle Binance Spot source TF original 5M/1M yang closed <= T0**:

- `BASE_NOT_RETESTED_AFTER_DEPARTURE`: dari candle setelah original `departure_closed_at` sampai T0, tidak satu pun wick candle yang menyentuh rentang `[base_bottom,base_top]`. Harga bertahan di atas bukan berarti support diuji.
- `RETEST_NEXT_CLOSED_BAR_ABOVE_BASE`: ada candle closed dengan `low<=base_top` dan `high>=base_bottom`, serta ada candle **berikutnya** yang sudah closed dan `close>base_top`. Ini **pengamatan reaksi** tanpa menjamin support hold jangka lanjut.
- `RETEST_PENDING_NEXT_CLOSED_BAR`: terdapat retest terakhir pada candle terakhir yang sudah closed ketika T0, maka *next candle* belum ada; tidak boleh memberi label reaksi yang belum tersedia.
- `RETEST_WITHOUT_NEXT_BAR_RECLAIM`: candle berikutnya tersedia tetapi close tidak berada di atas base. Status observasi, bukan otomatis gagal atau veto.
- `ORIGINAL_R6_SELECTED_CANDIDATE_INCONSISTENT_CLOSE_BELOW`: jika ditemukan close di bawah base, laporkan **kontradiksi terhadap seleksi R6**; jangan menghapusnya diam-diam.

Selain itu dicatat **jumlah bar closed setelah departure, jumlah bar retest, episode retest (rentetan bar sentuhan dihitung satu episode), wick di bawah base, candle close di dalam base, banyak reaksi next-bar, timestamp retest pertama/terakhir**. Tidak dibuat toleransi baru dari outcome untuk memilih winner. Wick menembus dasar base **bukan** identik dengan close invalidation.

## Source-lock dan pemilihan observasi

Cohort R9 dipakai **apa adanya**:
- Original **34 immutable FAST READY** pada exact `signal_id+generation_id+opportunity_id+plan_hash+ready_at`.
- Original **14 FAST WAIT** pada exact `symbol+generation_id+opportunity_id`, masing-masing pada dua cutoff yang tidak boleh dicampur: `SOURCE_FROZEN_EVIDENCE` dan `WAIT_DECISION`.
- 34 + 14×2 = **62 observasi T0**, bukan 62 sinyal independen. **54 observasi** mempunyai original MID uncalibrated selected departure; 8 sisanya merupakan `NO_BASE_CANDIDATE` atau `BASE_ONLY_NO_DEPARTURE` dan **tidak** dipaksakan memiliki retest.
- Source kline ditarik lagi dari **public Binance Spot `GET /api/v3/klines`** dengan `endTime=original T0`, `limit=1000`, pada TF **asli kandidat R9**, lalu **SHA-256 exact raw response wajib cocok** dengan R9/R7/R8. Source resmi: `https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market`. Tidak ada endpoint private, order, user data, atau future trade outcome.
- Dua receipt 31+31 row SHA-256 dan index bersumber dari R9 exact; loader menolak perubahan generation/ID/T0/TF/departure, hash atau bukti retest setelah original T0.

## Hasil audit real 54 original selected departure

| As-of T0 | Original observasi | Source-selected departure | **Tak pernah retest** | **Pernah retest** | **Pernah retest lalu next closed > base** | Retest terakhir masih pending | Close di bawah base |
|---|---:|---:|---:|---:|---:|---:|---:|
| READY asli | 34 | 32 | **23** | **9** | **7** | 2 | 0 |
| WAIT saat frozen evidence | 14 | 12 | **8** | **4** | **4** | 0 | 0 |
| WAIT saat final decision | 14 | 10 | **5** | **5** | **5** | 0 | 0 |

**Zero close below base adalah akibat seleksi R6 sebelumnya**, bukan hasil validasi out-of-sample. **Retest berikutnya dengan candle di atas base juga terjadi pada WAIT**, sehingga **tidak** layak menjadi universal demand/entry classifier. READY dan WAIT berbeda waktu, alasan qualification, dan ketersediaan Entry/SL; **tidak boleh dihitung sebagai FPR, precision, recall atau edge**.

**Empat original exact signal S8 dalam batch READY:** GMX `BSP-47384c0a662558797f5c88c8` mengalami retest dan beberapa next-bar closes di atas base, termasuk **2 wick di bawah dasar base** namun *tidak close* di bawah. GTC `BSP-d300b5f8c744c2858d2b5b99`, AMP `BSP-a5d12c5d728e2790c3c5620d`, dan EDU `BSP-a8463610be2db89b46e48f7b` **belum punya post-departure retest base** hingga masing-masing original READY—ini **tidak** membuktikan tidak ada support lain, entry buruk, atau SL salah. AMP memiliki original signal-ID lain pada cohort—dilarang join berdasarkan symbol saja.

## Keterbatasan dan langkah belum selesai

1. **R10 belum memberi sertifikasi demand/support**: retest wick, next close di atas, dan taker-buy volume hanyalah jejak OHLCV historis. Tidak menunjukkan bid replenishment, absorption, orderbook, atau independent chart label dengan timestamp as-of.
2. **Kondisi seleksi bersyarat** pada R6 aktif membuat close-below-base nol; pengujian seluruh *departures*, termasuk yang terinvalidasi dan yang awalnya tidak menjadi kandidat, diperlukan untuk menghindari survivorship selection.
3. **WAIT bukan false outcome dan bukan matched cohort**. Butuh paired independent controls dengan source dan strategi yang sama agar statistik prediktif bermakna.
4. Tidak ada event/entry/SL/TP/READY policy alteration, baik dari `NO_VALID_RANGE`, `NO_BASE_CANDIDATE`, `BASE_NOT_RETESTED`, maupun status retest. Existing BS canonical qualification owner tetap satu-satunya yang dapat mengeluarkan READY/WAIT/SKIP.
5. Gambar TradingView operator belum dipasangkan sebagai label historical exact T0, Pine 5/5 tie/parity masih unresolved. Tidak mengklaim visual parity/edge.

## Artefak, QA dan governance

- `research/bs_r10_post_departure_retest.py`: pure source-locked classifier observasional + loader 62 source IDs.
- `research/run_bs_r10_post_departure_retest.py`: read-only public Spot replay exactly 54 source-original MID selected departures.
- `research/fixtures/bs_r10_post_departure_retest_index_20261019.json`: index 62 with source sha and summary.
- `research/fixtures/bs_r10_post_departure_retest_part1_20261019.json` dan `...part2...`: 31+31 SHA-bound observations.
- `tests/test_bs_r10_post_departure_retest_20261019.py`: synthetic untested/retest/pending/closed-below/wick-below, strict as-of/TF, fake source SHA, source drift, real 54 original cases, tests immutable receipts.
- `CHANGELOG.md`: catatan wajib Git. Run Git SHA QA, governance and documentation sync before declaring session completed.

**Rollback:** close draft R10; no production runtime rollback. **S10 production remains NO-GO** until independent evidence and approval; neither presence nor absence of ranging/basing/demand/real retest is a new trade veto.
