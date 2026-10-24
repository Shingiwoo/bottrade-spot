# BOTTRADE-SPOT — Modul, Arsitektur, Akses & Repair Runbook — 24 Oktober 2026

Status: **CURRENT OPERATIONAL MAP / DOCUMENTATION ONLY**  
Git baseline saat audit: `952979d5940f92c1e744f3d568fe669b43ebef2e`  
Repo: `Shingiwoo/bottrade-spot`

Dokumen ini adalah indeks operasional untuk **M01–M40 existing**. Ia tidak membuat modul, service, timer, owner, strategy, READY, PAPER, BE atau jalur baru. Semantik canonical tetap di `docs/canonical/`; untuk apa yang benar-benar berjalan, exact deployed runtime/receipt menang atas dokumentasi.

## 1. Aturan sebelum repair

1. Satu masalah per sesi: **Audit → Repair → focused Test → Deploy → VPS Verify → Git Docs**.
2. Maksimum 20–30 menit; jika belum selesai, berhenti dan tulis blocker nyata.
3. Urutan source of truth: **exact deployed runtime + receipt/hash → current runtime state → canonical contract → Git main → Library/handoff historical**.
4. Jangan edit protected JSON/JSONL/SQLite secara manual untuk “memperbaiki” hasil. Perbaiki owner/writer existing.
5. Jangan membuat scanner/module/service/timer/gateway/READY owner baru.
6. Setiap join trading harus exact identity: symbol + opportunity + episode/generation + context/plan identifiers sesuai kontrak; symbol-only cross-generation dilarang.
7. Root hanya untuk operasi yang memang perlu privilege. Jika tidak tersedia, siapkan command minimum untuk operator; jangan mengganti dengan chmod/chown/network bypass.

## 2. Runtime identity & permission snapshot

| Area | Current owner / mode | Path / unit | Catatan akses |
|---|---|---|---|
| Unified BS | `spotv4bs` UID979/GID973 | `spot-v4-unified-bs-v1.service/timer`; state `/var/lib/bottrade-spot-s8/bs` | BS root 0710; research 0750; SentinelX punya ACL read/traverse, bukan write |
| PAPER | `spotv4paper` UID978/GID972 | `spot-v4-canonical-signal-dev-paper-v1.*`; `/var/lib/bottrade-spot-s8/paper` | PAPER 0700; audit biasanya perlu sudo/root |
| Micro | `spotv4micro` UID980/GID974 | `spot-v4-dev-micro-uid980.*` | private AF_UNIX; service FAILED pada snapshot audit |
| USDT.D transport | `spotv4usdtd` UID974, group spotv4bs | `spot-v4-s8-usdtd-coingecko-egress-v1.service` | existing restricted transport; bukan data owner/READY |
| Web | current process **root** | `fresh-rotation-web.service/socket`; `presentation/current` | immutable release root-owned; manual write hanya Custom/Focused paths |
| SentinelX | UID994/GID982; member `bottrade-data` | agent/worktrees/selected research paths | Git read/write via branch; S8 research read ACL; no implicit protected-state write |
| Receipts | root:bottrade-data 2750 | `/mnt/spot/research/ops_audit_receipts` | SentinelX group read where file modes allow |
| Git | authenticated CLI/SSH | `Shingiwoo/bottrade-spot` | use branch → PR → merge; Git main ≠ deployed runtime |

## 3. Network & secret boundaries yang wajib diingat

- Unified BS current External Intelligence exception is **narrow**: DNS `127.0.0.53/32` + verified `t.me` IPv4 `149.154.167.99/32`; all other IPv4/IPv6 denied by systemd cgroup filter. If t.me IP changes, source must fail closed until revalidated.
- PAPER is currently private-network / AF_UNIX with no general IP egress.
- Web process has network access but must use existing read/cached/guarded paths; browser never receives exchange credentials.
- FRED/account env/secret files are privileged. Document path/requirement only; never print secret contents.
- BE/exchange credentials are outside BS scope.

## 4. Access profiles

### GOV — Governance / Git / documentation

- **Runtime/owner:** GitHub repo + SentinelX worktree; tidak ada daemon khusus.
- **Paths:** Git: `docs/canonical/`, `AGENTS.md`, `README.md`, `docs/operations/`, `docs/releases/`.
- **Normal access:** Read/patch Git cukup lewat worktree SentinelX + GitHub auth. Root tidak dibutuhkan untuk perubahan dokumen.
- **Kapan root dibutuhkan:** Root hanya jika verifikasi menyentuh `/etc/systemd`, root-owned release/receipt, atau runtime protected path; jangan mengubah runtime dari sesi docs.
- **Network/secrets:** GitHub SSH/CLI existing. Tidak ada credential trading yang diperlukan.
- **Verifikasi minimum:** `git diff --check`, review canonical precedence, commit/PR/merge, lalu fetch `origin/main`.
- **Larangan:** Jangan mengubah authority/semantik trading lewat dokumentasi saja.

### S8 — Unified BS protected runtime (UID979)

- **Runtime/owner:** `spot-v4-unified-bs-v1.service/timer`; process user `spotv4bs` UID979/GID973; code release root-owned under `/opt/bottrade-spot/releases/<sha>`.
- **Paths:** State `/var/lib/bottrade-spot-s8/bs` (0710 spotv4bs); research `/var/lib/bottrade-spot-s8/bs/research` (0750) dengan ACL `sentinelx:r-x`; exact module namespaces di bawah `research/`.
- **Normal access:** SentinelX non-root dapat traverse/read research via named ACL; tidak punya write. Code Git/worktree dapat dibaca/edit di branch terpisah.
- **Kapan root dibutuhkan:** Wajib root untuk install immutable release, mengubah `/etc/systemd/...`, ACL, owner/mode, restart service/timer, atau mengubah protected state. Jangan chmod/chown state hanya agar mudah dibaca.
- **Network/secrets:** Default fail-closed. Current BS exception hanya DNS `127.0.0.53/32` + verified `t.me` IPv4 `149.154.167.99/32`; `IPAddressDeny=any`, AF_UNIX+AF_INET. Public Binance/USDT.D memakai existing approved transport paths. Tidak ada order credential.
- **Verifikasi minimum:** Exact Opportunity/Context/Generation IDs, source freshness, current service result, receipt/hash, mutation flags, then natural timer cycle.
- **Larangan:** Tidak boleh synthetic READY, symbol-only cross-generation join, direct manual edits ke canonical JSON/ledger, atau broad Internet egress.

### PAPER — Canonical Signal Dev PAPER protected runtime (UID978)

- **Runtime/owner:** `spot-v4-canonical-signal-dev-paper-v1.service/timer`; user `spotv4paper` UID978/GID972; current ExecStart release `4f2a97f...`.
- **Paths:** State `/var/lib/bottrade-spot-s8/paper` mode 0700 owner spotv4paper; ready feed `/var/lib/bottrade-spot-s8/paper/ready_feed.json`.
- **Normal access:** Normal SentinelX non-root tidak dapat membaca 0700 PAPER root. Audit memerlukan SentinelX sudo/root read-only.
- **Kapan root dibutuhkan:** Wajib untuk protected-state inspection bila ACL tidak tersedia, systemd/drop-in change, release deploy, restart, backup/restore. Jangan edit ledger manual.
- **Network/secrets:** Current PAPER unit `PrivateNetwork=yes`, AF_UNIX, `IPAddressDeny=any`; Telegram mode disabled by recovery drop-in. Secret/env files tidak boleh dicetak.
- **Verifikasi minimum:** Timer/service exit 0, exact READY identity, paper ledger integrity, no LIVE order, mutation flags, rollback/epoch rules.
- **Larangan:** Tidak boleh menganggap PAPER PnL sebagai Binance realized PnL atau menghidupkan LIVE/Telegram tanpa scope resmi.

### BE — BE handoff boundary / external project

- **Runtime/owner:** Execution owner berada di project `Bottrade-execute`, bukan BOTTRADE-SPOT.
- **Paths:** Di BOTTRADE-SPOT hanya immutable handoff/feed/contract references.
- **Normal access:** Read contract cukup Git. Akses BE terpisah hanya jika task memang handoff/execution dan harus memakai connector/project yang sesuai.
- **Kapan root dibutuhkan:** Tidak boleh menyentuh service/order BE dari sesi BS tanpa explicit scope/cutover.
- **Network/secrets:** Exchange credentials/order API di luar scope BS.
- **Verifikasi minimum:** Plan hash/identity immutable, authorization/cutover separately verified.
- **Larangan:** BS/Web tidak boleh mengubah mechanics order atau membuat order exchange.

### SONAR — Attention Sonar / Micro observation

- **Runtime/owner:** Sonar continuation `spot-v4-dev-sonar-fresh.service` (root, OnSuccess/continuation); Micro `spot-v4-dev-micro-uid980.service/timer` user `spotv4micro` UID980/GID974.
- **Paths:** Sonar state `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_unified_attention_sonar_v1`; Micro state `/opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1`; FAST ingress protected under S8 research.
- **Normal access:** Read public/legacy Sonar via Web/API or filesystem; protected FAST source via S8 ACL. Micro state/root/unit inspection may require sudo depending path.
- **Kapan root dibutuhkan:** Root required for unit/drop-in/release changes, service restart, DAC/ACL repair, or cross-owner state permissions.
- **Network/secrets:** Sonar continuation itself AF_UNIX/private network. Micro is AF_UNIX/private and uses delegated market transport; current audit shows Micro service FAILED and must be treated as source issue, not hidden.
- **Verifikasi minimum:** Source evaluated_at/TTL, OnSuccess receipt, FAST source join, micro source status, no READY authority.
- **Larangan:** Do not restart old independent Sonar schedulers or promote pulse/forward stats into READY.

### ROT — Capital Rotation read-only intelligence

- **Runtime/owner:** `spot-v4-capital-rotation-rolling-health-v1.service/timer`, user `sentinelx`, group `bottrade-data`.
- **Paths:** Historical data `/mnt/bottrade-data`; research/read-model under project research roots.
- **Normal access:** SentinelX/group read is sufficient for health/audit. No market fetch/write in rolling-health service.
- **Kapan root dibutuhkan:** Only for unit/timer edits or filesystem ownership/mount issues.
- **Network/secrets:** Service is read-only/local; no trading credentials.
- **Verifikasi minimum:** Per-source age, D1/1H coverage, 7D readiness, UI status; HTTP 200 alone is insufficient.
- **Larangan:** Never fabricate fresh 7D breadth or use rotation score as entry authority.

### MACRO — Macro / calendar / ETF evidence

