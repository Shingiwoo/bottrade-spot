# Pre-Pump Quality and Rearm Contract — v3.3.33

## READY generation 1

Syarat minimum:

1. Fresh bullish CHoCH → BOS dan latest internal event tidak bearish.
2. Execution readiness memenuhi minimum.
3. Nearest resistance berada di atas harga dan room memenuhi gate.
4. Authoritative support sudah matang.
5. Premium-zone setup sudah melakukan accepted retest.
6. Closed trigger bullish, EMA13 naik, close di atas EMA13, serta volume reacceleration.
7. Invalidation berada di bawah support dengan ATR/spread buffer dan risiko masih dalam batas mode.
8. Gainer persistence memenuhi minimum saat evidence persistence tersedia.

## WAIT_RETEST

Dipakai bila struktur bullish masih valid tetapi:

- role-reversal support terlalu baru;
- role-reversal belum disentuh ulang; atau
- harga berada di premium zone tanpa retest yang diterima.

`WAIT_RETEST` bukan READY dan tidak boleh dikonsumsi executor.

## Rearm setelah terminal

Sinyal baru setelah stop/invalid harus memenuhi:

- cooldown minimum;
- plan ID baru;
- EMA13 hold minimum;
- higher low baru;
- EMA13 rising;
- trigger contract baru;
- room dan geometry masih lolos.

Plan terminal lama tidak dapat dipromosikan ulang.

## Outcome interpretation

`STOP_FIRST` tidak otomatis berarti arah jangka panjang salah. Report membedakan:

- `STOP_CONTINUED_DOWN`: stop valid dan harga tetap lemah;
- `STOP_THEN_REBOUND_ENTRY`: rebound terjadi tetapi belum mencapai target lama;
- `STOP_THEN_TARGET_LEVEL`: target lama tercapai setelah stop, tetapi tetap bukan kemenangan trade lama;
- generation berikutnya dinilai sebagai trade episode baru.
