# Spot V4 Multi-Strategy Signal Contract V1

**Status: NORMATIVE / MANDATORY**

1. Spot V4 wajib menggunakan Multi-Strategy Signal Layer.
2. Setiap signal wajib memiliki `strategy_id`, `strategy_version`, `signal_id`, dan strategy-specific detection/generation identity.
3. Strategy berbeda pada symbol yang sama adalah signal/position paper berbeda. Symbol-only dedup dilarang.
4. Strategy yang sudah admitted wajib memasukkan seluruh valid signal ke paper lifecycle dan freeze pre-outcome.
5. `CONTINUATION_V4` tetap ACTIVE_PAPER. `MACRO_SCALP_V1` adalah strategy independen yang disetujui untuk integrasi. Early Entry dan Detection Limit/Retry tetap SHADOW sampai evidence cukup.
6. Semua admitted strategy wajib memakai TP Leader / Dynamic Target Ladder yang sudah aktif. +4/+8/+12/+20 hanya benchmark research, bukan TP production hard-coded.
7. Paper wajib menyimpan seluruh TP Leader, `highest_tp_hit`, `first_hit_at` per TP, `invalid_at`, MFE dan MAE.
8. Telegram tidak membuat topic baru. Satu `signal_id` = satu message dan lifecycle di-update dengan edit message yang sama.
9. Selama umur posisi <=24 jam dari `fill_at`, TP/INVALID menampilkan jam saja (`HH:MM WIB`). Setelah >24 jam boleh `DD-MM-YYYY HH:MM WIB`. Storage tetap full UTC.
10. Multi-Strategy boleh difilter berdasarkan forward edge terbaik per `strategy_id + strategy_version + market_regime`, tanpa outcome leakage.
11. Shared BTC/USDT.D/kline/context wajib direuse bila exact causal evidence sudah tersedia agar tidak menambah beban collector.
12. Historical backfill, post-outcome target reconstruction, target mutation setelah freeze, silent cross-strategy overwrite, dan live-order change tetap dilarang.

Arsitektur wajib:

`Shared Data -> Multi-Strategy -> Common Paper Lifecycle -> TP Leader -> TP/INVALID Tracking -> Telegram Message Edit`