- **Runtime/owner:** Several existing timers/services, mostly `sentinelx`; FRED service runs root and uses a secret file. Some sources may be intentionally held or failed.
- **Paths:** `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_weekly_macro_context_v1`, FRED history, ETF holdings/flow namespaces.
- **Normal access:** SentinelX can inspect ordinary research files/services it owns; FRED secret and root-owned configuration require root. Never read secret contents unless strictly necessary.
- **Kapan root dibutuhkan:** Required for `/etc/bottrade-spot/secrets/*`, unit/drop-in changes, enable/disable timers, and root-run FRED adjustments.
- **Network/secrets:** External macro providers may need Internet; maintain source-specific egress/hold policy. No Binance order authority.
- **Verifikasi minimum:** Source timestamp, official-vs-forecast semantics, service result, provider error, UI freshness.
- **Larangan:** Do not infer all Macro is fresh because one source passes; do not bypass egress hold by broadening network.

### RESEARCH — Research / shadow / replay / evaluator

- **Runtime/owner:** Mixed in-process sidecars and existing timers; no independent authority.
- **Paths:** Git `screener_v33/spot_v4`, `scripts/`, research namespaces under `/home/.../research` or S8 research depending owner.
- **Normal access:** Read via SentinelX/Git; writes only by the original owner service. Root only when owner/systemd/protected path requires it.
- **Kapan root dibutuhkan:** No new service/timer. Root only for existing owner deploy/permissions.
- **Network/secrets:** No credential/order access by default.
- **Verifikasi minimum:** Model/schema, causal watermark, holdout/forward status, no promotion flags.
- **Larangan:** Research PASS is not canonical promotion; no backfill that changes causal claims.

### ACCOUNT — Binance Account Performance V2 read model

- **Runtime/owner:** Existing `spot-v4-account-performance-v2*` services/timers; current timers disabled. Service has no explicit User => root when run.
- **Paths:** `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_binance_account_performance_v2/latest.json` plus account intelligence ledgers; env file `/data/binance/account-intelligence.env`.
- **Normal access:** Web reads normalized latest file. Account reconciliation/refresh needs privileged service context; never expose env contents.
- **Kapan root dibutuhkan:** Root required for secret/env access, service/timer changes, reconcile operations, protected backup.
- **Network/secrets:** May use signed Binance account API when service runs; browser never calls Binance directly. Treat keys as secrets.
- **Verifikasi minimum:** Ledger reconciliation, opening basis/cashflow separation, snapshot freshness, auth route, no secret leakage.
- **Larangan:** Do not treat deposits/withdrawals as PnL or enable account timers casually.

### EXT — External/Social Intelligence inside Unified BS

- **Runtime/owner:** Collector runs as fail-open sidecar of `spot-v4-unified-bs-v1.service` user `spotv4bs`.
- **Paths:** Writer `/var/lib/bottrade-spot-s8/bs/research/spot_v4_external_intelligence_shadow_v1`; Web gets read-only bind to legacy path.
- **Normal access:** SentinelX can inspect S8 research via ACL; Web is read-only. Writer changes follow S8 profile.
- **Kapan root dibutuhkan:** Root required for systemd network allowlist/drop-in, IP update, bind-mount config, restart/daemon-reload.
- **Network/secrets:** Narrow current egress: DNS stub `127.0.0.53/32` + `t.me` IPv4 `149.154.167.99/32`, all other IPs denied. If Telegram IP changes, fail closed and revalidate; never broaden to arbitrary Internet.
- **Verifikasi minimum:** `/api/v2/external-intel`, `sources_fresh/error`, source age, natural BS sidecar receipt PASS; current audit observed 7/9 fresh, 0 errors.
- **Larangan:** External events are evidence-only; no BUY/READY or unrestricted URL proxy.

### SOP — SOP analysis packet / documentation

- **Runtime/owner:** No standalone daemon; adapters consume existing evidence.
- **Paths:** Git adapters plus Library SOP v2.1 and entry timing addendum v2.2.
- **Normal access:** Read Library + Git. No root for analysis/doc review.
- **Kapan root dibutuhkan:** Only if validating protected runtime evidence used by packet.
- **Network/secrets:** None required by SOP itself.
- **Verifikasi minimum:** Every field must have source/as-of/provenance; missing evidence remains unavailable.
- **Larangan:** Do not fill missing structural state from returns or model guess.

### MANUAL — Manual Custom/Focused namespaces

- **Runtime/owner:** Web process currently root; Custom tracker also root. Manual namespaces are separate from canonical trading authority.
- **Paths:** Custom intake `/home/.../research/spot_v4_custom_signal_v1/intake`; Focused `/home/.../research/spot_v4_focused_position_intelligence_v1`; Web `ReadWritePaths` limited to these.
- **Normal access:** Authorized Web write methods only for operator actions; SentinelX ACL may be read-effective only despite named rw due mask.
- **Kapan root dibutuhkan:** Root required for unit/write-path/ACL changes or tracker deployment; not for normal authorized UI action.
- **Network/secrets:** Custom tracker network policy depends existing unit/drop-ins; no exchange order authority.
- **Verifikasi minimum:** Auth/session, namespace-specific ledger, no canonical READY mutation, event continuity.
- **Larangan:** Never treat manual alerts/FPI state as Canonical READY or BE order.

### WATCH — Native WATCH / signed S8 reader boundary

- **Runtime/owner:** Writer is existing Unified BS owner; Web reader read-only.
- **Paths:** S8 native watch receipts under `/var/lib/bottrade-spot-s8/bs/research/spot_v4_unified_opportunity_v1`; Web reader in `spot_v4_web/native_watch_read_model.py`.
- **Normal access:** SentinelX read via S8 ACL; no write. Web opt-in read-only.
- **Kapan root dibutuhkan:** Only for trusted owner ACL, systemd source root, release or Web bind changes.
- **Network/secrets:** No independent egress; evidence produced from existing market paths.
- **Verifikasi minimum:** Signature/hash, exact opportunity/generation/context, source cutoff, recent-vs-historical closed bars.
- **Larangan:** No cross-root mixing, no unsigned promotion, no WATCH=BUY.

### EGRESS — Public market / restricted egress boundary

- **Runtime/owner:** Existing S8 public transports and network sandbox; separate USDT.D transport user `spotv4usdtd` UID974 group spotv4bs.
- **Paths:** Systemd units/drop-ins, UDS sockets under `/run`, shared ledgers/state under protected roots.
- **Normal access:** Read configs with sudo where required. Changes require root and explicit bounded scope.
- **Kapan root dibutuhkan:** Always required for network policy, systemd, nft/cgroup, socket ownership, allowlists, service restarts.
- **Network/secrets:** Do not generalize historical G1B HOLD into an active global governor. Current specific exceptions/transports only.
- **Verifikasi minimum:** Final sender/headers if applicable, no extra requests, endpoint allowlist, unit sandbox, rollback.
- **Larangan:** No arbitrary proxy, broad Internet, secret-bearing endpoints, or new gateway/service.

### SYSTEMD — Systemd / scheduler / storage / immutable releases

- **Runtime/owner:** Owns existing timers/services and release roots.
- **Paths:** `/etc/systemd/system/spot-v4-*`, `/opt/bottrade-spot/releases`, `/var/lib/bottrade-spot-s8`, Web presentation root.
- **Normal access:** Metadata read can be nonroot; edits/deploy/restart require root.
- **Kapan root dibutuhkan:** Required for daemon-reload, unit/drop-in edits, enable/disable, restart, release ownership, protected backup/restore.
- **Network/secrets:** Inherited from each unit; never widen as a generic fix.
- **Verifikasi minimum:** `systemctl show/cat`, exact ExecStart/WorkingDirectory/drop-ins, timer result, immutable SHA, state path owner, rollback.
- **Larangan:** No new timer/service; oneshot inactive after success is normal.

### WEB — FastAPI Web/read model

- **Runtime/owner:** `fresh-rotation-web.service` + socket; no explicit User => current process root. WorkingDirectory is immutable `presentation/current`.
- **Paths:** `/home/coin_screener_v4_0_0_rc1_1/presentation/current`; trusted venv; source reads from project research and S8 read-only binds; manual writes only Custom/Focused.
- **Normal access:** HTTP/API read via loopback; code in Git/worktree. Production source/symlink root-owned.
- **Kapan root dibutuhkan:** Required for immutable release cutover, symlink, service restart, drop-ins/binds/write-paths. Web-only repair must not restart BS/PAPER.
- **Network/secrets:** Web has normal network namespace; public market calls must obey existing guarded/cached paths. Never add browser exchange credentials.
- **Verifikasi minimum:** `/health`, `/api/latest`, `/api/v3/live-root`, page endpoints, served asset hash, runtime CWD, no READY mutation.
- **Larangan:** UI cannot recompute/promote trading decisions; stale source stays explicit.

### AUTH — Web access/privacy

- **Runtime/owner:** Implemented in existing Web process.
- **Paths:** `spot_v4_web/web_access.py`, auth/session handling in `app.py`.
- **Normal access:** Public GET vs private Evidence/Account; manual POST/PATCH requires configured authorization.
- **Kapan root dibutuhkan:** Only for deployment/config changes; never make private endpoint public as workaround.
- **Network/secrets:** No new privileges.
- **Verifikasi minimum:** Expected 200/401/403, CSRF/origin/session method guard, public Sonar independence.
- **Larangan:** No auth bypass or secret exposure.

### WEBDEP — Immutable Web deployment

- **Runtime/owner:** Root-owned release directories, atomic `presentation/current`, restart only `fresh-rotation-web.service` for Web-only changes.
- **Paths:** `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/*`, `/home/.../presentation/current`, deployment receipts.
- **Normal access:** Git review nonroot; production staging/cutover root.
- **Kapan root dibutuhkan:** Required for release creation, ownership, symlink switch, systemctl restart, rollback.
- **Network/secrets:** No network policy change unless the scoped Web repair is specifically egress-related.
- **Verifikasi minimum:** Source/file hash parity, JS/Python checks, health/API/page checks, rollback path, exact active release.
- **Larangan:** Never copy arbitrary Git HEAD over live; preserve live-only parity before cutover.

### OPS — Tests / receipts / backup / release governance

- **Runtime/owner:** No single daemon; applies to all modules.
- **Paths:** `tests/`, `docs/operations/`, `docs/releases/`, `/mnt/spot/research/ops_audit_receipts` (2750 root:bottrade-data; sentinelx in group).
- **Normal access:** SentinelX can read group-accessible receipts; root required for root-private backups/systemd/protected state.
- **Kapan root dibutuhkan:** Use only minimum required privileged step; prepare exact command when tool cannot perform it.
- **Network/secrets:** No added network.
- **Verifikasi minimum:** Focused tests, diff check, deployed SHA/hash, natural runtime acceptance, docs merge.
- **Larangan:** Do not claim DONE without REPAIR/TEST/DEPLOY/VPS VERIFY/GIT DOCS.

