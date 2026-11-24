## 24 NOV 2026 07:25 CET — RULEBOOK v1.1: BEKUKAN KAPABILITAS, BEBASKAN DELTA (MENGGANTIKAN OWNER HARD FREEZE)

**Status:** `DOCUMENTATION_ONLY / NO_RUNTIME_CHANGE / GOVERNANCE_REPLACED`. Dokumen kanonis baru: `docs/canonical/RULEBOOK_BEKUKAN_KAPABILITAS_V1_1_20261124.md`. Owner hard freeze 24 Okt 2026 **digantikan** sebagai aturan default klasifikasi perubahan. Tidak ada kode, release, service, timer, state, READY/PAPER/Telegram/BE/LIVE yang diubah oleh commit dokumentasi ini.

**Prinsip tunggal:** yang dibekukan adalah **penambahan kapabilitas**; yang dibebaskan adalah **pengurangan dan perbaikan**. Empat kelas perubahan ditentukan oleh delta, bukan niat: **A Repair** (perilaku identik, bebas), **B Simplify** (net-line ≤ 0, selalu didorong, prioritas tinggi setelah A), **C Bounded Change** (perilaku berubah di dalam kontrak modul existing, butuh bukti delta + rollback 1 langkah), **D New Capability** (modul/service/timer/feeder/gateway/pipeline/sumber/authority baru, atau mengaktifkan kapabilitas yang dimatikan = **TOLAK** kecuali Unfreeze Ticket). Jika ragu antar kelas, naik kelas.

**Prosedur sesi (pengganti pembacaan longgar atas one-fix):** 1 sesi = 1 modul, 1 hipotesis, 1 bukti delta, 1 rollback point, 20–30 menit. Menyentuh >1 modul = sesi berhenti dan harus dipecah. Bukti delta wajib ada di `/mnt/spot/research/ops_audit_receipts/YYYY-MM-DD_M##_<kelas>.md` sebelum deploy; SHA yang dites harus sama dengan SHA executable yang dideploy. Kelas deploy R0/R1/R2 tetap berlaku dan terpisah dari kelas perubahan.

**Dua guardrail mutlak:** (1) menambah kapabilitas = Kelas D = tolak; (2) dilarang membaca `.env`, `EnvironmentFile`, API key, token Telegram, chat ID, SSH key, `/proc/*/environ` — bahkan untuk audit. Pemeriksaan scope otomatis (`ops/governance/check_scope_v1.sh`) **belum ada**; sampai ada receipt-nya, Guardrail-1 diperiksa manual lewat pohon keputusan.

**Audit read-only VPS 24 Nov 2026 07:25 CET (basis status, bukan klaim test):** GitHub main `d41076e`, source checkout `/home/bottrade-spot-sync` `0aa1fce9` (detached, clean), executable produksi BS `ea9bc7cc`, PAPER `e82dba91`, Web `web-s3-ui-recovery-a8af9d16-20261101`, custom signal `g1b-customsignal-direct-hold-48c91f06-20261023`. BS/PAPER/custom-signal/healthcheck/Telegram/Web berjalan `exit 0`; Web `/health` FRESH `decision_authority=NONE`; `canonical_ready_count=947` kumulatif dengan 4 posisi PAPER terbuka; disk 194G/194G (±51% terpakai). Satu unit gagal: `spot-v4-macro-daily-0700-v1.service` exit 1 `VALID_WEEKLY_BASELINE_REQUIRED` karena pointer baseline masih W45 (`2026-11-02/2026-11-08`) sementara minggu berjalan W47 dan `AUTO_PUBLISH_DISABLED`; konsekuensinya `current_macro_context=STALE`. Temuan lain: market mover window 1h/4h `MarketOnlyRejected`, Capital Rotation nested UI STALE sejak 21 Okt, Skrip `spot-v4-dev-sonar-fresh` `activating` (long-running, bukan failed).

**Gate otomatis (24 NOV 2026 08:30 CET, Kelas C):** `ops/governance/check_canonical_governance_v1` **selaras** dengan rulebook ini. `validate_owner_existing_only` diganti `validate_capability_freeze`: yang ditolak hanya penanda Kelas D yang terbukti dari path (berkas `.service`/`.timer` baru, path `feeder/`/`gateway/`/`pipeline/`, direktori top-level baru, URL sumber eksternal baru di `config/`). Delta Kelas A/B/C di dalam pohon existing **tidak lagi diblokir gate**, tetapi tetap wajib diklasifikasikan dan dibuktikan (Bagian 6); gate tidak menggantikan penilaian. `check_scope_v1.sh` untuk gating deploy VPS masih belum ada.

**P1 saat ini:** macro weekly publish W46/W47. Investigasi read-only dulu (Kelas A investigasi); keputusan akhir C (terbitkan dengan logika publish existing) atau D (butuh sumber/mekanisme baru). Jangan klaim FRESH, jangan paksa `source_complete`, jangan menyentuh W45 yang frozen.

---

## 8 NOV 2026 19:44 WIB — GLOBAL BS ARCHITECTURE / REAL WEEKLY RUN RECONCILIATION

