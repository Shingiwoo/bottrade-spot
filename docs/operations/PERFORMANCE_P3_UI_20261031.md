# Performance P3 — Riwayat sinyal mobile (31 Oktober 2026)

**FINAL_STATUS: `PASS_PERFORMANCE_P3_DEPLOYED_VERIFIED`.** Sesi 3 dari master plan Performance P1–P4 sudah selesai untuk scope riwayat canonical responsif tanpa perubahan data. Implementasi GitHub [PR #1822](https://github.com/Shingiwoo/bottrade-spot/pull/1822), exact merged Git SHA `9fdfad7407db7c88309e2205fdc602e57eb8d692`.

## Existing architecture, source, and safe scope

- Sumber kontrak: `AGENTS.md`, `docs/ARCHITECTURE.md`, `docs/canonical/DATA_CONTRACTS.md`, `docs/operations/PERFORMANCE_P1_UI_20261031.md`, `docs/operations/PERFORMANCE_P2_UI_20261031.md`, `spot_v4_web/app.py` dan frontend `spot_v4_web/static/performance.{html,js}`.
- Performance tetap **private**, `/api/v2/performance` tetap memakai `period/status/lane/page/page_size=25`. Dashboard tidak menciptakan API, sumber data, perhitungan profit, filter alternatif, atau transaksi baru.
- **Desktop:** tabel existing riwayat canonical `<tbody id="history">` dengan **14 kolom** tetap ada, beserta pagination dan detail action. Tampilan table normal dipertahankan di atas 720 CSS px.
- **Mobile pada <=720px:** `#performanceMobileHistory` menampilkan kartu ringkas hasil proyeksi `payload.rows` yang sama dengan tabel desktop, bukan hasil pemfilteran client yang berbeda. Mobile hanya menyembunyikan container tabel riwayat **khusus halaman Performance**; tabel evidence dari P2, regime, dan A2 tidak disentuh. Satu kartu per sinyal pada halaman yang sama.
- Informasi kartu: `symbol`, gaya canonical FAST/MEDIUM/SWING dengan terjemahan Scalping/Day Trading/Swing Trading, `lifecycle_state` tanpa mengubah kode raw, waktu `decision_at` WIB, harga `fill_price` **hanya jika benar-benar tersedia** diberi label `Entry terisi (PAPER)`, jika tidak ada `fill_price` menampilkan `entry_reference` sebagai `Harga rencana`; `highest_tp_hit/target_count`, durasi lifecycle (fungsi existing), `public_signal_id`.
- Tombol **Lihat Detail** (minimum tinggi 44px pada mobile) membuka panel existing `#detail`, menyelaraskan penandaan pilihan, dan mempertahankan `selectedSignalKey` pada auto-refresh. Ketika halaman/filter berubah, kartu mengikuti `payload.rows` dan selection reset existing. Empty state dibedakan antara data kosong untuk filter dan data canonical tidak tersedia.
- Data tak terpercaya selalu dipasang ke DOM menggunakan `textContent`, **bukan** template `innerHTML` yang memproses kode sumber. Tidak ada asumsi sinyal siap entry, keuntungan real, atau perubahan status.
- Tetap mempertahankan seluruh kontrak P1 dan P2: ringkasan KPI, filter, grafik lane `decisive_tp1_rate_pct`, evidence multi-horizon A2, refresh 30 detik saat tab terlihat, selected detail/pagination, dan tampilan root dengan enam kartu serta Macro BTC di kiri dan Market Movers di kanan desktop.
- Tidak ada perubahan M21 READY, M22 PAPER, M37 producer, Telegram, BE, LIVE, modal/ekonomi, Binance API, ataupun auth `web_access.py`.

## Exact source, QA, deploy

- Runtime delta terhadap P2 **tepat tiga file**:
  - `spot_v4_web/static/performance.html` blob `d289f650e66867121596db0c4c236edf6ff908d6`, region kartu mobile dan cache pin `performance-p3-mobile-history-20261031-r1`.
  - `spot_v4_web/static/performance.js` blob `c4203eff705a1650d94ff1d242442b04dbf8025f`, `renderMobileHistory(rows)` dan integrasi pilihan/detail menggunakan baris API yang sama.
  - `spot_v4_web/static/app.css` blob `2dba2bbc5ba4b0f6f258115cc74efe315e773de7`; rules yang relevan scoped ke `.performance-page`, breakpoint <=720 px.
- `spot_v4_web/static/app.js` root dan `spot_v4_web/web_access.py` tidak berubah; semua sumber merged exact SHA diperiksa dari trusted Git.
- **25/25 tes terfokus PASS** di VPS terhadap Git branch exact SHA `d4933995d140648f5c66288b9af0679dc0cf3005`. Tes meliputi P1/P2 evidence, filter, TP1–TP10, table/refresh, Node `--check`, HTML ID uniqueness, desktop table preservation, DOM fixture dua kartu, harga fill versus rencana, click detail, pemilihan yang bertahan setelah refresh, perbedaan halaman, empty state saat filter kosong dan saat canonical tidak tersedia. Tidak ada klaim seluruh suite historis.
- Deploy immutable sesudah **dua GET `/health=FRESH` berturut-turut**. Web-only `fresh-rotation-web.service` restart, sesudah restart `/health=FRESH`, service active. Tidak ada perubahan producer atau timer.
- Route privat `/performance` tanpa sesi tetap menampilkan `Akses Privat`; JS privat dan API privat tetap **HTTP401**, diverifikasi. HTTP `/static/app.css?v=performance-p3-mobile-history-20261031-r1` cocok byte-exact dengan source release. HTML/JS privat dicocokkan dengan Git **dari file trusted release**, bukan HTTP tanpa login. `/api/v3/live-root` M37 `primary4_active=true`, omission guard 0, selected_count=3 pada saat pemeriksaan.
- Release aktif: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-performance-p3-9fdfad74-20261031`.
- Rollback tersedia: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-performance-p2-b0ec913f-20261031`.
- Receipt root: `/home/coin_screener_v4_0_0_rc1_1/presentation/deployments/web-performance-p3-9fdfad74-20261031-receipt.json`; `PASS_PERFORMANCE_P3_DEPLOYED_VERIFIED`, `source_focused_tests=25_PASS`, `private_login_and_js_api_http_401=PASS`, `public_css_http_parity=PASS`, `M37_omission_guard=0`, `trading_mutation=NO`.

## Remaining work / boundaries

| Master Plan | Keadaan |
| --- | --- |
| P1 — Bahasa, KPI, filter | COMPLETE, DEPLOYED |
| P2 — Grafik FAST/MEDIUM/SWING berdasarkan evidence | COMPLETE, DEPLOYED |
| **P3 — Riwayat dan kartu mobile** | **COMPLETE, DEPLOYED** |
| P4 — Verifikasi visual desktop/mobile dan aksesibilitas | **BELUM** |

**Keterbatasan penting:** tidak ada sesi browser terautentikasi/screenshot resolusi mobile dan desktop dari produksi. Tes DOM fixture, source responsive rules, dan HTTP/auth/source parity **bukan** verifikasi visual nyata; pemeriksaan itu khusus P4. Browser screenshot setelah login dapat dilakukan dalam sesi P4 dengan akses browser yang terautentikasi dan terotorisasi. Perubahan P3 tidak boleh disalahartikan sebagai penambahan order trading atau realized PnL.