## 5. Dossier M01–M40

### M01 — Canonical Governance / Sector Authority

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** Governance hard-freeze diperketat menjadi larangan absolut komponen/fitur/scheduler/gateway baru, dan aturan satu perbaikan selesai Git+VPS sebelum tugas lain. Source: docs/canonical/CHANGE_CONTROL.md & AGENTS.md.
- **Access profile:** **GOV — Governance / Git / documentation**.
- **Runtime/service/path yang dicek pertama:** GitHub repo + SentinelX worktree; tidak ada daemon khusus. Git: `docs/canonical/`, `AGENTS.md`, `README.md`, `docs/operations/`, `docs/releases/`.
- **Akses normal:** Read/patch Git cukup lewat worktree SentinelX + GitHub auth. Root tidak dibutuhkan untuk perubahan dokumen.
- **Root/privileged action:** Root hanya jika verifikasi menyentuh `/etc/systemd`, root-owned release/receipt, atau runtime protected path; jangan mengubah runtime dari sesi docs.
- **Network/secrets:** GitHub SSH/CLI existing. Tidak ada credential trading yang diperlukan.
- **Acceptance repair:** `git diff --check`, review canonical precedence, commit/PR/merge, lalu fetch `origin/main`.
- **Do-not-do:** Jangan mengubah authority/semantik trading lewat dokumentasi saja.

### M02 — Exact Crypto Universe Gate

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** Tidak ada delta khusus; gunakan source/runtime exact saat repair.
- **Access profile:** **S8 — Unified BS protected runtime (UID979)**.
- **Runtime/service/path yang dicek pertama:** `spot-v4-unified-bs-v1.service/timer`; process user `spotv4bs` UID979/GID973; code release root-owned under `/opt/bottrade-spot/releases/<sha>`. State `/var/lib/bottrade-spot-s8/bs` (0710 spotv4bs); research `/var/lib/bottrade-spot-s8/bs/research` (0750) dengan ACL `sentinelx:r-x`; exact module namespaces di bawah `research/`.
- **Akses normal:** SentinelX non-root dapat traverse/read research via named ACL; tidak punya write. Code Git/worktree dapat dibaca/edit di branch terpisah.
- **Root/privileged action:** Wajib root untuk install immutable release, mengubah `/etc/systemd/...`, ACL, owner/mode, restart service/timer, atau mengubah protected state. Jangan chmod/chown state hanya agar mudah dibaca.
- **Network/secrets:** Default fail-closed. Current BS exception hanya DNS `127.0.0.53/32` + verified `t.me` IPv4 `149.154.167.99/32`; `IPAddressDeny=any`, AF_UNIX+AF_INET. Public Binance/USDT.D memakai existing approved transport paths. Tidak ada order credential.
- **Acceptance repair:** Exact Opportunity/Context/Generation IDs, source freshness, current service result, receipt/hash, mutation flags, then natural timer cycle.
- **Do-not-do:** Tidak boleh synthetic READY, symbol-only cross-generation join, direct manual edits ke canonical JSON/ledger, atau broad Internet egress.

### M03 — Binance Public Market Data Client / OHLCV

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** Current network boundary must be read from exact systemd state; Unified BS currently has only the scoped Telegram/DNS exception in addition to existing approved market-data transports. Do not describe this as unrestricted Internet or a globally accepted G1B governor.
- **Access profile:** **S8 — Unified BS protected runtime (UID979)**.
- **Runtime/service/path yang dicek pertama:** `spot-v4-unified-bs-v1.service/timer`; process user `spotv4bs` UID979/GID973; code release root-owned under `/opt/bottrade-spot/releases/<sha>`. State `/var/lib/bottrade-spot-s8/bs` (0710 spotv4bs); research `/var/lib/bottrade-spot-s8/bs/research` (0750) dengan ACL `sentinelx:r-x`; exact module namespaces di bawah `research/`.
- **Akses normal:** SentinelX non-root dapat traverse/read research via named ACL; tidak punya write. Code Git/worktree dapat dibaca/edit di branch terpisah.
- **Root/privileged action:** Wajib root untuk install immutable release, mengubah `/etc/systemd/...`, ACL, owner/mode, restart service/timer, atau mengubah protected state. Jangan chmod/chown state hanya agar mudah dibaca.
- **Network/secrets:** Default fail-closed. Current BS exception hanya DNS `127.0.0.53/32` + verified `t.me` IPv4 `149.154.167.99/32`; `IPAddressDeny=any`, AF_UNIX+AF_INET. Public Binance/USDT.D memakai existing approved transport paths. Tidak ada order credential.
- **Acceptance repair:** Exact Opportunity/Context/Generation IDs, source freshness, current service result, receipt/hash, mutation flags, then natural timer cycle.
- **Do-not-do:** Tidak boleh synthetic READY, symbol-only cross-generation join, direct manual edits ke canonical JSON/ledger, atau broad Internet egress.

### M04 — Pure BS Native Discovery

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** setelah development recovery, full original 400-symbol scan + BS pipeline sudah terekam sukses 24 Okt, tetapi tidak menjamin setiap cycle berhasil.
- **Access profile:** **S8 — Unified BS protected runtime (UID979)**.
- **Runtime/service/path yang dicek pertama:** `spot-v4-unified-bs-v1.service/timer`; process user `spotv4bs` UID979/GID973; code release root-owned under `/opt/bottrade-spot/releases/<sha>`. State `/var/lib/bottrade-spot-s8/bs` (0710 spotv4bs); research `/var/lib/bottrade-spot-s8/bs/research` (0750) dengan ACL `sentinelx:r-x`; exact module namespaces di bawah `research/`.
- **Akses normal:** SentinelX non-root dapat traverse/read research via named ACL; tidak punya write. Code Git/worktree dapat dibaca/edit di branch terpisah.
- **Root/privileged action:** Wajib root untuk install immutable release, mengubah `/etc/systemd/...`, ACL, owner/mode, restart service/timer, atau mengubah protected state. Jangan chmod/chown state hanya agar mudah dibaca.
- **Network/secrets:** Default fail-closed. Current BS exception hanya DNS `127.0.0.53/32` + verified `t.me` IPv4 `149.154.167.99/32`; `IPAddressDeny=any`, AF_UNIX+AF_INET. Public Binance/USDT.D memakai existing approved transport paths. Tidak ada order credential.
- **Acceptance repair:** Exact Opportunity/Context/Generation IDs, source freshness, current service result, receipt/hash, mutation flags, then natural timer cycle.
- **Do-not-do:** Tidak boleh synthetic READY, symbol-only cross-generation join, direct manual edits ke canonical JSON/ledger, atau broad Internet egress.

### M05 — Fresh Rotation Top-10 / Early Spot Expansion

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** Fresh Rotation tetap internal source. S8 FAST Strength memakai exact protected Fresh Rotation snapshot; source freshness harus lolos TTL.
- **Access profile:** **S8 — Unified BS protected runtime (UID979)**.
- **Runtime/service/path yang dicek pertama:** `spot-v4-unified-bs-v1.service/timer`; process user `spotv4bs` UID979/GID973; code release root-owned under `/opt/bottrade-spot/releases/<sha>`. State `/var/lib/bottrade-spot-s8/bs` (0710 spotv4bs); research `/var/lib/bottrade-spot-s8/bs/research` (0750) dengan ACL `sentinelx:r-x`; exact module namespaces di bawah `research/`.
- **Akses normal:** SentinelX non-root dapat traverse/read research via named ACL; tidak punya write. Code Git/worktree dapat dibaca/edit di branch terpisah.
- **Root/privileged action:** Wajib root untuk install immutable release, mengubah `/etc/systemd/...`, ACL, owner/mode, restart service/timer, atau mengubah protected state. Jangan chmod/chown state hanya agar mudah dibaca.
- **Network/secrets:** Default fail-closed. Current BS exception hanya DNS `127.0.0.53/32` + verified `t.me` IPv4 `149.154.167.99/32`; `IPAddressDeny=any`, AF_UNIX+AF_INET. Public Binance/USDT.D memakai existing approved transport paths. Tidak ada order credential.
- **Acceptance repair:** Exact Opportunity/Context/Generation IDs, source freshness, current service result, receipt/hash, mutation flags, then natural timer cycle.
- **Do-not-do:** Tidak boleh synthetic READY, symbol-only cross-generation join, direct manual edits ke canonical JSON/ledger, atau broad Internet egress.

### M06 — Market Mover 1H/4H/24H Telemetry

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** Tidak ada delta khusus; gunakan source/runtime exact saat repair.
- **Access profile:** **S8 — Unified BS protected runtime (UID979)**.
- **Runtime/service/path yang dicek pertama:** `spot-v4-unified-bs-v1.service/timer`; process user `spotv4bs` UID979/GID973; code release root-owned under `/opt/bottrade-spot/releases/<sha>`. State `/var/lib/bottrade-spot-s8/bs` (0710 spotv4bs); research `/var/lib/bottrade-spot-s8/bs/research` (0750) dengan ACL `sentinelx:r-x`; exact module namespaces di bawah `research/`.
- **Akses normal:** SentinelX non-root dapat traverse/read research via named ACL; tidak punya write. Code Git/worktree dapat dibaca/edit di branch terpisah.
- **Root/privileged action:** Wajib root untuk install immutable release, mengubah `/etc/systemd/...`, ACL, owner/mode, restart service/timer, atau mengubah protected state. Jangan chmod/chown state hanya agar mudah dibaca.
- **Network/secrets:** Default fail-closed. Current BS exception hanya DNS `127.0.0.53/32` + verified `t.me` IPv4 `149.154.167.99/32`; `IPAddressDeny=any`, AF_UNIX+AF_INET. Public Binance/USDT.D memakai existing approved transport paths. Tidak ada order credential.
- **Acceptance repair:** Exact Opportunity/Context/Generation IDs, source freshness, current service result, receipt/hash, mutation flags, then natural timer cycle.
- **Do-not-do:** Tidak boleh synthetic READY, symbol-only cross-generation join, direct manual edits ke canonical JSON/ledger, atau broad Internet egress.

