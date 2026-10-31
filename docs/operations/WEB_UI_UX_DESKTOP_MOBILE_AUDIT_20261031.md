# BOTTRADE-SPOT — Audit Awal UI/UX Desktop & Mobile (31 Oktober 2026)

**Status:** AUDIT SOURCE/HTTP SEBAGIAN + PERBAIKAN NAVIGASI SATU MASALAH `PASS_WEB_UX_NAV_ID_DEPLOYED_VERIFIED`. BUKAN sertifikasi UX/aksesibilitas dan BUKAN visual QA live browser penuh.

## Basis faktual dan batas audit

- Source Git `Shingiwoo/bottrade-spot` pada `97acc187bac49475bba796507ba55bdc2bb29bcc` (source awal audit), kemudian kode navigasi terbaru `fe44ef18bf8ff72a7c99e69fb0ada4d9049460e1`; service Web produksi `fresh-rotation-web.service` di `127.0.0.1:8877` belakang Web publik.
- Release sebelum koreksi `presentation/releases/runner-v2-parity-2c9ca009-20261031`. Sistem P7/S13 per 31 Oktober memiliki M21 sebagai satu-satunya owner canonical READY dan M22 PAPER; Web menampilkan fakta M37 dan rencana/posisi **tanpa** membuka LIVE. Label UI tidak boleh mengubah status atau menyamakan READY dengan order nyata.
- Delapan rute dibaca dari HTTP VPS: `/`, `/sonar-v2`, `/observation`, `/performance`, `/sonar`, `/capital-rotation`, `/macro`, `/research`. Tiga rute privat Pengamatan, Kinerja Sinyal, dan Riset menampilkan layar `Akses Privat` saat tidak terautentikasi; bukan bukti halaman rusak.
- Source saat pemeriksaan: header menu berlabel Inggris `Live Monitor`, `Capital Rotation`, tombol `Live Alerts`, `Focused Positions`, `Refresh`, `Copy Top 10`; di layar lain `External Radar`, `Source Health`, `Market Movers`, `Quick Analysis V2`, `BASE/BULL/BEAR` masih muncul. Mobile candidate Watch sudah memakai jendela scroll empat kartu. Four Priority mobile swipe, empat inner `details` di `Analisis Lanjutan`, dan enam kolom Trade Decision Board sudah ada.
- **Batas bukti:** tidak ada screenshot browser desktop/mobile yang diambil dari production dalam sesi ini. Browser Chromium/Playwright tidak tersedia pada VPS; akses browser container lokal ke host production tidak tersedia. Pemeriksaan bersifat source/DOM-template, source CSS responsif, HTML HTTP, API, service, pengujian source dan regression. Jangan menyebutnya audit visual interaksi pengguna yang komprehensif.

## Temuan dan prioritas, bukan klaim hasil visual live

| Prioritas | Temuan berbasis source/HTTP | Saran existing-only untuk sesi terpisah |
| --- | --- | --- |
| P1 | Status trading `READY`, `WATCH`, `WAIT`, `PAPER`, `BE` dan prosa campuran terlihat di banyak bagian. Potensi salah tafsir status trading tinggi bagi pemula. | Gunakan kalimat pendamping bahasa awam pada **teks tampilan saja**. `READY` adalah rencana canonical current, bukan bukti order Binance dieksekusi; `PAPER` simulasi bukan uang real. Jangan ganti backend code atau filter enum. |
| P1 | Navigasi utama dan tombol header memakai istilah Inggris. | **Sudah diperbaiki di sesi ini**: menu global server dan tombol root ditulis dalam bahasa Indonesia; rute, id, auth, dan handlers tetap. |
| P1 | Kartu kandidat dan beberapa prosa UI memakai font sangat kecil (~7–10px dalam CSS) serta kalimat panjang. | Audit viewport real terlebih dulu. Calon perbaikan khusus mobile: body teks kandidat lebih besar, line-height lega, alasan singkat di depan, detail penuh di workspace existing; density desktop tetap sesuai preferensi owner sampai ada evaluasi visual. |
| P2 | Ringkasan Macro BTC, Market Movers, radar dan kandidat prioritas ada pada halaman yang sama. | Tinjau hierarki informasi: status keselamatan/keaktualan dan 4 kandidat prioritas dapat dikenali lebih dahulu; gunakan panel/detail existing, bukan membuat dashboard baru. |
| P2 | Board enam kolom dan tabel PAPER padat, horizontal scrolling perlu konteks. | Pertahankan 6 kolom dan sumber aslinya; review sticky column, petunjuk geser, dan ukuran target di mobile. Tidak perlu tabel baru. |
| P2 | Beberapa rute sah mengarah ke layar autentikasi ketika belum login. | Periksa label/link `Akses Privat`, penjelasan alasan, dan alur kembali setelah login tanpa mengurangi privasi. |

