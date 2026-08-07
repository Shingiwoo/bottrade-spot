# Coin Screener v3.3.27 — Pump Freshness, Detection Boundary, Ranking Parity

## Scope

v3.3.27 memperbaiki empat defect yang tersisa dari acceptance VPS v3.3.26:

1. `PUMP_SQUEEZE` CTSI masih dapat READY setelah setup snapshot berumur sekitar 81 menit.
2. Candle trigger yang membuka sebelum `detection_at` masih dapat memakai low/high sebelum trade plan lahir.
3. Missed-mover replay memakai global low 24 jam, sedangkan ranking Binance memakai rolling 24h reference.
4. Progress terminal dapat menampilkan `RV completed/submitted` yang tampak tidak parity.

## 1. Pump setup freshness dan phase ownership

Untuk schema 3.3.27, `PUMP_SQUEEZE` dan `REVERSAL_WATCH` sekarang wajib memenuhi dua kontrak sekaligus:

```text
closed execution trigger 5M
AND
point-in-time setup freshness 15M
```

Freshness meliputi:

```text
PUMP_SQUEEZE max snapshot age = 45 menit
REVERSAL_WATCH max snapshot age = 60 menit
phase = NO_RECENT_IMPULSE atau INITIAL_IMPULSE
atau ACTIVE_CONTINUATION yang masih sangat muda:
  bars_since_peak <= 4
  drawdown_from_peak <= 4%
```

`FAST_RELOAD` tidak terkena age gate tersebut karena freshness dimiliki oleh immutable reload pattern. Ini menjaga regression MIRA.

## 2. Post-detection candle boundary

Bila candle trigger membuka sebelum `detection_at` dan menutup sesudahnya, full OHLC candle tidak lagi dipakai. Sistem menggunakan:

```text
1. Binance aggTrades setelah detection_at sampai candle close
2. fallback candle 1M yang seluruhnya berada setelah detection_at
3. bila keduanya tidak tersedia, range dinyatakan UNPROVEN dan tidak boleh menginvalidasi plan
```

Latest closed candle yang dipakai sebagai detection checkpoint juga hanya menjadi context trigger. High/low candle tersebut tidak dihitung sebagai invalidation atau TP1 touch karena terjadi sebelum plan ada.

## 3. Missed-mover ranking parity gate

Replay sekarang membuktikan lebih dulu:

```text
screenshot_price
screenshot_change_pct
rolling 24h reference time
rolling 24h reference price
computed_change_pct
change_error_pct_points
```

Strategi hanya direplay bila parity lolos. Episode +4% dihitung dari rolling 24h reference, bukan global low dalam window.

Jika parity gagal:

```text
strategy_replay_skipped=true
strategy_replay_skip_reason=RANKING_PARITY_NOT_PROVEN
```

Dengan demikian artifact tidak lagi mengklaim strategi gagal pada episode yang reference market-nya belum cocok dengan screenshot.

## 4. Revalidation accounting invariant

Setelah semua future selesai:

```text
pending_revalidation harus 0
revalidation_completed harus sama dengan revalidation_submitted
```

Mismatch sekarang menjadi hard runtime error. Terminal juga mencetak:

```text
REVALIDATION_ACCOUNTING=PASS completed=N submitted=N
```

## Regression preservation

Wajib tetap benar pada VPS:

```text
MIRAUSDT = TARGET_FIRST
MITOUSDT = TARGET_FIRST
ADAUSDT = NO_READY
OPUSDT = NO_READY
LINKUSDT = NO_READY
EDUUSDT = NO_READY
CELRUSDT = NO_READY
CTSIUSDT = NO_READY
```

Geometri continuation v3.3.26 tetap dipertahankan, termasuk ZAMA:

```text
LOCAL_CONTINUATION_SUPPORT_WITH_ATR_FLOOR
risk sekitar 2.58%
TP1 sekitar 5.17%
```

## Local verification

```text
VERSION=3.3.27
PYTHON_COMPILE=PASS
EXPLICIT_TIMEDELTA_UNIT_GUARD=PASS
V3327_SOURCE_CONTRACT_GUARD=PASS
UNIT_TEST_TOTAL=225
UNIT_TEST_PASS=225
BLOCKED_TRADE_PLAN_REASON_INVARIANT=PASS
```

Network/domain acceptance tetap harus dijalankan pada VPS yang dapat mengakses Binance.
