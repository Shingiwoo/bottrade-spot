# Coin Screener v3.3.26 — Quality Trigger & Continuation Geometry

## Dasar perbaikan

Audit VPS v3.3.25 membuktikan runtime sehat dan mampu menghasilkan READY, tetapi
kualitas domain belum lolos:

```text
STATIC_AND_UNIT=PASS
MIRA=TARGET_FIRST
MITO=TARGET_FIRST
POSITIVE_CONTROL_PASS=2/2
LATE_READY_STOP_FIRST=6
FULL_COHORT=FAIL
```

Enam kasus negatif terdiri dari dua Main Pullback (`ADA`, `OP`) dan empat
`PUMP_SQUEEZE` (`LINK`, `CTSI`, `EDU`, `CELR`). Semua memiliki
`before_pump_complete=false` dan `STOP_FIRST`. ZAMA berhasil ditemukan sebagai
`CONTINUATION_RECLAIM`, tetapi invalidasi berbasis support 4H menghasilkan risk
sekitar 20% dan target minimum sekitar 40%.

## 1. Pump-owned execution trigger

v3.3.25 menggunakan kontrak Pump tanpa pemeriksaan strategi:

```text
passed=true
reason=PUMP_TRIGGER_CONTRACT_UNCHANGED
```

v3.3.26 menggantinya dengan kontrak closed-candle yang fail-closed. Kandidat Pump
sekarang membutuhkan:

```text
bullish closed candle
EMA13 rising
close above EMA13
fresh micro-high break atau EMA13 reclaim
quote-volume reacceleration
mode ownership
```

`FAST_RELOAD` tetap didukung, tetapi hanya ketika pola immutable benar dan volume
current/immutable memenuhi ambang. `PUMP_SQUEEZE` dan `REVERSAL_WATCH` tidak dapat
lolos hanya karena dua candle bertahan di atas EMA13; harus ada reclaim atau break
baru.

## 2. Local continuation invalidation

`CONTINUATION_RECLAIM` sekarang memprioritaskan support eksekusi closed 15M:

```text
EMA13_15M
EMA21_15M
recent SWING_LOW_15M
```

Invalidasi memakai support terdekat yang valid dengan ATR 15M floor dan policy:

```text
LOCAL_CONTINUATION_SUPPORT_WITH_ATR_FLOOR
```

Support HTF tetap menjadi fallback bila struktur lokal tidak tersedia. Mode lain
tetap memakai kebijakan HTF lama.

## 3. Pullback quality gate

Pullback dengan kombinasi berikut tidak lagi dapat menjadi kandidat READY:

```text
HHLL4H=CHOPPY
volume_4h=DECREASING
```

Statusnya menjadi:

```text
WAIT_TRIGGER_RISK
risk_flag=CHOPPY_HTF_WITH_DECREASING_VOLUME
```

Gate ini menargetkan pola ADA/OP tanpa melonggarkan atau merusak MITO.

## 4. RR comparison dan blocker eksplisit

Perbandingan RR menggunakan epsilon numerik konsisten. Trade plan yang sebenarnya
berada di bawah minimum sekarang menghasilkan:

```text
REWARD_RISK_BELOW_MIN
```

bukan `TRADE_PLAN_INCOMPLETE_UNCLASSIFIED` akibat perbedaan nilai raw dan tampilan
hasil pembulatan.

## 5. Quality cohort semantics

Harness v3.3.25 memperlakukan seluruh delapan kasus sebagai positive control. Itu
membuat perbaikan false-positive tetap terlihat gagal ketika signal buruk sudah
berhasil ditolak.

v3.3.26 memisahkan:

```text
Positive controls:
- MIRAUSDT harus TARGET_FIRST, before pump, no severe chase
- MITOUSDT harus TARGET_FIRST, before pump, no severe chase

Negative controls:
- ADAUSDT
- OPUSDT
- LINKUSDT
- CTSIUSDT
- EDUUSDT
- CELRUSDT
  wajib tidak menghasilkan READY_SIGNAL
```

Target akhir harness:

```text
QUALITY_POSITIVE_PASS=2/2
QUALITY_NEGATIVE_REJECT_PASS=6/6
PASS_V3326_FULL_QUALITY_COHORT
```

## 6. Adaptive missed-mover replay

Replay tidak lagi memakai satu checkpoint setelah kenaikan. Untuk setiap pair Spot,
sistem:

1. mengambil sejarah 5M lebih lebar;
2. mengikat episode pada low terendah dalam window ranking 24 jam;
3. mencari first 4% touch setelah anchor;
4. membangun checkpoint coarse-to-fine sebelum anchor, antara anchor dan touch,
   tepat sebelum touch, saat touch, dan saat screenshot;
5. menjalankan Main diagnostic, Pump, serta historical revalidation;
6. memisahkan waktu first candidate dari first canonical READY.

Artifact tetap `diagnostic_only` karena exact production admission snapshot pada
setiap checkpoint tidak tersedia.

## 7. ZKC/ZAMA wrapper no-clobber

Exact evidence divalidasi sebelum output dibuat. File hilang, JSON rusak, atau schema
salah menghasilkan exit code `10` tanpa menghapus artifact diagnostic sebelumnya.
Diagnostic dan exact run disimpan pada directory timestamp terpisah.

## Validasi lokal

```text
VERSION=3.3.26
PYTHON_COMPILE=PASS
UNIT_TEST_SUITE=216_PASS
EXPLICIT_TIMEDELTA_UNIT_GUARD=PASS
V3326_SOURCE_CONTRACT_GUARD=PASS
BLOCKED_TRADE_PLAN_REASON_INVARIANT=PASS
```

## Batas klaim

Environment build tidak dapat me-resolve `api.binance.com`. Karena itu hasil berikut
masih wajib dibuktikan di VPS:

```text
MIRA/MITO positive regression
6/6 negative-control rejection
ZAMA local trade-plan geometry
adaptive missed-mover replay
full live signal quality
ZKC exact admission acceptance
```

Status sebelum acceptance VPS:

```text
LOCAL_STATIC_AND_UNIT=PASS
DOMAIN_ACCEPTANCE=PENDING
PRODUCTION_FINAL=NO
```
