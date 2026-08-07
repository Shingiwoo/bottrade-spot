# Missed-Mover Adaptive Cohort v3.3.26

## Binance Spot cohort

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

## Perubahan dari v3.3.25

v3.3.25 hanya mengevaluasi satu checkpoint yang berada setelah mayoritas pergerakan.
v3.3.26 melakukan backward reconstruction terhadap episode ranking 24 jam:

```text
24h anchor low
first 4% threshold touch
pre-anchor checkpoints
intra-impulse checkpoints
pre-touch checkpoint
touch checkpoint
screenshot checkpoint
```

Untuk setiap checkpoint disimpan:

```text
historical ticker
Main lane status dan blockers
Pump lane status dan blockers
trade-plan evidence
historical READY outcome
first Main candidate
first Pump candidate
first canonical READY
READY before first 4% touch
```

## Batas scope

Token berikut tetap bukan pair Binance Spot USDT pada audit sebelumnya dan tidak
masuk regression Spot:

```text
YALAUSDT
ATHUSDT
STBLUSDT
RIVERUSDT
TAGUSDT
ROAMUSDT
LABUSDT
```

Dukungan token tersebut memerlukan adapter Binance Alpha terpisah.