### M07 — FAST Strength / Major Mover / Early Evidence Sensors

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** S8 ingress source repair #1595 dan ranking calibration #1598 telah dideploy terverifikasi. Priority `attention +15 overlap +10 aligned +10 persistence +5 micro acceleration -5 early rank` mengurutkan active rows saja; `ranking_affects_admission=false`, tidak menciptakan opportunity di luar existing eligibility.
- **Access profile:** **S8 — Unified BS protected runtime (UID979)**.
- **Runtime/service/path yang dicek pertama:** `spot-v4-unified-bs-v1.service/timer`; process user `spotv4bs` UID979/GID973; code release root-owned under `/opt/bottrade-spot/releases/<sha>`. State `/var/lib/bottrade-spot-s8/bs` (0710 spotv4bs); research `/var/lib/bottrade-spot-s8/bs/research` (0750) dengan ACL `sentinelx:r-x`; exact module namespaces di bawah `research/`.
- **Akses normal:** SentinelX non-root dapat traverse/read research via named ACL; tidak punya write. Code Git/worktree dapat dibaca/edit di branch terpisah.
- **Root/privileged action:** Wajib root untuk install immutable release, mengubah `/etc/systemd/...`, ACL, owner/mode, restart service/timer, atau mengubah protected state. Jangan chmod/chown state hanya agar mudah dibaca.
- **Network/secrets:** Default fail-closed. Current BS exception hanya DNS `127.0.0.53/32` + verified `t.me` IPv4 `149.154.167.99/32`; `IPAddressDeny=any`, AF_UNIX+AF_INET. Public Binance/USDT.D memakai existing approved transport paths. Tidak ada order credential.
- **Acceptance repair:** Exact Opportunity/Context/Generation IDs, source freshness, current service result, receipt/hash, mutation flags, then natural timer cycle.
- **Do-not-do:** Tidak boleh synthetic READY, symbol-only cross-generation join, direct manual edits ke canonical JSON/ledger, atau broad Internet egress.

### M08 — Unified Opportunity Registry

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** Unified Opportunity union menerima FAST Strength source-identified rows; receipt 11:30 WIB memperlihatkan 72 opportunities (7 FAST Strength only). Exact record timestamps dipakai, no symbol-only join.
- **Access profile:** **S8 — Unified BS protected runtime (UID979)**.
- **Runtime/service/path yang dicek pertama:** `spot-v4-unified-bs-v1.service/timer`; process user `spotv4bs` UID979/GID973; code release root-owned under `/opt/bottrade-spot/releases/<sha>`. State `/var/lib/bottrade-spot-s8/bs` (0710 spotv4bs); research `/var/lib/bottrade-spot-s8/bs/research` (0750) dengan ACL `sentinelx:r-x`; exact module namespaces di bawah `research/`.
- **Akses normal:** SentinelX non-root dapat traverse/read research via named ACL; tidak punya write. Code Git/worktree dapat dibaca/edit di branch terpisah.
- **Root/privileged action:** Wajib root untuk install immutable release, mengubah `/etc/systemd/...`, ACL, owner/mode, restart service/timer, atau mengubah protected state. Jangan chmod/chown state hanya agar mudah dibaca.
- **Network/secrets:** Default fail-closed. Current BS exception hanya DNS `127.0.0.53/32` + verified `t.me` IPv4 `149.154.167.99/32`; `IPAddressDeny=any`, AF_UNIX+AF_INET. Public Binance/USDT.D memakai existing approved transport paths. Tidak ada order credential.
- **Acceptance repair:** Exact Opportunity/Context/Generation IDs, source freshness, current service result, receipt/hash, mutation flags, then natural timer cycle.
- **Do-not-do:** Tidak boleh synthetic READY, symbol-only cross-generation join, direct manual edits ke canonical JSON/ledger, atau broad Internet egress.

### M09 — Unified Market Context / BTC / RS / USDT.D

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** required BTC/coin closed-bar/RS tidak berubah; USDT.D telemetry-only sesuai policy. G1B restricted CoinGecko transport merupakan source path, tidak mengubah decision authority.
- **Access profile:** **S8 — Unified BS protected runtime (UID979)**.
- **Runtime/service/path yang dicek pertama:** `spot-v4-unified-bs-v1.service/timer`; process user `spotv4bs` UID979/GID973; code release root-owned under `/opt/bottrade-spot/releases/<sha>`. State `/var/lib/bottrade-spot-s8/bs` (0710 spotv4bs); research `/var/lib/bottrade-spot-s8/bs/research` (0750) dengan ACL `sentinelx:r-x`; exact module namespaces di bawah `research/`.
- **Akses normal:** SentinelX non-root dapat traverse/read research via named ACL; tidak punya write. Code Git/worktree dapat dibaca/edit di branch terpisah.
- **Root/privileged action:** Wajib root untuk install immutable release, mengubah `/etc/systemd/...`, ACL, owner/mode, restart service/timer, atau mengubah protected state. Jangan chmod/chown state hanya agar mudah dibaca.
- **Network/secrets:** Default fail-closed. Current BS exception hanya DNS `127.0.0.53/32` + verified `t.me` IPv4 `149.154.167.99/32`; `IPAddressDeny=any`, AF_UNIX+AF_INET. Public Binance/USDT.D memakai existing approved transport paths. Tidak ada order credential.
- **Acceptance repair:** Exact Opportunity/Context/Generation IDs, source freshness, current service result, receipt/hash, mutation flags, then natural timer cycle.
- **Do-not-do:** Tidak boleh synthetic READY, symbol-only cross-generation join, direct manual edits ke canonical JSON/ledger, atau broad Internet egress.

### M10 — Structural/SMC Engine & Signed Native Pattern

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** Tidak ada delta khusus; gunakan source/runtime exact saat repair.
- **Access profile:** **S8 — Unified BS protected runtime (UID979)**.
- **Runtime/service/path yang dicek pertama:** `spot-v4-unified-bs-v1.service/timer`; process user `spotv4bs` UID979/GID973; code release root-owned under `/opt/bottrade-spot/releases/<sha>`. State `/var/lib/bottrade-spot-s8/bs` (0710 spotv4bs); research `/var/lib/bottrade-spot-s8/bs/research` (0750) dengan ACL `sentinelx:r-x`; exact module namespaces di bawah `research/`.
- **Akses normal:** SentinelX non-root dapat traverse/read research via named ACL; tidak punya write. Code Git/worktree dapat dibaca/edit di branch terpisah.
- **Root/privileged action:** Wajib root untuk install immutable release, mengubah `/etc/systemd/...`, ACL, owner/mode, restart service/timer, atau mengubah protected state. Jangan chmod/chown state hanya agar mudah dibaca.
- **Network/secrets:** Default fail-closed. Current BS exception hanya DNS `127.0.0.53/32` + verified `t.me` IPv4 `149.154.167.99/32`; `IPAddressDeny=any`, AF_UNIX+AF_INET. Public Binance/USDT.D memakai existing approved transport paths. Tidak ada order credential.
- **Acceptance repair:** Exact Opportunity/Context/Generation IDs, source freshness, current service result, receipt/hash, mutation flags, then natural timer cycle.
- **Do-not-do:** Tidak boleh synthetic READY, symbol-only cross-generation join, direct manual edits ke canonical JSON/ledger, atau broad Internet egress.

### M11 — Unified Movement Stage Lifecycle

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** M11 Stage provenance repair is production-verified. Signed Stage current may be projected only on exact Opportunity+episode with current diagnostics PASS.
- **Access profile:** **S8 — Unified BS protected runtime (UID979)**.
- **Runtime/service/path yang dicek pertama:** `spot-v4-unified-bs-v1.service/timer`; process user `spotv4bs` UID979/GID973; code release root-owned under `/opt/bottrade-spot/releases/<sha>`. State `/var/lib/bottrade-spot-s8/bs` (0710 spotv4bs); research `/var/lib/bottrade-spot-s8/bs/research` (0750) dengan ACL `sentinelx:r-x`; exact module namespaces di bawah `research/`.
- **Akses normal:** SentinelX non-root dapat traverse/read research via named ACL; tidak punya write. Code Git/worktree dapat dibaca/edit di branch terpisah.
- **Root/privileged action:** Wajib root untuk install immutable release, mengubah `/etc/systemd/...`, ACL, owner/mode, restart service/timer, atau mengubah protected state. Jangan chmod/chown state hanya agar mudah dibaca.
- **Network/secrets:** Default fail-closed. Current BS exception hanya DNS `127.0.0.53/32` + verified `t.me` IPv4 `149.154.167.99/32`; `IPAddressDeny=any`, AF_UNIX+AF_INET. Public Binance/USDT.D memakai existing approved transport paths. Tidak ada order credential.
- **Acceptance repair:** Exact Opportunity/Context/Generation IDs, source freshness, current service result, receipt/hash, mutation flags, then natural timer cycle.
- **Do-not-do:** Tidak boleh synthetic READY, symbol-only cross-generation join, direct manual edits ke canonical JSON/ledger, atau broad Internet egress.

### M12 — Canonical Lane / Strategy Matrix 14 Cells

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** Lane FAST/MEDIUM/SWING canonical, Strategy Matrix masih UNPROMOTED menurut docs/canonical/SECTOR_REGISTRY.md; penelitian 14 cells tidak otomatis keputusan trading.
- **Access profile:** **S8 — Unified BS protected runtime (UID979)**.
- **Runtime/service/path yang dicek pertama:** `spot-v4-unified-bs-v1.service/timer`; process user `spotv4bs` UID979/GID973; code release root-owned under `/opt/bottrade-spot/releases/<sha>`. State `/var/lib/bottrade-spot-s8/bs` (0710 spotv4bs); research `/var/lib/bottrade-spot-s8/bs/research` (0750) dengan ACL `sentinelx:r-x`; exact module namespaces di bawah `research/`.
- **Akses normal:** SentinelX non-root dapat traverse/read research via named ACL; tidak punya write. Code Git/worktree dapat dibaca/edit di branch terpisah.
- **Root/privileged action:** Wajib root untuk install immutable release, mengubah `/etc/systemd/...`, ACL, owner/mode, restart service/timer, atau mengubah protected state. Jangan chmod/chown state hanya agar mudah dibaca.
- **Network/secrets:** Default fail-closed. Current BS exception hanya DNS `127.0.0.53/32` + verified `t.me` IPv4 `149.154.167.99/32`; `IPAddressDeny=any`, AF_UNIX+AF_INET. Public Binance/USDT.D memakai existing approved transport paths. Tidak ada order credential.
- **Acceptance repair:** Exact Opportunity/Context/Generation IDs, source freshness, current service result, receipt/hash, mutation flags, then natural timer cycle.
- **Do-not-do:** Tidak boleh synthetic READY, symbol-only cross-generation join, direct manual edits ke canonical JSON/ledger, atau broad Internet egress.

