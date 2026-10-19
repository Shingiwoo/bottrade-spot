# BS R4 — Three Ranging FAST Timeframe Fallback 15M → 5M → 1M

**Tanggal:** 19 Oktober 2026 WIB
**Change ID:** `BS_HHLL_R4_FAST_THREE_RANGING_TF_FALLBACK_20261019`
**Sektor existing:** ENTRY_RESEARCH / Structure BS.
**Git baseline:** R3 draft PR #1265, exact SHA `10f694e7e0d28203fd7f1ed37b17e953a9885634`. Semua PR R2/R3 dan upstream tetap draft.
**Status:** `R4_THREE_RANGING_LOCAL_FALLBACK_RESEARCH_ONLY / NO_CANONICAL_PROMOTION / TV_EXPORT_PARITY_PENDING`.

## Lingkup wajib — hanya tiga range

Pengguna menetapkan tepat tiga bentuk: **horizontal range**, **ascending channel**, dan **descending channel**. Tidak boleh dipaksakan adanya range bila tidak terbukti; gerakan lokal dapat terlihat lebih awal pada timeframe lebih kecil, tetapi tidak otomatis mengganti konteks owner besar. R4 **tidak mengerjakan** BOS/CHoCH, triangle, directional trend, SL/TP, BUY, qualification, READY, pasar makro BTC/USDT.D, atau deployment.

**Kebijakan penelitian FAST:**

```text
owner_tf_structure = 15m (tetap)
cek range 15m: 3+3 confirmed high/low, slope, residual, width,
               after-confirmation CLOSED price remains within projected corridor
jika valid -> range_source_tf=15m; stop research scan
jika tidak -> cek 5m dengan syarat validasi yang sama
jika tidak -> cek 1m sebagai range LOKAL/precision research only
jika tidak -> range_found=false; range_type=null;
              range_source_tf=null; range_validity_status=NO_VALID_RANGE
NO_VALID_RANGE tidak boleh otomatis berarti SKIP/WAIT/BUY.
```

Output menandai `range_is_local_child=true` untuk 5M/1M dan `owner_tf_overridden=false` selalu. 1M **bukan** mandatory READY confirmation, dan tetap research-only sesuai model R4; tidak ada perubahan lane FAST owner 15M / execution 5M / 1M precision candidate.

## Sumber & algoritme as-of

Modul baru: `research/bs_three_ranging_tf_fallback_r4.py`. `research/bs_coin_structure_regime_s6.py` menerima interval 1M **hanya di comparator riset**, tidak pada canonical structure. Test S6 yang semula mengharapkan 1M `UNSUPPORTED_STRUCTURE_TIMEFRAME` kini menolak klaim 1M dengan source 15M karena **GAPPED_CANDLES_NEED_EXPLICIT_EVIDENCE**; bukan menerima source TF yang salah.

- As-of: Binance **Spot public** `GET /api/v3/klines` untuk 15M/5M/1M, `https://data-api.binance.vision` memakai `endTime=READY`; hanya candle `close_time<=READY` diterima. API docs: `https://developers.binance.com/en/docs/products/spot/rest-api`. Per TF wajib OHLC standar, timestamp berurutan tanpa gap, generation sama, setidaknya 65 candle closed. Unknown/malformed source gagal tertutup, tidak dipakai sebagai bukti range.
- HHLL: S3 `compare_hhll()` dengan pivot 5 kiri/5 kanan, ditentukan hanya setelah bar right-5 **closed**. Masih berstatus **partial Pine semantics, NOT TradingView export-certified** (tie/plateau belum certified).
- S6: setiap TF memiliki 3 upper dan 3 lower confirmed swing independen, slope dua sisi, residual dari line-fit, lebar dan crossed/nondegenerate. Dari R3 ditambahkan **validasi containment**, yakni semua candle penutupan **sesudah** dua anchor batas paling akhir terkonfirmasi harus tetap di dalam koridor; close kini keluar atau ada post-confirmation breach → kandidat tidak valid meski slope paralel. Tanpa ada candle setelah kedua garis diketahui → not established.
- **Normalisasi duration:** threshold slope/parallel R1 **per 15 menit** diubah secara eksplisit menjadi toleransi per candle `TF_minutes/15`: 15M ×1; 5M ×1/3; 1M ×1/15. Residual price%, minimum width%, minimum 3 sentuhan tidak diubah; ini menjaga makna *slope per durasi* sambil tetap **hipotesis eksperimen, belum calibrated**. Tidak memilih profile terbaik berdasarkan outcome. Profil TIGHT/MID/WIDE lama semuanya diuji dan dipertahankan terpisah.
- Prioritas: TF besar dipilih jika memenuhi syarat, dan child TF tidak diperiksa lagi pada profil tersebut. Jika parent tidak valid, scan child; bila child valid, label selalu punya `range_source_tf` sendiri dan tidak boleh ditafsirkan sebagai owner 15M ranging.
- `NO_VALID_RANGE` **netral**, bukan veto entry; hasil ini tidak menghapus peluang READY historis positif GMX dan bukan bukti bahwa peluang tersebut seharusnya gagal.

