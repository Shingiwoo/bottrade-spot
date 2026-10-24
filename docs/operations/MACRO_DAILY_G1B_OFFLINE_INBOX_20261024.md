# Macro Daily 07 WIB — G1B offline source-inbox consumer

**Scope:** Observasi BTC, tanpa READY/trading. Jangan menyalakan timer `spot-v4-macro-daily-0700-v1.timer` lama karena sudah dipause untuk pengamanan shared-IP G1B.

## Alur yang diizinkan

1. Feeder **terpisah** yang sudah diaudit mendapatkan candle BTCUSDT dari konektor Binance resmi atau shared-IP owner yang nantinya diotorisasi. Consumer ini **tidak** mengambil data dari Binance melalui REST/WebSocket.
2. Feeder menyimpan immutable JSON pada
   `research/spot_v4_weekly_macro_context_v1/daily_source_inbox/YYYY-MM-DD.json`.
3. JSON wajib memuat `provider=BINANCE_FIRST_PARTY_PLUGIN`, `asset=BTCUSDT`, `cutoff_utc` cut-off 00:00 UTC, `close_ms` cut-off - 1ms, dan `series` 1D (3 bar), 4H (8), 1H (12), 15M (12) format Binance REST kline. Semua 4 timeframe harus kontinu dan sudah close tepat cut-off. Jangan gunakan candle dari setelah jam 07.00 WIB.
4. Consumer systemd network-denied memeriksa paket dan memanggil Macro Daily V1 dengan injected **offline fetch callback**, tidak pernah membuka network. Berkas harian atomik dan immutable; hari yang sudah terbit menjadi `ALREADY_PUBLISHED`.
5. Jika feeder belum menyediakan paket, consumer mengeluarkan `WAIT_APPROVED_SOURCE_PACKET`. **Jangan** menyebut ini fresh/otomatis selesai. Kualitas source / keaslian operator tetap perlu diverifikasi oleh feeder yang menulis JSON.

## Jadwal

07:04, 07:14, 07:34, 08:04, 09:04 WIB. Timer hanya menjalankan verifikasi inbox lokal. Jika sumber terlambat, publikasi ditandai `LATE_RECONSTRUCTION_FROM_CLOSED_CANDLES`. Tidak mengubah M1/M2/M3/M7, tidak membangkitkan sinyal trading, dan tidak memodifikasi G1B network hold.

## Penghalang produksi yang masih ada

G1B shared-IP owner/collector belum memberikan packet harian otomatis yang diotorisasi. Arsip capital rotation lokal terakhir terbit 21 Oktober untuk D1 dan awal Oktober untuk H1, tanpa 15M; tidak memenuhi data freshness. **Memasang consumer dan timer saja tidak membuktikan fresh daily source besok.** Jangan aktifkan raw Binance REST dari VPS. Sertifikasi shared governor atau feeder eksternal yang sudah disetujui tetap perlu sebelum fitur dapat diklaim benar-benar end-to-end otomatis.