### M13 — Rise/Movement Profile Classification

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** Rise/Profile canonical masih UNPROMOTED/null; retrospective evidence/observational labels tidak bisa mengisi field READY.
- **Access profile:** **S8 — Unified BS protected runtime (UID979)**.
- **Runtime/service/path yang dicek pertama:** `spot-v4-unified-bs-v1.service/timer`; process user `spotv4bs` UID979/GID973; code release root-owned under `/opt/bottrade-spot/releases/<sha>`. State `/var/lib/bottrade-spot-s8/bs` (0710 spotv4bs); research `/var/lib/bottrade-spot-s8/bs/research` (0750) dengan ACL `sentinelx:r-x`; exact module namespaces di bawah `research/`.
- **Akses normal:** SentinelX non-root dapat traverse/read research via named ACL; tidak punya write. Code Git/worktree dapat dibaca/edit di branch terpisah.
- **Root/privileged action:** Wajib root untuk install immutable release, mengubah `/etc/systemd/...`, ACL, owner/mode, restart service/timer, atau mengubah protected state. Jangan chmod/chown state hanya agar mudah dibaca.
- **Network/secrets:** Default fail-closed. Current BS exception hanya DNS `127.0.0.53/32` + verified `t.me` IPv4 `149.154.167.99/32`; `IPAddressDeny=any`, AF_UNIX+AF_INET. Public Binance/USDT.D memakai existing approved transport paths. Tidak ada order credential.
- **Acceptance repair:** Exact Opportunity/Context/Generation IDs, source freshness, current service result, receipt/hash, mutation flags, then natural timer cycle.
- **Do-not-do:** Tidak boleh synthetic READY, symbol-only cross-generation join, direct manual edits ke canonical JSON/ledger, atau broad Internet egress.

### M14 — Generation, Persistent Episode, Requalification, Rearm

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** Tidak ada delta khusus; gunakan source/runtime exact saat repair.
- **Access profile:** **S8 — Unified BS protected runtime (UID979)**.
- **Runtime/service/path yang dicek pertama:** `spot-v4-unified-bs-v1.service/timer`; process user `spotv4bs` UID979/GID973; code release root-owned under `/opt/bottrade-spot/releases/<sha>`. State `/var/lib/bottrade-spot-s8/bs` (0710 spotv4bs); research `/var/lib/bottrade-spot-s8/bs/research` (0750) dengan ACL `sentinelx:r-x`; exact module namespaces di bawah `research/`.
- **Akses normal:** SentinelX non-root dapat traverse/read research via named ACL; tidak punya write. Code Git/worktree dapat dibaca/edit di branch terpisah.
- **Root/privileged action:** Wajib root untuk install immutable release, mengubah `/etc/systemd/...`, ACL, owner/mode, restart service/timer, atau mengubah protected state. Jangan chmod/chown state hanya agar mudah dibaca.
- **Network/secrets:** Default fail-closed. Current BS exception hanya DNS `127.0.0.53/32` + verified `t.me` IPv4 `149.154.167.99/32`; `IPAddressDeny=any`, AF_UNIX+AF_INET. Public Binance/USDT.D memakai existing approved transport paths. Tidak ada order credential.
- **Acceptance repair:** Exact Opportunity/Context/Generation IDs, source freshness, current service result, receipt/hash, mutation flags, then natural timer cycle.
- **Do-not-do:** Tidak boleh synthetic READY, symbol-only cross-generation join, direct manual edits ke canonical JSON/ledger, atau broad Internet egress.

### M15 — Parent Thesis / HTF Context / Lane Timing

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** Tidak ada delta khusus; gunakan source/runtime exact saat repair.
- **Access profile:** **S8 — Unified BS protected runtime (UID979)**.
- **Runtime/service/path yang dicek pertama:** `spot-v4-unified-bs-v1.service/timer`; process user `spotv4bs` UID979/GID973; code release root-owned under `/opt/bottrade-spot/releases/<sha>`. State `/var/lib/bottrade-spot-s8/bs` (0710 spotv4bs); research `/var/lib/bottrade-spot-s8/bs/research` (0750) dengan ACL `sentinelx:r-x`; exact module namespaces di bawah `research/`.
- **Akses normal:** SentinelX non-root dapat traverse/read research via named ACL; tidak punya write. Code Git/worktree dapat dibaca/edit di branch terpisah.
- **Root/privileged action:** Wajib root untuk install immutable release, mengubah `/etc/systemd/...`, ACL, owner/mode, restart service/timer, atau mengubah protected state. Jangan chmod/chown state hanya agar mudah dibaca.
- **Network/secrets:** Default fail-closed. Current BS exception hanya DNS `127.0.0.53/32` + verified `t.me` IPv4 `149.154.167.99/32`; `IPAddressDeny=any`, AF_UNIX+AF_INET. Public Binance/USDT.D memakai existing approved transport paths. Tidak ada order credential.
- **Acceptance repair:** Exact Opportunity/Context/Generation IDs, source freshness, current service result, receipt/hash, mutation flags, then natural timer cycle.
- **Do-not-do:** Tidak boleh synthetic READY, symbol-only cross-generation join, direct manual edits ke canonical JSON/ledger, atau broad Internet egress.

### M16 — Causal Provenance / Data Packet

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** Tidak ada delta khusus; gunakan source/runtime exact saat repair.
- **Access profile:** **S8 — Unified BS protected runtime (UID979)**.
- **Runtime/service/path yang dicek pertama:** `spot-v4-unified-bs-v1.service/timer`; process user `spotv4bs` UID979/GID973; code release root-owned under `/opt/bottrade-spot/releases/<sha>`. State `/var/lib/bottrade-spot-s8/bs` (0710 spotv4bs); research `/var/lib/bottrade-spot-s8/bs/research` (0750) dengan ACL `sentinelx:r-x`; exact module namespaces di bawah `research/`.
- **Akses normal:** SentinelX non-root dapat traverse/read research via named ACL; tidak punya write. Code Git/worktree dapat dibaca/edit di branch terpisah.
- **Root/privileged action:** Wajib root untuk install immutable release, mengubah `/etc/systemd/...`, ACL, owner/mode, restart service/timer, atau mengubah protected state. Jangan chmod/chown state hanya agar mudah dibaca.
- **Network/secrets:** Default fail-closed. Current BS exception hanya DNS `127.0.0.53/32` + verified `t.me` IPv4 `149.154.167.99/32`; `IPAddressDeny=any`, AF_UNIX+AF_INET. Public Binance/USDT.D memakai existing approved transport paths. Tidak ada order credential.
- **Acceptance repair:** Exact Opportunity/Context/Generation IDs, source freshness, current service result, receipt/hash, mutation flags, then natural timer cycle.
- **Do-not-do:** Tidak boleh synthetic READY, symbol-only cross-generation join, direct manual edits ke canonical JSON/ledger, atau broad Internet egress.

### M17 — Expected Remaining Move / Capture/Rotation Intelligence

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** Tidak ada delta khusus; gunakan source/runtime exact saat repair.
- **Access profile:** **S8 — Unified BS protected runtime (UID979)**.
- **Runtime/service/path yang dicek pertama:** `spot-v4-unified-bs-v1.service/timer`; process user `spotv4bs` UID979/GID973; code release root-owned under `/opt/bottrade-spot/releases/<sha>`. State `/var/lib/bottrade-spot-s8/bs` (0710 spotv4bs); research `/var/lib/bottrade-spot-s8/bs/research` (0750) dengan ACL `sentinelx:r-x`; exact module namespaces di bawah `research/`.
- **Akses normal:** SentinelX non-root dapat traverse/read research via named ACL; tidak punya write. Code Git/worktree dapat dibaca/edit di branch terpisah.
- **Root/privileged action:** Wajib root untuk install immutable release, mengubah `/etc/systemd/...`, ACL, owner/mode, restart service/timer, atau mengubah protected state. Jangan chmod/chown state hanya agar mudah dibaca.
- **Network/secrets:** Default fail-closed. Current BS exception hanya DNS `127.0.0.53/32` + verified `t.me` IPv4 `149.154.167.99/32`; `IPAddressDeny=any`, AF_UNIX+AF_INET. Public Binance/USDT.D memakai existing approved transport paths. Tidak ada order credential.
- **Acceptance repair:** Exact Opportunity/Context/Generation IDs, source freshness, current service result, receipt/hash, mutation flags, then natural timer cycle.
- **Do-not-do:** Tidak boleh synthetic READY, symbol-only cross-generation join, direct manual edits ke canonical JSON/ledger, atau broad Internet egress.

### M18 — Entry Planner & Timing Adapter

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** Tidak ada delta khusus; gunakan source/runtime exact saat repair.
- **Access profile:** **S8 — Unified BS protected runtime (UID979)**.
- **Runtime/service/path yang dicek pertama:** `spot-v4-unified-bs-v1.service/timer`; process user `spotv4bs` UID979/GID973; code release root-owned under `/opt/bottrade-spot/releases/<sha>`. State `/var/lib/bottrade-spot-s8/bs` (0710 spotv4bs); research `/var/lib/bottrade-spot-s8/bs/research` (0750) dengan ACL `sentinelx:r-x`; exact module namespaces di bawah `research/`.
- **Akses normal:** SentinelX non-root dapat traverse/read research via named ACL; tidak punya write. Code Git/worktree dapat dibaca/edit di branch terpisah.
- **Root/privileged action:** Wajib root untuk install immutable release, mengubah `/etc/systemd/...`, ACL, owner/mode, restart service/timer, atau mengubah protected state. Jangan chmod/chown state hanya agar mudah dibaca.
- **Network/secrets:** Default fail-closed. Current BS exception hanya DNS `127.0.0.53/32` + verified `t.me` IPv4 `149.154.167.99/32`; `IPAddressDeny=any`, AF_UNIX+AF_INET. Public Binance/USDT.D memakai existing approved transport paths. Tidak ada order credential.
- **Acceptance repair:** Exact Opportunity/Context/Generation IDs, source freshness, current service result, receipt/hash, mutation flags, then natural timer cycle.
- **Do-not-do:** Tidak boleh synthetic READY, symbol-only cross-generation join, direct manual edits ke canonical JSON/ledger, atau broad Internet egress.

