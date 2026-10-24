# G1B — SCOPE FREEZE / NO EXPANSION (24 Oktober 2026)

**Keputusan operator: FINAL untuk scope saat ini.** G1B tidak boleh dikembangkan, diperluas, atau dijadikan dependency baru tanpa instruksi eksplisit operator yang membatalkan freeze ini. Prioritas proyek kembali ke kualitas deteksi kandidat coin pra-kenaikan, analisis, dan sinyal yang tepat waktu.

## Batas wajib

1. G1B hanya boleh mengatur **jalur permintaan Binance API yang memang telah disetujui dalam Bottrade-Spot**; bukan pembatas seluruh VPS, seluruh aplikasi, atau seluruh modul Spot.
2. **Dilarang** onboarding aplikasi lain di VPS (termasuk Market Intelligence, Futures, Bottrade Execute, atau aplikasi independen lainnya) ke G1B. Tidak boleh menambahkan proxy, shared lock, environment, service, timer, network interception, atau governor global baru untuk memaksa aplikasi lain masuk.
3. **Dilarang** memaksa modul yang tidak mengirim request Binance (Strategy Matrix/scoring, Canonical READY/admission, entry timing, database/cache, Web UI, Telegram, replay offline) melewati G1B. Modul yang memiliki request Binance hanya boleh mengatur **request egress-nya**, bukan keseluruhan pipeline.
4. **Dilarang** membuat perubahan G1B yang menghentikan, menunda tanpa batas, atau memblokir pipeline produksi, refresh data, publikasi Macro Daily, Unified BS, Canonical Signal Dev Paper, maupun Web UI. Bila limit Binance terdeteksi, pertahankan error/telemetry eksplisit dan lakukan investigasi terpisah; jangan diam-diam mematikan proses lain.
5. Existing integrations **tidak otomatis disetujui sebagai PROD**. Audit read-only, inventarisasi jalur aktif, dan pemulihan otomatisasi yang terganggu diperbolehkan; perluasan fitur atau cakupan G1B tidak diperbolehkan.
6. Perubahan di luar cakupan ini memerlukan **persetujuan eksplisit operator, bukti kebutuhan, analisis dampak, rencana rollback, dan verifikasi isolasi antar-aplikasi**. Jangan menafsirkan persetujuan perbaikan Macro Daily sebagai izin memperluas G1B.

## Fakta audit VPS (read-only; belum menjadi bukti kausal)

- Macro Daily memiliki drop-in `97-g1b-macro-independent-binance-rest-hold-20261024.conf` yang mengatur `SPOT_V4_G1B_RESEARCH_BINANCE_REST=hold`.
- Macro Daily timer teramati `enabled` tetapi `inactive`, dengan `Trigger: n/a`. **Belum terbukti** G1B yang menghentikan timer.
- Snapshot Macro Daily 2026-10-24 ada, dengan `PARTIAL_SOURCE`, `LOW`, dan `LATE_RECONSTRUCTION_FROM_CLOSED_CANDLES`; bukan bukti penerbitan terjadwal normal.
- Unified BS dan Canonical Signal Dev Paper mempunyai eksekusi terakhir sukses pada pemeriksaan, tanpa bukti keduanya diblokir G1B.
- Referensi G1B ditemukan di kode Macro Daily dan release Custom Signal; keberadaan kode tidak membuktikan aktivasi runtime.

## Acceptance untuk perbaikan terkait

- Timer Macro Daily kembali aktif dan memiliki next trigger 07:02 WIB; snapshot hari berikutnya terbit sesuai jadwal, dengan status sumber dan timestamp jelas.
- Unified BS, Canonical READY, Web UI, dan aplikasi VPS lain tetap berfungsi seperti sebelumnya.
- Tidak ada onboarding G1B baru, tidak ada governor lintas aplikasi, dan tidak ada perubahan pada pemilik otoritas READY/LIVE.
- Laporkan yang terverifikasi dan yang belum; dokumentasikan setiap perbaikan berikutnya di Git.

**Status dokumen:** scope freeze operator, bukan klaim bahwa konfigurasi runtime sudah diperbaiki.