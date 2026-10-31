# Performance R3 — Kalender laporan harian WIB, KPI dan riwayat kejadian (31 Oktober 2026)

**FINAL_STATUS: `PASS_PERFORMANCE_R3_DEPLOYED_VERIFIED`.** Sesi R3 dari rencana tiga sesi tambahan R1–R3 telah diimplementasikan, di-merge dan deployed secara Web-only. Halaman `https://bot.frixcore.com/performance` memerlukan login; tidak ada perubahan producer dan tidak ada bukti screenshot browser terautentikasi dalam sesi ini.

## Source dan scope

- Arsitektur dan kontrak referensi: `AGENTS.md`, `docs/ARCHITECTURE.md`, `docs/canonical/DATA_CONTRACTS.md`, `docs/operations/PERFORMANCE_R1_UI_20261031.md`, `docs/operations/PERFORMANCE_R2_DAILY_WIB_20261031.md`; R2 API private `GET /api/v2/performance/daily`.
- Implementasi UI [PR #1831](https://github.com/Shingiwoo/bottrade-spot/pull/1831), merge SHA `a2182b2ab6099a1fbae020b136e470bf27df6735`. Perbaikan proteksi aset sebelum deployment [PR #1832](https://github.com/Shingiwoo/bottrade-spot/pull/1832), **source deploy final SHA `0476d43d29aa2d93e1bc2f69fea692598c97628b`**.
- Halaman utama Performance tetap: filter Periode/Status/Gaya, enam KPI historis, grafik FAST/MEDIUM/SWING yang memakai evidence decisive, lalu panel **Laporan Harian — Pilih Tanggal WIB**, Riwayat Sinyal desktop14/mobile cards, Detail Rencana dan empat bagian Analisis Lanjutan tertutup.
- Laporan harian **terpisah** dari filter Periode/Status/Gaya yang memakai `fill_at`. Pemilih kalender native `input[type=date]` (`#performanceDailyDate`) default tanggal kalender **Asia/Jakarta** (formatToParts, bukan timezone lokal browser), pilihan tanggal maksimal hari ini, tombol Tampilkan dan Hari Ini. Query API adalah `date=YYYY-MM-DD&page=N&page_size=25`.
- Enam KPI R3 membaca **langsung** nilai `summary.signal_issued`, `paper_filled`, `tp1_qualified`, `tp1_observed_unqualified`, `invalidated`, `unique_signals_with_activity` dari backend R2. Tidak ada perhitungan jumlah dari DOM, rate/win-rate, PnL, atau pencampuran sumber A2.
- Cohort terpisah `issued_cohort_current` menampilkan `issued_count`, `filled_as_of_snapshot`, `tp1_qualified_as_of_snapshot`, `currently_terminal`; label penjelas menekankan bahwa **status adalah saat snapshot terkini**, bukan status akhir hari lampau.
- Daftar event desktop menggunakan table read-only enam kolom (waktu kejadian WIB, koin, gaya trading, jenis kejadian, ID, status snapshot); mobile <=720px memakai kartu dari **array `rows` yang sama**. Pagination menggunakan `pagination.page/pages/total/from/to` server. Data dinamis ditulis menggunakan `textContent` dan DOM element factory (tanpa inject `innerHTML`).
- Event `TP1_QUALIFIED` dan `TP1_OBSERVED_UNQUALIFIED` diberi label terpisah. `INVALIDATED` adalah kejadian invalidasi, **bukan otomatis kegagalan PRE-TP1**. Satu sinyal dapat mempunyai beberapa event pada tanggal yang sama atau berbeda; jumlah kejadian bukan jumlah sinyal unik.
- Laporan hari sebelum `activation_watermark` mendapat peringatan keterbatasan cakupan; source `UPDATING/STALE` dilabeli snapshot non-live; bila API HTTP503 atau kontrak respons tidak cocok, kartu menjadi `—` dan status menjadi **data tidak tersedia**, bukan `0` palsu. Nol teramati tetap angka `0`. Qualified TP1 tanpa timestamp valid tidak dialokasikan sembarangan ke tanggal. Tidak ada keuntungan terealisasi atau EOD reconstruction.
- Sinkronisasi dengan refresh Performance yang sudah ada melalui event `performance:refreshed`; **tidak ada timer refresh kedua**. `AbortController` dan `requestId` mencegah respons tanggal lama menimpa tanggal terpilih baru; pause permintaan ketika tab hidden, dan muat ulang ketika kembali terlihat.

## Keamanan dan file runtime

- Pengaman existing `web_access.private_path` melindungi aset `/static/performance.*` tetapi **tidak** melindungi nama awal `/static/performance_daily.js`. Audit pre-deploy menemukan hal itu sebelum cutover; PR #1832 mengganti nama menjadi **`/static/performance.daily.js`**, menghapus underscore asset dari Git dan memperbarui tes. `web_access.py` **tidak diubah/dilonggarkan**. GET tanpa sesi ke JS baru dan lama tetap HTTP401 setelah cutover.
- Perubahan runtime **tepat empat file** relatif ke release R2:
  - `spot_v4_web/static/performance.html` Git blob `8ef52182d6f46740c7fea3043efd515dd0a1e4a9`;
  - `spot_v4_web/static/performance.js` Git blob `d85a5fcda57fc00a8590d864a452275e7d7097ce` (hanya trigger refresh event);
  - `spot_v4_web/static/performance.daily.js` Git blob `53670e27e392e474997546bd14f2bca4afe4fc96` (presentasi laporan harian);
  - `spot_v4_web/static/app.css` Git blob `30bea5eac0bff7b042b56c49ee76ea1a09fe1079`, selector baru scoped ke `.performance-page`.
- `spot_v4_web/app.py` dan `performance_daily.py` backend R2, `web_access.py`, `static/app.js` root, API Performance lama, BS/READY/PAPER producer, M37, Binance, Telegram, BE dan LIVE seluruhnya **tidak berubah**. Susunan root dashboard yang dikunci (6 konteks, Macro kiri, Movers kanan desktop) tidak disentuh.

## QA exact source dan bukti deployment

- QA sumber final branch SHA `be3c5d7832e1f0bd12ceb4aec96f886b2d82b0d5` setelah penggantian nama aset: **37/37 targeted regressions PASS**, termasuk R2 strict WIB/date/producer event tests, P1–P4/R1, parser HTML/ID/tables, fixture DOM R3 (tanggal default WIB, ganti tanggal mereset page, pagination server, TP1 terverifikasi versus hanya teramati, nilai 0, status UPDATING, HTTP503 kosong, validasi tanggal, mobile versus desktop) dan `node --check` kedua JS PASS.
- Source hasil merge final Git SHA `0476d43d29aa2d93e1bc2f69fea692598c97628b` dan blobs di atas diverifikasi via Git fetch di VPS sebelum deploy; old release R2 masih aktif sampai health gate dua FRESH.
- Deploy: `/health` pertama UPDATING; kemudian **#3/#4 FRESH berurutan**. Stage immutable dari R2 dengan empat file reviewed; restart **hanya** `fresh-rotation-web.service`; `/health` postrestart langsung FRESH.
- Post-verify: tanpa login `/performance` tetap **Akses Privat**, GET `/static/performance.daily.js`, `/static/performance.js`, `/api/v2/performance/daily` serta old private APIs **HTTP401**. Publik `/static/app.css?v=performance-r3-calendar-20261031-r1` cocok byte dengan source deployed. HTML/JS privat diverifikasi **dari trusted release terhadap Git** (bukan HTTP tanpa sesi). Root dashboard tetap utuh, `/api/v3/live-root` M37 `primary4_active=true`, `omitted_without_reason_count=0`, `selected_count=4` saat verifikasi.
- **Release produksi aktif:** `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-performance-r3-0476d43d-20261031`.
- **Rollback:** `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-performance-r2-2f2176af-20261031`.
- Receipt: `/home/coin_screener_v4_0_0_rc1_1/presentation/deployments/web-performance-r3-0476d43d-20261031-receipt.json`, `PASS_PERFORMANCE_R3_DEPLOYED_VERIFIED`, `pre_health=TWO_FRESH`, `post_health=FRESH`, `private_page_daily_js_and_apis=HTTP401_PASS`, `source_focused_tests=37_PASS`, `js_node_checks=2_PASS`, `M37_omission_guard=0`, `trading_mutation=NO`.

## Penerimaan dan keterbatasan

| Sesi | Status |
| --- | --- |
| R1 — hierarchy UI Performance | COMPLETE / DEPLOYED |
| R2 — backend read-only calendar WIB | COMPLETE / DEPLOYED |
| **R3 — kalender, KPI dan daftar aktivitas** | **COMPLETE / DEPLOYED** |

- **Tidak mengklaim visual browser login atau respons HTTP200 JSON dalam sesi terautentikasi**. VPS tidak memiliki browser visual terautentikasi. Frontend diuji melalui DOM fixtures dan source diisolasi, backend R2 diuji handler asli dalam test terisolasi; HTTP401 dan parity server diuji pada runtime produk. Browser-based visual/aksesibilitas final dapat dilakukan terpisah melalui sesi login yang diizinkan.
- Laporan bersifat **post-activation Signal Dev**. Periode historis sebelum sumber aktif tidak boleh disebut tanpa aktivitas seumur hidup; status berkala mungkin kembali `UPDATING` saat producer canonical menjalankan siklus walaupun cutover pernah lolos FRESH.
- User dapat hard refresh halaman setelah login bila browser masih menyimpan markup sebelumnya; asset pin CSS/JS sudah dipisahkan untuk release immutable.
