# Coin Screener v3.3.29 — Episode Controls and Live Quality Hardening

## Basis perbaikan

Shadow acceptance v3.3.28 menghasilkan 19 READY dengan 16 STOP_FIRST, 1 TARGET_FIRST, dan 2 FILLED_NO_EVENT. Sebagian besar kegagalan berasal dari `CONTINUATION_RECLAIM`, sementara episode EDU dan BEAMX menunjukkan bahwa `PUMP_SQUEEZE` juga memiliki winner nyata. Acceptance karena itu diubah dari identitas simbol menjadi identitas episode.

## Perubahan runtime

1. `CONTINUATION_RECLAIM` wajib memiliki impulse episode aktif.
2. Freshness continuation dibatasi maksimal 12 candle 15M setelah peak dan drawdown maksimal 4%.
3. Sell-volume contraction memakai bearish-volume share, bukan median volume yang diisi nol.
4. Trigger micro-LH harus strict `>` dengan buffer minimal 0,15% atau 2x spread.
5. Room continuation hanya sah di dalam episode aktif dan local resistance.
6. Plan ID tidak lagi memasukkan waktu scan; fallback episode merupakan hash struktur plan.
7. Persistent lifecycle store menekan plan baru ketika simbol masih memiliki plan READY/filled/unresolved.
8. Normal live scan mengarantina production READY `CONTINUATION_RECLAIM`; shadow mode tetap mengobservasinya.
9. `PUMP_SQUEEZE` dikarantina sampai replay ordered aggTrades membuktikan EDU dan BEAMX keduanya `TARGET_FIRST`; setelah artifact control PASS tersedia, lane ini dapat kembali menghasilkan production READY.

## Episode-level controls

Registry: `EPISODE_CONTROLS_V3329.json`

- EDU 24 Jul 2026 03:04:59 UTC — positive candidate Pump Squeeze.
- BEAMX 24 Jul 2026 04:19:59 UTC — positive candidate Pump Squeeze.
- OPN 24 Jul 2026 03:04:59 UTC — negative continuation control.
- EDU 23 Jul 2026 — negative Pump episode, terpisah dari EDU positive episode.
- STEEM 24 Jul 2026 — pending sampai plan geometry lama tersedia.

`replay_episode_controls_v3329.py` memakai ordered Binance aggregate trades setelah trigger untuk menentukan fill, TP1, dan invalidasi.

## Acceptance

Static/unit verification tidak menggantikan network acceptance. VPS wajib menjalankan:

```bash
bash scripts/replay_episode_controls_v3329.sh
bash scripts/replay_acceptance_cohort_v3329.sh
```

Pump Squeeze baru memiliki positive-control PASS bila EDU dan BEAMX keduanya `TARGET_FIRST` pada ordered trade replay.

## Primary kline evidence captured during build

Binance Spot 1M evidence places the first EDU TP1-cross candle at 2026-07-24 09:24 UTC and the first BEAMX TP1-cross candle at 2026-07-24 06:57 UTC. In both cases the target and invalidation are not inside the same 1M candle. The package still requires ordered aggTrades on VPS before finalizing the controls.

## Persistent production state

Live CLI stores active plans in `.screener_state/lifecycle_store_v3329.json`, independent from `--output-dir`, so deleting `output/` does not erase suppression state. Unresolved plans expire after 24 hours unless shadow acceptance resolves them earlier.