### M19 — Final Qualification / Risk / Room / Anti-Chase

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** M19 remains the current qualification source used by M37 tradeability. M37 reads it; M37 does not recompute M19 rules.
- **Access profile:** **S8 — Unified BS protected runtime (UID979)**.
- **Runtime/service/path yang dicek pertama:** `spot-v4-unified-bs-v1.service/timer`; process user `spotv4bs` UID979/GID973; code release root-owned under `/opt/bottrade-spot/releases/<sha>`. State `/var/lib/bottrade-spot-s8/bs` (0710 spotv4bs); research `/var/lib/bottrade-spot-s8/bs/research` (0750) dengan ACL `sentinelx:r-x`; exact module namespaces di bawah `research/`.
- **Akses normal:** SentinelX non-root dapat traverse/read research via named ACL; tidak punya write. Code Git/worktree dapat dibaca/edit di branch terpisah.
- **Root/privileged action:** Wajib root untuk install immutable release, mengubah `/etc/systemd/...`, ACL, owner/mode, restart service/timer, atau mengubah protected state. Jangan chmod/chown state hanya agar mudah dibaca.
- **Network/secrets:** Default fail-closed. Current BS exception hanya DNS `127.0.0.53/32` + verified `t.me` IPv4 `149.154.167.99/32`; `IPAddressDeny=any`, AF_UNIX+AF_INET. Public Binance/USDT.D memakai existing approved transport paths. Tidak ada order credential.
- **Acceptance repair:** Exact Opportunity/Context/Generation IDs, source freshness, current service result, receipt/hash, mutation flags, then natural timer cycle.
- **Do-not-do:** Tidak boleh synthetic READY, symbol-only cross-generation join, direct manual edits ke canonical JSON/ledger, atau broad Internet egress.

### M20 — Canonical Target Ladder / Exit Policy

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** baseline target/exit belum dipromosikan menjadi runner; `FULL_TP1_V1`, TP2+ milestone informational. Jangan menyamakan objective FAST/MEDIUM/SWING dengan target otomatis.
- **Access profile:** **S8 — Unified BS protected runtime (UID979)**.
- **Runtime/service/path yang dicek pertama:** `spot-v4-unified-bs-v1.service/timer`; process user `spotv4bs` UID979/GID973; code release root-owned under `/opt/bottrade-spot/releases/<sha>`. State `/var/lib/bottrade-spot-s8/bs` (0710 spotv4bs); research `/var/lib/bottrade-spot-s8/bs/research` (0750) dengan ACL `sentinelx:r-x`; exact module namespaces di bawah `research/`.
- **Akses normal:** SentinelX non-root dapat traverse/read research via named ACL; tidak punya write. Code Git/worktree dapat dibaca/edit di branch terpisah.
- **Root/privileged action:** Wajib root untuk install immutable release, mengubah `/etc/systemd/...`, ACL, owner/mode, restart service/timer, atau mengubah protected state. Jangan chmod/chown state hanya agar mudah dibaca.
- **Network/secrets:** Default fail-closed. Current BS exception hanya DNS `127.0.0.53/32` + verified `t.me` IPv4 `149.154.167.99/32`; `IPAddressDeny=any`, AF_UNIX+AF_INET. Public Binance/USDT.D memakai existing approved transport paths. Tidak ada order credential.
- **Acceptance repair:** Exact Opportunity/Context/Generation IDs, source freshness, current service result, receipt/hash, mutation flags, then natural timer cycle.
- **Do-not-do:** Tidak boleh synthetic READY, symbol-only cross-generation join, direct manual edits ke canonical JSON/ledger, atau broad Internet egress.

### M21 — READY Authority Cutover + Immutable Canonical Plan

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** one READY authority exact generation; no change from Sonar/G1B/Micro ranking. Git SHA terbaru tidak otomatis mengganti active S8 plan owner.
- **Access profile:** **S8 — Unified BS protected runtime (UID979)**.
- **Runtime/service/path yang dicek pertama:** `spot-v4-unified-bs-v1.service/timer`; process user `spotv4bs` UID979/GID973; code release root-owned under `/opt/bottrade-spot/releases/<sha>`. State `/var/lib/bottrade-spot-s8/bs` (0710 spotv4bs); research `/var/lib/bottrade-spot-s8/bs/research` (0750) dengan ACL `sentinelx:r-x`; exact module namespaces di bawah `research/`.
- **Akses normal:** SentinelX non-root dapat traverse/read research via named ACL; tidak punya write. Code Git/worktree dapat dibaca/edit di branch terpisah.
- **Root/privileged action:** Wajib root untuk install immutable release, mengubah `/etc/systemd/...`, ACL, owner/mode, restart service/timer, atau mengubah protected state. Jangan chmod/chown state hanya agar mudah dibaca.
- **Network/secrets:** Default fail-closed. Current BS exception hanya DNS `127.0.0.53/32` + verified `t.me` IPv4 `149.154.167.99/32`; `IPAddressDeny=any`, AF_UNIX+AF_INET. Public Binance/USDT.D memakai existing approved transport paths. Tidak ada order credential.
- **Acceptance repair:** Exact Opportunity/Context/Generation IDs, source freshness, current service result, receipt/hash, mutation flags, then natural timer cycle.
- **Do-not-do:** Tidak boleh synthetic READY, symbol-only cross-generation join, direct manual edits ke canonical JSON/ledger, atau broad Internet egress.

### M22 — Canonical Signal Dev PAPER + Market Outcome

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** PAPER consumer beroperasi terpisah; development evidence menyebut 1 menit timer aktif kembali setelah valid BS cycle; tidak pernah berarti Binance actual order. Gunakan fresh feed/hashes, bukan stale root baseline.
- **Access profile:** **PAPER — Canonical Signal Dev PAPER protected runtime (UID978)**.
- **Runtime/service/path yang dicek pertama:** `spot-v4-canonical-signal-dev-paper-v1.service/timer`; user `spotv4paper` UID978/GID972; current ExecStart release `4f2a97f...`. State `/var/lib/bottrade-spot-s8/paper` mode 0700 owner spotv4paper; ready feed `/var/lib/bottrade-spot-s8/paper/ready_feed.json`.
- **Akses normal:** Normal SentinelX non-root tidak dapat membaca 0700 PAPER root. Audit memerlukan SentinelX sudo/root read-only.
- **Root/privileged action:** Wajib untuk protected-state inspection bila ACL tidak tersedia, systemd/drop-in change, release deploy, restart, backup/restore. Jangan edit ledger manual.
- **Network/secrets:** Current PAPER unit `PrivateNetwork=yes`, AF_UNIX, `IPAddressDeny=any`; Telegram mode disabled by recovery drop-in. Secret/env files tidak boleh dicetak.
- **Acceptance repair:** Timer/service exit 0, exact READY identity, paper ledger integrity, no LIVE order, mutation flags, rollback/epoch rules.
- **Do-not-do:** Tidak boleh menganggap PAPER PnL sebagai Binance realized PnL atau menghidupkan LIVE/Telegram tanpa scope resmi.

### M23 — Telegram Presentation / Episode / Delivery Queue

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** Tidak ada delta khusus; gunakan source/runtime exact saat repair.
- **Access profile:** **PAPER — Canonical Signal Dev PAPER protected runtime (UID978)**.
- **Runtime/service/path yang dicek pertama:** `spot-v4-canonical-signal-dev-paper-v1.service/timer`; user `spotv4paper` UID978/GID972; current ExecStart release `4f2a97f...`. State `/var/lib/bottrade-spot-s8/paper` mode 0700 owner spotv4paper; ready feed `/var/lib/bottrade-spot-s8/paper/ready_feed.json`.
- **Akses normal:** Normal SentinelX non-root tidak dapat membaca 0700 PAPER root. Audit memerlukan SentinelX sudo/root read-only.
- **Root/privileged action:** Wajib untuk protected-state inspection bila ACL tidak tersedia, systemd/drop-in change, release deploy, restart, backup/restore. Jangan edit ledger manual.
- **Network/secrets:** Current PAPER unit `PrivateNetwork=yes`, AF_UNIX, `IPAddressDeny=any`; Telegram mode disabled by recovery drop-in. Secret/env files tidak boleh dicetak.
- **Acceptance repair:** Timer/service exit 0, exact READY identity, paper ledger integrity, no LIVE order, mutation flags, rollback/epoch rules.
- **Do-not-do:** Tidak boleh menganggap PAPER PnL sebagai Binance realized PnL atau menghidupkan LIVE/Telegram tanpa scope resmi.

### M24 — Immutable READY Feed / BE Handoff Boundary

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** Tidak ada delta khusus; gunakan source/runtime exact saat repair.
- **Access profile:** **BE — BE handoff boundary / external project**.
- **Runtime/service/path yang dicek pertama:** Execution owner berada di project `Bottrade-execute`, bukan BOTTRADE-SPOT. Di BOTTRADE-SPOT hanya immutable handoff/feed/contract references.
- **Akses normal:** Read contract cukup Git. Akses BE terpisah hanya jika task memang handoff/execution dan harus memakai connector/project yang sesuai.
- **Root/privileged action:** Tidak boleh menyentuh service/order BE dari sesi BS tanpa explicit scope/cutover.
- **Network/secrets:** Exchange credentials/order API di luar scope BS.
- **Acceptance repair:** Plan hash/identity immutable, authorization/cutover separately verified.
- **Do-not-do:** BS/Web tidak boleh mengubah mechanics order atau membuat order exchange.

### M25 — Sonar / Micro Sonar / Attention Sonar

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** Current Sonar API is fresh in this audit, but `spot-v4-dev-micro-uid980.service` is FAILED. Treat Micro as a source-specific failure while Sonar may still run from remaining evidence; never hide the failure.
- **Access profile:** **SONAR — Attention Sonar / Micro observation**.
- **Runtime/service/path yang dicek pertama:** Sonar continuation `spot-v4-dev-sonar-fresh.service` (root, OnSuccess/continuation); Micro `spot-v4-dev-micro-uid980.service/timer` user `spotv4micro` UID980/GID974. Sonar state `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_unified_attention_sonar_v1`; Micro state `/opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1`; FAST ingress protected under S8 research.
- **Akses normal:** Read public/legacy Sonar via Web/API or filesystem; protected FAST source via S8 ACL. Micro state/root/unit inspection may require sudo depending path.
- **Root/privileged action:** Root required for unit/drop-in/release changes, service restart, DAC/ACL repair, or cross-owner state permissions.
- **Network/secrets:** Sonar continuation itself AF_UNIX/private network. Micro is AF_UNIX/private and uses delegated market transport; current audit shows Micro service FAILED and must be treated as source issue, not hidden.
- **Acceptance repair:** Source evaluated_at/TTL, OnSuccess receipt, FAST source join, micro source status, no READY authority.
- **Do-not-do:** Do not restart old independent Sonar schedulers or promote pulse/forward stats into READY.

### M26 — Capital Rotation / Sector-Follower Intelligence

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** Capital Rotation `/api/v2/capital-rotation/health` pada audit menunjukkan UI `STALE` walau parent status bisa FRESH; evaluated_at 21 Okt 23:03 UTC; memory 5 Okt. 7D sector intelligence belum valid.
- **Access profile:** **ROT — Capital Rotation read-only intelligence**.
- **Runtime/service/path yang dicek pertama:** `spot-v4-capital-rotation-rolling-health-v1.service/timer`, user `sentinelx`, group `bottrade-data`. Historical data `/mnt/bottrade-data`; research/read-model under project research roots.
- **Akses normal:** SentinelX/group read is sufficient for health/audit. No market fetch/write in rolling-health service.
- **Root/privileged action:** Only for unit/timer edits or filesystem ownership/mount issues.
- **Network/secrets:** Service is read-only/local; no trading credentials.
- **Acceptance repair:** Per-source age, D1/1H coverage, 7D readiness, UI status; HTTP 200 alone is insufficient.
- **Do-not-do:** Never fabricate fresh 7D breadth or use rotation score as entry authority.

