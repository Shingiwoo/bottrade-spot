# Coin Screener v3.3.25 — Implementation Report

## Audit input

Artifact VPS v3.3.24 R1 membuktikan:

```text
STATIC_AND_UNIT=PASS
UNIT_TEST=199/199
MANIFEST_HASH=PASS
BINANCE_HTTP=200
MIRA=TARGET_FIRST
MITO=PUMP_COMPLETED_BEFORE_READY
FULL_COHORT=FAIL
LIVE_READY=2
```

Live READY saat audit:

```text
OPNUSDT = CONTINUATION_RECLAIM
EDUUSDT = PUMP_SQUEEZE
```

## Defect MITO yang terkonfirmasi

Forensik MITO berisi urutan exact:

```text
detection_at=2026-07-22T04:31:46Z
first_5m_execution_trigger_at=2026-07-22T05:59:59.999Z
trigger_reason=PULLBACK_5M_EMA13_RECLAIM
tp1_first_touch_at=2026-07-23T05:44:59.999Z
invalid_first_touch_at=null
```

Trigger valid terjadi sekitar 23 jam 45 menit sebelum TP1 disentuh. Kandidat tetap
tertahan karena historical revalidation menggunakan `recent_impulse_phase` dari
snapshot deteksi ketika tidak menerima frame phase 15M point-in-time.

## Perbaikan MITO

1. Historical replay memuat frame 15M terpisah untuk Main bila trigger memakai 5M.
2. Setiap checkpoint hanya menerima candle 15M yang sudah closed pada checkpoint itu.
3. Pullback post-impulse dapat menggunakan recovery reclaim hanya jika seluruh syarat
   berikut terpenuhi:

```text
source_lane=MAIN
best_mode=PULLBACK
trigger_interval=5m
phase=POST_PUMP_RETRACE
episode_active=true
drawdown_from_peak <= 18%
EMA4H in {FULL_BULL, BULL_PARTIAL}
HHLL4H in {UPTREND, UPTREND_WEAK, ACCUMULATION}
price tetap di entry zone asli
closed 5M owned reclaim valid
```

Exception ini tidak mengubah invalidasi, target cap, risk cap, RR, spread gate,
atau severe-chase gate.

## ZKC regression protection

ZKC tetap diblokir bila:

```text
drawdown > 18%
struktur HTF tidak konstruktif
harga tidak berada dalam entry zone asli
5M trigger tidak dimiliki strategi
```

Test memastikan post-pump block tidak berubah menjadi bypass global.

## ZAMA diagnostic parity

v3.3.24 targeted sweep berhenti pada:

```text
PUMP_NO_MATCH
```

Karena Main hanya dijalankan setelah core admission atau Pump promotion. v3.3.25
menambahkan `diagnostic_main_record` khusus acceptance ketika promotion ditolak.
Record tersebut:

```text
diagnostic_only=true
production_eligible=false
```

Sehingga continuation dan blocker ZAMA dapat diaudit tanpa mengarang production PASS.

## Missed mover cohort 24 Juli 2026

Pair Binance Spot yang masuk cohort forensik:

```text
ESPUSDT
PUMPUSDT
CUSDT
SIGNUSDT
AEVOUSDT
KITEUSDT
GUNUSDT
TOWNSUSDT
MAVUSDT
```

Hasil v3.3.24 live yang sudah diketahui:

```text
GUNUSDT=PUMP_WATCH_RISK / HTF_CHOPPY
ESP/PUMP/C/SIGN/AEVO/KITE/TOWNS/MAV=NO_MATCH
```

Script v3.3.25 merekonstruksi Main diagnostic, Pump result, lane blocker, future
maximum gain, maximum drawdown, dan first 4% touch.

Token screenshot berikut bukan pair Binance Spot USDT pada pengecekan dan tidak
boleh dijadikan regression Spot:

```text
YALA
ATH
STBL
RIVER
TAG
ROAM
LAB
```

Dukungan kelompok tersebut memerlukan Binance Alpha market adapter terpisah.

## Validasi lokal

```text
VERSION=3.3.25
PYTHON_COMPILE=PASS
UNIT_TEST_SUITE=205_PASS
EXPLICIT_TIMEDELTA_UNIT_GUARD=PASS
BLOCKED_TRADE_PLAN_REASON_INVARIANT=PASS
```

## Status domain sebelum VPS

```text
MIRA_REGRESSION=PENDING_V3325
MITO_REGRESSION=PENDING_V3325
ZKC_PRODUCTION_ACCEPTANCE=PENDING_EXACT_ADMISSION
ZAMA_CONTINUATION_DIAGNOSTIC=PENDING_V3325
MISSED_MOVER_FORENSICS=PENDING_V3325
FULL_COHORT_ACCEPTANCE=PENDING_V3325
LIVE_SCAN=PENDING_V3325
FINAL_STATUS=DOMAIN_ACCEPTANCE_PENDING
```