**Latest evidence:** `docs/operations/BS_GLOBAL_ARCHITECTURE_AUDIT_20261108_1944.md`. At read-only audit GitHub main and VPS detached source HEAD were `0aa1fce90540f28bf0f646bf0a8011a25d8052a0` (post-PR #1915), distinct from effective immutable BS `ea9bc7cc`, PAPER `e82dba91` and Web `web-s3-ui-recovery-a8af9d16-20261101`. This is **documentation only**; no VPS source checkout sync, runtime change, restart, code patch, new timer/owner, BE/LIVE or Web UI edit.

**Critical status update:** scheduled ChatGPT Sunday Macro W46 task **actually ran 8 Nov 19:20–19:24 WIB**; its artifact and receipt SHA256 were verified on VPS. It produced `OPERATOR PARTIAL` / `NOT_CANONICAL_M1`, 14 raw provider records, `m9b_gate=WAIT_SOURCE`, `m9c=BLOCKED_NO_VALID_M9B`, `m9d=BLOCKED_NO_VALID_M9C`, `m1=NOT_PUBLISHED`. This supersedes the 17:40 note *automation not yet run*, but **does not complete** weekly auto-publish. Required Bloomberg original-survey PIT, verified US/global/weekend event inventory, cross-market and macro cluster inputs remain missing; CPI proxy 0.3% vs 0.5% conflict remains unresolved. Frozen W45 `source_complete=false` remains unchanged.

**New source-only M9B:** Census2 + NYFed3 expanded original-publisher W46 preview to **10 PARTIAL source-only calendar rows** (BLS3/DoL1/ADP1/Census2/NYFed3), tests 66/66 and 70/70 per existing owner receipts. Sunday operator capture happened **before** NYFed checkout sync; do not mix their immutable cutoffs. Protected Macro runtime executable was not replaced by the source-checkout updates, and M9C→M9D→M1 still OPEN.

**Other unchanged owner facts:** FRED M27 8 Nov natural run and validated four-series cache SHA PASS; BS/PAPER timers active, zero systemd failed units, disk 183G used/205G available; Web live-root at 19:43 `UPDATING`, cumulative READY525, PAPER economic open2, pending0, BE false. Capital Rotation outer FRESH but nested UI STALE since 21 Oct. M21 only canonical READY owner, M22 PAPER-only 60/20/Runner20 V2, M24 BE disconnected, LIVE OFF.

---
## 8 NOV 2026 17:40 WIB — LATEST BS ARCHITECTURE AUDIT (DOCS ONLY; VPS SOURCE READ-ONLY)

See docs/operations/BS_GLOBAL_ARCHITECTURE_AUDIT_20261108_1740.md for full canonical owner topology, runtime evidence and next gates. Source baseline before docs PR: GitHub main = VPS detached source HEAD **d4ed590eabe3bcde6d687f45ee9802e5e12701fb** (PR #1908). Immutable executable BS **ea9bc7cc**, PAPER **e82dba91**, Web **web-s3-ui-recovery-a8af9d16-20261101** unchanged. Source checkout is not running executable; do not sync it as part of this documentation audit.

- **FRED M27 first natural cycle VERIFIED:** native timer 8 Nov 12:20:46 WIB, service exit0 12:20:47; validated 4-series DCOILWTICO/DGS10/DGS2/DTWEXBGS cache and pointer SHA256 **b0273e4acb66d2e71d85c36d60a71ae6a4aa55da495dbdbbcc40cf8a27dd9ccf** exact match. Previous NATURAL_PENDING status superseded for this one cycle; next 9 Nov 12:23 WIB. Canonical macro baseline not mutated, W45 source_complete=false stays true.
- **Global BS owner contract unchanged:** S8→M08/M09 BTC+coin+RS→M10/M11→M12 single lane→M13/M14→M18/QIN/M19 veto→M20 structural TP1 net>=1%→**M21 ONLY immutable READY**→M22 PAPER 60/20/Runner20 V2→M23 Telegram/M37 Web consumer. FAST 1m observation only; M24 BE disconnected; LIVE OFF.
- **Current VPS 17:39 WIB:** BS and PAPER timers active, last cycles exit0; 0 failed units, root 183G used/205G available. Web live-root FRESH, 522 cumulative READY, 2 PAPER economic open, pending0, read-only authority; Capital Rotation outer FRESH but nested UI STALE (21 Oct source). W45 Web macro PARTIAL 9 events/7 days, source_complete=false.
- **Macro W46:** PR #1900–#1908 deepen M9B existing checkout source-only original publisher provenance (Fed, TreasuryDirect, NBS, OPEC/FinCEN/OFAC), calendar/consensus still PARTIAL and P0-4 original survey PIT unverified. Original rolling Treasury feed W46 six announced + three tentative; zero events in future week does not mean complete empty. Latest test receipt 386/386 native PASS is historical verification, not rerun now; protected runtime Macro import not proven. M9C/M9D/M1 auto publication still OPEN; Sunday 19:00 WIB new instructions not yet naturally run as of 17:40.
- Web UI was **NOT edited or audited for layout**. All Web references here concern read-only output contracts only; no deployment, service restart, system configuration, Git checkout mutation, new timer, order or BE/LIVE change.

---
## 8 NOV 2026 00:44 WIB — VERIFIED GLOBAL BS ARCHITECTURE & VPS RECONCILIATION

See docs/operations/BS_GLOBAL_ARCHITECTURE_RECONCILIATION_20261108.md for evidence and exact scope. As audited, GitHub main = VPS source HEAD 5f64e65bf95928f38c0126491ac0c8a1f8aa9403 (PR #1895), distinct from immutable BS ea9bc7cc, PAPER e82dba91 and Web web-s3-ui-recovery-a8af9d16-20261101. BS/PAPER/FRED/storage/Web S4 timers active, failed systemd units 0, Web health/live-root/roadmap/capital HTTP200, root 184G used/204G available. Web UPDATING: cumulative READY510, PAPER open1, pending0, BE false; not LIVE orders. W45 macro AVAILABLE but source_complete=false, roadmap PARTIAL 9 events/7 daily, Capital Rotation outer FRESH but nested UI STALE.

Superseded prior open items: S8 native compact scanner CLOSED (natural JSON22/22, 38.42% tested JSON-only saving); M37 Web macro active-file byte parity CLOSED; S4 narrow incident-monitor governance CLOSED; Performance UI USER_VERIFIED_PASS by operator attestation (not independent browser suite). FRED Chicago vintage fix existing service four-series CACHE_VALID manual canary, **8 Nov 12:20:46 WIB natural timer still PENDING**. W46 M9B BLS3+DoL1+ADP1 and 5 raw-source hashed archive PASS source-only; forecast consensus/calendar still PARTIAL, CPI proxy 0.3/0.5 conflict, NO M1/M9D source-complete weekly publish. M21 sole READY, M22 PAPER-only 60/20/Runner20 V2, M24 BE disconnected, LIVE OFF unchanged. No application changes or restart from this documentation work. Protected nonroot Git status has permission warnings, so exact worktree-clean claim requires existing authorized root verification.

---

## 8 NOV 2026 ~00:18 WIB — WEEKLY MACRO W46 OFFICIAL DOL+ADP EVIDENCE (SOURCE ONLY)

Existing M9B CLI `--free-consensus-preview` now collects DoL 12 Nov Initial Claims 08:30 ET via original official DoL recurring rule parser; new optional `--adp-official-press-url <first-party prior ADP media link>` confirms 10 Nov **weekly NER Pulse at 08:15 ET** (NOT ADP monthly Employment Report); both join BLS 3 events as **M9B PARTIAL** pre-baseline evidence, never M9E active overlay or M1 calendar COMPLETE. Additional 2 original raw source HTML blobs can join BiQuote+ShowMyTrades+BLS opt-in immutability archive, private, SHA/cutoff checked. Live candidate W46 5 official events, unchanged CPI MoM forecast 0.3 vs 0.5 conflict, M9B PARTIAL source and consensus, `WAIT_SOURCE` for other missing inputs; 39/39 tests, isolated archive 5/5 hashes PASS. Official ISM Manufacturing/Services Nov 2/4, no regular ISM W46; external source web review, native ISM direct source proof unavailable. No new module/service/timer, user API registration, W45 revision, READY/PAPER/Telegram/BE/LIVE mutation. Full source complete and natural weekly M9C/M9D/M1 still OPEN. Runbook `docs/SPOT_V4_WEEKLY_MACRO_M9B_CURRENT_HANDOFF_20261008.md`.

---

## LATEST 7 NOV 2026 ~23:30 WIB — M9B W46 SOURCE SNAPSHOT CANARY & WEEKLY AUTO PROMPT
PR #1892 `f7727f5605c3cb8b4bd6ccab6d1ef3c52b68c8db` merged, clean VPS Git detached checkout. Source-only W46 preview via authorized admin read BiQuote+SMT and official BLS 3 releases, computed M9B calendar PARTIAL and consensus PARTIAL; CPI 0.5 vs 0.3 conflicting. Private Base64 (NOT encrypted) exact byte public source archive at `<macro-state-root>/automation/m9b_free_forecast_snapshots_v1`: filename digest `835e4b79a48b6c26caa3a0aaeef47fb61ef0790d7b397a195c0d2417e4594941`, 130786B, 3/3 raw hashes PASS, owner sentinelx, 0600 file/0700 effective dir. Frozen W45 M1/M7 hashes unchanged. Existing ChatGPT Sunday weekly macro task (ID `6ad5769fda10819180bae442209ef299`) prompt amended in-place to include guarded pre-cutoff capture; enabled schedule unchanged; next run NOT observed. Remaining complete US calendar/consensus/native M9C/M9D/M1 publish OPEN. No extra timer, ACL broadening, READY/PAPER/Telegram/BE/LIVE authority. Runbook `docs/SPOT_V4_WEEKLY_MACRO_M9B_CURRENT_HANDOFF_20261008.md`.

---

## 7 NOV 2026 ~23:25 WIB — W46 BLS BEFORE BASELINE AND FREE RAW EVIDENCE ARCHIVE
Original M9E overlay is active-baseline-bound, so it cannot resolve next-week pre-baseline source completeness. Existing opt-in `scripts/spot_v4_macro_weekly_source_packet_v1.py --free-consensus-preview` now also captures agency BLS ICS and projects its W46 CPI/PPI/Real Earnings official publication dates into existing M9B `calendar_events` **PARTIAL ONLY**, matching aggregator clock without inventing full week, consensus or actual. `--free-evidence-archive` is **separate opt-in**, records byte-exact BiQuote/ShowMyTrades/BLS sources privately 0600 with SHA/time/cutoff and no pointer or trading side effects. 34/34 targeted tests PASS. Still OPEN: ISM/ADP/DoL calendar admission, verified pre-release survey consensus/license, weekly orchestration, natural W46 M1 publication. Do not edit W45. See `docs/SPOT_V4_WEEKLY_MACRO_M9B_CURRENT_HANDOFF_20261008.md`.

---

## 7 NOV 2026 ~22:08 WIB — M9B DUAL NO-KEY FORECAST PROXY INGRESS (NOT FULL WEEKLY MACRO)

Existing M9B CLI can opt into `--free-consensus-preview`, reading documented public BiQuote + ShowMyTrades endpoints with zero credentials/no writes. Existing M9B builder receives an evidence object with SHA256/capture/cutoff, exact metric/time/period/unit normalization, and **PARTIAL only**. W46 live source probe 11 + 40 provider rows, 9 metric identities, CPI MoM 0.5 vs 0.3 conflict, Claims 195K single-source, 29/29 stdlib targeted tests PASS. No actual values included, no fake survey consensus, no official schedule approval without exact trusted source match. Default CLI unchanged; --publish/--output/backdated cutoff explicitly blocked with preview. No scheduled data ingestion, raw snapshot archive, W45 frozen baseline re-write, M1/M9E/M9B publish, READY/PAPER/Telegram/BE/LIVE change. Next source-owner work must address official publisher admission and verifiable pre-release consensus/forecast-first, not flip M4 boolean. Runbook `docs/SPOT_V4_WEEKLY_MACRO_M9B_CURRENT_HANDOFF_20261008.md`.

---

## 7 NOV 2026 ~21:30 WIB — WEEKLY MACRO SOURCE DISCOVERY BUG FIX PARTIAL

W45 `source_complete=false` is genuine and must not be falsified. Found original existing M9B official-source probe omitted BLS schedules (W46 CPI/PPI not discovered). Enhanced **existing** primary publisher adapter and probe with official BLS ICS read-only source, bounded fetch, exact US-Eastern release -> UTC/WIB, SHA256 and fail-closed error. W46 candidate source reads Nov10 CPI/Real Earnings and Nov13 PPI; 22/22 targeted unittest PASS. All events `PRIMARY_DISCOVERED_NOT_M9E_APPROVED`, consensus/actual null; no M9E/M1 promotion, no change to timer, LIVE/READY/PAPER/Telegram. **Still open:** auto admission to full weekly packet, ISM/ADP source verification, licensed/verifiable pre-release consensus and natural source reliability. AlphaMetrics.gg/calendar is JS-rendered crypto calendar with no verified supported public US macro API or consensus provenance; do not wire undocumented endpoints. See `docs/SPOT_V4_WEEKLY_MACRO_M9B_CURRENT_HANDOFF_20261008.md`.

---

## 7 NOV 2026 ~20:45 WIB — MACRO BTC W45 SOURCE COMPLETE FALSE ROOT-CAUSE AUDIT

**W45 source_complete=false is CORRECT:** M1 frozen/pointer/hash valid for `MW-2026-W45-LATE-RECOVERY-v2` but `calendar=CALENDAR_PARTIAL`. M9B nine events: 5 VERIFIED / 4 PARTIAL (ISM Manufacturing, ADP, ISM Services, DOL Claims), Claims consensus has no verified pre-release source/timestamp. Current M4 output `AVAILABLE, source_complete=false, degraded_sources=['MACRO_CALENDAR_PARTIAL']`; isolated no-write source audit reproduced. M9B `PARTIAL_READY_FOR_REASONING`; other source gaps include consensus PARTIAL, macro cluster external verification and no liquidity/institutional/pre-pricing/event clusters. M3 NO_SNAPSHOT is separate. W45 frozen source **must not be rewritten** or boolean greened; newer FRED cache and publicly checked post-cutoff official calendars cannot confer historical pre-cutoff evidence. Fix upstream evidence-gathering and verifications **before the next week's source cutoff** with existing M9B/M9C/M1 workflows; keep honest PARTIAL if unresolved. **DIAGNOSIS_CLOSED / W45_SOURCE_DATA_STILL_PARTIAL**, no new timer, code, release or trading change. `docs/SPOT_V4_WEEKLY_MACRO_M9B_CURRENT_HANDOFF_20261008.md`.

---

## FRED DAILY MACRO M27 — 7 NOV 2026 INCIDENT SCOPE

Existing isolated four-series FRED cache scheduler at 05:15 UTC failed Nov4–7 HTTP400. Fresh read-only live API for all four series succeeded (same credential); future `realtime_start` probe returned HTTP400, pointing to the code's former NY date selection during the hour St. Louis Central is still on previous date. **Minimal fix in existing `macro_fred_daily_history_v1.py`:** use `America/Chicago` consistently for request and strict response vintage. Candidate 6/6 isolated boundary/negative tests PASS; pytest missing in VPS Python. Preserve timer 12:15 WIB, existing root-only secret, isolated cache integrity and M9F intraday prohibition. Next *natural scheduled* source refresh must be observed before claiming recurrence eliminated. Documentation: `docs/SPOT_V4_FRED_DAILY_ISOLATED_AUTO_REFRESH_20261008.md`. No new owner/READY/Binance trading source.

---

## LATEST OPERATOR ACCEPTANCE — 7 NOV 2026 ~20:05 WIB: PERFORMANCE UI

Owner/operator menyatakan sudah menguji langsung Performance UI dengan login yang sah dan fitur dapat digunakan. Item tindak lanjut nomor 4 adalah **`CLOSED — USER_VERIFIED_PASS`**, bukan hasil tes browser berautentikasi independen yang dijalankan agent. Jangan terus tampilkan historical 1 Nov `AUTHENTICATED_UI_UNTESTED` sebagai blocker *operator acceptance* terbaru; sejarah itu tetap benar untuk saat audit dilakukan. Jangan menyimpulkan screenshot, viewport/aksesibilitas WCAG lengkap, angka seluruh transaksi, atau HTTP200 privat teruji oleh agent. Scope dokumen saja; tidak ada deploy/restart/otoritas trading berubah. Rincian `docs/operations/PERFORMANCE_ACCOUNTING_UI_POLISH_20261101.md`.

---

## LATEST S8 STORAGE NATIVE ACCEPTANCE — 7 NOV 2026 ~19:40 WIB

**CLOSED:** corrected `--compact-json` forwarding in already deployed BS release `ea9bc7ccd95d000cc5dd79e54be3f4f28ca97251` now has actual natural scanner acceptance (not just a fixture or opt-in flag). Completed run IDs `run_20261107T113503Z`, `run_20261107T115007Z`, `run_20261107T121007Z`: native exit0 (3/3), result JSON exact-compact 22/22, CSV0, scan/signal JSONL full parse PASS (2,328 records), legacy READY diagnostic stream absent with no diagnostic READY. Both opt-ins=1 and scanner/engine/launcher/owner source hashes match main; runner-captured test function (without pytest package) covered opt-in and default. BS Pure/Fresh/M21 sidecars PASS, PAPER timer remains active, source state live_order_change=NO. JSON result size 49,650,553 bytes vs same objects pretty-print counterfactual 80,629,245 bytes (38.42% smaller **for result-pair JSON only**); do not infer daily savings, compressed JSONL or automatic READY. No runtime changes. More evidence: `docs/operations/S8_COMPACT_FLAG_FORWARD_FIX_20261101.md`. Previous S8 natural pending claims below are dated history; do not re-open without actual regression.

---

## CURRENT SOURCE PROVENANCE UPDATE — 7 NOV 2026 ~19:11 WIB

M37 Web Macro reader provenance point from Nov2 is **CLOSED** after read-only exact-byte audit: active `web-s3-ui-recovery-a8af9d16-20261101` module `spot_v4_web/macro_roadmap.py` (PID1168/PYTHONPATH current) is byte-identical to Git main `e007f9f88ced45a3ddc8bbee9707270b58304b37` and PR #1877 commit `f034dbebd09a4d1fca9d63b99e35bdce286d33bd`, SHA256 `a876dc0d1bfcdf297e175b06fcce252f360886226a0119940b8becabdf948474`, Git blob `770f4d84615c1d3ff8247724d5332cc0b79c17d7`. W45 object-shaped daily source renders HTTP200 with 9 events / 7 Mon–Sun rows; read-only authority NONE; 16/16 Macro stdlib unittest PASS. Adjacent pytest-dependent weekend suite not runnable (pytest absent), so do not claim it passed. No new release or restart. Macro PARTIAL/source completeness is a separate owner concern, not contradicted by this provenance proof. Existing earlier Nov2 provenance warning below is historical. See `docs/operations/WEB_S3_CANONICAL_TRANSIENT_FRONTEND_20261101.md`.

---

## LATEST OWNER POLICY UPDATE — 7 NOV 2026 ~20:00 WIB: S4 INCIDENT EXCEPTION

The operator explicitly clarified that the 24-Oct owner hard freeze is to prevent unjustified new/duplicate systems—not to block evidence-backed, non-duplicative mitigation of actual outages/storage/resource incidents. The narrow conditional exception is in `docs/canonical/CHANGE_CONTROL.md`. Existing M37 read-only S4 disk/memory timer was re-enabled after a temporary S4-only disable: `spot-v4-web-s4-resource-guard.timer` **active/enabled**, oneshot success/exit0 with `WARN WEB_MEMORY_HIGH` at 2026-11-07 13:00:42 CET; separate storage-housekeeping, BS/PAPER/Macro timers active, Web and USDT.D transport PIDs unchanged. Details `docs/operations/WEB_S4_DISK_MEMORY_OOM_RESOURCE_AUDIT_20261101.md`. Existing user `nobody` advisory and memory warnings remain open. Do not disable S4 solely based on the historic freeze text; do not infer blanket authorization for other timers/new trading systems. Below 16:43 snapshot is historical relative to this update.

---

## CURRENT ARCHITECTURE / OPS PREFLIGHT — 7 NOV 2026 16:43 WIB

**Read** `docs/ARCHITECTURE.md` top, `docs/operations/SENTINELX_UBUNTU_POST_UPGRADE_SERVICE_AUDIT_20261107.md`, `docs/canonical/CHANGE_CONTROL.md`, `docs/canonical/sectors/TARGET_EXIT.md`, and Library SOP crypto v2.1 plus timing addendum v2.2 before bounded work. Existing owner hard freeze and one-fix policy below remain unchanged.

- SentinelX agent **0.23.59** ping/capabilities PASS. Ubuntu **26.04.1 LTS**, running `7.0.0-43-generic`, boot 2026-11-07 10:33:52 CET / 16:33:52 WIB; no reboot-required marker. The older 7-Nov receipt's kernel38/reboot-pending state is **historical**, superseded by confirmed reboot; **do not reboot again** for this docs task.
- `systemctl --failed` = 0 at sample, networkd-wait-online now success. **FRED NOT CLOSED:** FRED timer active and last trigger 7 Nov 06:18 CET was before reboot; service success/idle now is a reset state, **NOT** a verified 400/WAIT_SOURCE fix. Next native attempt 8 Nov ~06:24 CET; diagnose only inside existing FRED adapter without secret exposure or blind retries.
- All canonical owners unchanged: FAST15m/5m/optional1m OBS, MEDIUM4H/1H/15m, SWING1W/1D/4H, M21 **sole immutable READY**, net>=1% TP1 after estimated taker fees, M22 PAPER 60/20/Runner20 with causal Runner V2 max-hold, Telegram read/broker, Web read-only. BE disconnected/LIVE OFF. P7/S13 historical acceptance CLOSED, not a universal post-reboot release acceptance.
- Runtime at 2026-11-07T09:40Z: BS immutable `ea9bc7ccd95d000cc5dd79e54be3f4f28ca97251`, PAPER `e82dba912c4107e4db8b9bac3881c5035c913a5d`, Web `web-s3-ui-recovery-a8af9d16-20261101`; service BS was `activating` (not completed cycle proof), PAPER last successful cycle, Web HTTP200/`UPDATING` while producer writes; cumulative READY506 is NOT open positions (2 economic open). Macro W45 still incomplete, Capital Rotation STALE, root >50% free.
- SentinelX Git checkout detached clean same as Git main at audit `b5cbfcf2a2300dbac22e1aadbc4a7b37ccb6f2d7`; after docs merge, fetch+guarded clean fast-forward only. Never confuse Git HEAD, effective BS/PAPER/Web immutable releases or partial Macro status; no service reboot/restart for docs.
- Still open: FRED upstream 400, S8 natural compact proof, W45 macro incomplete, Capital Rotation STALE, Web macro exact byte provenance, Web S4 added monitoring timer governance vs hard freeze, authenticated Performance tests. **One bounded issue** per session; no new feature/service/timer, no market outcome invention, preserve PASS_DEPLOY_VERIFIED vs NATURAL_PENDING.

---

## CURRENT — 2 November 2026 09:41 WIB: Macro W45 M9D/M37 follow-up

**Source baseline:** GitHub main f034dbebd09a4d1fca9d63b99e35bdce286d33bd; only two commits after PR #1875 (PR #1876 M9D, PR #1877 M37). VPS inspected read-only 2026-11-02T02:40–02:41Z. This is a new point-in-time documentation snapshot, superseding dated Macro W44/older Nov2 03:19 state below, not changing existing trading owners.

### Latest repairs and evidence

- **M9D activation verifier #1876:** existing activation verifier accepts optional production UMC state path (--umc-state) without changing defaults or introducing an owner/timer. PR records W45 PASS_ACTIVATION_VERIFIED, receipt MAVR-5055956b74caf283c8f205fc, including natural-cycle M4/M5 check and NONE trading/execution mutations. A valid activation does NOT imply full macro source completeness or on-time frozen forecast: current baseline is MW-2026-W45-LATE-RECOVERY-v2 for 2026-11-02/2026-11-08.
- **M37 Macro Web #1877:** existing read-only macro-roadmap adapter accepts object-shaped W45 daily_paths (including nested Saturday/Sunday) as well as historical lists; corrects previous HTTP500. VPS GET /api/v3/macro-roadmap = HTTP200/PARTIAL with 9 events and 7 daily rows; /api/v3/live-root current_macro_context = AVAILABLE, source_complete=false. Do not upgrade PARTIAL to COMPLETE.
- **Source-provenance nuance:** active Web release is still named web-s3-ui-recovery-a8af9d16-20261101. Its macro_roadmap.py includes new object/list logic and serves W45 successfully, but sampled active file Git blob 770f4d84615c1d3ff8247724d5332cc0b79c17d7 differs from current Git main blob; exact byte provenance of the Web patch is NOT VERIFIED in this read-only audit. Production behavior PASS does not mean exact blob match; no source/restart mutation here.
- **Production 09:40 WIB:** BS immutable ea9bc7ccd95d000cc5dd79e54be3f4f28ca97251 and PAPER e82dba912c4107e4db8b9bac3881c5035c913a5d each last service Result=success/ExecMainStatus=0 and timers active. Web /health and live-root HTTP200/FRESH; M23 notifier running. cumulative READY346 (not live orders), Primary4 1 eligible/3 empty/no weak padding, active economic positions0, BE disconnected, Web authority/execution NONE.
- **Storage & other sources:** ext4 /dev/sda1 387G total, 187G used, ~200G available/49% used. Sole storage-cleanup timer spot-v4-storage-housekeeping.timer active; separate Web S4 resource-monitor timer active and owner hard-freeze conflict still pending review. Sonar nested UI FRESH, Capital Rotation nested UI STALE with Oct21 source. Private Performance accounting endpoint 401 without auth is intentional, no login-flow acceptance asserted.
- **Unchanged canonical ownership:** FAST 15m/5m, optional 1m OBS only; MEDIUM 4H/1H/15m; SWING 1W/1D/4H; M21 sole READY; P4 TP1 NET >=1% after fee assumptions; M22 PAPER-only 60/20/Runner20 with Runner V2 fresh structure/max hold; M24 BE disconnected, LIVE OFF. Prior P7/S13 closed. S8 corrected compact JSON native-run output receipt still not proven from existing record; do not invent it.
- **Current Git checkout at snapshot:** clean detached source HEAD 4fce5a2089f9654b27147917f0692159fd2dee3d, separate from immutable deployed releases; can fast-forward with guarded root procedure after documentation merged. Earlier W44 stale refers to previous week, not new W45 baseline.

**Outstanding per-owner evidence:** W45 source completeness and timing, Web exact active-file vs Git byte provenance, S8 natural compact scanner evidence, Capital Rotation stale source, Web S4 added timer governance, authenticated Performance report. Each remains a separate in-freeze existing-owner audit/repair, not grounds for adding service, timer, shadow or parallel READY authority. Engineering PASS_DEPLOY_VERIFIED and future NATURAL_PENDING must remain distinct.

---

## CURRENT ARCHITECTURE PRECHECK — 2 NOV 2026 03:19 WIB

**Read before one-fix work:** `docs/ARCHITECTURE.md` top section, `docs/operations/STORAGE_UNIFIED_AUTO_COMPRESSION_RETENTION_20261101.md`, `docs/canonical/sectors/TARGET_EXIT.md`, `docs/operations/WEB_S3_CANONICAL_TRANSIENT_FRONTEND_20261101.md`, `docs/operations/PERFORMANCE_ACCOUNTING_S1_20261101.md`, `docs/operations/PERFORMANCE_ACCOUNTING_ALLOCATION_MODES_20261101.md`, and existing SOP Crypto v2.1 + timing v2.2 from Library. Owner 24-Oct hard freeze and one-issue 20–30min policy below remain mandatory; older dated point-in-time status is historical. Git main audited `5b378c455f99e14636b269aa002a62d90fd3ec41` and SentinelX at 2026-11-01T20:17–20:18Z.

- **Do not confuse source/release:** clean detached VPS checkout HEAD `afb13fd5...` is behind Git main `5b378c455f99e14636b269aa002a62d90fd3ec41` (origin/main track at latest); BS actual immutable `ea9bc7ccd95d000cc5dd79e54be3f4f28ca97251`, PAPER `e82dba912c4107e4db8b9bac3881c5035c913a5d`, Web `web-s3-ui-recovery-a8af9d16-20261101`. Different BS/PAPER builds are intentional S8 output-version separation until comparison proves otherwise.
- **S8 compact source gate:** corrected `--compact-json` forwarding is deployed to BS S8 scanner; natural end-to-end native compact receipt still **UNVERIFIED** in latest Git closeout, so no fabricated PASS. Initial canary was only CSV-free. Keep JSONL and governed Binance broker.
- **Storage:** source-owner `spot-v4-storage-housekeeping.timer` is the sole active *storage cleanup* scheduler. S8 raw >=24h, checksum+restore verified gzip thereafter, normal archive expiration >=60d and confirmed pressure expiration source >=7d only when root free<50%. Latest root `df` 188G used/200G available/49% used; last housekeeping service success. Other parallel storage timers inactive. **Separate Web S4 resource-monitor timer is active**: this is a newly added timer according to PR #1855, and conflicts with strict no-new-timer wording; flag for governance reconciliation, never auto-disable or implicitly approve it.
- **M37 resilience and Performance:** verified last-completed read-only cache TTL<=600s; Web UPDATING during producer writes may serve valid completed presentation, otherwise fail closed; Web S3 currently active. Private `/api/v2/performance/accounting` HTTP401 without session intentional. Performance NET PAPER is normalized equal-quantity reporting by WIB fill cohort, not real account USD PnL or exit-day cashflow. Producer M22 supports FULL_TP1 and STANDARD_60_20_20 only; 50/50 and 60/40 are report-only labels, not strategies or executable new orders.
- **Trading:** FAST 15m/5m with optional 1m OBS ONLY, MEDIUM 4h/1h/15m, SWING 1w/1d/4h canonical; M21 sole READY, P4 net TP1>=1% after 0.1%+0.1% fee assumptions, Runner V2 60/20/20 post-TP2 fresh structural ratchet and lane max hold. No BE/auto trailing/LIVE order. P7/S13 closed acceptance is not current Macro completion or future natural SWING proof.
- **Known source risks:** Web Primary4 1 eligible +3 empty no padding; cumulative READY344 not current live orders, economic open0 at latest FRESH; Sonar FRESH, Capital Rotation nested STALE from 21 Oct, Macro W44 STALE/incomplete at sample. Do not promote stale optional context or report HTTP200 as source COMPLETE.

Keep exact owner repair→historical/current positive+negative test→exact-SHA production deploy with rollback→VPS function/safety verification→Git docs. A future natural event may be `NATURAL_PENDING` only after required current functionality proven. Documentation-only update must never touch active order paths or create timers/services.

---


## 2026-10-31 17:04 WIB — VPS root-owned Git checkout sync RESOLVED

**Status: verified clean checkout; documentation-only operational repair.** At `2026-10-31T10:03:56Z`, the previously detached `/home/bottrade-spot-sync` checkout was successfully reconciled using the SentinelX approved sudo execution path. The preflight required detached HEAD `f3190eec...`, remote `origin/main=48ec88ec...`, only six expected tracked Markdown differences, no staged/untracked files, and byte equality of all six files with the original pre-sync source `5f2b7c9a...`. A root-private tar backup was created before modifying those exact six files. The operator restored only the six known old worktree documents, then switched detached HEAD to `48ec88ecdc9e33a4fa4f7ab0cd77b067965c70b4`. Root read-back: `HEAD=origin/main=48ec88ec...`, `git status --porcelain` empty, six documentation file blobs match HEAD 6/6; **SYNC_PASS**. Older warnings that the VPS checkout remains dirty or inaccessible are historical and **superseded** by this verification.

This correction affects the **separate source checkout only**; immutable Unified BS/PAPER release `e82dba912c4107e4db8b9bac3881c5035c913a5d` and Web `web-primary4-readable-9933475e-20261031` were unchanged. Web `/health` HTTP200. No restart, trade logic, service, unit, credential, database, Telegram delivery, BE/LIVE, ACL chmod, or `git reset --hard` occurred. For documentation commits merged **after** the verified `48ec88ec` point, re-check and fast-forward the detached checkout under the same guarded root procedure; don't treat the dated initial SHA as the permanent main SHA. Normal owner one-fix and exact active-release verification remain mandatory.

---

## 31 OCT 2026 14:47 WIB — AGENT READING GATE / CURRENT RUNTIME DELTA

**Read before acting:** `docs/ARCHITECTURE.md` latest top section, `docs/canonical/sectors/TARGET_EXIT.md`, `docs/canonical/DATA_CONTRACTS.md`, `docs/operations/P7_S13_P75_FINAL_PRODUCTION_ACCEPTANCE_20261031.md` and `P7_S13_P76_FINAL_DOCUMENTATION_CLOSEOUT_20261031.md`. Owner hard freeze and security instructions below remain fully in force. Do not use older 05:33 or 30 Oct snapshot for currently active Runner, Web or P7 status.

- **Latest contract:** Runner allocation **60% TP1 / 20% TP2 / 20% Runner** retained; after TP2 management is `FRESH_STRUCTURE_RATCHET_MAX_HOLD_V2` in existing M20(2.1)/M21(3.1)/M22 PAPER(4.1). Protection floor TP2, fresher confirmed post-activation structure only and no downward protection; FAST 5m max4h, MEDIUM 1h no overnight WIB, SWING 4h+1D guard max30d. TP3+ never sell Runner; no auto trailing or BE. Historical V1 immutable. Web `CLOSED_RUNNER` terminal; Telegram same-message EDIT and at-most-once mapping.
- **P7/S13 = CLOSED**, not PENDING: P7.5 accepted 556/556 current tests, 809/809 core and 82/82 Web byte parity, natural BS→PAPER passes; P7.6 PR #1814 docs-only. Historical broad-suite 136 failures are mixed archival-contract debt, not the active release gate.
- **HAEDAL Telegram is not a successful delivery:** one historic PREPARED/unknown message formally closed without positive receipt; 191 accounted=190 confirmed+1 no-positive+0 unaccounted. No invent ID, resend or retroactivity.
- **Current runtime** as-of UTC 2026-10-31T07:47:41Z: GitHub main `9ccec7013bf04278de59b00c346dd4a66fd21bc9`, BS/PAPER release `e82dba912c4107e4db8b9bac3881c5035c913a5d`, Web `web-primary4-readable-9933475e-20261031`, BS timer active/service activating at instant, PAPER last oneshot success; Web HTTP200/UPDATING with 4/4 Primary4, BE disconnected, Macro PARTIAL, Capital Rotation UI STALE. Local VPS detached checkout stale/6 docs dirty; no reset or unsafe chmod.
- **Still true:** P2 FAST1m canonical promotion evidence insufficient (OBS ONLY), P3 concurrent independent READY NO-GO, SWING actual next natural trade NATURAL_PENDING; P7 closure is not proof of forecasting/profit or complete macro. No automatic P7.7, no new module/service/timer/shadow or BE/LIVE cutover. Continue one-fix policy and `PASS_DEPLOY_VERIFIED` vs future `NATURAL_PENDING` separation.

---

## P7/S13 P7.6 FINAL CLOSEOUT — 31 OCTOBER 2026

**Authoritative current status:** `P7_6_DONE / P7_S13_CLOSED / DOCUMENTATION_ONLY / NO_RUNTIME_CHANGE`.

P7.5 accepted the existing production baseline with exact runtime/source parity and a 556/556 current release gate. P7.6 performs documentation closeout only. Older dated text saying P7/S13 is open, P7.4 is blocked, HAEDAL still awaits receipt reconciliation, or the old English Web hierarchy assertion is unresolved is historical and superseded by the P7.4.1 operator close, P7.5 production acceptance, and this P7.6 closeout.

No automatic P7.7 exists. Natural SWING remains NATURAL_PENDING, Macro remains PARTIAL/non-authoritative, historical broad-suite debt remains archival test debt, and HAEDAL remains one formally closed no-positive-receipt exception; none of these alone reopens P7/S13.

Canonical closeout: `docs/operations/P7_S13_P76_FINAL_DOCUMENTATION_CLOSEOUT_20261031.md`.

---

## P7/S13 P7.5 FINAL PRODUCTION ACCEPTANCE — 31 OCTOBER 2026

**Status:** `PASS_EXISTING_DEPLOY_VERIFIED / CURRENT_RELEASE_GATE_556_OF_556 / NO_APPLICATION_DEPLOY_REQUIRED`

P7.5/S13 verifies the already deployed production system; it does not promote a new strategy, threshold, READY owner, service, timer, Telegram route, BE path or LIVE execution path. Git main at acceptance base is `f97564040b8d62e32d4b6c0f4276660c9e302b2f`. BS/PAPER continue to run immutable `e82dba912c4107e4db8b9bac3881c5035c913a5d`; Web continues to run `web-primary4-readable-9933475e-20261031`.

### Exact source/runtime identity

All tracked executable source under `screener_v33` + `scripts` was compared byte-for-byte against the e82d runtime release: **809/809 match, 0 missing, 0 different**. All tracked `spot_v4_web` source was compared against the active Web release: **82/82 match, 0 missing, 0 different**. Git main has no executable core/Web delta from the deployed component sources.

### Current release-gate regression

Current canonical-owner tests were run one file per fresh pytest process to prevent Python module-cache contamination from historical tests:

- canonical/core owner gate: **515/515 PASS** across 29 files;
- current distribution/presentation gate: **41/41 PASS** across 7 files;
- total current release gate: **556/556 PASS, 0 FAIL**.

The only P7.5 source repair is test-only: `test_spot_v4_live_ui_p1_trading_lane_hierarchy_v1.py` no longer anchors layout ordering to the old English heading or four retired macro DOM IDs; it uses the stable semantic `secondaryPaperDetails` ID and current owned selectors. Production Web source was already correct.

### Natural production full-cycle acceptance

Exact e82d Unified BS natural cycle:

```text
start: 2026-10-31 05:55:01 CET
exit : 2026-10-31 05:58:05 CET
Result=success
ExecMainStatus=0
NRestarts=0
```

The next PAPER consumer cycle began only after that producer completion:

```text
start: 2026-10-31 05:58:54 CET
exit : 2026-10-31 05:59:05 CET
Result=success
ExecMainStatus=0
```

This establishes natural producer→consumer ordering rather than comparing a PAPER snapshot that predates BS completion.

Post-cycle state: M21 schema3.1 remains `CANONICAL_ACTIVE`, sole owner `SPOT_V4_CANONICAL_BS_PLAN_READY_V1`, duplicate owner false, generation identity preserved, and symbol-only/future/outcome/retrospective joins false. PAPER schema4.1 has signal_count285, active positions6, duplicate symbols0, one-symbol-one-active-position=true, lifecycle errors0, `PAPER_ONLY`, live_order_change=false and be_mutation=false.

### Current distribution and idempotency

M21 and PAPER ready feeds are byte-identical at SHA256 `34a17aeddf3080e957b2f309a862ab2c93efc4dc2b2b7a8f5344a5da75086832`. All 300 feed rows are accounted: **285 PAPER + 5 explicit rejection + 10 trigger-only + 0 missing**. All PAPER rows preserve exact symbol/OID/GID/plan hash/full canonical plan. Trigger-only rows create no new owner signal/message/capital.

Current economic positions are **6**, and Web exposes the exact same six IDs with exact OID/GID/hash/state/accounting. Stable Web acceptance is HTTP200/FRESH, ready_pending0, decision_authority=NONE, execution_effect=NONE, be_connected=false. Telegram mapping count894 has zero duplicate message owners; all current economic positions have exact public-ID/hash mapping.

Notifier final ownership audit has exactly one unresolved send key: the already formally closed HAEDAL historical case. Six other PREPARED keys are historical edit-attempt identities; none equals the current edit key for any mapped signal. Therefore there is no current Telegram edit outcome uncertainty.

### Safety / airgap

All inspected `bottrade-execute*` units remain inactive; preflight remains disabled; active execution process count is zero. M24/BE remains disconnected and LIVE remains off. No P7.5 application deployment or runtime mutation was required.

M09 current context is causal and complete for required BTC/coin/relative-strength components; USDT.D is now FRESH/FULL telemetry. Macro roadmap remains PARTIAL because calendar/reaction sources are incomplete, but macro carries decision_authority=NONE and is not a canonical READY gate.

### Historical broad-corpus disclosure

A diagnostic glob over all 849 historical `test_spot_v4_*.py` files produced **6885 PASS / 136 FAIL / 6 SKIP**. This corpus contains mutually historical/frozen contracts: old UI asset cache keys/headings/DOM surfaces, old release-lineage pinning, retired research target ladders, synthetic ACL/rollback fixtures, and replay artifacts. It is not treated as the current release gate. Representative current-looking failures were audited: SWING failure was module-cache contamination and passes 2/2 isolated; the old six-target adaptive ladder conflicts with the current structural-target contract; Web failures pin superseded presentation revisions. These historical failures are retained as test-maintenance debt rather than repaired by changing current production semantics.

### Remaining non-blocking observations

- Natural canonical SWING READY/PAPER remains `NATURAL_PENDING`; implementation/causal lane acceptance is already PASS and no event is fabricated.
- Macro roadmap remains PARTIAL/non-authoritative.
- HAEDAL remains one formally closed historical no-positive-receipt case: 190 confirmed/mapped + 1 formally closed + 0 unaccounted. It is not reported as a successful delivery.

**Decision:** P7.5 / S13 current production acceptance is PASS on the existing deployed system. This is an operational correctness/authority/safety acceptance, not a profitability claim.

---

## P7/S13 P7.4.1 HAEDAL — FORMAL NEGATIVE RECEIPT CLOSE — 31 OCTOBER 2026

P7.4.1 is now **FORMALLY_CLOSED_NO_POSITIVE_RECEIPT / NO_OWNERSHIP_IMPORT / NO_RESEND**. The operator manually searched the configured Signal Dev Telegram topic for `BS#900001097` / `HAEDALUSDT` around the expected 06:22–06:23 WIB window and did not find the message.

Server evidence agrees with the negative receipt: adjacent public IDs have confirmed mappings (`BS#900001096 -> message 19833`, `BS#900001098 -> message 19840`), while HAEDAL has no message mapping and its exact notifier send key remains PREPARED/message_id0 with no CONFIRMED row. No positive receipt can be established.

Per the at-most-once broker contract, the resolution is to preserve PREPARED as immutable ambiguous evidence and perform **no** CONFIRMED import, ownership import, message-ID inference or historical resend. Historical post-cutover Telegram accounting is now complete: 191 PAPER signals = 190 confirmed/mapped + 1 formally closed no-positive-receipt HAEDAL + 0 unaccounted.

This removes the P7.4.1 blocker for P7.5/S13 while explicitly **not** claiming 191/191 successful Telegram delivery. No production runtime/state mutation occurred.

---

## P7/S13 P7.4.1 HAEDAL RECONCILIATION — 31 OCTOBER 2026

P7.4.1 is **BLOCKED_EXTERNAL_RECEIPT_REQUIRED / SERVER_SIDE_READY / NO_PRODUCTION_MUTATION**. HAEDAL owner `BSP-8d62c80c8921bcd682da1025` / public ID `BS#900001097` is pinned to notifier send key `aecb8ca0789f7efde900c3294ad8400bb80187a822144b693d2e7c7def12a522`, packet SHA `5a768651c95cc76e82f6a9b92d6bf47453896d6865774123e689fc11018fcfad`, journal state PREPARED/message_id0 with no CONFIRMED. Root-private evidence checkpoint: `/mnt/spot/backup/p741-haedal-telegram-20261031T042947Z`.

Telegram Bot API cannot provide a general outbound-history lookup after a lost `sendMessage` response, and no authenticated Telegram-history connector is available. No message ID is guessed or inferred. Existing broker reconciliation primitive was regression-tested: externally confirmed PREPARED->CONFIRMED for the identical key+packet digest replays without a network resend. Broker tests 13 PASS (+6 subtests); focused PAPER/Telegram tests18 PASS; copied HAEDAL journal dry-run PASS; production journal unchanged.

Positive operator receipt is the only remaining gate: locate `BS#900001097` in the configured Signal Dev topic and obtain its real Telegram message link/message_id. Only then may existing journal ownership be imported and the verified original card force-edited to current CLOSED_INVALID state. No historical resend is allowed.

Runbook: `docs/operations/P7_S13_P741_HAEDAL_TELEGRAM_RECONCILIATION_20261031.md`.

---
## P7/S13 P7.4 DISTRIBUTION PARITY — 31 OCTOBER 2026

P7.4 automated verification is **CURRENT_PARITY_PASS / HISTORICAL_TELEGRAM_OUTCOME_UNCERTAIN_BLOCKER**. No production trading code/runtime was changed. A quiescent snapshot was created by pausing the existing BS trigger timer, allowing the active e82d BS cycle to drain successfully, verifying PAPER consumed the final M21 feed, then pausing the PAPER timer. Both original timers were restored after the snapshot.

Frozen source truth: M21 READY feed evaluated at `2026-10-31T04:03:35.339956Z`, count 300; PAPER evaluated at `2026-10-31T04:03:47.856668Z`, count 284. BS and PAPER copies of `ready_feed.json` are byte-identical with SHA256 `edddeb972052269821f3c7750d579afad41d99201855d18b7ed75e46f2e1049a`. All 300 immutable READY feed rows are accounted exactly: 284 PAPER signals + 6 explicit PAPER rejections + 10 same-symbol trigger-only episodes, zero unaccounted. Current M21 READY set is 10 = 8 PAPER signal rows + 2 explicit rejections, zero missing.

For all 284 PAPER signals, M22 preserves exact signal_id/symbol/opportunity_id/generation_id/plan_hash and exact canonical plan, with PAPER_ONLY, immutable plan and no live order mutation. Trigger-only rows do not create a second PAPER signal or Telegram card, add zero capital, remain PAPER_TRIGGER_ONLY and bind to the existing same-symbol owner.

Current economic distribution parity is exact. Frozen PAPER has 5 economic positions = OPEN4 + PARTIAL_TP1_60=1; Web has exactly the same five signal IDs and exact OID/GID/plan hash/lane/entry/invalidation/exit profile/position/accounting/target identity. Frozen Web returned HTTP200/FRESH, canonical_ready_count300, open_positions5, ready_pending0, decision_authority=NONE, execution_effect=NONE, be_connected=false. Current economic Telegram parity is also exact for all five positions: broker-owned mapping, public ID, plan hash, `RUNNER_V2_PARITY_20261031` revision and normalized lifecycle signature all match M22. Historical actual Runner Web replay additionally projects 9/9 CLOSED_RUNNER rows correctly, with realized_fraction=1.0 and remaining_fraction=0.0.

Strict historical Telegram parity is **not fully provable**. Telegram cutover was `2026-10-26T10:31:47.210940Z`, baseline93/no historical backfill/no legacy adoption. Of 191 PAPER signals after cutover, 190 have valid broker-owned mappings; one HAEDAL owner signal `BSP-8d62c80c8921bcd682da1025` / public `BS#900001097` has no message mapping. Its durable notifier send key is only `PREPARED` (message_id=0), never `CONFIRMED`; a later HAEDAL trigger `BSP-ffe519ef873ad2429d62fdf9` therefore recorded `TRIGGER_TELEGRAM_EDIT_ERROR`. Existing Telegram contract requires operator-controlled reconciliation for PREPARED-without-CONFIRMED and forbids blind automatic retry. Do not synthesize a message ID or resend automatically.

**Historical P7.4 checkpoint (superseded by P7.4.1/P7.5/P7.6):** source parity suite after aligning one stale Web schema assertion to the already-current candidate reconciliation schema 1.5.0 was 96/96 PASS. At that checkpoint P7.4 remained PARTIAL solely because of the historical Telegram uncertain record; that blocker was later formally closed by P7.4.1 and P7.5/S13 was accepted.

---

## P7/S13 P7.3 NEGATIVE / SAFETY REGRESSION — 31 OCTOBER 2026

P7.3 is **DONE / PASS / NO PRODUCTION RUNTIME CHANGE**. Primary safety suites: core negative 61/61, airgap/delivery/Web fail-closed 50/50, Telegram broker 12/12 = 123/123 PASS. Critical spotlight 15/15 PASS. Covered exact identity mismatch, stale/future evidence, duplicate ownership, symbol-only prohibition, anti-chase, net TP1 floor, immutable/hash/authority, Runner ratchet/max-hold, Telegram ownership, Web unverified-plan suppression and root/live airgap refusal.

Only repair is test-only: Web safety Node harness now includes the existing active-position helper used by production JS. Production behavior was already correct and was replayed before repair. No strategy/threshold/service/runtime changed.

Runtime safety snapshot: M21 sole CANONICAL_ACTIVE owner/no future-outcome-retro join; PAPER active9, duplicate open symbols0, lifecycle errors0, PAPER_ONLY/no LIVE/no BE mutation; Telegram duplicate message owners0; Web HTTP200/FRESH + READ_ONLY env; bottrade-execute units inactive and process count0. Natural rejection evidence includes M19 anti-chase drift and PAPER `EXECUTION_TP1_CONSUMED` with no canonical plan mutation. P7.4 distribution parity is next.

---

## P7/S13 P7.2 CROSS-LANE REGRESSION — 31 OCTOBER 2026

P7.2 is **DONE / PASS_WITH_SWING_NATURAL_PENDING**. Canonical roles: FAST 15m/5m/1m OBS; MEDIUM 4h/1h/15m; SWING 1w/1d/4h. Exact e82d Runner rules: FAST 5m max4h, MEDIUM 1h same-WIB-day/no overnight, SWING 4h + 1d guard max30d. Cross-lane core suite 204/204 PASS; focused critical lane/Runner checks 10/10 PASS.

One test-only repair updated `test_spot_v4_medium_swing_canonical_admission_s4_v1.py` with causal 15m resistance fixture data required by current structural-target P4/P5 semantics. The prior `WAIT_STRUCTURAL_TARGET_LEVEL` was correct runtime behavior, not a trading regression. No production module or runtime was changed.

Natural evidence: M21 READY history FAST289, MEDIUM11, SWING0; PAPER history FAST275, MEDIUM9, SWING0. All 9 MEDIUM PAPER rows have exact eligible parent-thesis + lane-timing identities. Do not claim natural SWING production proof until one exists; use NATURAL_PENDING. One unrelated Web layout test remains stale because #1802 localized `Open PAPER Positions` to `Posisi Simulasi (PAPER) Aktif`; leave that to Web/full-system owner, not lane logic.

---

## P7/S13 P7.1 CANONICAL E2E REGRESSION — 31 OCTOBER 2026

P7.1 is **DONE / REGRESSION PASS / NO RUNTIME CHANGE**. Targeted canonical and consumer regression completed 375/375 PASS; focused negative identity/fail-closed controls completed 44/44 PASS. Core production code is unchanged between e82d and the P7.0 main; only current deployed M37 adapter/test plus docs differ.

Current M21 remains the sole CANONICAL_ACTIVE READY owner with duplicate owner false, exact generation identity preserved, no symbol-only/future/outcome/retrospective join. At the production audit sample, 10 current READY resolved fully at M22: 8 exact PAPER admissions and 2 explicit rejections (SPK/ENA `EXECUTION_TP1_CONSUMED`), no missing row. All admitted rows preserve signal/OID/GID/plan hash; rejected rows correctly do not have Telegram mappings. PAPER lifecycle errors0/PAPER_ONLY/no LIVE/no BE mutation; active positions8 matched Web open_positions8.

For future P7 replay, do not treat JSONL as a full snapshot per cycle. M09/QIN/M19 ledgers emit semantic state changes, so an exact refreshed MCID may be present in the immutable READY plan without a dedicated same-status event row. Never compare immutable READY causality to a later latest upstream WAIT. Exact decision-time evidence is frozen M21 plan + exact-binding builder/test contract + relevant transition events. P7.2 is next and must cover lane-specific FAST/MEDIUM/SWING semantics; P7.1 current READY sample was FAST-only.

---

## P7/S13 P7.0 FROZEN BASELINE — 31 OCTOBER 2026 08:51 WIB

P7.0 is **DONE / AUDIT-ONLY BASELINE FROZEN**. No code, service, timer, runtime state, READY, PAPER, Telegram, BE or LIVE mutation was made. GitHub main at freeze is `246959ad41c19d1fec326bdc86e9bc064d445b2c`. Effective BS/PAPER runtime is immutable `e82dba912c4107e4db8b9bac3881c5035c913a5d`; Web is `presentation/releases/runner-v2-parity-2c9ca009-20261031` with adapter source `2c9ca009bedc6c3f0dd83d71237c65e3f490ff41`. Deployed owner-file byte parity PASS. `/home/bottrade-spot-sync` remains detached `f3190eec...` with six pre-existing doc modifications and is not runtime authority.

Frozen authority chain: M03 -> M04/M05/M07 -> M08 -> M09 -> M10/M11 -> M12 one Lane -> M14 exact Generation -> M18 -> M19 -> M20 -> **M21 sole READY** -> M22 PAPER -> M23 Telegram/M37 Web; M24/BE disconnected. Strategy/Profile remain UNPROMOTED. FAST 1m remains OBS only; SWING canonical remains 1W bias / 1D closed confirmation / fresh 4H trigger; flags FAST1m=1 and SWING1W=1 do not grant independent READY. Runner V2 60/20/20 + fresh post-TP2 ratchet/max-hold and Session-2 distribution parity remain the current contract.

Freeze sampled at 2026-10-31T01:51:43Z: BS timer active with current cycle still activating (do not call it completed); PAPER timer active and sampled one-shot exit0; notifier and Web service/socket active. M21 schema3.1 had current READY15 / registry300 and exactly `active_ready_owner=SPOT_V4_CANONICAL_BS_PLAN_READY_V1`. PAPER schema4.1 had signals281, active positions8, lifecycle errors0, PAPER_ONLY, live_order_change=false, be_mutation=false. Web was HTTP200/UPDATING during BS writer overlap. All inspected bottrade-execute intake/preflight/research/shadow/spot-intake units were inactive and no bottrade-execute process was present.

Known non-green baseline carried to P7.1, not repaired here: Capital Rotation nested UI STALE (source 21 Oct), Macro roadmap PARTIAL, M09 USDT.D quality IMMATURE in the sampled 67/67 complete contexts. SOP v2.1 remains canonical; timing v2.2 remains SHADOW/NOT CANONICAL. Official Binance kline and 429/418/backoff contracts were rechecked and remain compatible. P7.0 does **not** establish P7/S13 final acceptance; P7.1 must regress the canonical end-to-end chain from this baseline.

---

## CURRENT RUNNER V2 DISTRIBUTION OVERRIDE — 31 OCTOBER 2026, SESSION 2

**Latest production truth; supersedes the Session-1 statement that Web/Telegram parity is open.** Runner core semantics remain unchanged at 60/20/20. BS/PAPER now execute exact immutable release `e82dba912c4107e4db8b9bac3881c5035c913a5d` (PR #1797 includes the Session-2 Telegram presentation repair on top of core PR #1794). Existing M23 delivery remains one public signal -> one Telegram message: SEND once, then EDIT the same message for lifecycle changes. Presentation revision is `RUNNER_V2_PARITY_20261031`.

Telegram now reads producer-owned Runner fields only. READY declares TP1 60% / TP2 20% / Runner 20%, activation after TP2 and lane Runner rule. PARTIAL_TP1_60 shows 60% realized / 40% remaining. RUNNER_ACTIVE_20 shows current protection, source, prior protection when ratcheted, management TF/HTF guard, activation time, max-hold rule and persisted deadline. CLOSED_RUNNER shows human-readable structural/HTF/max-hold reason, exit price/time and final realized/remaining. Runner-field changes are part of the existing material lifecycle signature so a protection ratchet triggers EDIT, never a new card.

Production proof after cutover: five broker-owned active mappings TLM 19841, ROBO 19829, BIO 19830, SOPH 19832, PENDLE 19842 kept the exact same message IDs and all received `presentation_revision=RUNNER_V2_PARITY_20261031`; mapping count stayed 887 -> 887. Lifecycle journal records `EDIT_SIGNAL_DEV` for all five. PAPER schema 4.1.0 remained lifecycle_error_count=0, PAPER_ONLY, live_order_change=false, be_mutation=false. Existing notifier remained active/running with NRestarts=0. A future natural in-position protection ratchet is `NATURAL_PENDING`; same-message ratchet behavior is already covered by causal tests and is not a deployment blocker.

M37 Web parity is also closed. PR #1795 projected producer `runner_closed_at` as economic `CLOSED_RUNNER`; PR #1798 merge `2c9ca009bedc6c3f0dd83d71237c65e3f490ff41` adds producer state `RUNNER_CLOSED` to the existing Web terminal observation set. Before repair, stable idle Web returned 503 `PAPER_ECONOMIC_STATE_MISMATCH`; after #1795 it exposed the second defect `CONSUMER_SNAPSHOT_IN_PROGRESS` because eight Runner closes were still counted active. Actual frozen snapshot after #1798: 278/278 producer/projection parity, active_signals=16, open_positions=6, UI=FRESH in 0.76s. Production Web release is `presentation/releases/runner-v2-parity-2c9ca009-20261031`; final `/api/v3/live-root` HTTP200/FRESH, canonical_ready_count=298, open_positions=6, rotation_candidates=10.

Exact BS/PAPER verification: the e82d cycle started 2026-10-31 02:11:16 CET and completed successfully at 02:18:51 CET (7m34.813s wall), then the active timer immediately started the next normal cycle. Both original timers are active. Backup/rollback checkpoint: `/mnt/spot/backup/runner-v2-presentation-e82dba91-20261031T005853Z`; prior core executable `7c84e05c...` and prior Web `master-v3-p6-71aff916-20261030` remain rollback sources. **Runner V2 core + Telegram + Web distribution = PASS_DEPLOY_VERIFIED. P7/S13 remains separate and not completed by this work.**

---

## CURRENT RUNNER V2 OVERRIDE — 31 OCTOBER 2026, SESSION 1

**Latest production truth for P5-B Runner core; supersedes the 05:33 WIB structural-invalidation-only Runner sentence below.** Git source PR #1794 merged as `7c84e05c132cfeb35cf2680918d16299f86ae20c`; BS and PAPER effective ExecStart now use that exact immutable release. Existing allocation remains **TP1 60% / TP2 20% / Runner 20%**. After TP2, the entry-era invalidation no longer governs Runner: TP2 is the initial protection floor, only fresh causal post-activation structure may ratchet protection upward, and max hold is FAST 4h, MEDIUM same-WIB-day/no overnight, SWING 30d with 4H management + 1D guard. TP3+ remain structural objectives and never consume additional Runner inventory. No new service/timer/READY owner or BE/LIVE path.

Production migration proof: seven legacy FAST `RUNNER_ACTIVE_20` positions were already beyond 4h. First V2 PAPER processing closed all seven as `CLOSED_RUNNER` / `RUNNER_MAX_HOLD_EXPIRED`, realized fraction 1.0 and remaining 0.0. Their immutable plan hash, TP hit history, and initial `invalid_below` stayed unchanged. Old `observed_at=2026-10-31T00:17:00Z`; close was deterministically recorded on the first unprocessed closed 1m bar at 00:18Z, not selected retrospectively by outcome. PAPER schema 4.1.0 reported lifecycle_error_count=0, execution_effect=PAPER_ONLY, live_order_change=false, be_mutation=false. M20 schema 2.1.0 and M21 schema 3.1.0 completed on the same release; natural RLCUSDT FAST became CANONICAL_READY using `FRESH_STRUCTURE_RATCHET_MAX_HOLD_V2`, 5m structure and 14400s max hold.

**Consumer boundary:** PR #1795 (`2beed174dc149486df33692f6d303b24a2201469`) adds the minimal Web projection for `runner_closed_at -> CLOSED_RUNNER` and passed 14/14 tests, but its production Web cutover was rolled back because Web acceptance remained unavailable during snapshot/cold-start verification. Current presentation remains `master-v3-p6-71aff916-20261030`; Telegram formatting enhancement is Session 2. Therefore Runner **core is production-verified**, while Web/Telegram distribution parity for new Runner-close fields remains OPEN and must not be reported complete.

---

# BOTTRADE-SPOT AI Agent Instructions


## CURRENT AGENT ARCHITECTURE PRECHECK — 31 OCTOBER 2026 05:33 WIB

**Latest factual override to dated 27 October example in section E below; do not delete owner rules.** GitHub source main at audit `d153a4a3748ea3452b628206cbb3e469a3afdc36`; immutable BS/PAPER deployed SHA `54085c49d215f78fc253cf1271556c59698bc2a3`; Web release `master-v3-p6-71aff916-20261030`. Verify again before any action, because source checkout, Git main and production releases are distinct. **Never act on an old snapshot as if current.**

- **SWING P1 canonical roles promoted in existing QIN/structure:** 1W bias/regime -> 1D closed confirmation -> 4H fresh trigger after confirmation. Existing 4H/1D invalidation, M19 risk veto and one 1W fetch/cycle remain. This **supersedes** the 27 October SWING 1W=OFF and entirely-observational statement in section E. Current weekly flag=1.
- **FAST P2:** 15m bias/5m confirm with conditional 1m OBS ONLY; failed evidence to promote 1m to canonical. No independent READY.
- **P3:** research-only pre-arbitration QIN native diagnostics for all matched lanes; global owner remains exactly one. Full independent multi-lane downstream qualifications NO-GO under freeze.
- **P4/P5:** current PAPER requires TP1 **NET>=1%** after BUY/SELL taker fee baseline 0.1%/0.1%; interim 4% gross/2R hard gates **superseded**. M20 picks first causal tick-normalized structural line meeting net floor; higher structural targets uncapped, no artificial lines. New M21/M22 plans use **TP1 60%, TP2 20%, runner 20%** of original filled quantity; runner closes only at structural invalidation; no auto BE/trailing/stop widening. Historical FULL_TP1 immutable.
- **P6:** Web projects `OPEN | PARTIAL_TP1_60 | RUNNER_ACTIVE_20` as capital-active, reads persisted PAPER `TP1_NET_OK`, no obsolete Web TP1 >=4%/2R recompute; natural SHELL exact parity with M21/PAPER/Telegram `BS#900001051`, same Telegram message 19762 SEND+EDIT. No Web decision authority.
- **Macro Web:** frozen pre-T0 event prediction direction vs previous, range accuracy independently evaluated only after verified M2 actual; W44 missing forecast remains BELUM_BISA_DINILAI, Macro overall PARTIAL.
- **Operator truth:** Web API `ui.status=UPDATING` during BS cycle, Primary4 4/4 no weak padding, BE disconnected; Capital Rotation source STALE. Current /home/bottrade-spot-sync HEAD `f3190eec...` detached with six doc modifications from an interrupted past sync — **do not claim synced or reset**, read GitHub main for source and effective immutable BS/PAPER/Web release for live truth.
- **Roadmap limit:** P1/P4/P5/P6 accepted, P2 promotion BLOCKED (insufficient evidence), P3 independent parallel READY NO-GO, and P7/S13 is now CLOSED by P7.6 after P7.5 `PASS_EXISTING_DEPLOY_VERIFIED`. A future NATURAL_PENDING event does not reopen a closed acceptance without new contradictory evidence; no natural-event fabrication, new shadow, or new service.

Read `docs/ARCHITECTURE.md`, `docs/operations/BOTTRADE_SPOT_MODULE_ACCESS_RUNBOOK_20261024.md`, latest P1–P6 receipts in `docs/operations/ENTRY_QUALITY_LANE_CONVERSION_V2_SESSION0_BASELINE_20261027.md`. Older 27 October AGENTS snapshot is archival, not current. **No new subsystem, service, scheduler, trading authority or direct Binance order access.**

---

## OWNER MACRO BTC SOP — FORECAST-FIRST + ARAH WAJIB (29 Oktober 2026)

**WAJIB untuk semua AI/Codex/operator yang mengerjakan M27 Weekly Macro BTC dan M9A–M9E, M1–M8 atau Web M37.** Baca Library `SOP-Weekly-Macro-BTC-v1.4.md` beserta **ADDENDUM WAJIB V1.4 — FORECAST-FIRST DAN PREDIKSI ARAH (29 OKTOBER 2026)**, dan dokumen arsitektur existing `docs/plans/SPOT_V4_WEEKLY_MACRO_CONTEXT_V1_20261003.md` sebelum mengubah modul Macro.

1. **Forecast dahulu, actual kemudian.** Sabtu/Minggu WIB: M9B source/historical/previous/consensus → M9C reasoning arah **NAIK/TURUN/STABIL** setiap indikator high-impact (atau blocker eksplisit), rentang numerik/unit, surprise vs consensus, confidence, dan BTC BASE/BULL/BEAR berarah → validasi dan freeze M1/M9D **sebelum rilis resmi**. Target publikasi existing Minggu 19.00–22.00 WIB, retry 23.30; Senin 05.30 adalah emergency/recovery **TERLAMBAT** dan tidak boleh dihitung memenuhi deadline Minggu.
2. **Rentang saja bukan forecast lengkap.** Arah indikator harus jelas basisnya terhadap `previous_original`/`previous_revised`; arah surprise terhadap consensus disimpan **terpisah**; arah BTC BASE/BULL/BEAR tidak boleh disimpulkan mekanis dari arah indikator. Cantumkan alasan historical/cluster, rates/DXY, technical/flow, trigger, invalidation, target % dari harga referensi.
3. **Tabel wajib** `Previous | Consensus referensi+source/as_of | Prediksi NAIK/TURUN/STABIL + rentang/unit/confidence | Official actual | Evaluasi arah + kisaran`. Jika previous/consensus/forecast tak terverifikasi, tampilkan UNAVAILABLE/WAIT_SOURCE/BELUM BISA DINILAI; jangan mengarang angka atau menganggap konsensus sebagai model forecast.
4. **Freeze/no hindsight:** actual M2 hanya sesudah source T0 dan bukti penerbit resmi; bandingkan arah terhadap previous **dan** nilai terhadap frozen range (dua evaluasi independen). Jika prediksi awal kosong, actual boleh verified tetapi **akurasi tidak bisa dinilai**. DILARANG backfill W41–W44 yang sudah dibekukan. Perubahan berikutnya hanya melalui revisi immutable M7 dengan timestamp baru dan bukan klaim pre-release forecast lama.
5. **Urutan sistem tetap:** M9A/M9B/M9C/M9D → M1 frozen forecast → M2 official actual → M3 BTC/DXY/yields/flow → M7 KEEP/MINOR_REVISE/REBASE/FAILED → M8 accuracy. **M9E actual PASS saja tidak membuat roadmap weekly COMPLETE**. Publikasi tanpa arah forecast + evidence wajib dinyatakan PARTIAL/FAIL_CLOSED, bukan prediksi selesai.
6. **Acceptance review:** cek jam WIB, cutoff/forecast-created-at vs T0, validated source and unit, direction + numeric range + BTC scenarios, immutable hash, status WEEKLY_AUTO/AUTO_PUBLISH, dan read-only Web. Tidak boleh menambah sumber/feeder/timer/pipeline atau memberikan READY/PAPER/BE/LIVE authority; owner hard-freeze 24 Oktober tetap tertinggi.

**Historical proof of gap, not an instruction to rewrite data:** W44 published 26 Oct 03.43 WIB, `forecast_actual_ranges=[]`, M9C reasoning W44 absent while event polling M2 worked. Restore original weekly forecast-first process **for the next eligible week**, never fabricate W44. This documentation is policy only; it does **not** assert weekly automation has been repaired.

---

## PRINSIP UTAMA OWNER — SATU PERBAIKAN TUNTAS DI PRODUKSI (24 Oktober 2026)

**WAJIB bagi Codex, semua AI/agen, operator, dan pengerjaan VPS; prioritas tertinggi bersama larangan absolut fitur/sistem baru.**

**SATU MASALAH, SATU PENYELESAIAN TUNTAS:** Audit → Repair → Test → Deploy → Verify. Selesaikan satu perbaikan hingga instalasi dan fungsi/safety terverifikasi di produksi sebelum pindah masalah; menunggu outcome pasar natural yang tidak menjadi mandatory safety gate tidak memblokir pekerjaan berikutnya. Aturan keras:
1. **AUDIT:** identifikasi satu gejala konkret dan akar masalah melalui API/UI/log/source/service existing; tentukan acceptance yang dapat diperiksa.
2. **REPAIR:** modifikasi minimal pada komponen existing. DILARANG menambah atau menawarkan fitur, sistem, modul, feeder, service, timer, pipeline atau jalur baru, bahkan dengan persetujuan jika keluar dari sistem yang ada. Tidak memperluas pekerjaan.
3. **TEST:** uji positif dan negatif/regresi minimal yang relevan dengan perbaikan tersebut. Jangan mengulang ratusan tes yang tidak terkait.
4. **DEPLOY:** segera deploy setelah acceptance perbaikan terpenuhi, lewat release/rollback existing. Jangan menunggu roadmap lain. PR merged dan test PASS bukan deploy.
5. **VERIFY:** verifikasi pemasangan exact reviewed SHA dan hasil fungsi/guard dengan data current, historical causal replay, API/service/ledger produksi yang tersedia; validasi safety dan rollback. Tidak memerlukan kejadian harga/entry natural baru untuk menyatakan implementasi PASS jika semua yang dapat diuji telah lulus. Bila event natural belum muncul, tandai NATURAL_PENDING untuk outcome tersebut, bukan otomatis BLOCKED. Jika fungsi saat ini gagal, perbaiki masalah sama atau rollback; staging/tes lokal saja tidak cukup.
6. **GIT DOCS:** setelah VPS VERIFY PASS, perbarui dokumentasi Git existing dengan akar masalah, patch, tes, versi/deploy, bukti verifikasi VPS dan rollback. Untuk perubahan policy/dokumentasi murni, deploy berarti perubahan sudah merged ke Git authoritative yang digunakan Codex/operator dan diverifikasi pada checkout nyata di VPS; tidak perlu restart service aplikasi.

**DEFINISI SELESAI TEKNIS (semuanya wajib):** REPAIR PASS → TEST CAUSAL/HISTORICAL/NEGATIVE PASS → EXACT-SHA PROD DEPLOY PASS → VPS INSTALL/FUNCTION/SAFETY VERIFY PASS → GIT DOCS UPDATED = **PASS_DEPLOY_VERIFIED**. Bila pasar belum menghasilkan event natural spesifik, catat **NATURAL_PENDING** secara terpisah: bukan otomatis BLOCKED dan tidak menghalangi lanjut issue lain. Jika deploy, fungsi yang dapat diuji, atau safety guard gagal, status **BLOCKED / BELUM SELESAI**. Jangan pernah menyatakan natural outcome atau profit PASS tanpa bukti real.

**BATAS SESI:** maksimal 20–30 menit per sesi. Bila belum selesai, laporkan akar blocker aktual, tahap terakhir yang lulus, dan status rollback/aman; jangan mengaku pekerjaan selesai atau menjanjikan proses latar belakang.

**TUJUAN TUNGGAL:** perbaiki data/info pasar dan scanner/strategi yang sudah ada sampai informasi fresh dan sinyal READY SIAP TRADE valid sesuai SOP/konfirmasi BTC–USDT.D/R:R/anti-chase/risk guard existing. Jangan memalsukan READY atau membuka LIVE tanpa gate yang berlaku.

**JANGAN MEMPERSULIT:** hindari rencana paralel, penambahan audit, persyaratan, approval baru, pekerjaan baru, sistem cadangan, atau pekerjaan di luar masalah yang sedang diperbaiki. Pilih solusi sederhana pada kode/konfigurasi existing.

---


## INSTRUKSI OWNER — HARD FREEZE, PERBAIKAN EXISTING SAJA (24 Oktober 2026)

**WAJIB / TIDAK ADA PENGECUALIAN BERDASARKAN PERSETUJUAN / BERLAKU UNTUK SEMUA AI, CODEX, AGEN, PR, DAN PEKERJAAN VPS.**

**DILARANG KERAS** membuat, menawarkan, merancang untuk implementasi, mengaktifkan, atau menyisipkan sistem baru, fitur baru, modul fungsional baru, service/systemd unit baru, scheduler/timer/cron baru, bot baru, feeder/collector baru, pipeline/jalur data baru atau paralel, gateway/proxy baru, database baru, dashboard/radar baru, strategi/signal engine baru, ataupun workaround berupa komponen tambahan. Larangan berlaku sekalipun dikemas sebagai "fix", "MVP", "cadangan", "observasi saja", "sementara", "lebih aman", "refactor", atau "integrasi".

**MESKI ADA PERSETUJUAN SEKALIPUN**, jika perubahan tersebut keluar dari **sistem dan modul yang SUDAH ADA saat perintah 24 Oktober 2026**, pekerjaan harus **DITOLAK / NO-GO**. Persetujuan, permintaan baru, atau proposal dari AI **tidak menjadi pengecualian**. Jangan menawarkan pilihan untuk membuat fitur baru. Jangan mengubah lingkup dengan mengganti nama komponen; bukti keberadaan aktual wajib didasarkan pada source dan runtime yang sudah ada, bukan mock/staging/rencana.

**SATU-SATUNYA FOKUS YANG DIPERBOLEHKAN:** memperbaiki bug, mengembalikan fungsi yang pernah berjalan, mengoptimalkan, memperbaiki kualitas data, menghubungkan kembali antarmuka yang **sudah ada**, menertibkan sumber otoritatif existing, menyederhanakan/mengonsolidasikan/menonaktifkan duplikasi yang terbukti, serta menguji dan memulihkan operasi modul yang sudah ada. Lakukan perubahan minimal **di tempat** (in-place) dengan sumber, owner, kode, service, penyimpanan dan jadwal yang sudah ada; jangan menambah lifecycle owner, command/service, atau ketergantungan baru. Dokumentasi dan tes pada file/struktur yang sudah ada diperbolehkan untuk menjaga aturan ini, bukan untuk menyelundupkan fitur.

**HASIL WAJIB DITUJU:** seluruh informasi pasar yang sudah menjadi fungsi sistem terbaca akurat, tersedia sesuai jadwal, bersumber jelas dan fresh; scanner/strategi/plan **yang sudah ada** menghasilkan kandidat dan sinyal **READY SIAP TRADE** *hanya jika* seluruh validasi serta pengaman entry, BTC/USDT.D, risk/reward dan anti-chase existing lulus. **DILARANG memalsukan READY**, melemahkan kontrol risiko, atau membuka LIVE/trade otomatis tanpa gate yang berlaku. Jika belum valid, tampilkan blocker aktual dan perbaiki komponen existing yang menyebabkan blocker.

**ALUR KERJA WAJIB:** (1) periksa gejala real dari UI/API/log/DB/timer existing; (2) temukan penyebab sampai ke akar; (3) pilih modifikasi paling kecil di komponen existing; (4) uji negatif dan regresi; (5) rilis dengan backup/rollback dan verifikasi hasil pada runtime sebenarnya; (6) laporkan apa yang sudah pulih, apa yang masih gagal, dan dampaknya pada READY. Jangan menumpuk rencana, audit, PR atau lapisan keamanan baru yang tidak menyelesaikan kegagalan aktual.

**AUTOMATIC NO-GO / TOLAK:** setiap perubahan yang menambah komponen/fungsi/jalur baru di luar inventory 24 Oktober 2026; setiap "perbaikan" yang menambah service, timer, feeder, gateway, framework, alur approval atau feature flag baru; setiap solusi yang meminta pembangunan subsistem pengganti alih-alih memperbaiki yang existing. Jika perbaikan murni pada komponen lama belum mungkin, jawab **BLOCKED: <akar masalah>**, nyatakan kebutuhan pada komponen lama, dan jangan membangun pengganti.

**PRESEDENSI:** Instruksi owner ini memperketat arsitektur freeze 2026-10-09 dan menggantikan klausul/perilaku terdahulu yang memperbolehkan fitur baru melalui izin operator atau penambahan internal module pada komponen existing. Approval/deployment gate keamanan yang sah tetap berlaku untuk *perbaikan existing*; approval bukan celah untuk memperluas produk.

---

### KLARIFIKASI OWNER 30 OKTOBER 2026 — PASS IMPLEMENTASI VS HASIL NATURAL

**Tujuan:** membuat pengerjaan cepat dan presisi, tanpa mengorbankan keselamatan. Jangan membiarkan ketiadaan event pasar natural menghalangi penutupan teknis perbaikan yang sudah lulus tes historis/point-in-time dan benar-benar terpasang serta diverifikasi di produksi. Jangan pernah mengarang hasil natural atau membuat shadow/service/timer/feeder/route baru untuk memaksakan penerimaan.

**DEFINISI SELESAI TEKNIS:** AUDIT akar masalah + REPAIR di owner existing + TEST relevan/causal/history/negative controls PASS + DEPLOY exact reviewed SHA ke runtime produksi PASS + VPS VERIFY instalasi/fungsi/safety PASS + GIT DOCS UPDATED = **PASS_DEPLOY_VERIFIED / DONE IMPLEMENTASI**.

**VPS VERIFY dua bagian terpisah:**
- **Wajib sekarang (menentukan PASS implementasi):** produksi memakai source/konfigurasi exact SHA yang diuji; hash/source parity dan service/timer sesuai; tidak ada startup/import/error yang relevan; gejala bisa direproduksi/diperiksa dengan input saat ini atau data historis/frozen replay; keluaran fungsi, negative/fail-closed guards, identitas/causal cutoff, izin, READY/PAPER/Telegram/BE/LIVE non-mutation, dan rollback semuanya valid. Gunakan API/ledger/siklus normal yang memang tersedia. Boleh controlled read-only replay/existing tests; tidak boleh melakukan synthetic live order/Telegram.
- **Bisa setelahnya (bukan otomatis blocker):** kondisi pasar spesifik belum muncul, mis. exact SWING candidate, TP, event breakout atau perubahan harga masa depan. Laporkan **NATURAL_PENDING** untuk hasil/outcome tersebut dan gunakan monitor/log/event existing; JANGAN klaim NATURAL_BEHAVIOR_PASS atau keberhasilan ekonomi sampai evidence nyata tersedia. Bukti natural lama yang sah dan masih exact-relevant tidak harus dipaksa terulang tiap rilis.

**Status yang wajib dibedakan:**
1. **PASS_DEPLOY_VERIFIED:** perbaikan telah diuji dan di-deploy/verified; natural outcome yang belum ada dilabel NATURAL_PENDING, **boleh tutup sesi dan lanjut masalah lain** tanpa audit ulang/release ulang hanya untuk menunggu.
2. **TEST_PASS_NOT_DEPLOYED / PARTIAL:** tes lulus tetapi belum terpasang/terbukti aktif di produksi; BUKAN PASS produksi.
3. **BLOCKED / FAIL / ROLLBACK:** exact SHA tidak cocok, patch tidak terpasang, tes relevan gagal, bug masih terjadi pada data yang tersedia, fungsi production gagal, atau mandatory safety/rollback/auth/R2-PAPER-BE guard gagal. **Tidak** boleh mengklaim PASS atau lanjut menutup issue sebagai selesai teknis.
4. **NO_CODE_CHANGE_VALIDATED:** audit/replay menemukan tidak ada defect pada owner yang sedang diuji, dengan bukti exact source dan negative controls; bukan klaim repair/deploy baru atau strategi sukses.

**Pengecualian keselamatan:** jika event natural adalah satu-satunya cara memverifikasi fungsi yang berdampak langsung pada uang/order/BE LIVE dan kontrol itu diwajibkan oleh kontrak release, approval/live cutover tetap BLOCKED hingga bukti pengaman yang dipersyaratkan tersedia. Jangan melonggarkan proteksi demi mempercepat label PASS. Untuk pemantauan research/dev atau kondisi pasar yang bukan syarat keselamatan, hasil natural bukan gate wajib untuk menutup patch.

**Alur efisien:** (1) satu root cause dan source owner; (2) freeze exact current+historical data relevan; (3) perbaiki fungsi/file existing minimal; (4) focused tests dan negative controls, tidak perlu ulang suite ratusan jika tidak relevan; (5) deploy one transaction dengan rollback; (6) verifikasi real code+unit+data/guard pada VPS; (7) dokumentasi Git; (8) catat natural outcome pending jika ada. STOP setelah satu perbaikan dan laporan ringkas. Maksimal 20–30 menit sesi. Dilarang membuat shadow baru untuk menyelesaikan acceptance, menggabungkan unrelated PR/audit atau menunggu kondisi pasar tanpa batas.

**Scope:** kebijakan ini memperjelas (bukan menghapus) kewajiban audit, test, deploy, verified prod, Git docs, 12-sector freeze, unique M21 READY, SOP v2.1/v2.2, risk controls, dan pemisahan BE/LIVE. Berlaku untuk Codex/AI/operator. Jika dokumen lama menyebut 'harus satu natural event per release', tafsirkan sebagai target observasi **kecuali** dinyatakan eksplisit mandatory safety gate untuk cutover yang terkait.

## START HERE — BOOTSTRAP WAJIB AI AGENT, CURRENT ARCHITECTURE & TOOL/ACCESS POLICY (27 Oktober 2026)

**Berlaku sebelum setiap AUDIT, REPAIR, TEST, DEPLOY, atau dokumentasi Git.** Bagian ini menerjemahkan owner hard freeze di atas ke prosedur teknis. **Tidak mengganti, melemahkan, atau memberi pengecualian** terhadap aturan 24 Oktober, sector authority, atau safety gate. Snapshot bertanggal adalah petunjuk audit, **bukan jaminan status real-time**. Baca dokumen normatif untuk aturan; baca exact Git dan VPS untuk fakta yang berjalan.

### A. Mandatory first-read / source-of-truth precedence

Lakukan pemeriksaan terarah berikut **sebelum membuat proposal patch atau menyentuh VPS**. Jika dokumentasi historis berbeda dengan current source/runtime, jangan diam-diam menyatukannya; catat perbedaannya dan gunakan pemilik kanonis yang tepat.

1. **Repository / owner rules:** baca `AGENTS.md` ini, `README.md` (Goal Lock, zero-paid CI, exact SHA dan deployment) serta `docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md` (12 frozen logical groups; larangan penambahan).
2. **Canonical authority:** baca `docs/canonical/SYSTEM_CONTRACT.md`, `docs/canonical/SECTOR_REGISTRY.md`, `docs/canonical/CHANGE_CONTROL.md` dan `docs/canonical/EVIDENCE_DEPTH_AND_CAUSAL_REPLAY_RULES_V1_20261011.md`. Periksa per-sector owner dan status promoted/unpromoted **sebelum** mengusulkan perubahan.
3. **Current system topology:** baca `docs/ARCHITECTURE.md`, `docs/operations/BOTTRADE_SPOT_MODULE_ACCESS_RUNBOOK_20261024.md`, `docs/canonical/RUNTIME_COMPONENT_INVENTORY_V1.md`, serta `docs/operations/BOTTRADE_SPOT_ARCHITECTURE_RUNTIME_VERIFY_20261026.md`. Baca dossier khusus modul yang bermasalah dan commit/PR/receipt terbaru. Banyak bagian CURRENT lama adalah snapshot historis: **yang bertanggal paling baru dan yang sesuai deployed SHA** harus dibedakan.
4. **Trading SOP:** baca user Library `SOP-ANALISIS-CRYPTO-v2.1.md` sebagai SOP analisis utama dan addendum **v2.2 khusus entry timing**. Jika file belum dapat diakses, laporkan `SOP_SOURCE_UNAVAILABLE`; jangan mengarang isinya atau menggantinya dengan asumsi generik.
5. **Runtime truth:** gunakan GitHub Connector untuk `main` HEAD, file/diff dan merged PR; **SentinelX** untuk service, release symlink, timer, timestamp source, API lokal, owner/ACL metadata dan receipt tersanitasi. Bandingkan **Git HEAD vs checkout VPS vs effective immutable BS/PAPER/Web releases** — empat hal itu bisa berbeda.
6. **External dependency docs ketika relevan:** verifikasi dokumentasi resmi [Binance Spot REST](https://developers.binance.com/en/docs/products/spot/rest-api), [Market Data](https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market) dan [WebSocket Streams](https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/ws-streams/~) sebelum memperbaiki OHLCV, interval/closed bar, rate/weight, 429/418/Retry-After, precision atau broker. Dokumen resmi **tidak mengizinkan** penambahan client, endpoint, koneksi order atau akses jaringan baru. Untuk Macro, cek jadwal/data official publisher per sumber dan as-of, bukan sekadar tanggal file/cache.
7. **Gate pra-kerja:** tulis satu gejala terukur; modul OWNER; input→writer→consumer; identity dan closed-bar cutoff; source/data freshness; **exact deployed SHA**; ruang lingkup file/transitive dependencies; class R0/R1/R2; tes sukses dan negatif; dampak PAPER/Telegram/BE/LIVE; rollback. Jika belum cukup bukti, lanjutkan pembacaan *read-only* yang relevan saja, bukan membuat subsistem/audit paralel.

**Hierarki kebenaran:** instruksi owner hard-freeze/keamanan → canonical contract & sector registry → reviewed implementation/exact production release dan current signed receipts → API/observed source freshness → docs terbaru → archived snapshot/research. **Git merge ≠ deployed, HTTP200 ≠ FRESH, service active ≠ successful complete cycle, historical READY ≠ current READY, research QUALIFIED ≠ canonical READY.** Bila ada konflik nyata antara dokumen canonical dan runtime, fail-closed dan eskalasi satu masalah tersebut; jangan memilih status yang mempermudah sinyal.

### B. Current global topology and ownership — existing-only, one BS

~~~text
Existing Binance public Spot data / closed OHLCV / BTC / macro / USDT.D
  -> M03 existing governed Spot market-only UDS broker and closed-bar cache
  -> M04 Pure Discovery + M05 Fresh Rotation Top-10 + M07 FAST Strength sensors
  -> M08 one Unified Opportunity (exact opportunity_id, episode, first_seen)
  -> M09 Market Context (BTC + coin + RS required; macro optional/freshness-gated)
  -> M10 causal S/R + closed-bar structure; M11 signed current Stage
  -> M12 canonical Lane FAST|MEDIUM|SWING; Strategy/Profile UNPROMOTED
  -> M14 exact Generation owner + parent thesis/invalidation provenance
  -> M18 Entry Policy -> M19 Qualification/Risk (exact ID and causal cutoff)
       -> opt-in post-M19 closed-1m FAST / closed-1W SWING OBS ONLY
  -> M20 Target/Exit -> M21 sole immutable canonical READY plan authority
      -> M22 Signal Dev PAPER -> M23 Telegram notifier + M37 Web (read models)
      -> M24 separate BS->BE handoff ONLY after authorized cutover (disconnected)
Research/Sonar/Micro/Macro/Capital Rotation/Web evidence cannot mint READY.
~~~

`M01–M40` are **operational labels for existing responsibilities**, not permission to run 40 independent services. No new lane, 13th component, new strategy cell, separate decision engine, pipeline, observer daemon, HTTP feeder, scheduler or gateway.

| Existing IDs | Owner and responsibility | May / must NOT do |
|---|---|---|
| M01–M03 | Governance, Universe, authorized public Spot broker | source membership, market data, network quotas; NOT orders/new egress |
| M04–M07 | Pure, Fresh, Mover and FAST Strength ingress | find/dedup evidence, no READY from ranking |
| M08–M11 | Opportunity, Market Context, native Structure, signed Movement Stage | exact current episode/market context; Stage receipt age/birth guard; no retroactive Stage |
| M12–M18 | Lane, unpromoted Strategy/Profile, Generation, Thesis, Expected Move, Entry | exact owner + causal cutoff; no symbol-only join, future data or v2.2 shadow auto-promotion |
| M19–M21 | Final Qualification/Risk, Target/Exit, **sole canonical READY** | only current qualified generation can become immutable READY; observation cannot override it |
| M22–M24 | PAPER lifecycle, Telegram presentation, separate BE handoff | PAPER != LIVE/realized PnL; Telegram cannot qualify; BE executes only approved immutable plan |
| M25–M27 | Sonar/Micro, Capital Rotation, Macro/ETF/Wall Street | source-specific freshness; no synthesized BUY or stale-data promotion |
| M28–M35 | Research, account read, external/social, SOP, manual Custom/Focused, Native WATCH, market egress | evidence, scoped operator actions and research only; no new authority |
| M36–M40 | Existing scheduler/release, Web/read-model, privacy/access, QA/rollback | Web is presentation; no direct writer to protected canonical ledgers |

**Causal keys:** Opportunity/Episode, Market Context ID, Generation ID and sequence, original source cutoff, M18 Entry ID, M19 qualification identity, immutable plan hash, PAPER signal ID, and public Telegram `BS#...` are **different identities**. A current symbol cannot inherit past same-symbol READY/Stage/Generation. No tentative observation, historical outcome, unverified RSI/RS, or future forming candle may fill a missing qualified field.

**User's trading analysis TF reference (not a silent change to canonical Lane):**

| Trading style | Analisa/bias | Konfirmasi | Entry/trigger |
|---|---|---|---|
| Scalping | 15m | 5m | 1m |
| Day Trading | 4H | 1H | 15m |
| Swing Trading | 1W | 1D | 4H |

Do **not** infer Scalping/Day/Swing is a 1:1 automatic mapping of canonical FAST/MEDIUM/SWING, or turn a reference TF into an already-promoted producer. Verify exact currently deployed owner fields and SOP. Current M10 production structure does not globally provide trade-authoritative 1m/1W; conditional M19/M37 observation is distinct.

### C. Approved tools — responsibility and least privilege

**Use the tools that are actually connected/available to the executing agent.** Tool availability and ability to READ do **not** confer WRITE, sudo, deployment or trading authorization.

| Tool / interface | Approved use | Strict boundary |
|---|---|---|
| **GitHub Connector** | inspect repository, `main` SHA, source history, PR, diff, issues, docs; scoped branch/PR/merge when task explicitly authorizes writing | no direct force push/main bypass; no merge via alternate identity after explicit tool/platform safety denial; merge is NOT deploy |
| **SentinelX** (VPS `control-plane` / `vmi3305168`) | non-secret read-only service/timer/systemd status, exact release, worktree SHA, API health, source age, curated logs, ACL/mode and sanitized receipts; targeted approved tests/maintenance only if capability + scope allow | no blanket root privilege, protected state edits, `.env`/token reads or arbitrary system changes; use safe `sudo` operator handoff if necessary |
| **Git CLI / `gh` / Git SSH** | existing authenticated VPS worktree: `git status`, `rev-parse`, `log`, `diff --check`, `fetch`, authorized PR/Git sync | verify clean worktree/branch and expected SHA; do NOT silently change detached production checkout, force push, or bypass safety denial |
| **Files / Library** | owner SOP v2.1, v2.2, prior 6-part architecture, evidence and source docs | Library narrative supplements but never overrides exact runtime / canonical authority |
| **Existing VPS local QA** | focused `pytest`, compile, syntax, negative/causal/exact-ID fixtures, repo governance + docs-sync scripts, checked receipts | no paid hosted GitHub Actions/runner, no unrestricted full-suite ritual or new CI service; distinguish known baseline failures |
| **Official docs + vetted public read-only sources** | Binance current REST/WS weights, symbols/filter/precision, macro original calendars, dates/consensus provenance | public-read only, no API keys, no trading orders; connected Binance market-data tool if available is public/read-only, not authority to alter broker |
| **Other existing operator tools, e.g. Frix Ops if connected** | same already-approved read-only/least-privilege operator workflow when available | do not assume installed; no new agent/service/plugin required to complete a narrow fix |

**Never read or output secrets:** `.env`, `EnvironmentFile` values, API keys/secrets, Telegram token/chat routing, auth cookie/passwords, SSH private key, protected private Telegram/PAPER data, `/proc/*/environ`. Inspect only specific non-secret metadata/filtered fields; do not dump whole `systemctl show -p Environment`, `systemctl cat`, full command line, or broad journal if they may contain credentials. Root must be task-bound and operator-authorized; if the agent lacks root, supply a narrow reviewed **operator-executed** command with expected result, guard and rollback. Never `chmod 777` or relax existing secret ACL for convenience.

**Safe investigation examples** (read-only; check output does not contain secrets before sharing):

~~~bash
git -C /home/bottrade-spot-sync status --short
git -C /home/bottrade-spot-sync rev-parse HEAD
git -C /home/bottrade-spot-sync remote
systemctl show spot-v4-unified-bs-v1.timer -p ActiveState -p SubState -p Result
systemctl show spot-v4-unified-bs-v1.service -p ActiveState -p SubState -p Result -p ExecMainStatus
readlink -f /home/coin_screener_v4_0_0_rc1_1/presentation/current
curl --fail --max-time 5 -sS http://127.0.0.1:8877/health
~~~

`systemctl show` metadata, process ownership and file modes are observations, not general approval to change a unit. Verify actual **GitHub remote SHA** separately; an outdated `/home/bottrade-spot-sync` checkout or legacy RC1.1 `SOURCE_GIT_SHA` is not the currently deployed S8 executable hash.

### D. Existing VPS units, owners and allowed scope

**Authoritative inventory:** `docs/operations/BOTTRADE_SPOT_MODULE_ACCESS_RUNBOOK_20261024.md` (access profiles GOV/S8/PAPER/BE/SONAR/ROT/MACRO/RESEARCH/ACCOUNT/EXT/SOP/MANUAL/WATCH/EGRESS/SYSTEMD/WEB/AUTH/WEBDEP/OPS) plus exact `docs/canonical/RUNTIME_COMPONENT_INVENTORY_V1.md`. Verify these names **in VPS before actions**, never auto-start/enable everything listed.

| Existing unit/scope | Owner/path or role | Default permitted agent operation | Mutating gate |
|---|---|---|---|
| `spot-v4-unified-bs-v1.service/.timer` | `spotv4bs` UID979, immutable `/opt/bottrade-spot/releases/<sha>`, state `/var/lib/bottrade-spot-s8/bs` | read status, exact process/release SHA, source/freshness and sanitized receipt | R2 source/writer impact review, protected backup, root-operated exact SHA cutover and natural cycle verification |
| `spot-v4-canonical-signal-dev-paper-v1.service/.timer` | `spotv4paper` UID978, PAPER protected `/var/lib/bottrade-spot-s8/paper` | read sanitized ledger counts, continuity, timer/success | PAPER_CONTINUOUS vs PAPER_NEW_EPOCH policy, root-owned backup and zero-active check before any epoch reset |
| `spot-s8-telegram-notifier.service` | existing notifier UID976 and Unix broker, sole Telegram HTTPS egress | service/queue/receipt only | never extract token, mass backfill or send synthetic public message; require post-cutover canonical READY + PAPER timestamps |
| `fresh-rotation-web.service/.socket` | existing Web FastAPI, root-owned `/home/coin_screener_v4_0_0_rc1_1/presentation/current` | read GET, /health, exact release/asset hashes; private mutation auth negative tests | R1 only if dependency isolation proven; root for symlink/restart, **do not restart BS/PAPER for Web-only patch** |
| `spot-v4-dev-sonar-fresh.service`, `spot-v4-dev-micro-uid980.service/.timer` | Sonar sensor / Micro UID980 | source-asof/health/timer metadata and causal observational output | relevant existing owner only, no independent READY or extra sensor |
| `spot-v4-capital-rotation-rolling-health-v1.timer` | existing Capital Rotation | per-source `ui.status` and 7D/1H/D1 source freshness | repair existing reader/source only, no source timestamp fabrication |
| Existing FRED/Macro Daily/Weekly/ETF Reaction/Institutional Flow/Wall Street units | separate original-source publishers, protected research roots | verify individual source dates, missingness, FAILED/PARTIAL, timers | existing respective owner, source truth, scope-limited root actions only; do not mark whole Macro healthy on one unit PASS |
| Existing External/Social Intelligence under S8 | original S8 sidecar, narrowly approved DNS/t.me exception | read per-source error/freshness | no generic Internet allowance; `IPAddressDeny=any` policy and documented exception remain mandatory |
| Existing BE/execution integration | **separate** `Shingiwoo/Bottrade-execute` project and authorized boundary | read immutable contract only | no BE/LIVE order, OMS, fund or exchange mutation without a separately explicit BE/LIVE request and protections |
| Existing manual Web Custom Signal / Focused Position | authorized private Web mutation namespaces | read GET or authenticated functional regression only | existing private login/authorization; manual alerts never become canonical READY |

**Network reality:** S8 typically uses governed market-only UDS broker, **but** the approved narrow External Intel `t.me`/local DNS exception documented in `CHANGE_CONTROL.md` means agents must not claim every S8 process is literally AF_UNIX-only. Signal Dev PAPER itself stays private-network/tokenless; notifier alone handles Telegram HTTPS. Retired/inactive optional G1B global-HOLD governor blueprints must not be promoted as production dependencies or used to demand new services.

### E. Current implementation deltas (verify again, never copy as timeless runtime truth)

**Observed 27 Oct 2026**, Git baseline `93236c38bd925bd578047185b3c64a86f0bb7f9b` and VPS `vmi3305168`. These snapshots can be superseded by the next release.

- **Unified BS release:** `8e5ad3e782005fdac351fb6912be377aabf8eb12`, BS timer active. **PAPER release:** `7b4630fb10839b8288270e72a276db5aa777138b`, timer active. **Web release:** `web-private-auth-ui-c2081e44-20261027`; active Web private-auth fix PR #1714/#1715 uses existing `/private/login` UI prompt for authorized non-GET manual actions, retains HTTP401 unauthenticated; does not weaken auth or create order authority.
- **M08/M10/M11/M14:** exact current Episode/current-vs-history Stage, 1D/4H/1H and 15m/5m causal structure, adaptive M11 Native WATCH 5–8/current opportunity batch with 12-cycle coverage, M14 Generation exact owner/end-of-ownership history; **none** authorizes future/historical READY promotion.
- **M36:** Pure12/Fresh14 workers, accepted existing-parent **Fresh pre-heavy stagger V2** (Pure trigger 5.5m; proactive Fresh max age 3m; normal age12m). One heavy source run 284.238s, later FAST-enabled heavy 321.632s: do **not** claim all end-to-end cycles <300s. No reintroducing failed Pure14 optimization.
- **M19/M37 1m/1W:** Existing M19 child and M37 read model contain optional closed-candle evidence only. Directly observed effective flags `SPOT_V4_FAST_1M_SHADOW_ENABLED=1` (FAST 1m accepted **OBS ONLY**), `SPOT_V4_SWING_1W_SHADOW_ENABLED=0` (wait natural exact SWING); total <=3 optional UDS kline fetches per cycle (FAST<=2, SWING<=1). HTTP429/418 fail closed. PR #1703 standalone new modules **reverted**; PR #1705 in-place existing owners accepted. This is NOT an entry/READY rule.
- **M22/M23:** existing Canonical Signal Dev PAPER and Telegram notifier active, cutover watermark blocks historical delivery/backfill. Legacy mappings/past public IDs preserved. Sending a test Telegram message to real users is not an acceptance shortcut.
- **M27 Macro:** Web current **`MW-2026-W44-OPERATOR-PARTIAL-v1`** available but `source_complete=false`. Earlier M9B full-source `WAIT_SOURCE` is historic full-packet gate and does not invalidate the separate *operator partial* baseline; never turn partial events/consensus into verified actuals.
- **M37 Web:** `/api/v3/live-root` HTTP200 and `ui.status=UPDATING` during natural writer overlap, canonical last-completed bounded grace <=600s; Primary-4 `0/4` is legitimate when no exact current READY/NEAR_ENTRY/reclaim REENTRY candidate. Observed `be_connected=false`, `decision_authority=NONE`, `execution_effect=NONE`. Count of historic/cumulative canonical READY rows is NOT count of current buy orders.
- **Known observations:** Sonar sampled FRESH; Capital Rotation `ui.status=STALE` despite HTTP200/top-level legacy FRESH; Macro roadmap PARTIAL. Institutional ETF Flow latest service result success observed in later audit; **do not** infer source completeness or retain an older FAILED label without rechecking its writer, dataset and timestamp.

### F. Single-issue audit → repair → test → deploy → verify → Git docs

**Mandatory issue receipt** (one task, no new module):

1. **AUDIT:** exact symptom/reproducer, request/route, failing source, current versus historical identities, owner Mxx, snapshot time, repo HEAD, deployed BS/Web/PAPER SHA, source age, tests/gates. Source of truth must include actual runtime; no "unit active" => "data fine".
2. **REPAIR:** smallest edit **inside existing module/file/service**; no additive feature/system/service/timer/gateway/flow. Guard against policy mutation (no READY threshold lowering to increase signal count). For unrepairable source/provider absence, return `BLOCKED: <specific root cause>` with fail-closed state.
3. **TEST:** isolate exact-SHA VPS/source, targeted positive and negative/causal ID/freshness/error gates, static compile/JS syntax, required governance + documentation-sync checks. Classify pre-existing unrelated failures separately using known baseline; no paid GitHub Actions.
4. **DEPLOY:** classify **R0 offline**, **R1 truly isolated Web/read-only**, **R2 shared BS/PAPER/root writer** per `docs/operations/SPOT_V4_FAST_DEPLOYMENT_PATH_RUNBOOK_20261012.md` and `docs/canonical/DEPLOYMENT_POLICY_PAPER_EPOCH_AND_LIVE_V1_20261012.md`. Exact reviewed SHA, scoped backups, owner/permissions, unaffected writer safety, rollback and operator gates. No LIVE deployment under ordinary BS approval.
5. **VERIFY:** verify exact reviewed SHA installed in production, scoped service/config/source parity, present/historical causal behavior and negative safety guards, API/ledger receipt and rollback. A specific future market event is **NATURAL_PENDING** and may be observed later on the existing timer; do not demand that event every release. **Merged/test PASS alone is not deployed PASS.** If current verification or mandatory safety fails, BLOCKED/rollback; no new project.
6. **GIT DOCS:** after successful production install/function/safety verification (not gated on unrelated future market event), update **existing** `docs/ARCHITECTURE.md` and/or affected owner runbook/runtime inventory + `CHANGELOG.md` as appropriate; record root cause, tested exact SHA, production release, receipts, remaining blocker and rollback. For **docs-only** tasks, merge to Git authoritative, verify GitHub HEAD and remote **and** whether actual operating checkout is synced; do not label a stale detached checkout up-to-date. No application restart for docs-only work.

**Bounded time:** target <=20 minutes per implementation session, absolute owner cap 20–30 minutes; stop, report exact stage and rollback status when budget reached. Do not silently continue in background. An R1/isolated author-approved release does not require a Chat A/B/C mutual signoff; **merge access and root/BE/LIVE authorizations** remain independent. A GitHub connector/platform *safety denial* cannot be evaded by local `gh`, SSH or another account; hand off for human PR review.

**Required final human-facing summary:** `ISSUE / OWNER / EXACT BASE SHA / RUNTIME SHA / AUDIT ROOT CAUSE / PATCH FILES / TEST PASS-FAIL / DEPLOY AND VPS VERIFY / GIT PR-SHA / BLOCKERS / ROLLBACK`. Distinguish **DONE**, **PARTIAL**, and **BLOCKED**, rather than treating a plan, review, green suite or docs alone as production repair completion.

---

Read README.md, docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md, docs/canonical/SECTOR_REGISTRY.md, docs/canonical/CHANGE_CONTROL.md, and docs/canonical/EVIDENCE_DEPTH_AND_CAUSAL_REPLAY_RULES_V1_20261011.md.

Inside the already approved project goal, proactively seek deeper relevant NON-SECRET read-only Git, VPS, source history, public market data and existing causal replay. Do not stop at a shallow audit or LUMIA-only generalization when multi-coin proof is needed. Distinguish T0-known evidence, later outcomes and synthetic fixtures.

NEVER read API keys, .env/EnvironmentFile contents, private keys, passwords, auth tokens or sensitive Telegram routing and process environment values. For necessary sudo/root non-secret checks, provide an exact safe operator command. Do not run root on untrusted mutable files. Production changes require existing specific approval and real rollback gates.

No unrelated audit paralysis, new service/scheduler/strategy/decision owner, paid CI, unapproved stage carryover or READY/PAPER/BE/LIVE mutation. Implementation sessions max 20 minutes. Update Git docs for changes.

## Chat-independent technical execution

`SELF_SERVICE_RELEASE_OWNER_CHAT_INDEPENDENCE_20261011`: Chat A/B/C are organizational labels, **not mutual approval gates**. A task-owning agent may check non-secret Git/VPS/history, run appropriate isolated tests and prepare/execute the smallest *explicitly operator-authorized* deployment once existing real release gates PASS. Do not require a signoff from another chat merely by name. Genuine S7/S8 source-integrity, affected-writer backup/restore, rollback and PAPER/LIVE safety gates still apply. Root required? Give the user exact safe operator command, no secret reads. Avoid repeated audits and unrelated services.

## Fast deployment path R0/R1/R2 — required

[Fast Deployment Runbook](docs/operations/SPOT_V4_FAST_DEPLOYMENT_PATH_RUNBOOK_20261012.md) (`SPOT_V4_FAST_DEPLOYMENT_PATH_RUNBOOK_V1_20261012`): classify real changed files plus transitive writers; R0 isolated (not deployed), R1 independent read-only observation, R2 shared root BS/Stage/PAPER. Reuse exact-SHA evidence and one 20-minute release transaction, not repetitive scans/PRs. No Chat B/C mutual signoff; actual source/rollback/S7/S8/PAPER/LIVE/operator gates remain. No secret access or paid Actions.


## Mandatory deployment policy — PAPER vs PROD LIVE

[Permanent Deployment Policy](docs/canonical/DEPLOYMENT_POLICY_PAPER_EPOCH_AND_LIVE_V1_20261012.md) (`SPOT_V4_PAPER_EPOCH_LIVE_DEPLOY_POLICY_V1_20261012`). Use PAPER_NEW_EPOCH only after current active PAPER positions=0 and signals=0, preserving immutable legacy archives and Telegram dedup/public IDs, with no old signal replay. LIVE must preserve exchange positions/orders and reconciled OMS/BE state, exact reviewed SHA/tag and rollback; no reset. Classify actual shared root imports before cutover; no unrelated audit chain. Root command goes to operator; never access secrets.

