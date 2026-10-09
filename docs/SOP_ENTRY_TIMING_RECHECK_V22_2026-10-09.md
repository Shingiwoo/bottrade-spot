# ADDENDUM SOP-ANALISIS-CRYPTO V2.2 — ENTRY TIMING & BS CONVERSION

**Tanggal:** 9 Oktober 2026; **status:** EXPERIMENTAL / SHADOW / NOT CANONICAL; **scope:** Spot V4 BS, Sonar, entry timing advisor. **Tidak mengubah SOP historis atau default capital allocation.**

## 0. Masalah yang ditemukan (GitHub canonical code, bukan dugaan)

- `sonar_fast_qualification_v1.py`: `direct_ready` menyatukan setup 1H + EMA13 acceptance 15M (4 dari 6 bar) + micro-HL/5M execution + RS 1H/4H + flow + BTC + resistance + structural risk. Ini layak sebagai **decision gate**, tetapi terlambat bila digunakan sebagai **first alert**.
- `sonar_entry_decision_v1.py`: `_action_for()` memetakan `REACCEL_WATCH → WAIT_RETEST`; `REACCEL` yang actionable juga dikalibrasi kembali `WAIT_RETEST`. Breakout FRESH juga dibatasi RS slope 1H ≥0,8 poin persentase. Jangan hapus guard tanpa hasil causal forward.
- `_decision_lane()` di Sonar Entry Decision berisi `FRESH/REACCEL/SECOND_LEG` = **movement mode**, BUKAN lane FAST/MEDIUM/SWING. Jangan pakai field ini untuk memilih clock.
- `sonar_fast_qualification` membatasi kandidat ke `MAX_SYMBOLS_PER_CYCLE=6` (seleksi prioritas). Recheck downstream tidak dapat menjamin menangkap coin yang tidak masuk kandidat; recall harus diaudit upstream juga.
- `BinancePublicClient.get_klines()` membuat frame dari `klines_to_frame()` yang memfilter `close_time <= as_of`. Karena itu `frame['close_time'].iloc[-1]` adalah candle **benar-benar tertutup**, bukan live open bar. Pipeline baru harus meneruskan timestamp ini sebagai provenance.

## 1. Perubahan kebijakan timing

```
Discovery → MOVEMENT STAGE (FRESH / EARLY / CONTINUATION / SECOND_LEG / CHASE)
→ TRADING LANE (FAST / MEDIUM / SWING)
→ FIRST DETECTION (tanpa izin BUY)
→ TIMING RECHECK (observational, tanpa izin BUY)
→ Final qualification → Canonical READY → PAPER/live orders sesuai guard terpisah
```

- **FAST / Scalping**: 5M closed breakout atau 5M shallow reclaim + evidence spot buy/volume + forward RS 15M + room; *tidak menunggu 4/6 candle 15M EMA13 hanya untuk mengirim RECHECK*. Semua syarat tambahan tetap diperlukan untuk keputusan BUY pada sistem produksi sekarang.
- **MEDIUM / Day Trading**: 15M accepted + 1H structure, 5M hanya eksekusi presisi. Tidak menerima FAST-only event sebagai keputusan MEDIUM.
- **SWING / Swing Trading**: 1H accepted + struktur 4H/D1, tanpa mengandalkan candle 5M sebagai authority.

Kategori status:
- `MOMENTUM_OBSERVED` = coin terdeteksi mulai bergerak; no BUY; boleh muncul walau setup historis invalid hanya akibat deep pullback dengan struktur terbaru belum dibuktikan.
- `RECHECK_ENTRY_NOW` = candle lane benar-benar sudah closed, 5M/15M/1H evidence cukup untuk meminta evaluasi ulang, bukan BUY.
- `WAIT_SETUP`, `WAIT_MARKET`, `WAIT_RISK`, `WAIT_RESISTANCE` = belum memenuhi recheck; sebut alasan.
- `DO_NOT_CHASE` = struktur rusak/vertical/fake reclaim; jangan follow breakout hanya karena wick.

**Historical INVALID tidak otomatis mematikan sensor momentum.** Bila risiko lama bersumber dari 24H prior high/deep drawdown, tetap beri `MOMENTUM_OBSERVED` dengan flag `HISTORICAL_INVALID_REQUIRES_FRESH_GENERATION`, bukan mengubah INVALID menjadi READY. Structural invalidation dan failed reclaim tetap menahan.

**Pemisahan keputusan:** `RECHECK_ENTRY_NOW` adalah input analisis berikutnya. BS READY / USER CUSTOM PLAN / Telegram BUY hanya berubah lewat gate aslinya. Tidak ada auto-ARM, auto-CANCEL, auto-order.

## 2. Kasus CTSI — timeline evidence, bukan look-ahead signal

Data yang tersedia di percakapan tanggal 9 Okt (WIB):

