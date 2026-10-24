# G1B production cutover — audit dan keputusan 2026-10-24

**Status: NO-GO. Tidak boleh menyebut G1B production sebelum acceptance berhasil. Scope tetap frozen** menurut [G1B_SCOPE_FREEZE_NO_EXPANSION_20261024.md](G1B_SCOPE_FREEZE_NO_EXPANSION_20261024.md).

## Bukti runtime via SentinelX (read-only)

- `spot-s8-public-market-bs.service` aktif, namun environment efektif `SPOT_V4_G1B_PUBLIC_SENDER_MODE=direct`, `PrivateNetwork=no`.
- Drop-in `99-g1b-bs-governed-unix-only-20261024.conf` sudah menyiapkan `governed_uds`, `PrivateNetwork=yes`, `AF_UNIX` only, tetapi **ditimpa** drop-in `zzzz-dev-public-market-data-only-20261024.conf` yang bertanda **NONPRODUCTION RECOVERY / TEMPORARY**. Komentar drop-in menyebut override sementara sampai **full-IP attestation** diterima.
- `spot-v4-s8-g1b-minute-heartbeat.timer` disabled/inactive; service efektif `SPOT_V4_G1B_MINUTE_HEARTBEAT=hold`. Kode heartbeat menolak mode selain `governed`/`diagnostic`, dan pada mode governed memerlukan broker dengan `PrivateNetwork=yes` serta `governed_uds`.
- `spot-v4-s8-g1b-web-rest-egress-guard.service` inactive. `fresh-rotation-web.service` active. Jangan aktifkan guard Web tanpa acceptance WebSocket/Web UI dan bukti isolasi.
- `spot-v4-macro-daily-0700-v1.timer` aktif dengan next trigger 2026-10-25 07:02 WIB; pemulihan timer tidak membuktikan readiness G1B.

## Keputusan operasional

**Jangan hanya menyalakan timer heartbeat atau menghapus drop-in dev**. Keduanya dapat memutus market data: direct egress sekarang menopang broker; governed path harus membuktikan full-IP quota ledger dan request berhasil sebelum cutover.

### Minimum acceptance (tanpa perluasan scope)

1. Buktikan identitas public egress IP dan seluruh Binance REST consumers yang *memang* masuk cakupan; pastikan weight ledger Binance aktual dan kebijakan limit satu-IP sesuai dokumen Binance terkini. Tidak perlu onboarding aplikasi/modul lain.
2. Buktikan broker `governed_uds` siap, permission UDS dan quota accounting berfungsi melalui pengujian terisolasi yang tidak mengubah production.
3. Siapkan rollback atomik ke drop-in dev saat ini, lalu maintenance cutover terarah pada broker **hanya jika** tes 1–2 lulus; verifikasi request public GET, status unit, receipt, dan tidak ada error baru.
4. Baru aktifkan heartbeat dengan mode sesuai kontrak, setelah attestation broker berhasil; verifikasi quota nyata. Web REST guard tetap independen dan tidak boleh mengganggu Web UI/WebSocket.
5. Periksa Macro Daily, Unified BS, Canonical Dev Paper, Web UI; dokumentasikan hasil PASS/FAIL dan SHA konfigurasi yang dipakai.

**Yang dilakukan pada sesi ini:** audit read-only, identifikasi drop-in dev override sebagai blocker utama, dokumentasi keputusan NO-GO. **Belum dilakukan:** cutover/activation; alasan: bukti full-IP attestation, ledger, dan uji governed path belum tersedia. Tidak ada perubahan runtime.

## Verifikasi tambahan 2026-10-24 13:04 WIB

Readiness preflight **dijalankan menggunakan UID 977 (spotv4market)**, bukan root, pada kode release yang tersedia. Hasil persis: `status=HOLD_COMPLETE_OWNER_ATTESTATION_MISSING`, `all_senders_wired=false`, `live_ip_admission=false`, `market_requests=0`, `state_mutations=0`, `trading_mutations=0`. File `/etc/bottrade-spot/spot_v4_s8_global_ip_owners_attestation_v1.json` **tidak ada**. Ledger directory `/var/lib/bottrade-spot-s8/g1b-real-ip-governor-v1` masih kosong. Status unit broker, Macro Daily timer, dan Web UI terverifikasi `active`. Karena full-IP owner attestation wajib dan belum ada, cutover tidak dapat dinyatakan aman/selesai; jangan membuat attestation atau angka kuota fiktif. Pengguna mengizinkan gangguan sementara, tetapi izin tersebut tidak menggantikan attestation yang valid. Tidak ada runtime mutation pada verifikasi ini.
