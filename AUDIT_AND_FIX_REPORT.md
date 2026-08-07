# Audit dan Perbaikan Binance Coin Screener v3.2

## Verdict source v3.2

```text
SYNTAX=PASS
LIVE_SCREENING_CONCEPT=USEFUL
POINT_IN_TIME_REPLAY=FAIL
CLOSED_CANDLE_ONLY=FAIL
INDICATOR_CONTRACT_PARITY=FAIL
PUMP_SCORE_CONTRACT=FAIL
PRODUCTION_READY=NO
```

## Defect yang ditemukan

1. Candle aktif ikut dihitung karena `close_time` dibuang dan tidak ada filter `close_time <= as_of`.
2. Pump Watch memakai RSI rolling-SMA terpisah, sedangkan Jalur 1–3 memakai RSI Wilder.
3. `EMA200` dihitung dari hanya 100 candle sehingga menghasilkan `NaN`, tetapi dilaporkan `BELOW`.
4. `taker_buy_base`/`taker_buy_quote` tidak seluruhnya dinormalisasi numeric sebelum CVD.
5. CVD lama membandingkan nilai kumulatif negatif menggunakan perkalian `1.1`, sehingga arah trend dapat salah.
6. VWAP lama ter-anchor ke awal window API yang tidak dideklarasikan.
7. BBW memakai batas absolut yang sama untuk semua aset dan menyamakan expansion dengan breakout genuine.
8. OBV/CVD/volume berpotensi double-counting tanpa `score_components` dan schema version.
9. Pump Watch menampilkan skor `/18`, sedangkan jumlah maksimum komponen lama adalah `23`.
10. Pump Watch menggunakan 52 weekly candle terbaru tanpa kontrak `as_of`; historical ATL/low dapat memakai data masa depan.
11. Jalur Pump Watch tidak berjalan bila hasil Jalur 1–3 kosong karena early `return`.
12. Endpoint ticker dipanggil dua kali dalam satu run.
13. `except Exception: return None` mengubah error menjadi seolah-olah `NO_CANDIDATE`.
14. Jalur Breakout tidak membuktikan close di atas resistance.
15. Pullback hanya memeriksa StochRSI rendah, belum membuktikan curl-up dan close di atas EMA13.
16. Trade plan memakai fixed stop/default target tanpa provenance struktural yang jelas.
17. Hanya alasan lane pertama yang disimpan saat coin lolos beberapa lane.

## Perbaikan v3.3.0

```text
CLOSED_CANDLE_FILTER=PASS
POINT_IN_TIME_SINGLE_SYMBOL=IMPLEMENTED
RSI_METHOD=WILDER_ONLY
EMA200_UNAVAILABLE_STATE=IMPLEMENTED
KLINE_LIMIT_FOR_EMA200=260
CVD_PROXY=QUOTE_VOLUME_NUMERIC
VWAP=ROLLING_24_CLOSED_1H
BBW=RELATIVE_PERCENTILE_PLUS_EXPANSION
OBV=NORMALIZED_SLOPE_PROXY
PULLBACK_CURL_UP_TRIGGER=IMPLEMENTED
BREAKOUT_RESISTANCE_CLOSE=IMPLEMENTED
PUMP_SCORE_MAX=23
PUMP_LANE_INDEPENDENT=yes
TICKER_FETCH_DUPLICATION=REMOVED
SILENT_EXCEPTION=REMOVED
STRUCTURAL_TRADE_REFERENCE=IMPLEMENTED_WITH_FALLBACK_PROVENANCE
FIRST_EVENT_REPLAY=IMPLEMENTED
```

## Perubahan status output

```text
READY_CANDIDATE = screening candidate yang trigger-nya sudah valid
WAIT_TRIGGER    = setup lolos tetapi trigger belum lengkap
WATCH_SETUP     = Volume Anomaly
PUMP_WATCH      = speculative watchlist only
BLOCKED_RR      = setup ada tetapi R:R reference < policy minimum
```

Tidak ada status di atas yang setara dengan `READY_SIGNAL` BotTrade.

## Validasi lokal

```text
PYTHON_COMPILE=PASS
UNIT_TEST_TOTAL=10
UNIT_TEST_PASS=10
UNIT_TEST_FAIL=0
```

Tes mencakup:

- candle aktif dibuang;
- taker-buy quote numeric;
- EMA200 unavailable/available;
- RSI flat = 50;
- CVD proxy;
- BBW percentile;
- breakout acceptance recent;
- structural reference;
- event-first resolver;
- Pump score maximum 23.

## Batas validasi

Live Binance smoke test tidak dapat dijalankan di sandbox karena DNS/network runtime tidak tersedia. Jalankan command smoke test di VPS DEV sebelum menggunakan output live.

## Gate sebelum dijadikan referensi BotTrade

```text
RAW_COHORT_REPLAY_REQUIRED=yes
ERA_POINT_IN_TIME_REPLAY_REQUIRED=yes
THRESHOLD_CALIBRATION_REQUIRED=yes
LIVE_REQUEST_BUDGET_TEST_REQUIRED=yes
NO_SEVERE_CHASE_REQUIRED=yes
EXECUTION=OFF
```


## Acceptance v3.3.4 -> patch v3.3.5

Temuan VPS:

- ERA replay tetap `AMBIGUOUS_ENTRY_EVENT_SAME_CANDLE@1m`.
- `WAIT_TRIGGER_RISK` masih dihitung sebagai `main_sendable`.
- Test pass tetapi menghasilkan `DeprecationWarning`.

Closure v3.3.5:

- exact event ordering via `/api/v3/aggTrades` pada event minute;
- stateful continuation setelah entry fill;
- `main_sendable/main_risk/main_blocked` terpisah;
- deprecation warnings dijadikan test failure.

## v3.3.14 — Live/replay parity

Closed defects:

- replay discarded the latest closed trigger candle already available at detection;
- one universal 15m trigger delayed FAST/PUMP setups;
- pre-detection candle lows incorrectly invalidated plans created later;
- first partial minute after READY mixed pre-READY and post-READY OHLC;
- live and historical revalidation did not share strategy-owned trigger mapping.

Static acceptance: 114/114 tests PASS with DeprecationWarning treated as error.
Real Binance cohort acceptance remains mandatory and must return
`PASS_HISTORICAL_READY_SIGNAL_ACCEPTANCE`; otherwise status remains
`FAIL_NO_READY_SIGNAL_PRODUCED`.

## v3.3.24 — Production-path acceptance, evidence, dan forensics

Closed defects:

- ZKC/ZAMA replay tidak lagi menggunakan Main-only shortcut.
- Trade-plan details tidak lagi hilang dari checkpoint artifact.
- Highest-progress state tidak lagi tertimpa rejection checkpoint terakhir.
- MITO replay sekarang menyimpan 5m/15m trigger evidence dan TP1/invalidation first-touch timestamps.
- `BLOCKED_TRADE_PLAN` selalu membawa blocker deterministik.
- Source-plan TP1 tidak lagi memicu false late classification ketika canonical TP1 hasil actual execution checkpoint belum tersentuh.

Static acceptance: full unit suite dan DeprecationWarning-as-error wajib PASS melalui `scripts/verify_v3324.sh`.

Domain acceptance ZKC/ZAMA tetap membutuhkan exact production checkpoint admission artifact. Tanpa evidence tersebut status harus fail-closed; tidak ada estimasi spread historis.