## Replay candle riil terhadap exact READY T0

Reproducible runner: `research/run_three_ranging_tf_fallback_r4.py`. Empat immutable source IDs yang sudah dibekukan R1: GMX, AMP, EDU (contoh gambar user), plus LDO (kontrol horizontal R3). Source join menggunakan `signal_id + generation_id + opportunity_id + plan_hash + ready_at` terhadap root VPS **read-only**, bukan join hanya menurut symbol. Screenshot TradingView yang user kirim merupakan tampilan chart periode lebih luas; **tidak diasumsikan sebagai candle pada timestamp READY**. Semua row R4 sumber independen memakai **T0 READY asli**.

| Sinyal | Hasil 15M | Hasil 5M | Hasil 1M jika diperlukan | Final MID |
|---|---|---|---|---|
| GMXUSDT `BSP-47384c0a662558797f5c88c8` | no valid ranging | no valid ranging | no valid ranging | **NO_VALID_RANGE** |
| AMPUSDT `BSP-a5d12c5d728e2790c3c5620d` | no valid ranging | no valid ranging | **ASCENDING_CHANNEL lokal valid** | **1M ASCENDING_CHANNEL**, parent 15M unchanged |
| EDUUSDT `BSP-a8463610be2db89b46e48f7b` | no valid ranging | no valid ranging | harga **di luar koridor** | **NO_VALID_RANGE** |
| LDOUSDT `BSP-5857cf536022b4eac71d1af7` | **HORIZONTAL_RANGE valid** | tidak perlu dicek | tidak perlu dicek | **15M HORIZONTAL_RANGE** |

Untuk empat coin tersebut, hasil kategori final **tetap sama** pada ketiga profil eksperimen TIGHT, MID, WIDE. Sebagai contoh riset **AMP 1M**: kedua garis terbaru confirmed tersedia, hanya **6 candle 1M closed** sejak kedua batas diketahui, `post_confirmation_breach_count=0`, `position_fraction≈0.7657009` (antara kedua garis). **Jangan menyimpulkan range sudah stabil untuk hold berjam-jam** dari 6 menit bukti. **EDU 1M**: posisi berada di atas batas upper (fraction ≈2.3357, 20 close breaches), sehingga tidak diberi ascending/horizontal range hanya karena ada dua garis.

Receipt `research/fixtures/bs_three_ranging_fallback_r4_real_samples_20261019.json` menyimpan empat original exact IDs, hash sumber kline 15M/5M/1M, last closed timestamp, profil, kandidat vs range final, alasan gagal per TF, dan source stop-at-first-valid. **Tidak ada first-hit, SL/TP1 future atau PnL** dalam data R4. Raw candle array tidak disimpan; reproduksi sumber memerlukan Binance public OHLC dan digest SHA-256 yang dipin.

## Pengujian dan batasan

- `tests/test_bs_three_ranging_tf_fallback_r4_20261019.py`: urutan prioritas, valid 15M tidak memerlukan scanning child, fallback 15M→5M, fallback 15M→5M→1M, failure `NO_VALID_RANGE` tidak veto, source tidak ada, source 15M korup tidak diam-diam dilompati, time-normalized per bar, future candle diabaikan, forming candle tidak digunakan, gap tertolak, exact empat original IDs dan real AMP 1M local, tidak mengganti owner. R4+S6 focused: **46 PASS** sebelum final Git QA.
- Original `R3` tetap ada dan tidak ditimpa; S6 research hanya menambah dukungan satu interval (1M) yang memang sebelumnya secara eksplisit tidak didukung. Tidak ada main branch atau service update.
- **Belum dibuktikan:** TV HHLL 5/5 export parity, confirmation touch sesuai seluruh area yang terlihat di chart pengguna, ketahanan channel di luar bar observasi yang tersedia, pilihan parameter optimal dengan independent dataset, seberapa sering area lokal muncul dalam universe yang lebih luas, integrasi ke canonical trading. MEDIUM/SWING fallback **tidak dikerjakan** dalam sesi fokus FAST ini.

## Status dan rollback

R4 source/tests/docs/replay saja; `READY_MUTATION=NO`, `PAPER_MUTATION=NO`, `TELEGRAM_MUTATION=NO`, `BE_MUTATION=NO`, `LIVE_ORDER_CHANGE=NO`, `DEPLOY=NO`, `TIMER_CHANGE=NO`. Existing BS original READY/ATR-zone/SL/TP/gates and VPS production unchanged. Rollback = close draft stacked R4; no production rollback. S10 remains NO-GO. Next requested change within **the same three-ranging scope** should evaluate more fixed original source packets and chart-independent visual checks, without broadening to unrelated strategy.
