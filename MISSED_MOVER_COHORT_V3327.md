# Missed-Mover Ranking-Parity Cohort v3.3.27

## Spot cohort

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

## Perubahan metodologi

v3.3.26 mengukur expansion dari global low 24 jam. Metode itu tidak parity dengan ranking Binance.

v3.3.27 melakukan urutan berikut:

```text
1. Ambil last closed 5M sebelum screenshot_at.
2. Ambil last closed 5M pada rolling reference screenshot_at - 24h.
3. Hitung computed_change_pct.
4. Bandingkan dengan screenshot_change_pct.
5. Hanya bila parity lolos, cari first +4% touch dari rolling reference price.
6. Bangun adaptive checkpoints dan jalankan Main/Pump replay.
```

## Artifact parity fields

```text
ranking_parity.available
ranking_parity.passed
ranking_parity.screenshot_price
ranking_parity.reference_price
ranking_parity.computed_change_pct
ranking_parity.change_error_pct_points
ranking_parity.reference_time_error_minutes
strategy_replay_skipped
strategy_replay_skip_reason
```

## Interpretasi

```text
parity=false
```

berarti screenshot dan historical reference belum cocok. Itu bukan bukti strategi gagal.

```text
parity=true + ready_before_first_4pct_touch=false
```

baru dapat dipakai sebagai missed-mover domain evidence.

Token Alpha/non-Spot tetap berada di luar scope Spot:

```text
YALAUSDT
ATHUSDT
STBLUSDT
RIVERUSDT
TAGUSDT
ROAMUSDT
LABUSDT
```