### M27 — Weekly/Daily Macro & Calendar / Reaction

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** G1B menghentikan tiga independent Binance REST macro senders (ETF Reaction, Macro Daily 07 WIB, BTC Wallstreet) saat owner full-IP belum benar-benar siap. M9 event/daily research lain punya jadwal/gate sendiri; PMI Web fix tidak berarti official actual M2 promoted.
- **Access profile:** **MACRO — Macro / calendar / ETF evidence**.
- **Runtime/service/path yang dicek pertama:** Several existing timers/services, mostly `sentinelx`; FRED service runs root and uses a secret file. Some sources may be intentionally held or failed. `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_weekly_macro_context_v1`, FRED history, ETF holdings/flow namespaces.
- **Akses normal:** SentinelX can inspect ordinary research files/services it owns; FRED secret and root-owned configuration require root. Never read secret contents unless strictly necessary.
- **Root/privileged action:** Required for `/etc/bottrade-spot/secrets/*`, unit/drop-in changes, enable/disable timers, and root-run FRED adjustments.
- **Network/secrets:** External macro providers may need Internet; maintain source-specific egress/hold policy. No Binance order authority.
- **Acceptance repair:** Source timestamp, official-vs-forecast semantics, service result, provider error, UI freshness.
- **Do-not-do:** Do not infer all Macro is fresh because one source passes; do not bypass egress hold by broadening network.

### M28 — Research / Shadow / Replay / Evidence & Evaluator

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** Sonar Forward V2 ranking adalah exploratory (later sparse period bukan untouched holdout); tidak ada bukti meningkatkan PnL, win rate atau canonical READY conversion.
- **Access profile:** **RESEARCH — Research / shadow / replay / evaluator**.
- **Runtime/service/path yang dicek pertama:** Mixed in-process sidecars and existing timers; no independent authority. Git `screener_v33/spot_v4`, `scripts/`, research namespaces under `/home/.../research` or S8 research depending owner.
- **Akses normal:** Read via SentinelX/Git; writes only by the original owner service. Root only when owner/systemd/protected path requires it.
- **Root/privileged action:** No new service/timer. Root only for existing owner deploy/permissions.
- **Network/secrets:** No credential/order access by default.
- **Acceptance repair:** Model/schema, causal watermark, holdout/forward status, no promotion flags.
- **Do-not-do:** Research PASS is not canonical promotion; no backfill that changes causal claims.

### M29 — Binance Account Performance V2 (Read Model)

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** Actual Binance account performance read model tetap terpisah dari PAPER PnL; browser tidak langsung signed Binance REST. Jangan menyimpulkan freshness tanpa service/API audit.
- **Access profile:** **ACCOUNT — Binance Account Performance V2 read model**.
- **Runtime/service/path yang dicek pertama:** Existing `spot-v4-account-performance-v2*` services/timers; current timers disabled. Service has no explicit User => root when run. `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_binance_account_performance_v2/latest.json` plus account intelligence ledgers; env file `/data/binance/account-intelligence.env`.
- **Akses normal:** Web reads normalized latest file. Account reconciliation/refresh needs privileged service context; never expose env contents.
- **Root/privileged action:** Root required for secret/env access, service/timer changes, reconcile operations, protected backup.
- **Network/secrets:** May use signed Binance account API when service runs; browser never calls Binance directly. Treat keys as secrets.
- **Acceptance repair:** Ledger reconciliation, opening basis/cashflow separation, snapshot freshness, auth route, no secret leakage.
- **Do-not-do:** Do not treat deposits/withdrawals as PnL or enable account timers casually.

### M30 — External/Social Intelligence Radar

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** S8 External Intelligence egress repair is production-verified over natural cycles. Current API sample is FRESH, 7/9 fresh sources, 0 source errors. Egress is restricted to t.me/DNS only.
- **Access profile:** **EXT — External/Social Intelligence inside Unified BS**.
- **Runtime/service/path yang dicek pertama:** Collector runs as fail-open sidecar of `spot-v4-unified-bs-v1.service` user `spotv4bs`. Writer `/var/lib/bottrade-spot-s8/bs/research/spot_v4_external_intelligence_shadow_v1`; Web gets read-only bind to legacy path.
- **Akses normal:** SentinelX can inspect S8 research via ACL; Web is read-only. Writer changes follow S8 profile.
- **Root/privileged action:** Root required for systemd network allowlist/drop-in, IP update, bind-mount config, restart/daemon-reload.
- **Network/secrets:** Narrow current egress: DNS stub `127.0.0.53/32` + `t.me` IPv4 `149.154.167.99/32`, all other IPs denied. If Telegram IP changes, fail closed and revalidate; never broaden to arbitrary Internet.
- **Acceptance repair:** `/api/v2/external-intel`, `sources_fresh/error`, source age, natural BS sidecar receipt PASS; current audit observed 7/9 fresh, 0 errors.
- **Do-not-do:** External events are evidence-only; no BUY/READY or unrestricted URL proxy.

### M31 — SOP V2.1 Data Requirements Packet / Entry Timing V2.2

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** Tidak ada delta khusus; gunakan source/runtime exact saat repair.
- **Access profile:** **SOP — SOP analysis packet / documentation**.
- **Runtime/service/path yang dicek pertama:** No standalone daemon; adapters consume existing evidence. Git adapters plus Library SOP v2.1 and entry timing addendum v2.2.
- **Akses normal:** Read Library + Git. No root for analysis/doc review.
- **Root/privileged action:** Only if validating protected runtime evidence used by packet.
- **Network/secrets:** None required by SOP itself.
- **Acceptance repair:** Every field must have source/as-of/provenance; missing evidence remains unavailable.
- **Do-not-do:** Do not fill missing structural state from returns or model guess.

### M32 — Custom Signal (Operator Manual)

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** Tidak ada delta khusus; gunakan source/runtime exact saat repair.
- **Access profile:** **MANUAL — Manual Custom/Focused namespaces**.
- **Runtime/service/path yang dicek pertama:** Web process currently root; Custom tracker also root. Manual namespaces are separate from canonical trading authority. Custom intake `/home/.../research/spot_v4_custom_signal_v1/intake`; Focused `/home/.../research/spot_v4_focused_position_intelligence_v1`; Web `ReadWritePaths` limited to these.
- **Akses normal:** Authorized Web write methods only for operator actions; SentinelX ACL may be read-effective only despite named rw due mask.
- **Root/privileged action:** Root required for unit/write-path/ACL changes or tracker deployment; not for normal authorized UI action.
- **Network/secrets:** Custom tracker network policy depends existing unit/drop-ins; no exchange order authority.
- **Acceptance repair:** Auth/session, namespace-specific ledger, no canonical READY mutation, event continuity.
- **Do-not-do:** Never treat manual alerts/FPI state as Canonical READY or BE order.

### M33 — Focused Position / WATCH_ONLY / Alert Event Read Model

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** Tidak ada delta khusus; gunakan source/runtime exact saat repair.
- **Access profile:** **MANUAL — Manual Custom/Focused namespaces**.
- **Runtime/service/path yang dicek pertama:** Web process currently root; Custom tracker also root. Manual namespaces are separate from canonical trading authority. Custom intake `/home/.../research/spot_v4_custom_signal_v1/intake`; Focused `/home/.../research/spot_v4_focused_position_intelligence_v1`; Web `ReadWritePaths` limited to these.
- **Akses normal:** Authorized Web write methods only for operator actions; SentinelX ACL may be read-effective only despite named rw due mask.
- **Root/privileged action:** Root required for unit/write-path/ACL changes or tracker deployment; not for normal authorized UI action.
- **Network/secrets:** Custom tracker network policy depends existing unit/drop-ins; no exchange order authority.
- **Acceptance repair:** Auth/session, namespace-specific ledger, no canonical READY mutation, event continuity.
- **Do-not-do:** Never treat manual alerts/FPI state as Canonical READY or BE order.

### M34 — Native WATCH & S8 Source/Reader Boundary

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** S8 signed Native WATCH dan source roots tetap protected; no cross-root joins; Micro UID980 terbaru berjalan via public-only DEV broker, bukan production API governor.
- **Access profile:** **WATCH — Native WATCH / signed S8 reader boundary**.
- **Runtime/service/path yang dicek pertama:** Writer is existing Unified BS owner; Web reader read-only. S8 native watch receipts under `/var/lib/bottrade-spot-s8/bs/research/spot_v4_unified_opportunity_v1`; Web reader in `spot_v4_web/native_watch_read_model.py`.
- **Akses normal:** SentinelX read via S8 ACL; no write. Web opt-in read-only.
- **Root/privileged action:** Only for trusted owner ACL, systemd source root, release or Web bind changes.
- **Network/secrets:** No independent egress; evidence produced from existing market paths.
- **Acceptance repair:** Signature/hash, exact opportunity/generation/context, source cutoff, recent-vs-historical closed bars.
- **Do-not-do:** No cross-root mixing, no unsigned promotion, no WATCH=BUY.

### M35 — Public-Market Shared Egress / S8 Broker Guard

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** Current production exception: Unified BS `spotv4bs` has `PrivateNetwork=no`, AF_UNIX+AF_INET, `IPAddressDeny=any`, `IPAddressAllow=127.0.0.53/32 149.154.167.99/32` solely for existing Telegram HTML evidence. Separate USDT.D restricted transport remains existing. No broad gateway.
- **Access profile:** **EGRESS — Public market / restricted egress boundary**.
- **Runtime/service/path yang dicek pertama:** Existing S8 public transports and network sandbox; separate USDT.D transport user `spotv4usdtd` UID974 group spotv4bs. Systemd units/drop-ins, UDS sockets under `/run`, shared ledgers/state under protected roots.
- **Akses normal:** Read configs with sudo where required. Changes require root and explicit bounded scope.
- **Root/privileged action:** Always required for network policy, systemd, nft/cgroup, socket ownership, allowlists, service restarts.
- **Network/secrets:** Do not generalize historical G1B HOLD into an active global governor. Current specific exceptions/transports only.
- **Acceptance repair:** Final sender/headers if applicable, no extra requests, endpoint allowlist, unit sandbox, rollback.
- **Do-not-do:** No arbitrary proxy, broad Internet, secret-bearing endpoints, or new gateway/service.

