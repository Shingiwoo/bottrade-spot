# Performance P4 — Audit aksesibilitas dan verifikasi integrasi (31 Oktober 2026)

**Status operasional:** `PASS_PERFORMANCE_P4_FOCUS_DEPLOYED_VERIFIED` untuk satu perbaikan fokus detail. **Status audit visual penuh:** `AUTHENTICATED_DESKTOP_MOBILE_VISUAL_QA_PENDING`; jangan diklaim lulus screenshot, audit pembaca layar, atau WCAG 2.2 AA. Ini adalah sesi 4 yang dibatasi pada satu perbaikan aman sesuai aturan proyek. Implementasi [PR #1824](https://github.com/Shingiwoo/bottrade-spot/pull/1824), source merge SHA `d7a66d1f96d08cd5267908b837a030fbddaa175a`.

## Dasar audit

- Git source `spot_v4_web/static/performance.html`, `performance.js`, `app.css`, `spot_v4_web/web_access.py`, `AGENTS.md`, `docs/ARCHITECTURE.md`, `docs/canonical/DATA_CONTRACTS.md`; handoff sebelumnya P1/P2/P3 masing-masing `docs/operations/PERFORMANCE_P{1,2,3}_UI_20261031.md`.
- Di VPS, source/release terpasang melalui `fresh-rotation-web.service`, GET `/health=FRESH` pada awal audit, M37 omission guard 0, `/performance` tanpa login tampil `Akses Privat`. Mesin ini **tidak memiliki Chromium/Firefox/Playwright/wkhtmltoimage**, dan tool yang tersedia tidak memberi sesi browser produksi terautentikasi. Browser desktop/mobile yang telah login serta screenshot viewport riil **tidak** dapat diobservasi. Jangan menyebut review source/DOM fixture sebagai screenshot/visual QA produksi.
- Layout yang sebelumnya dikunci pengguna tetap: enam kartu context root di atas, Macro BTC kiri dan Market Movers kanan desktop; tidak ada perubahan `app.js` root atau `live-monitor-layout.css`.

## Audit P1–P3 (berdasarkan source dan QA, bukan inspeksi visual browser)

| Alur / permukaan | Bukti source/regresi | Temuan dan batas |
| --- | --- | --- |
| Header, filter, 6 KPI P1 | `performance.html` + 27 current focused tests | Periode/Status/Lane tetap berdasarkan `/api/v2/performance`. `TP1` bukan realized win rate; PnL real tetap tidak tersedia. Sebagian teks P1 masih ~10–11px pada CSS; perlu uji keterbacaan sebenarnya/zoom. |
| P2 grafik evidence | `renderLaneComparison`, native `<meter>`, server `lane_metrics` + fixture | Hanya indikator decisive TP1 per FAST/MEDIUM/SWING; sumber evidence mengikuti Periode saja, terpisah dari Status/Lane; tidak ada grafik laba riil. Uji kontras/fokus visual nyata dan pembaca layar meter belum dilakukan. |
| P3 desktop riwayat | `<tbody id="history">` tetap 14 kolom + source test | Desktop tabel tetap ada di atas breakpoint 720px. Di viewport sedang 721–980px, tabel masih memerlukan scroll horizontal; ini perlu uji visual dan usability, bukan pelanggaran otomatis. |
| P3 mobile <=720px | `#performanceMobileHistory`, `renderMobileHistory(payload.rows)`, DOM fixture | Kartu mengikuti page/filter/refresh yang sama (page_size=25). Fill PAPER dibedakan dari entry reference. Reflow pada 320/360/390/430px dan zoom 200% **belum dicek dengan screenshot sebenarnya**. |
| Klik Lihat Detail | `renderDetail(s,{scroll:true})`, DOM/Node fixture | **Temuan terkonfirmasi sebelum P4:** scrolling saja tidak memindahkan fokus keyboard, berisiko melanggar urutan fokus/konteks. P4 memperbaiki fokus region, sambil menjaga auto-refresh tidak mengambil fokus. |
| Reduced motion | Script sebelumnya selalu `behavior:"smooth"` | **Temuan terkonfirmasi sebelum P4:** gerakan tidak menghormati `prefers-reduced-motion`. P4 mengganti menjadi `auto` bila preferensi aktif. |
| Navigasi halaman mobile | P3 pagination controls di CSS minimum 40px | P4 naikkan minimum tombol pagination menjadi 44px di <=720px. Form kontrol lain dan kontrol non-Performance tidak diganti. |
| Akses privat | GET unauthenticated `/performance` login; `/static/performance.js` dan API performa mengembalikan 401 | Keamanan dipertahankan. Tidak menggunakan/bypass cookie/secret pengguna untuk simulasi screenshot. |

## P4 perbaikan fokus/detail yang diterapkan

- HTML: `<h2 id="performanceDetailHeading">Detail rencana</h2>` dan panel existing `#detail` memperoleh `role=region`, `aria-labelledby=performanceDetailHeading`, `tabindex=-1`. Pengguna keyboard dapat menerima fokus pada region tanpa menambah tab stop permanen.
- JavaScript: bila `renderDetail(s,{scroll:true})` dipanggil dari tombol/aksi pengguna, lakukan `detail.focus({preventScroll:true})` lalu scroll ke region. Sistem memeriksa `window.matchMedia("(prefers-reduced-motion: reduce)")`; gunakan `behavior:auto` jika reduce aktif, selain itu `smooth`. `renderDetail(keep)` pada auto-refresh **tidak** mengambil fokus/scroll.
- CSS: aturan `.performance-page #detail:focus` menambah ring dengan `var(--accent)`, serta minimum 44px pada tombol pagination mobile. Semua selector khusus halaman Performance, tanpa mengubah sistem status atau warna global.
- Cache pin HTML JS/CSS `performance-p4-focus-20261031-r1`.
- QA exact Git branch `24bf37f6a4021d4f93a27bfc299c50c9c3fae501`: **27/27 focused tests PASS**, Node `--check` PASS. Fixture Node menjalankan potongan JS aktual: fokus hanya saat `scroll=true`, `smooth` saat default, `auto` ketika reduce aktif. Regression P1 KPI/filter, P2 evidence, P3 mobile cards, paginator dan detail PASS. Ini **belum** menggantikan tes NVDA/VoiceOver/TalkBack.

## Deployment dan rollback

- Exact reviewed Git merge SHA: `d7a66d1f96d08cd5267908b837a030fbddaa175a`.
- Runtime delta tepat tiga file:
  - `spot_v4_web/static/performance.html` blob `0f38d8cc4ece721d904ab2c8d10585f460002b0c`;
  - `spot_v4_web/static/performance.js` blob `4765d54337b4bda43fe1cc6941adc10ebdcff512`;
  - `spot_v4_web/static/app.css` blob `d204f16dc3353909d0f21a92472351006c297424`.
- `spot_v4_web/static/app.js` dan `spot_v4_web/web_access.py` byte-identical dengan release P3. Tidak ada perubahan `spot_v4_web/app.py`, API, data, M21 READY, M22 PAPER, M37, Telegram, BE, LIVE, fee ataupun Binance.
- **Preflight:** dua `/health=FRESH` berturut-turut, tanpa memaksa restart producer. Stage immutable, pindah symlink dan restart **hanya** `fresh-rotation-web.service`. **Postcheck:** `/health=FRESH`, service active, halaman privat login, JS privat/API 401, CSS publik byte-exact, HTML/JS privat dibandingkan langsung terhadap Git melalui trusted local release. Root menu/guide utuh dan `/api/v3/live-root` M37 omission guard 0 (selected_count=3 saat diperiksa).
- **Release aktif** `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-performance-p4-d7a66d1f-20261031`.
- **Rollback** `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-performance-p3-9fdfad74-20261031`.
- **Receipt** `/home/coin_screener_v4_0_0_rc1_1/presentation/deployments/web-performance-p4-d7a66d1f-20261031-receipt.json`, `PASS_PERFORMANCE_P4_FOCUS_DEPLOYED_VERIFIED`, `27_PASS`, `M37_omission_guard=0`, `trading_mutation=NO`, `authenticated_production_screenshots=NOT_AVAILABLE`, `full_wcag_aa_validation=NOT_VERIFIED`.

## P4 visual & accessibility pending: required follow-up checklist (audit only)

1. **Authenticated viewport screenshots**, source-backed production session: desktop 1440/1280, tablet 768, mobile 430/390/360/320 CSS px; validate header navigation, six KPI, three lane meters, evidence tables, P3 cards, full detail and empty/error/loading.
2. **Reflow/zoom:** browser zoom 200% and 400%, landscape, ensure no unintended horizontal body overflow. Horizontal scrolling limited to long evidence tables; at 720/721 boundary verify switch from card to desktop table is understandable.
3. **Keyboard/screen reader:** Tab/Shift-Tab navigation, focus visible after `Lihat Detail`, region accessible label, focus no-steal after 30s refresh, reduced motion browser emulation, VoiceOver/NVDA/TalkBack. Current Node fixture is a logical test, not real screen-reader evidence.
4. **Typography and contrast:** baseline `body` uses 10.75px, `.panel-head p` 8.75px, `.performance-note` 10px, P1 KPI labels 10px, P3 small ID text 10px. This is a **legibility risk**, not a conclusively demonstrated WCAG violation; inspect computed rendered size and readability before broad CSS changes. Check contrast on actual backgrounds/status states, touch targets of all interactive controls, not only P4 pagination.
5. **Real data reconciliation:** authenticated review compare card text with corresponding desktop table row and original API JSON for sample FAST/MEDIUM/SWING, including no fill, zero TP, terminal state, and differing filters; no synthetic actual profit or win-rate claim.
6. Use authorized browser session (e.g., ChatGPT Work cloud browser with user login) or user-supplied authenticated screenshots. Never disable auth, expose JS/API to unauthenticated clients, or simulate a live screenshot as evidence.

**Closeout verdict:** **P1–P3 implemented + deployed; P4 targeted accessibility defect repaired + deployed + documented. Full P4 visual/assistive-technology acceptance remains PENDING** until authorized browser evidence exists; do not label the whole UI/UX as visually verified.
