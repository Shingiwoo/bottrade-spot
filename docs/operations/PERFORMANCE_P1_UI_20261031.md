# Performance P1 UI/UX — 2026-10-31

**Status final sesi: CODE_MERGED / SOURCE_QA_PASS / DEPLOY_BLOCKED_HEALTH_UPDATING / NO_RUNTIME_CHANGE.** Jangan menganggap P1 sudah tayang. Ini adalah sesi pertama dari master plan Performance P1–P4 dan hanya menyentuh label/penyajian ringkasan serta filter, tanpa perubahan data, API, kalkulasi, atau aturan trading.

## Sumber dan kontrak

- Repo: `Shingiwoo/bottrade-spot`. PR implementasi [#1817](https://github.com/Shingiwoo/bottrade-spot/pull/1817), merge SHA **`bf87c70a534463341b575be38ff9912cde6a1f44`**.
- Arsitektur terbaru: `AGENTS.md`, `docs/ARCHITECTURE.md`, `docs/canonical/DATA_CONTRACTS.md`. M21 sole canonical READY, M22 PAPER only, M37 Web read-only, BE disconnected, LIVE off. Performance adalah laporan Signal Dev dan cohort riset yang terpisah, bukan hasil transaksi akun riil.
- Web aktif saat audit: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-primary4-readable-9933475e-20261031`, `fresh-rotation-web.service`, domain `bot.frixcore.com`.
- `/performance` **privat**. GET tanpa sesi login menampilkan `Akses Privat`. Source-audit dan tes terfokus BUKAN screenshot visual dashboard yang terautentikasi; jangan bypass authentication.

## Satu patch P1 (kode sudah merge; belum terpasang)

- `spot_v4_web/static/performance.html`: judul `Kinerja Sinyal`, filter `Periode / Status / Gaya Trading`, gaya `Scalping (FAST) / Day Trading (MEDIUM) / Swing Trading (SWING)`, label KPI ringkas berbahasa Indonesia, penjelasan TP1 bukan realized win rate dan `Laba/rugi terealisasi — Belum tersedia`. TP3–TP10 tetap tersedia dalam opsi lanjutan.
- Nilai asli semua pilihan `period`, `status`, `lane` dan ID `total / filled / active / terminal / tp1` tetap sama; keenam kartu dipertahankan, tidak ada simulasi nilai profit baru.
- Perbedaan cakupan filter dibuat eksplisit: *ringkasan + riwayat* memakai Periode/Status/Gaya; *evidence strategi* memakai Periode saja; *registry kesiapan bukti* sumber terpisah.
- `spot_v4_web/static/performance.js`: presentasi status sumber menjadi `Data terbaru (FRESH)` / `Sedang diperbarui (UPDATING)` / dst; label `Halaman` dan empty-state bahasa Indonesia. Tidak mengubah fetch endpoint `/api/v2/performance`, `/api/v2/performance/evidence`, `/api/v2/research/evidence`, TP1 calculations, refresh scheduling, navigation, or decision authority.
- `spot_v4_web/static/app.css`: aturan khusus hanya `.performance-page`, KPI 3 kolom desktop/2 mobile, filter 3 kolom desktop/2 tablet/1 HP kecil, teks KPI/filter lebih terbaca. Layout root (enam kartu konteks, Macro BTC kiri, Market Movers kanan) tidak diubah.
- Cache pins pada `performance.html`: `performance-p1-id-20261031-r1` untuk JS/CSS.
- Tes lama yang mengunci pin cache immutable diperbarui, plus regression P1 yang memeriksa nilai filter/ID/rumus API tetap sama.

## Bukti QA

- Di VPS, exact Git source branch `f4062c57150bfe260489f63af4d3eea9608bb7ed` diisolasi dan diuji: **18/18 focused tests PASS** dari foundation, evidence, refresh, observability dan regression P1; `node --check` untuk `performance.js` PASS.
- Blobs hasil merge: `performance.html=2bc443700b634f4eb9ad59647272e99004b6318e`, `performance.js=41cda7113df2b14e83602e3eebd4962a59282e09`, `app.css=f0d2b4e9282af714f075ec1833e5d7a340c4fcdf`. Tiga file runtime ini saja yang berubah dari active Web. `app.js` dan `web_access.py` tidak berubah.
- Tidak ada GUI screenshot langsung browser login, perangkat mobile, atau verifikasi ukuran visual nyata pada sesi ini.

## Pengaman deployment dan alasan penundaan

- Root preflight SHA dan kesetaraan source PASS. GET `/performance` tanpa sesi tetap `Akses Privat` (PASS).
- Deployment mensyaratkan **dua GET `/health` berturut-turut `FRESH`** sebelum stage/cutover. Hasil: 14/14 pemeriksaan pertama `UPDATING`; 8/8 pemeriksaan berikutnya `UPDATING` dengan `ui.update_reason=CANONICAL_CYCLE_IN_PROGRESS:M10,M14,M18,M19,M21`; tambahan 8/8 `UPDATING`. `ok=true` sendiri tidak memenuhi syarat dua `FRESH`.
- **TIDAK ADA** staging release baru, symlink cutover, restart unit, atau perubahan runtime. Release lama `web-primary4-readable-9933475e-20261031` tetap aktif. **Tidak ada receipt PASS**.
- Audit diagnosis M10/M14/M18/M19/M21 harus read-only terlebih dahulu dan terpisah dari patch UI. Jangan memaksa update/restart producer untuk mengakali health gate.

## Handoff sesi berikutnya

1. Periksa Git main SHA dan tiga reviewed blobs, aktif Web release, akses privat, dan nilai M37 omission guard.
2. Jalankan preflight dua `/health=FRESH` berturut-turut; jika belum lulus, berhenti tanpa deploy.
3. Bila lulus, buat immutable Web release `web-performance-p1-bf87c70a-20261031` dari release aktif, ganti tepat tiga file reviewed, rollback ke release aktif sebelumnya, restart hanya `fresh-rotation-web.service`.
4. Postverify: `/health=FRESH`, akses privat tidak bocor, HTTP-served JS/CSS byte parity, `app.js`/auth tidak berubah, root dashboard tetap utuh, M37 omission guard 0; baru buat receipt `PASS_PERFORMANCE_P1_DEPLOYED_VERIFIED` dan pembaruan dokumen status.
5. P2 grafik, P3 riwayat/mobile, dan P4 visual QA belum dimulai; tidak otomatis dikerjakan dalam sesi ini.


## 2026-10-31 — Production PASS closeout — P1 Kinerja Sinyal

**FINAL_STATUS: `PASS_PERFORMANCE_P1_DEPLOYED_VERIFIED`.** Status `DEPLOY_BLOCKED_HEALTH_UPDATING / NO_RUNTIME_CHANGE` pada bagian sebelumnya adalah **riwayat pemeriksaan awal**, bukan status terkini. Tidak ada perubahan lanjutan pada rumus/metrik, market/entry authority, atau backend.

### Recovery dan dua batas keamanan

- P1 source yang telah di-merge pada [PR #1817](https://github.com/Shingiwoo/bottrade-spot/pull/1817), exact SHA `bf87c70a534463341b575be38ff9912cde6a1f44`, masih sama dengan Git main `4a7e6c131e978afd6da5c00422ce88bdee5bddb9` untuk kelima file Web relevan (tiga berubah dan `app.js` serta `web_access.py` yang tidak diubah). QA source sebelumnya **18/18 PASS**, `node --check performance.js` PASS.
- Pemeriksaan sebelumnya menolak deploy karena `/health=UPDATING`. Diagnosis read-only memastikan `spot-v4-unified-bs-v1.service` sedang menjalankan siklus producer canonical; status `ui.update_reason` berpindah antar-M08/M10/M14/M18/M19/M21, sementara Web tetap aktif dan M37 omission guard 0. **Bukan** bukti Web gagal atau alasan untuk restart producer.
- Pada 2026-10-31 sekitar `10:23:32Z–10:23:33Z` Web menghasilkan **dua respons `FRESH` berturut-turut**, tanpa intervensi producer. Upaya cutover pertama lolos health namun auto-rollback saat verifier salah mengharapkan GET tanpa login untuk `/static/performance.js` menghasilkan HTTP 200. Read-only audit `web_access.private_path` memastikan `/performance`, API Performance, dan `/static/performance.js` adalah private; HTTP **401** tanpa login adalah kontrak yang **benar**. Tidak ada kebocoran sesi, bypass auth, atau perubahan ACL.
- Upaya berikutnya tetap tidak melakukan cutover selama `UPDATING`; kemudian pemantauan read-only kembali melihat enam `FRESH` berturut-turut. Pada cutover final `2026-10-31T10:29:44Z`, gate ulang dua `FRESH` PASS, immutable stage yang sebelumnya dibuat cocok byte-exact terhadap Git, dan service Web-only di-restart. Postrestart `/health=FRESH` PASS.
- Verifikasi akses: GET tanpa sesi `/performance` tetap menampilkan `Akses Privat`; GET `/static/performance.js` dan `/api/v2/performance` tetap HTTP 401; read-back *local trusted release files* memastikan JS/HTML privat cocok persis blob Git. Karena route privat, **tidak mengklaim HTTP-served private JS byte-parity tanpa login**. HTTP `/static/app.css` (publik) cocok byte-exact dengan file release. Akses auth sama karena `web_access.py` tidak diubah.
- Root Web `GET /` tetap menampilkan menu Indonesia dan panduan status Primary-4. `/api/v3/live-root` sesudah cutover: `primary4_active=true`, M37 `omitted_without_reason_count=0`, `selected_count=4` pada saat cek (nilai real-time dapat berubah). BS, M21 READY, M22 PAPER, Macro/Movers, M23 Telegram, BE, LIVE serta Binance endpoints tidak berubah.

### Exact immutable release

- **Aktif:** `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-performance-p1-bf87c70a-20261031`.
- **Rollback tersedia:** `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-primary4-readable-9933475e-20261031`.
- **Runtime delta tepat tiga file:** `spot_v4_web/static/performance.html` (blob `2bc443700b634f4eb9ad59647272e99004b6318e`), `performance.js` (blob `41cda7113df2b14e83602e3eebd4962a59282e09`), dan shared `app.css` (blob `f0d2b4e9282af714f075ec1833e5d7a340c4fcdf`; aturan baru hanya scoped ke `.performance-page`). Tidak ada perubahan `app.js` root ataupun `web_access.py`.
- **Receipt root:** `/home/coin_screener_v4_0_0_rc1_1/presentation/deployments/web-performance-p1-bf87c70a-20261031-receipt.json` dengan `status=PASS_PERFORMANCE_P1_DEPLOYED_VERIFIED`, `pre_health=TWO_CONSECUTIVE_FRESH`, `post_health=FRESH`, `protected_js_api_401=PASS`, `private_asset_disk_git_parity=PASS`, `public_css_http_disk_parity=PASS`, `M37_omission_guard=0`, `trading_mutation=NO`.

**Remaining boundaries:** Browser visual QA dalam sesi login (desktop/HP) belum dilaksanakan; tidak ada klaim screenshot performance setelah login. P2 grafik, P3 riwayat/mobile, P4 verifikasi visual/konsistensi adalah sesi terpisah dan belum otomatis dimulai. Status `FRESH` adalah health gate **pada saat cutover**, bukan janji bahwa antarsiklus canonical tidak akan pernah kembali menampilkan `UPDATING`.