### M36 — Unified BS Scheduler / Systemd / Storage & Release

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** Current audit: Unified BS timer active; PAPER timer active; Web active. Micro UID980 service and ETF institutional-flow service are FAILED and must be tracked separately. One-shot services may be inactive after a successful run.
- **Access profile:** **SYSTEMD — Systemd / scheduler / storage / immutable releases**.
- **Runtime/service/path yang dicek pertama:** Owns existing timers/services and release roots. `/etc/systemd/system/spot-v4-*`, `/opt/bottrade-spot/releases`, `/var/lib/bottrade-spot-s8`, Web presentation root.
- **Akses normal:** Metadata read can be nonroot; edits/deploy/restart require root.
- **Root/privileged action:** Required for daemon-reload, unit/drop-in edits, enable/disable, restart, release ownership, protected backup/restore.
- **Network/secrets:** Inherited from each unit; never widen as a generic fix.
- **Acceptance repair:** `systemctl show/cat`, exact ExecStart/WorkingDirectory/drop-ins, timer result, immutable SHA, state path owner, rollback.
- **Do-not-do:** No new timer/service; oneshot inactive after success is normal.

### M37 — FastAPI Read Model + Web UI Router

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** Sesi 3 active: Primary-4 phase `M37_PRIMARY4_TRADEABILITY_V1`, selection `EXACT_CURRENT_M19_TRADEABILITY_LEXICOGRAPHIC_NO_SCORE`, weak padding false. Current Web release `aef0558081b821191c0db83218807a048d490f3f`.
- **Access profile:** **WEB — FastAPI Web/read model**.
- **Runtime/service/path yang dicek pertama:** `fresh-rotation-web.service` + socket; no explicit User => current process root. WorkingDirectory is immutable `presentation/current`. `/home/coin_screener_v4_0_0_rc1_1/presentation/current`; trusted venv; source reads from project research and S8 read-only binds; manual writes only Custom/Focused.
- **Akses normal:** HTTP/API read via loopback; code in Git/worktree. Production source/symlink root-owned.
- **Root/privileged action:** Required for immutable release cutover, symlink, service restart, drop-ins/binds/write-paths. Web-only repair must not restart BS/PAPER.
- **Network/secrets:** Web has normal network namespace; public market calls must obey existing guarded/cached paths. Never add browser exchange credentials.
- **Acceptance repair:** `/health`, `/api/latest`, `/api/v3/live-root`, page endpoints, served asset hash, runtime CWD, no READY mutation.
- **Do-not-do:** UI cannot recompute/promote trading decisions; stale source stays explicit.

### M38 — Presentation Access & Privacy Boundary

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** public Sonar and authenticated `/api/v2/research/evidence` tetap dibedakan (401 tanpa login); Web manual write endpoint milik Custom/Focused tidak punya READY authority.
- **Access profile:** **AUTH — Web access/privacy**.
- **Runtime/service/path yang dicek pertama:** Implemented in existing Web process. `spot_v4_web/web_access.py`, auth/session handling in `app.py`.
- **Akses normal:** Public GET vs private Evidence/Account; manual POST/PATCH requires configured authorization.
- **Root/privileged action:** Only for deployment/config changes; never make private endpoint public as workaround.
- **Network/secrets:** No new privileges.
- **Acceptance repair:** Expected 200/401/403, CSRF/origin/session method guard, public Sonar independence.
- **Do-not-do:** No auth bypass or secret exposure.

### M39 — Presentation Deployment / Immutable Web Release

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** Current active Web presentation is `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/aef0558081b821191c0db83218807a048d490f3f`; production process runs as root via systemd and trusted venv.
- **Access profile:** **WEBDEP — Immutable Web deployment**.
- **Runtime/service/path yang dicek pertama:** Root-owned release directories, atomic `presentation/current`, restart only `fresh-rotation-web.service` for Web-only changes. `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/*`, `/home/.../presentation/current`, deployment receipts.
- **Akses normal:** Git review nonroot; production staging/cutover root.
- **Root/privileged action:** Required for release creation, ownership, symlink switch, systemctl restart, rollback.
- **Network/secrets:** No network policy change unless the scoped Web repair is specifically egress-related.
- **Acceptance repair:** Source/file hash parity, JS/Python checks, health/API/page checks, rollback path, exact active release.
- **Do-not-do:** Never copy arbitrary Git HEAD over live; preserve live-only parity before cutover.

### M40 — Tests, Receipts, Backups, Release Governance

- **Fungsi:** Lihat source module/current canonical docs.
- **Input:** Sesuai current contract.
- **Output:** Sesuai current contract.
- **Source/code utama:** Cari owner existing di Git sebelum edit.
- **Relasi/authority:** Tidak boleh mengambil authority sektor lain.
- **Status/delta terbaru:** Git authoritative main at this audit is `952979d5940f92c1e744f3d568fe669b43ebef2e`. Latest docs include M37 tradeability and S8 External Intelligence egress verification.
- **Access profile:** **OPS — Tests / receipts / backup / release governance**.
- **Runtime/service/path yang dicek pertama:** No single daemon; applies to all modules. `tests/`, `docs/operations/`, `docs/releases/`, `/mnt/spot/research/ops_audit_receipts` (2750 root:bottrade-data; sentinelx in group).
- **Akses normal:** SentinelX can read group-accessible receipts; root required for root-private backups/systemd/protected state.
- **Root/privileged action:** Use only minimum required privileged step; prepare exact command when tool cannot perform it.
- **Network/secrets:** No added network.
- **Acceptance repair:** Focused tests, diff check, deployed SHA/hash, natural runtime acceptance, docs merge.
- **Do-not-do:** Do not claim DONE without REPAIR/TEST/DEPLOY/VPS VERIFY/GIT DOCS.

## 6. Quick routing — mulai dari mana ketika ada masalah

| Gejala | Mulai dari modul | Cek pertama | Access |
|---|---|---|---|
| Coin terlambat/tidak ditemukan | M02→M07→M08 | universe, Pure BS/Fresh/FAST source timestamp & union identity | S8 read ACL; root hanya jika writer/service rusak |
| Coin dianggap baru lagi | M08→M11→M14 | opportunity_id, episode_index, first_seen, signed stage history, generation | S8 read ACL |
| Stage kosong/salah | M10→M11 | exact context + signed Stage cycle diagnostics/receipt | S8 read; root only ACL/service repair |
| Struktur 15M/5M salah | M09→M10 | exact market_context_id/as_of, closed bars, HH/HL/LH/LL source | S8 read |
| Entry/qualification tidak masuk akal | M18→M19 | current generation, exact M19 reason_codes/gates | S8 read |
| Four Priority salah | M37 + M19 | phase/method, exact M19 tradeability, exclusion reason | Web API + S8 read |
| Web blank/API unavailable | M37→M39 | /health, /api/v3/live-root, service journal, active release/hash | read first; root only Web restart/cutover |
| External Intel stale | M30→M35→M36 | sources_error/fresh, BS sidecar receipt, t.me allowlist/DNS | S8 read; root for network drop-in |
| Sonar stale | M25→M07 | source_evaluated_at, continuation result, micro source, FAST publish | mixed; root for service/drop-in |
| PAPER tidak bergerak | M21→M22 | ready_feed identity, PAPER timer/result, state integrity | sudo/root for 0700 PAPER |
| Macro stale | M27 | individual provider/service/timestamp; do not assume whole Macro | sentinelx or root depending provider |
| Rotation stale | M26 | memory/D1/1H timestamps and health UI status | sentinelx/bottrade-data read |
| Account page stale | M29 | latest.json freshness, timers, reconcile status | root for account service/secrets |
| Manual alert/focused write gagal | M32/M33/M38 | auth, Web ReadWritePaths, namespace ACL/ledger | Web/API; root for path/unit repair |
| Permission denied | M34/M36/M39 | owner, mode, getfacl, systemd ReadWrite/BindReadOnly | root only to repair exact ACL/path |
| Network failure | M35 | unit sandbox, allowed IPs/AFs, approved transport, source receipt | root; never broad bypass |

## 7. Root access checklist

Root is normally required only for:
- `/etc/systemd/system/*` unit/drop-in edits, daemon-reload, enable/disable, restart;
- immutable release install under `/opt/bottrade-spot/releases/*`;
- Web release/symlink cutover and rollback;
- ACL/owner/mode changes on protected S8/PAPER paths;
- PAPER 0700 state inspection when no delegated read exists;
- network/IP allowlist/cgroup/nft/UDS ownership;
- privileged backup/restore;
- account/FRED secret/env access when explicitly in scope.

Root is **not** required merely to:
- read Git/canonical docs;
- inspect Web public APIs;
- read S8 research through the existing SentinelX ACL;
- run source/static tests in a worktree;
- review Library SOP/architecture.

## 8. Current critical operational notes

1. **M37 Sesi 3 is active.** Primary-4 uses exact-current tradeability; generic WATCH does not fill slots; weak padding is false.
2. **M11/M37 lifecycle continuity is active.** Current signed Stage, M10 15M/5M structure, exact M19 chain, and Pure BS continuity are projected without return-based fake structure.
3. **External Intelligence egress repair is active.** API is currently fresh; narrow t.me/DNS exception only.
4. **Micro UID980 is currently FAILED** in the audit snapshot. This is a source-specific issue and must not be silently interpreted as healthy.
5. **ETF institutional-flow service is currently FAILED** in the audit snapshot; treat separately from BS core.
6. **Capital Rotation UI remains stale by source age** even if parent health object has other PASS fields.
7. **Canonical Strategy/Profile remain UNPROMOTED**; no research field may fill them just to complete a plan.
8. **LIVE exchange execution remains outside BS** and requires separate BE authorization.

## 9. Required closeout template for any future repair

```text
ISSUE:
OWNER_MODULE:
CANONICAL_SECTOR:
SYMPTOM:
ROOT_CAUSE:
CODE_PATH:
RUNTIME_PATH:
SERVICE_TIMER:
PROCESS_USER:
ACCESS_USED:
ROOT_REQUIRED: YES/NO
NETWORK_CHANGE: YES/NO
SECRET_ACCESS: YES/NO
INPUT_CONTRACT:
OUTPUT_CONTRACT:
EXACT_IDENTITY_JOIN:
TESTS:
DEPLOY_SHA:
ACTIVE_RELEASE:
ROLLBACK_TARGET:
VPS_VERIFY:
READY_MUTATION:
PAPER_MUTATION:
TELEGRAM_MUTATION:
BE_MUTATION:
LIVE_ORDER_CHANGE:
DOCS_UPDATED:
REMAINING_BLOCKER:
```

A repair is not DONE until the relevant runtime evidence is verified and Git documentation is updated.