## Matriks teks yang dianjurkan (PENJELASAN, bukan perubahan keputusan)

| Kode sumber / istilah | Teks bantu yang aman bagi pengguna |
| --- | --- |
| `WATCH` | `Dipantau — belum menjadi sinyal entry` |
| `WAIT` | `Menunggu syarat analisis lengkap` |
| `NEAR` | `Mendekati kondisi entry, tetapi belum siap` |
| `READY` | `Rencana trading terverifikasi; periksa harga, risiko, dan status eksekusi` |
| `PAPER` | `Simulasi trading, bukan transaksi uang nyata` |
| `BE` | `Titik impas (break-even)` |
| `MFE/MAE` | `Pergerakan terbaik/terburuk sejak entry` |
| `No canonical plan` | `Rencana entry yang valid belum tersedia` |
| `Source freshness` | `Kapan data terakhir diperbarui` |

Jangan menyamakan M21 READY dengan admisi M22 PAPER atau dengan order live. Teks bantuan harus mengikuti *exact current source* dan fail-closed.

## Referensi UI/UX publik yang dipelajari

1. [TradingView — Crypto Coins Screener](https://www.tradingview.com/support/solutions/43000718742-crypto-coins-screener-discover-hidden-gems/): pola filter yang dapat disembunyikan, preset dan pilihan data; **adaptasi perilaku filter pada modul existing**, bukan clone UI atau copy strategi.
2. [IBM Carbon — Data table guidelines](https://www.carbondesignsystem.com/building-blocks/core/components/data-table/guidelines): hierarki tabel, toolbar filter, tindakan yang jelas, lebih banyak ruang untuk tabel; referensi untuk Trade Decision Board/PAPER yang sekarang padat.
3. [Nielsen Norman Group — Progressive Disclosure](https://www.nngroup.com/articles/progressive-disclosure/): informasi utama tampil lebih dahulu; detail sekunder dibuka saat diperlukan. Gunakan collapse existing; hindari lebih banyak lapisan collapse.
4. [Google Material — UX Writing](https://codelabs.developers.google.com/codelabs/material-communication-guidance): label jelas, ringkas, konsisten dan menuntun tindakan.
5. [W3C WCAG 2.2](https://www.w3.org/TR/WCAG22/): target interaksi minimal 24×24 CSS px atau pengecualian yang sah, kontras, zoom teks 200%, fokus keyboard dan layar kecil. Belum diuji secara komprehensif pada produksi.

**Theme rujukan:** TradingView/Carbon lebih cocok sebagai *pola interaksi* dibanding menyalin tema dark trading secara mentah. Pertahankan style aset/kelas Web existing; jangan mengganti framework atau membuat aplikasi baru di tengah fase Canonical/PAPER aktif.

## Satu perbaikan existing yang sudah selesai pada sesi ini

**Masalah:** menu global dirender server `spot_v4_web/web_access.py:render_page` dan menggantikan navigasi dari `static/index.html`. Mengganti teks HTML saja tidak membuat menu yang disajikan server ikut berubah.

- PR [#1802](https://github.com/Shingiwoo/bottrade-spot/pull/1802): mengganti teks tampilan tombol root dan label menu template: `Notifikasi Sinyal`, `Posisi Manual`, `Perbarui Data`, `Salin 10 Koin`, `Pantauan Utama`, `Kinerja Sinyal`, `Rotasi Modal`, dll. Tidak mengubah id, route, handler, JavaScript, CSS atau akses privat.
- Deploy pertama dari patch HTML saja **AUTO_ROLLBACK_PASS** karena HTTP-served global menu masih memakai label dari pemilik server. Ini adalah kontrol verifikasi yang berfungsi, bukan penyelesaian.
- PR [#1803](https://github.com/Shingiwoo/bottrade-spot/pull/1803): perbaiki *owner sebenarnya* `PUBLIC_NAV` pada existing `spot_v4_web/web_access.py`. Hanya tiga label: `Pantauan Utama`, `Detail Kandidat`, `Rotasi Modal`. Tidak mengubah daftar href, `PRIVATE_PAGES`, autentikasi, noindex atau timeout/session.
- Source merge deployment: `fe44ef18bf8ff72a7c99e69fb0ada4d9049460e1`. File Web yang berubah relatif terhadap rollback **tepat** `spot_v4_web/static/index.html` dan `spot_v4_web/web_access.py`. `static/app.js` dan `static/app.css` tetap identik.
- QA terfokus **7 PASS HTML** (markup, advanced collapse, tabel dan bahasa root) + **4 PASS navigasi server** (semua halaman, menu mobile, batas privat, safe redirect). Tidak mengklaim seluruh legacy tests PASS.
- Release: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-ux-nav-id-fe44ef18-20261031`. Rollback tersedia: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/runner-v2-parity-2c9ca009-20261031`.
- Deploy immutable `presentation/current` dan restart hanya `fresh-rotation-web.service` dengan dua preflight FRESH berturut-turut. Verifikasi VPS: `/health=FRESH`, GET `/` dan `/capital-rotation` mengandung menu terjemahan, tombol root tampil baru, noindex dan private nav exclusion tidak berubah, served JS/CSS exact-byte PASS, API M37 `omitted_without_reason_count=0`.
- Root receipt: `/home/coin_screener_v4_0_0_rc1_1/presentation/deployments/web-ux-nav-id-fe44ef18-20261031-receipt.json`, status `PASS_WEB_UX_NAV_ID_DEPLOYED_VERIFIED`, `trading_mutation=NO`.

## Status setelah sesi

- **SELESAI:** satu masalah konkret yakni konsistensi bahasa menu/tombol utama, beserta deploy/QA production.
- **BELUM dikerjakan:** redesign layout desktop/mobile keseluruhan, normalisasi seluruh teks UI, audit aksesibilitas visual/keyboard real, perombakan urutan panel. Setiap langkah membutuhkan satu repair terpisah setelah memeriksa source dan release terbaru untuk mencegah drift sistem.


## 2026-10-31 — UI locked-header / Primary-4 readability — deployment gated

**STATUS: CODE_MERGED / SOURCE_QA_PASS / DEPLOY_BLOCKED_HEALTH_UPDATING / NO_RUNTIME_CHANGE**. Implementation PR [#1806](https://github.com/Shingiwoo/bottrade-spot/pull/1806), merged exact source SHA `9933475e701fa6043f9472851d651ae20c774a20`. Do **not** mark deployed or visually verified.

### Scope and explicit user layout lock

- User's screenshot establishes an immutable desktop first fold: the same six small status cards (BTC/USDT, USDT.D, MARKET, BS, OPEN, WIB SESSION PRIOR), then **Ringkasan Macro BTC on the left** and **Market Movers · Gainer/Loser on the right**. On mobile those existing panels can follow existing responsive stacking without changing their content/order.
- Scoped lower-area improvement only: inside existing `section.live-funnel-panel` preceding `#primary4Grid`, add a short Indonesian status explainer: `PANTAU` observed/not entry; `READY` verified BS plan but not an automatically executed order; `PAPER` simulated/not real money. Existing M21/M22 machine statuses remain authoritative.
- `spot_v4_web/static/app.css` adds selectors explicitly prefixed `.live-funnel-panel` and mobile breakpoint <=680px for larger candidate description text (~11px), visible labels (~10px), card padding, explanatory text wrapping, at least 40px action buttons. Desktop original font density remains, except the compact guidance text.
- `spot_v4_web/static/index.html` adds this guide and bumps only `app.css` query pin `primary4-readable-20261031-r1`. **No** new module, backend, route, JS, interface for order actions or external resources.
- Exact Git blobs: `index.html=56684b2a9dffbba6f4d5e51c5fccc23f67d5af9b`; `app.css=a562d5717e135636920d8ae3a0135086ab402df8`. Existing runtime `app.js=080010b54f200719e186438926689d6acaf1e18d` and locked-top `live-monitor-layout.css=d945fba267c944ff0bc98ed9d0c778c3864dfe18` were byte-identical to existing Web production release at audit.

### QA, block, and next safe action

- On exact branch source, **10/10 targeted tests PASS**: strict HTML nesting; locked top order summary → Macro left → Movers right → Primary-4; existing Macro/Mover equal-height CSS/JS; new guide semantics and mobile styles; native dialogs; four independent nested Advanced collapses; six-column Decision Board mobile behavior; earlier Indonesian status/filter code contract. No JS or M37 producer was edited.
- Preflight attempted controlled root-owned Web release; required **two consecutive `/health=FRESH`** checks. First attempt returned **12 consecutive `UPDATING`**; independent second audit returned **8 consecutive `UPDATING`**. Unit `fresh-rotation-web.service` still `active`, and M37 omission guard at read-only sample 0. No forced restart.
- **No staging, cutover, or production mutation** occurred: `presentation/current` still points to `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-ux-nav-id-fe44ef18-20261031`; candidate new release `web-primary4-readable-9933475e-20261031` does not exist. Previous trusted immutable release remains active.
- **Next session:** independently diagnose persistent `UPDATING` (read-only first), require stable FRESH again; if permitted by current freeze/incident context, deploy this exact reviewed SHA with trusted separate release, atomic Web-only symlink cutover, served HTML/CSS confirmation, unchanged JS/Macro layout, M37 guard, rollback, and a new **PASS-only** deployment receipt. If this preflight cannot pass, leave current release untouched and record blocker. Do not bypass health checks or modify BS/PAPER/Telegram/LIVE.
- No production desktop/mobile browser screenshot or visual interaction QA claimed; user screenshot is visual reference, not evidence of the new patch.


## 2026-10-31 — Primary-4 readability — production deployment recovered

**FINAL_STATUS: `PASS_PRIMARY4_MOBILE_READABILITY_DEPLOY_VERIFIED`**. This entry supersedes the earlier `CODE_MERGED / DEPLOY_BLOCKED_HEALTH_UPDATING` as the **current deployment state**, while preserving that earlier failed preflight as historical evidence. Implementation PR [#1806](https://github.com/Shingiwoo/bottrade-spot/pull/1806), reviewed production source SHA `9933475e701fa6043f9472851d651ae20c774a20`. Git main as rechecked before deploy: `9be8633643896cbecf0f9a4bbd92fd21f3e5f902`, with **identical blobs** of `index.html`, `app.css`, `app.js`, `live-monitor-layout.css`, `web_access.py` to the reviewed implementation source.

### Health recovery, no unsafe bypass

- Previous session's deployment remained safely blocked after 12+8 consecutive `/health=UPDATING` polls; Web unit stayed active and no cutover was attempted.
- This session's independent read-only diagnosis observed `/health` transition from `UPDATING` to `FRESH` **without restarting the service**, then four consecutive FRESH samples. Concurrent `/api/v3/live-root` samples sometimes reported `ui.status=FRESH` while a neighbouring health call reported `UPDATING`: this is consistent with a transient snapshot-refresh window; **not proven** to be the only root cause of previous prolonged `UPDATING`.
- Controlled deployment repeated the original safety gate, observing **two consecutive `/health=FRESH`** before immutable staging and cutover. No gate was disabled or overridden.
- Post Web-only restart, `/health` returned `UPDATING` for three sequential checks and then `FRESH` on the fourth check. A missing FRESH or any failed HTTP/source/M37 guard would have invoked the existing atomic rollback path.

### Immutable Web-only release and source parity

- Changed file blobs only: `spot_v4_web/static/index.html=56684b2a9dffbba6f4d5e51c5fccc23f67d5af9b`, `spot_v4_web/static/app.css=a562d5717e135636920d8ae3a0135086ab402df8`.
- Unmodified and verified byte-exact: `spot_v4_web/static/app.js=080010b54f200719e186438926689d6acaf1e18d`, `spot_v4_web/static/live-monitor-layout.css=d945fba267c944ff0bc98ed9d0c778c3864dfe18`, and existing `spot_v4_web/web_access.py` server navigation.
- Production `presentation/current` now resolves to:
  `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-primary4-readable-9933475e-20261031`.
- Retained rollback:
  `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-ux-nav-id-fe44ef18-20261031`.
- Only `fresh-rotation-web.service` restarted. Existing six context cards remain ahead of the paired Macro BTC left / Market Movers right, which remain ahead of the new helper in existing `4 Kandidat Prioritas`. Native compact Macro/Mover CSS and JavaScript unchanged.
- Actual production `GET /` contains `primary4-readable-20261031-r1`, `Cara membaca status`, `Rencana BS terverifikasi, bukan order otomatis`, and previous Indonesian global menu labels. Actual `/static/app.css` exactly matches immutable reviewed CSS; served `/static/app.js` exactly matches unchanged old release.
- Actual `/api/v3/live-root` M37 selected_count=3, `primary4_active=true`, `omitted_without_reason_count=0` on post-deploy verification. Count is time-varying and not a trading performance claim.
- Production receipt was read back through SentinelX:
  `/home/coin_screener_v4_0_0_rc1_1/presentation/deployments/web-primary4-readable-9933475e-20261031-receipt.json`
  with `status=PASS_PRIMARY4_MOBILE_READABILITY_DEPLOY_VERIFIED`, `source_preflight=TWO_FRESH`, `served_css_byte_parity=PASS`, `trading_mutation=NO`.
- Pre-merge source regression **10/10 targeted PASS** (HTML nesting, locked top panel order, Macro/Mover layout sync unchanged, four independent inner collapses, decision board mobile, existing Indonesian labels and filter/authority code contract). No complete browser screenshot/mouse/touch visual test was performed: **live browser visual QA remains NOT_VERIFIED**.

**Scope closure:** This session is only the previously tested beginner-readable Primary-4 presentation and its safe deployment. Broader redesign, typography on other modules, and screenshot verification remain separate future sessions. No BS/M21, PAPER/M22, Telegram/M23, M37 data selection, Binance API, BE or LIVE changes.
