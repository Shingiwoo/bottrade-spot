# PRE_PUMP_STRUCTURE_ARMED — v3.3.32

## Tujuan

Menutup promotion gap ketika top-gainer diagnostic sudah menemukan struktur awal pump tetapi seluruh lane lama menolak kandidat karena RSI/Stoch/slow-HTF context.

Lane ini **bukan** jalur bypass kualitas. Diagnostic membership saja tidak pernah cukup untuk READY.

## Lifecycle

```text
GAINER_DIAGNOSTIC
→ PRE_PUMP_WATCH
→ WAIT_TRIGGER
→ READY_SIGNAL
→ AVOID_CHASE
→ POST_PUMP_REARM
```

## Promotion contract

Promosi dari diagnostic ke Main hanya terjadi jika seluruh syarat struktural terpenuhi:

```text
fresh setup bullish CHoCH→BOS
setup bias bullish
latest internal event tidak bearish
SMC direction gate passed
execution readiness >= 4/5
phase bukan POST_PUMP_RETRACE
chase distance dari trigger <= 2.5%
nearest active resistance masih berada di atas harga
```

Room ke nearest resistance menentukan status:

```text
room >= 4%  → WAIT_TRIGGER
room < 4%   → PRE_PUMP_WATCH + WAIT_RESISTANCE_BREAK_RETEST
```

## Trigger contract 5M

READY tetap memerlukan closed-candle revalidation:

```text
bullish close
close di atas EMA13 yang naik
closed reclaim di atas trigger reference
fresh micro-high break / EMA reclaim / acceptance
volume reacceleration
complete trade plan
valid structural invalidation
RR dan risk cap valid
SMC direction tetap bullish
S&R room gate tetap pass
anti-chase pass
```

## Legacy context

Untuk lane ini, kondisi berikut tidak menjadi universal hard blocker:

```text
RSI 1D rendah
Stoch 1H/15M tidak dari oversold
4H belum full bullish
volume belum anomaly pada fase watch
```

Kondisi tersebut tetap dicatat sebagai context/warning. Hard blocker tetap berlaku untuk stale data, likuiditas buruk, wide spread, bearish structure terbaru, post-pump retrace tanpa rearm, room ilegal, severe chase, dan trade geometry tidak lengkap.

## Acceptance control

`COTI_PRE_PUMP_CONTROL_V3332.json` menguji:

- fresh setup bullish CHoCH→BOS;
- internal bullish BOS;
- execution readiness 5/5;
- room 4.055%;
- promosi menjadi `WAIT_TRIGGER`;
- bearish internal control ditolak;
- post-pump retrace control ditolak.

Fixture ini merupakan deterministic contract control, bukan klaim outcome live atau exact exchange replay.