| Waktu sekitar | Harga/closed bar | Pelajaran |
|---|---:|---|
| 11.08 | CTSI ≈0,03479 | User menanyakan; stage sebenarnya perlu diuji, bukan langsung ditolak hanya karena pump sebelumnya |
| 12.20 | 5M closed 0,03498 | Baru membangun gerak; belum close >resistance 0,03589 |
| 12.30 | 5M closed 0,03668 | Sudah melampaui 0,03589; layak **RECHECK FAST** jika buyer/RS/room dan finality terverifikasi |
| 12.43 | Spot sekitar 0,03900 | Kelanjutan gerak; **tidak boleh** digunakan untuk meloloskan kondisi pada 12.20/12.30 |
| 12.46 | Spot sekitar 0,04057 | Bukan bukti bahwa setiap early alert itu profit |

**Replay terbatas Binance pada 12.30 WIB (hanya closed-bar as-of T0):** 5M close 0,03668 > enam high sebelumnya 0,03500; taker spot buyer tiga candle 5M **57,54%**; RVOL 5M **6,05×**; RS 15M vs BTC **+8,30 pp**; room ke 0,03859 sekitar **+5,21%**. Ini mendukung **RECHECK FAST NOW** pada waktu itu. **Tetap belum merupakan replay seluruh BS:** `qualification_status`, candidate stage, S/R authority, intrabar availability, event scheduling dan BTC/USDT.D lengkap belum direkonstruksi. Fixture unit memakai data flow/RS terverifikasi tetapi field stage/status/risk disimulasikan untuk uji fungsi. Jangan menganggap hasil ini sebagai bukti READY atau return strategy.

## 3. Contoh alur keputusan

```
CTSI resistance 0,03589
→ 5M close 0,03668
→ buyer spot/volume + forward RS + room valid
→ RECHECK FAST NOW (informasi, bukan BUY)
→ requalify closed 5M/15M + supply + RR/SL + BTC/USDT.D
→ READY hanya bila semua canonical hard gate lolos

CTSI wick 0,03670 tapi 5M close 0,03560
→ wick-only / failed acceptance → NO RECHECK

CTSI current candle di atas 0,03589 tapi belum tutup
→ MOMENTUM OBSERVED only, WAIT 5M CLOSE

CTSI close breakout tetapi supply berikutnya hanya 1%
→ MOMENTUM OBSERVED; not attractive entry
```

## 4. Implementasi aman / koneksi kode

Prototype: `screener_v33/spot_v4/timing_recheck_advisory_v22.py` + stdlib `tests/test_timing_recheck_advisory_v22.py`. Cek schema dan *fail-close*;
`trading_lane` berbeda dari `movement_stage`, event id per primary closed candle + episode, no changes to authority.

Untuk memasang pada **shadow** Sonar:
1. Ambil `5m.close_time[-1]` dari frame `BinancePublicClient` yang telah difilter menjadi closed bars.
2. Cantumkan `verified_5m_close_at` di evidence `sonar_fast_qualification` bersama source version.
3. Pass data ke `timing_recheck(row, trading_lane='FAST', closed_bar_at=..., evaluated_at=snapshot_time)`.
4. Tambahkan output hanya sebagai `timing_advisory_v22` di Sonar decision row, **jangan** ubah `action`, `actionable_entry_shadow`, `decision_key`, decision lifecycle, READY, Telegram, PAPER.
5. MEDIUM/SWING menggunakan native 15M/1H closed-bar authority, bukan memaksakan 5M Sonar.
6. Simpan shadow event/telemetry terbatas dan dedup per episode + closed candle; jangan tambah full-universe deep scanner atau scheduler baru.

**Peringatan:** Modul prototype saja tidak cukup menjadi alarm. UI/Telegram informational baru boleh dihubungkan sesudah shadow replay + dedup + delivery tests; jangan klaim sudah aktif bila belum ada wiring.

## 5. Uji promosi

Lakukan baseline frozen dengan **CTSI, EUL, RLC, STRK, NEAR** beserta *negative controls*: wick breakout-fail, pump lalu dump, volume buyer rendah, stale frame, BTC crash, room <4%, status `INVALID` karena struktur rusak, serta fresh-entry yang sukses.

Ukur per movement stage × trading lane:

- `first_detection_at`, `first_recheck_at`, `first_canonical_ready_at`, `first_price_+3/+5/+8/+10_at` (jika event ada)
- recall/missed-mover *full-universe denominator*, alert lead-time dan latency; jangan hanya cohort pemenang
- false alerts, no-room, chase, direct SL, MAE/MFE, RR, TP1, win rate, PF, expectancy, per-lane
- data-provenance timestamps, failed readiness reason, trajectory `WAIT → RECHECK → READY / FAILED`
- jangan hitung kemenangan hipotetis dari harga terendah yang belum diketahui pada waktu keputusan.

**STOP** promosi jika recheck banyak keluar sesudah lonjakan habis, no-room makin sering, false positives naik tanpa peningkatan kualitas, atau ada regresi lane lain. Promosi READY harus terpisah dan berdasarkan data, bukan semata-mata frekuensi alert yang meningkat.

## 6. Status akhir draft ini

Aturan analisis diperjelas, modul advisory dan tes unit disediakan; **belum ada perubahan produksi sampai wiring tervalidasi melalui Git exact SHA → tes/regression → shadow → metrics → decision promosi**. Tidak boleh menyebut BS profitable hanya dari addendum ini.