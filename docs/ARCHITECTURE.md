> Fast AI-oriented map: [`../ARCHITECTURE.md`](../ARCHITECTURE.md). This file is the append-only operational log; read only its newest 1–3 sections.

## 8 NOV 2026 19:44 WIB — GLOBAL BS ARCHITECTURE / REAL WEEKLY RUN RECONCILIATION

**Latest evidence:** `docs/operations/BS_GLOBAL_ARCHITECTURE_AUDIT_20261108_1944.md`. At read-only audit GitHub main and VPS detached source HEAD were `0aa1fce90540f28bf0f646bf0a8011a25d8052a0` (post-PR #1915), distinct from effective immutable BS `ea9bc7cc`, PAPER `e82dba91` and Web `web-s3-ui-recovery-a8af9d16-20261101`. This is **documentation only**; no VPS source checkout sync, runtime change, restart, code patch, new timer/owner, BE/LIVE or Web UI edit.

**Critical status update:** scheduled ChatGPT Sunday Macro W46 task **actually ran 8 Nov 19:20–19:24 WIB**; its artifact and receipt SHA256 were verified on VPS. It produced `OPERATOR PARTIAL` / `NOT_CANONICAL_M1`, 14 raw provider records, `m9b_gate=WAIT_SOURCE`, `m9c=BLOCKED_NO_VALID_M9B`, `m9d=BLOCKED_NO_VALID_M9C`, `m1=NOT_PUBLISHED`. This supersedes the 17:40 note *automation not yet run*, but **does not complete** weekly auto-publish. Required Bloomberg original-survey PIT, verified US/global/weekend event inventory, cross-market and macro cluster inputs remain missing; CPI proxy 0.3% vs 0.5% conflict remains unresolved. Frozen W45 `source_complete=false` remains unchanged.

**New source-only M9B:** Census2 + NYFed3 expanded original-publisher W46 preview to **10 PARTIAL source-only calendar rows** (BLS3/DoL1/ADP1/Census2/NYFed3), tests 66/66 and 70/70 per existing owner receipts. Sunday operator capture happened **before** NYFed checkout sync; do not mix their immutable cutoffs. Protected Macro runtime executable was not replaced by the source-checkout updates, and M9C→M9D→M1 still OPEN.

**Other unchanged owner facts:** FRED M27 8 Nov natural run and validated four-series cache SHA PASS; BS/PAPER timers active, zero systemd failed units, disk 183G used/205G available; Web live-root at 19:43 `UPDATING`, cumulative READY525, PAPER economic open2, pending0, BE false. Capital Rotation outer FRESH but nested UI STALE since 21 Oct. M21 only canonical READY owner, M22 PAPER-only 60/20/Runner20 V2, M24 BE disconnected, LIVE OFF.

---
## 8 NOV 2026 19:31 WIB — PR1914 NYFED SOURCE-SYNC / NATURAL W46 OPERATOR PARTIAL

PR #1914 NYFed-owned release source-preview is now merged and synchronized to VPS **source checkout** at `ed114dd74327721908feb291c998b59f02939055` (clean, exact reviewed M9B source SHA; 70/70 focused tests). Post-switch official source preview yields 10 calendar subset rows (BLS3/DoL1/ADP1/Census2/NYFed3), including NYFed Nowcast Sat14Nov00:45 WIB, but **M9B calendar and consensus remain PARTIAL/WAIT_SOURCE**, never `source_complete=true`. The protected Macro application executable and M1 frozen W45 files are byte-unchanged. The source-checkout rollback point is `a369ca2368be002473666246fa9974e54b54c9b8`; see M9B handoff for hashes and audited scopes.

Separately, the existing Sunday GPT W46 automation naturally executed 8 Nov **19:20–19:24 WIB**, completed an **OPERATOR PARTIAL / NOT_CANONICAL_M1** audit. Its prior-source-run 14-item archived source evidence was verified on VPS at original-byte SHA `dd5b243479a2be35dd4bb7c459a45594b85564911b9d3f92261a83c6a616266a`; original Bloomberg survey PIT, cross-market macro cluster and weekend coverage remain missing. It did NOT publish M9C/M9D/M1 and ran **before** the NYFed code source-sync. Native weekly-auto and auto-publish flags remain false; do not conflate GPT task execution with successful M1 publish. No new services, orders or READY/PAPER/BE/LIVE authority.

---

## 8 NOV 2026 ~19:26 WIB — P0 W46 NY FED ORIGINAL SOURCE-ONLY COVERAGE

The existing M9B preview was missing first-party New York Fed own release dates. Existing M9B CLI now reads the original NY Fed `i-nov26.html` economic calendar **only in source-only opt-in preview**, extracting the three NYFed-owned releases for W46 (SCE Nov9, Consumer Credit Panel Nov10 and Staff Nowcast Nov13 ET→Nov14 00:45 WIB). The official calendar also links to many non-NYFed publishers, which remain non-primary and are not duplicated. BLS3/DoL1/ADP1/Census2+NYFed3 = **10 projected source-only calendar rows** in isolated candidate preview; `WEEKEND_WIB` on NYFed Staff Nowcast is evidence of timezone coverage, not of global weekend completeness.

Existing M9B immutable raw-evidence archive is reused with exact original HTML/URL/SHA/reparse/cutoff, no new subsystem; dedicated positive+negative 70/70 PASS and live temporary real-source canary PASS on reviewed candidate SHA `336bf985418c5bb9a4f7a6d4dfbf02e382c7454e`. **M9B remains PARTIAL/WAIT_SOURCE** due to missing total seven-day US/global/weekend and original survey PIT. M9C→M9D→M1 W46 auto-publication not proven, W45 immutable, no M21/READY/PAPER/Telegram/BE/LIVE authority. See `docs/SPOT_V4_WEEKLY_MACRO_M9B_CURRENT_HANDOFF_20261008.md` for producer receipts and protected application release boundary.

---

## 8 NOV 2026 ~19:10 WIB — W46 CENSUS M9B SOURCE SYNC VERIFIED (NOT AUTO-PUBLISH)

PR #1912 code for the existing M9B Census original-publisher calendar source-only subset is now **merged and synchronized to the VPS detached Git source checkout** at `0deb810172cc68a5f7b88ff7fb243ff8511796cc`, clean. Exact 66/66 focused tests pass; post-switch live W46 source-preview finds Census2 and BLS3/DoL1/ADP1 = 7 projected M9B calendar rows. The protected historical Macro application CLI was **not** overwritten; existing M1 baseline and summary hashes did not change. The last active baseline is W45, while W46 M9B still `PARTIAL/WAIT_SOURCE`, forecast-survey PIT and global/weekend inventory unverified, and M9C/M9D/M1 production auto-publication unproven. No weekly-auto flag, READY/PAPER/BE/LIVE change. Rollback point for source checkout only is `d4ed590eabe3bcde6d687f45ee9802e5e12701fb`. Exact receipt is recorded in `docs/SPOT_V4_WEEKLY_MACRO_M9B_CURRENT_HANDOFF_20261008.md`.

---

## 8 NOV 2026 18:45 WIB — M9B W46 ORIGINAL CENSUS COVERAGE (SOURCE-ONLY; NOT FULL MACRO PUBLISH)

P0 W46 source-preview repaired within the **existing M9B CLI**, reusing the existing original Census economic indicator annual schedule parser. The 2026-11-09 to 2026-11-15 preview now includes two previously omitted Census events (9 Nov Monthly Wholesale Trade, 12 Nov Business Formation Statistics), exact US/Eastern→UTC/WIB, source SHA and optional byte-exact private research archive with negative verification. Targeted VPS tests 66/66 PASS; real isolated W46 candidate archive SHA/event parity PASS. Across projected BLS/DoL/ADP/Census source-only calendar rows the count is 7. Other Fed/Treasury/China source receipts remain distinct and are not proof of a complete global inventory.

**Owner gates unchanged:** M9B calendar/consensus PARTIAL, `WAIT_SOURCE`, M9C/M9D/M1 W46 auto publication unverified, W45 frozen immutable. Production protected Macro script / native weekly-auto flags unchanged by this source-only patch; no READY/PAPER/BE/LIVE changes. Evidence, exact prior source checkout rollback and full scope are in `docs/SPOT_V4_WEEKLY_MACRO_M9B_CURRENT_HANDOFF_20261008.md`. Git code merge is not production Macro import/deploy.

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

> **8 NOV 2026 ~00:18 WIB — W46 DoL+ADP source-only pre-baseline M9B admission extends BLS (5 official source-subset events).** Reuses original first-party DoL weekly recurring rule parser (Claims 12 Nov 20:30 WIB) and optionally explicitly supplied, first-party ADP dated prior-press URL attesting weekly NER Pulse (10 Nov 20:15 WIB), not monthly NER. Strict URL/press date/timing, bytes SHA/cutoff, and `PARTIAL` source-class. Existing research archive optionally retains 5 raw public sources; 39/39 targeted tests and five-source temp archival hash parity PASS. November 2026 ISM PMI dates 2/4 Nov outside W46 (official external web proof; not native ISM hash). The M9E active-baseline calendar overlay and canonical M1/M9C/M9D remain unchanged. **No whole-week inventory or independent survey consensus claim; CPI MoM BiQuote 0.5% vs SMT 0.3% conflict persists; original W45 frozen not rewritten.** Runbook `docs/SPOT_V4_WEEKLY_MACRO_M9B_CURRENT_HANDOFF_20261008.md`.

> **7 NOV 2026 ~23:25 WIB — M9B source-only W46 BLS pre-baseline partial calendar + immutable provider archive.** M9E calendar overlay is restricted to active M1/M7 and cannot supply pre-baseline next-week full schedule. Existing opt-in M9B `--free-consensus-preview` now captures first-party BLS ICS byte proof, projects official CPI/PPI/Real Earnings W46 as **PARTIAL** calendar rows, matches their exact UTC clocks to BiQuote+ShowMyTrades forecasts while keeping CPI MoM 0.5 vs 0.3 `FORECAST_CONFLICT`; calendar weekly inventory and survey consensus not verified. New opt-in `--free-evidence-archive` stores raw three-source bytes in private 0700/0600 immutable hash-named isolated M9B research files, never changes M1/M9E/READY/PAPER/Telegram/BE/LIVE. W46 source preview: BLS 3 official dates, M9B `weekly_calendar=PARTIAL`, `consensus_nowcast_inputs=PARTIAL`, 34/34 targeted unittest PASS. Future full calendar admission, survey consensus, scheduled source ingest and published weekly forecast remain OPEN. Runbook `docs/SPOT_V4_WEEKLY_MACRO_M9B_CURRENT_HANDOFF_20261008.md`.

> **7 NOV 2026 ~22:08 WIB — M9B free-forecast evidence ingestion added (READ-ONLY, NO M1 PUBLISH).** Existing M9B CLI opt-in `--free-consensus-preview` now makes bounded HTTPS GETs to free documented BiQuote and ShowMyTrades, SHA256+local timestamp/source cutoff, normalizes CPI/PPI/Claims metric+period+units with explicit conflicts and optional verified BLS/DOL schedule match. Pure `build_free_forecast_evidence` is injected into existing `build_weekly_source_packet(... consensus_nowcast_inputs=...)` with status **PARTIAL** and never survey COMPLETE. Live W46 preview found 9 metric/release identities and conflict CPI MoM BiQuote 0.5 vs ShowMyTrades 0.3; 29/29 targeted stdlib tests PASS. It is intentionally **not** connected to M9B publication, M1 baseline, scheduler, READY/PAPER/BE/LIVE, and source-complete remains OPEN pending official calendar admission, cutoff archive and licensed/survey-grade consensus. W45 remains unchanged frozen PARTIAL. Full details `docs/SPOT_V4_WEEKLY_MACRO_M9B_CURRENT_HANDOFF_20261008.md`.

> **7 NOV 2026 ~21:30 WIB — Weekly Macro US calendar recurring completeness gap: BLS DISCOVERY COVERAGE PATCH ONLY.** The existing M9B source-only primary discovery omitted BLS official publication schedules, so W46 before patch missed Nov10 CPI and Nov13 PPI while old M9B only emitted DoL/UM/BEA/Census/Fed subsets. Existing M9B primary adapter now safely parses the BLS agency's ics feed, exact ET date/time -> UTC/WIB, source SHA256, no consensus/actual and no M1/M9E promotion. Candidate W46 BLS official source yields CPI+Real Earnings Nov10 / PPI Nov13 and 22/22 targeted stdlib tests PASS. **NOT a `source_complete=true` solution:** M9B feed admission, ISM/ADP/DoL completeness, consensus before cutoff, and source reliability remain separate. No new unit/scheduler, paid API, Web/BS/READY/PAPER trading effect. Source selection and full gap matrix `docs/SPOT_V4_WEEKLY_MACRO_M9B_CURRENT_HANDOFF_20261008.md`.

> **7 NOV 2026 ~20:45 WIB — W45 Macro M4 `source_complete=false` is a genuine M1 source gap, not a Web defect.** Active immutable baseline `MW-2026-W45-LATE-RECOVERY-v2` correctly validates, but `completeness.calendar=CALENDAR_PARTIAL`; actual M9B gate PARTIAL (9 events: 5 VERIFIED/4 PARTIAL, DOL Claims missing pre-release consensus; other M9B optional/core source families incomplete). Live Web M4 `AVAILABLE/source_complete=false/degraded_sources=['MACRO_CALENDAR_PARTIAL']`; deterministic source audit PASS. M3 reaction snapshot `NO_SNAPSHOT` is distinct. Existing M4 fail-closed gate **must not** be changed to report green. Frozen W45 cannot be retroactively made complete with post-cutoff official sources, including newly valid FRED cache. Audit-only: no runtime/code/source file mutation, new owner/timer or trading changes. Follow-up is evidence-backed pre-cutoff source collection in existing next weekly flow. Full gap list `docs/SPOT_V4_WEEKLY_MACRO_M9B_CURRENT_HANDOFF_20261008.md`.

> **7 NOV 2026 — M27 FRED Daily historical 400 incident addressed within existing adapter.** Timer `spot-v4-fred-daily-v1.timer` at 05:15 UTC failed Nov4–7 for all DCOILWTICO/DGS10/DGS2/DTWEXBGS with HTTP400; read-only key-format and live four-source probes on 7 Nov succeeded with the existing credential. A future `realtime_start` probe reproduced HTTP400. Root cause most consistent with old request-date selection from `America/New_York` at ~00:18 NY while St. Louis was ~23:18 previous day; previous error bodies were not captured. Existing code now selects the `America/Chicago` FRED local day for both request vintage and response normalization; no new service, provider, key, timer schedule or trading authority. Six direct isolated source tests PASS; native next-day scheduled verification is separate. See `docs/SPOT_V4_FRED_DAILY_ISOLATED_AUTO_REFRESH_20261008.md`. Do not claim live repaired until exact deployed source, isolated cache audit and native run have been checked.

> **7 NOV 2026 ~20:05 WIB — M37 Performance UI authenticated acceptance point 4 CLOSED by operator.** Owner menyatakan telah menguji sendiri Performance UI dengan akses sah dan fitur dapat digunakan: `CLOSED — USER_VERIFIED_PASS`. Status ini **bukan** verifikasi browser login oleh agen, bukti screenshot/respons HTTP200 private, atau penyelesaian QA aksesibilitas WCAG 2.2 AA. Hasil deploy/canary historis tetap pada tanggal asalnya. Dokumentasi di `docs/operations/PERFORMANCE_ACCOUNTING_UI_POLISH_20261101.md` dan `docs/operations/PERFORMANCE_ACCOUNTING_UI_20261101.md`. Tidak ada implementasi, deployment, service, trading/READY/PAPER/Telegram/BE/LIVE yang berubah.

> **7 NOV 2026 ~19:40 WIB — S8 `--compact-json` natural production proof CLOSED.** No new scanner, timer, patch or deploy: effective BS source `ea9bc7ccd95d000cc5dd79e54be3f4f28ca97251` has both existing opt-ins =1 and byte-equal scanner/engine/launcher/owner pins vs Git. Three native completed 7-Nov runs (11:35, 11:50, 12:10 UTC) had exit0; 22/22 produced result JSON files exact compact bytes, no result CSV, all six scan+signal JSONL streams valid (2,328 rows). Observed compact total 49,650,553 bytes vs pretty JSON of equivalent objects 80,629,245 bytes => **38.42% smaller in those files only**, NOT overall VPS/daily reduction. BS Pure/Fresh/M21 sidecars completed PASS, PAPER timer active/success, `live_order_change=NO`, Web health HTTP200. Original no-ready diagnostic scan stream absent (zero scanner diagnostic READY), not a canonical M21 issue. Prior Nov1 natural-proof PENDING is superseded. Detailed receipt: `docs/operations/S8_COMPACT_FLAG_FORWARD_FIX_20261101.md`.

> **7 Nov 2026 ~19:11 WIB — M37 Web Macro exact code provenance CLOSED (read-only).** Earlier Nov2 warning of active Macro Web reader vs Git mismatch is historical: effective Web `web-s3-ui-recovery-a8af9d16-20261101` `spot_v4_web/macro_roadmap.py` and Git main/PR #1877 merge share **Git blob `770f4d84615c1d3ff8247724d5332cc0b79c17d7` and SHA-256 `a876dc0d1bfcdf297e175b06fcce252f360886226a0119940b8becabdf948474`**, `cmp` byte identical, live PID1168 imports from that release. `GET /api/v3/macro-roadmap` HTTP200 renders W45 object daily paths into seven Mon–Sun rows including weekend (9 events) with authority NONE; `/health` HTTP200/FRESH. 16/16 existing Macro Roadmap unittest PASS, weekend pytest-dependent suite NOT RUN due missing pytest. No redeploy/restart or trading/runtime mutation. The separate W45 source-quality status sampled PARTIAL, **not** reclassified as COMPLETE. Full receipt: `docs/operations/WEB_S3_CANONICAL_TRANSIENT_FRONTEND_20261101.md`.

> **7 November 2026 ~20:00 WIB — Web S4 real-incident exemption and RESTORED runtime.** Operator clarified that the 24-Oct hard freeze is intended to prevent unjustified duplicate systems, not to discard a proven narrowly scoped response to a real storage/memory incident. Existing M37 S4 resource monitor from PR #1855 (1 Nov) is explicitly authorized by the new limited incident addendum in `docs/canonical/CHANGE_CONTROL.md`. Following a temporary S4-only disable earlier in the session, the **same installed timer is again active/enabled**; its read-only oneshot produced PASS/exit0 and `WARN WEB_MEMORY_HIGH` in journald. Existing storage-housekeeping performs retention, S4 only observes; BS/PAPER/Macro/storage timers all active and Web/S8 transport PIDs unchanged. Disk ~48% used. No Web code/logic, service additions, READY/PAPER/Telegram/BE/LIVE changes or restart. The systemd `nobody` warning and actual Web memory pressure remain separate operational issues, not closed by re-enabling monitoring. Detailed audit `docs/operations/WEB_S4_DISK_MEMORY_OOM_RESOURCE_AUDIT_20261101.md`. Earlier temporary-disabled state is historical.

## CURRENT VERIFIED ARCHITECTURE — 7 November 2026 16:43 WIB (post-Ubuntu reboot)

**Source and evidence:** GitHub baseline `b5cbfcf2a2300dbac22e1aadbc4a7b37ccb6f2d7`; exactly **one new documentation-only commit** since PR #1878. Canonical operational receipt: [Post-Ubuntu/SentinelX audit](docs/operations/SENTINELX_UBUNTU_POST_UPGRADE_SERVICE_AUDIT_20261107.md). Independent read-only SentinelX verification 2026-11-07T09:40–09:43Z **supersedes that receipt's point-in-time pending-reboot and failed-unit observations**. The historical receipt is preserved. This update does NOT change module contracts, LIVE execution, timers, code, or trading thresholds.

### Current production architecture / decision authority

```text
Existing governed Binance Spot market sources / S8 discovery
 -> M08 exact Opportunity/Episode -> M09 BTC+coin+RS context
 -> M10 native causal structure / M11 signed Stage
 -> M12 single selected FAST|MEDIUM|SWING Lane -> M13/M14 thesis/generation
 -> M18 Entry -> existing native QIN -> M19 risk/veto
 -> M20 first structural TP1 net>=1% -> M21 sole immutable CANONICAL_READY
 -> M22 PAPER-only 60/20/Runner20, causal Runner V2 -> M23 Telegram same-ID broker
 -> M37 read-only Web (live-root, verified completed cache, Performance NET PAPER, Macro)
 M24 BE disconnected / LIVE orders OFF
Cross-cutting: original spot-v4-storage-housekeeping timer and Web S4 read-only monitor
```

FAST bias/confirm/optional observation = **15m/5m/1m OBS ONLY**; MEDIUM **4H/1H/15m**; SWING **1W/1D/4H** canonical. P3 multi-lane diagnostics remain research-only. P7/S13 previously CLOSED with its dated 556/556 current-release acceptance (not automatically re-tested during this OS audit). Paper admission estimates fee-aware TP1 net>=1%; Runner V2 post-TP2 causal structure: FAST 5m max4h, MEDIUM 1h same WIB day, SWING 4h+1D guard max30d. Historical FULL_TP1 remains immutable. No independent READY or authenticated live orders.

### Latest upgrade / reboot resolution and exact runtime

| Area | Verified at 7 November 2026 | Interpretation |
|---|---|---|
| Operating system | **Ubuntu 26.04.1 LTS**, running `7.0.0-43-generic`; `uptime -s` gives 2026-11-07 **10:33:52 CET** (16:33:52 WIB); `/var/run/reboot-required` absent | Previous 7 Nov audit saying loaded kernel `7.0.0-38` and reboot pending has been **superseded** by completed post-audit reboot; no extra reboot requested by this documentation |
| SentinelX | Agent **0.23.59**, ping+capabilities verified; prior agent 0.23.28 -> 0.23.59 in initial audit | Management integration available; no new owner/trading path |
| systemd | `systemctl --failed` shows **0 failed units** at sample; networkd-wait-online `active/exited, success` | Prior wait-online failure was historical and **not currently active** |
| FRED M27 | `spot-v4-fred-daily-v1.timer` active/waiting, most recent trigger **7 Nov 06:18:33 CET**, **before reboot**; service now `inactive/dead, Result=success`, with no new post-reboot execution recorded; next scheduled **8 Nov ~06:24:52 CET** | Previous 4–7 Nov `HTTP400/WAIT_SOURCE` (DCOILWTICO, DGS10, DGS2, DTWEXBGS) is **NOT verified fixed**. A cleared failed flag after reboot is not successful upstream data acquisition; needs existing owner diagnosis and next actual cycle receipt |
| BS | Immutable executable `ea9bc7ccd95d000cc5dd79e54be3f4f28ca97251`; timer active; service `activating/start` while sampled at 09:40–09:43Z | In-progress cycle not recorded as completed in this snapshot |
| PAPER | Immutable executable `e82dba912c4107e4db8b9bac3881c5035c913a5d`; timer active, prior sample exit0, newer post-boot cycle briefly `activating` | Do not infer order/LIVE from PAPER |
| M23/M37 | Existing Telegram notifier and Web service/socket active; named Web release `web-s3-ui-recovery-a8af9d16-20261101`. Web `/health`, live-root, Macro roadmap HTTP200 | Live-root `UPDATING` during BS writer, not `FRESH` proof; `decision_authority=NONE`, `execution_effect=NONE`, `be_connected=false` |
| Canonical read model | `canonical_ready_count=506` **cumulative**, `open_position_count=2`, ready_pending0, lifecycle_errors0, Primary4 eligible1/selected1/3 empty (no weak padding) | 506 is NOT 506 live trades. Empty candidates are by eligibility, not presentation padding |
| Macro and sources | W45 `MW-2026-W45-LATE-RECOVERY-v2` status AVAILABLE **source_complete=false**, roadmap PARTIAL with 9 events/7 daily paths; Sonar FRESH; Capital Rotation nested UI STALE since Oct21 | Macro activation verification ≠ all sources COMPLETE; optional context has no READY authority. FRED needs independent verification |
| Storage | Root `/dev/sda1` ext4 `387G / 185G used / 203G available`, ~52.3% available by available/total bytes; existing `spot-v4-storage-housekeeping.timer` active; separate Web S4 monitoring timer active | Storage remains above 50% free; do not claim independent offsite backup or approve extra S4 timer under hard freeze |
| Git checkout | `/home/bottrade-spot-sync` detached clean `HEAD=origin/main=b5cbfcf2a2300dbac22e1aadbc4a7b37ccb6f2d7` at audit | Source checkout is NOT immutable executable BS/PAPER/Web releases; after this docs merge guard-synchronize the checkout |

**Open:** FRED external-source HTTP400 WAIT_SOURCE confirmation (do not retry blindly); full natural S8 corrected `--compact-json` output proof; W45 macro completeness; Capital Rotation stale nested data; M37 exact active Web macro reader Git-blob parity; Web S4 added timer hard-freeze governance; authenticated Performance browser acceptance. All are **separate one-owner issues**. No new service/timer/provider/shadow, no LIVE/BE activation, no forced FRESH or premature PASS. One issue per 20–30 min session; after any repair exact-SHA test+deploy+VPS functional/safety verify+Git docs.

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

## CURRENT OPERATING ARCHITECTURE — 2 November 2026 03:19 WIB (S8 / M37 Web / Storage / Performance)

**Factual source priority:** GitHub main at start of this documentation transaction `5b378c455f99e14636b269aa002a62d90fd3ec41` (106 commits after Oct31 PR #1816) and read-only SentinelX production `2026-11-01T20:17–20:18Z`. Current section supersedes older dated status/SHAs below. Prior P7/S13 completion remains authoritative; this is not a new trading-plan phase. Read `AGENTS.md`, `docs/canonical/CHANGE_CONTROL.md`, `docs/canonical/sectors/TARGET_EXIT.md`, `docs/operations/STORAGE_UNIFIED_AUTO_COMPRESSION_RETENTION_20261101.md` and the Web/Performance closeout receipts.

### End-to-end owner map (no extra READY authority)

~~~text
Existing S8 Spot public-market acquisition / broker / governed Binance request
  -> M03 broker / M04 Pure / M05 Fresh / M07 FAST discovery
  -> M08 exact Opportunity / Episode
  -> M09 BTC + coin + relative-strength required context
       M27 weekly Macro optional/read-only; missing/stale is not forecast proof
  -> M10 causal structure / M11 signed Stage / M12 canonical single lane
  -> M13 thesis / M14 Generation -> M18 Entry
  -> QIN existing native roles / M19 Qualification and safety
  -> M20 first real causal structural TP1 NET>=1%, higher structural targets
  -> M21 one immutable READY authority (only canonical writer)
  -> M22 existing PAPER-only fee/size/Runner V2 lifecycle
  -> M23 Telegram broker one public episode/message SEND then EDIT
  -> M37 Web read-model (verified completed-cache + LIVE/Performance UI)
  -> M24 BE disconnected; LIVE execution OFF

Cross-cutting ops: M36 timers / existing storage-housekeeping owner /
  S8 lossless output compression / reviewed backups + rollback /
  Web read-only resource guard and source-health provenance
~~~

**Trading contracts unchanged:** FAST 15m bias / 5m confirmation / conditional 1m observer only (P2 promotion blocked); MEDIUM 4H / 1H / 15m; SWING 1W bias/regime / 1D confirmed / fresh 4H trigger. P3 pre-arbitration multiple-lane diagnostics are research only, not independent M19/READY. P4 PAPER economic admission TP1 net at least 1% after 0.1% buy + 0.1% sell baseline, drift <3%, invalidation/risk guards retained. M20 selects first tick-normalized causal structural line that meets net floor without fabricating targets. New plans TP1 60%, TP2 20%, runner 20% of original fill. Runner V2 `FRESH_STRUCTURE_RATCHET_MAX_HOLD_V2`: post-TP2 protection floor TP2 and causal structure available after activation only, monotonic LONG; FAST closed5m max4h, MEDIUM closed1h no overnight WIB, SWING closed4h +1D guard max30d. `FULL_TP1_V1` historical immutable; TP3+ observation only, no BE/trailing or LIVE order. M21 remains sole immutable READY writer; P7/S13 closed with its dated 556/556 release acceptance, not a blanket PASS for newer Web/ops changes.

### 31 October–1 November changes now in Git and/or production

| Existing owner/plane | Latest observed change | Accepted boundary / outstanding verification |
|---|---|---|
| **S8 discovery** (#1865/#1867/#1868) | Opt-in scanner compact JSON and omission of duplicative CSV for new discovery, default behavior otherwise unchanged. Initial canary only proved `--omit-csv`; corrected native flag forwarding was merged and immutable BS release `ea9bc7ccd95d000cc5dd79e54be3f4f28ca97251` selected. | **Corrected full natural native scanner `--compact-json` receipt remains UNVERIFIED** in reviewed #1868, even though release is active and BS process succeeds. Do not claim real compact output from corrected natural run without exact arguments/content receipt. JSONL, canonical signals and historical raw data not deleted as a shortcut. |
| **Storage M36** (#1872–#1874) | Restored **sole existing storage scheduler** `spot-v4-storage-housekeeping.timer`; compression/archive of complete S8 runs after >=24h hot raw, per-file SHA256+streamed restore verification and no open process, <=96 runs/16GiB/cycle. Archive normal expiry >=60d; below 50% free, oldest verified archive with original age >=7d may expire to recover headroom. Temporary parallel **storage** cleanup timers inactive. Retired verified unused roots/P012B restore-test copies; original P012B snapshots preserved. | PR #1874 exact production receipt final 50.8424% free; current fresh `df -B1 /`: total 415,381,426,176, available **213,887,193,088** (~51.49%), `df -h /` **188G used / 200G available / 49% used**. Existing housekeeping timer active and latest service exit0. Storage availability is not offsite backup proof; archiving on same ext4 root is not independent DR media. |
| **M37 Web completed read-cache** (#1837–#1841) | Existing Web M37 keeps validated *last completed canonical* read-only disk cache across cold Web restarts; private root-owned 0600, source signature/identity, TTL hard limit 600s, fail-closed on stale/malformed/tampered and no alternate READY. Completed cache persistence retry on cache hits and narrow Web systemd writable path were repaired. | `UPDATING` with verified LAST_COMPLETED_CANONICAL can serve presentation HTTP200; do not treat it as a fresh new BUY signal. Source-coherent unverified request must still fail closed. |
| **M37 Web UI resiliency** (#1853/#1854) | Bounded recovery refresh, canonical UI source-age and UPDATING messaging, mover backoff, no copy/actionability on unverifiable status; Web-only immutable release `web-s3-ui-recovery-a8af9d16-20261101`. | Actual `fresh-rotation-web.service/.socket` active and HTTP200; sampled `UPDATING` during BS cycle and subsequent `FRESH`. No extra order or canonical authority. |
| **M37 Performance accounting** (#1844–#1852) | New private read-only M22 PAPER ledger report and `/performance` panel: normalized NET per original-quantity exit leg and BUY/SELL fee, cohort by WIB **fill date**, coverage, per policy, filters/day-week-month, responsive UI. API `GET /api/v2/performance/accounting` stays session protected; observed unauthenticated **HTTP401**. | Two current producer policies **FULL_TP1_V1** and **STANDARD_60_20_20_REFERENCE_V1**; 50/50 and 60/40 are **reader/report-only compatibility**, not M22 trade configurations. Historical missing ledgers excluded; partial cohort returns null. No notional, true realized portfolio USDT profit or exit-date cashflow inferred. Actual authenticated browser/API JSON-200 verification **not evidenced** by the reviewed closeout. |
| **S4 read-only VPS resource guard** (#1855/#1856) | Web S4 read-only disk/cgroup monitor `spot-v4-web-s4-resource-guard.timer` observed active. | This is **an additional monitoring timer**, separate from sole *storage cleanup* timer. Because owner hard freeze forbids new timers, classify as **governance reconciliation needed**, not silently claim all timers unchanged. Do not disable/alter its owner while docs-only audit runs. |
| **Canonical safety** | P7/S13 legacy acceptance remains **CLOSED**. Source/strategy M20/M21/PAPER/Telegram BE/LIVE owners unchanged by Web/storage repairs; cannot equate a Web/ops test with a new full canonical release validation. | BE disconnected, LIVE off, no execution effects on Web. Source health/Performance metrics do not promote Strategy/Profile or cause READY. |

### Read-only effective runtime (2026-11-01T20:17–20:18Z)

| Component | Actual process and state |
|---|---|
| Git | GitHub main `5b378c455f99e14636b269aa002a62d90fd3ec41`; clean detached source checkout HEAD `afb13fd574b2c2c022e8bd7d3801b0d5b2d6083a`, local origin/main tracking already at `5b378c455f99e14636b269aa002a62d90fd3ec41`; source checkout is **behind** main, **not dirty**. Production uses isolated releases, not checkout HEAD. |
| BS | Immutable executable release `ea9bc7ccd95d000cc5dd79e54be3f4f28ca97251`; active timer; service was activating at initial sample and was later confirmed last run `Result=success / ExecMainStatus=0` (20:15:02–20:18:29Z). This does not alone prove native compact flag content. |
| PAPER | Immutable release **different** from BS: `e82dba912c4107e4db8b9bac3881c5035c913a5d`; timer active, last run exit0; separate S8-only output optimization should not be interpreted as trading policy mismatch without comparison. |
| Web | `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-s3-ui-recovery-a8af9d16-20261101`; service and socket active, `NRestarts=0`, public `/health`/live-root HTTP200. Live-root initially `UPDATING` during producer write, second sampled `FRESH`. |
| Read model | `canonical_ready_count=344` cumulative (not open orders). Primary4 selected/eligible **1 of 4**, **3 empty**, no weak padding. Later FRESH snapshot: active economic open positions **0**, `ready_pending=0`, `lifecycle_error_count=0`, `paper_status=PASS_WITH_BLOCKED_ROWS` with 2 gate-blocked candidates (not lifecycle failure). |
| Market context | Sonar nested UI FRESH; Capital Rotation `ui.status=STALE` with source evaluated **2026-10-21T23:03:13Z**, even when top-level `status=FRESH`; W44 Weekly Macro source `MW-2026-W44-OPERATOR-PARTIAL-v1` **STALE/incomplete**, Macro roadmap STALE at sample. Required BTC+coin+RS context is distinct from stale optional macro. |
| Storage | Root ext4 `/dev/sda1` 387G, `df` 188G used/200G avail/49% used; one storage-housekeeping timer active; scratch/S8 derived CSV standalone timers inactive, Web S4 resource monitoring timer active separately. |
| Security | Web `decision_authority=NONE`, `execution_effect=NONE`, `be_connected=false`; private Performance accounting endpoint 401 without authentication; do not request/print credentials or switch LIVE to test docs. |

**Priorities after this audit:** (1) obtain full natural native scanner flag/compact content proof for corrected `ea9bc7cc` source; (2) preserve storage >50% headroom with existing verified retention/checkpoint and independent backup reality, without broad deletion; (3) reconcile new Web S4 monitoring timer with explicit owner hard-freeze; (4) treat Macro/Capital Rotation staleness as separate existing-owner issues (not new decision services); (5) perform authenticated Web Performance validation only with lawful existing session and without asserting an unobserved result. No strategy rewrite, extra lane/READY owner, unsolicited service or timer for an architecture-only request.

**Completion semantics:** documentation merge + checked source/library paths can be DONE independently; a future market/source natural event `NATURAL_PENDING` does not block a previously fully verified implementation, but cannot be invented. No mutable production code/config/restart or broad cleanup as part of this documentation synchronization.

---


## 1 November 2026 — Storage 50% free floor achieved in production

Unified existing housekeeping is deployed and verified at Git SHA 274bfbf01601141a1d8c32f1578f2882fbe9eb98. Unused retired data reclaimed 111,995,056,128 bytes before S8 catch-up. Sequential verified S8 gzip/tar catch-up plus pressure expiry brought the 387G root filesystem to 196.686 GiB / 50.8424% free. Final observed storage ownership: only spot-v4-storage-housekeeping.timer active/waiting; temporary parallel storage timers inactive. Policy is hot raw >=24h, verified compressed history thereafter, normal expiry >=60d, and verified archive pressure expiry only for source-age >=7d while free <50%. Web/BS remained healthy and trading authority unchanged. Runtime receipt: docs/operations/STORAGE_UNIFIED_AUTO_COMPRESSION_RETENTION_20261101.md.

---

## 1 November 2026 — Unified existing storage housekeeping / 50% free target

Retired unused legacy/projects and P012B restore-test duplicates reclaimed 111,995,056,128 bytes (~104.3GiB) in this session, moving root to about 65% used / 138G free. Existing spot-v4-storage-housekeeping.timer is restored as the sole scheduler: S8 raw runs stay hot >=24h, then deterministic gzip/tar + per-file SHA256 round-trip archive under existing evidence storage; max 96 runs/16GiB source per cycle, normal verified archive expiry >=60d plus >=7d verified pressure expiry while free space is below 50%, with 50% free target receipt. No new storage service/timer and no trading authority change. Details: docs/operations/STORAGE_UNIFIED_AUTO_COMPRESSION_RETENTION_20261101.md.

---

## 1 November 2026 — Emergency disk reclaim of redundant code copies

Safe owner-checked one-off reclaim removed 77 **clean merged** old Git worktrees (2,995,404,800 available bytes) plus 10 orphaned unreferenced immutable app releases (2,110,308,352 bytes), combined 5,105,713,152 bytes of verified additional df headroom. Initial root occupancy ~360G/387G; post-reclaim ~355G (~92% used). No canonical S8/raw JSONL, primary discovery, P012B backup, PAPER, Telegram or active release touched. The 47G legacy discovery now has an independently protected exact CSV-only reclaim policy PR #1869, resource headroom PR #1870 and an active ~15-minute timer; 98 derived CSV exports (1,239,388,160 allocated bytes) were positively verified and removed in bounded manual + systemd + first automatic timer acceptance. No blanket run deletion. Full owner/audit/recovery and remaining risks: docs/operations/STORAGE_EMERGENCY_RECLAIM_20261101.md.

---

## 1 November 2026 — legacy discovery derived CSV reclaim

New fixed-root legacy cleanup safely reclaims only byte-for-byte reconstructible screener/gainer CSV exports from >72h completed runs, protecting latest 24 runs and retaining primary JSON, JSONL and source ledger. Requires exact SHA256 reconstruction, no symlink/hardlink, root owner in a strictly scoped systemd sandbox and max 48 files/1GiB per pass; inactive blanket legacy housekeeping remains disabled. This is not broad run retention, nor an offsite backup. See docs/operations/LEGACY_DERIVED_CSV_STORAGE_RECLAIM_20261101.md.

---

## 1 November 2026 — S8 compact flag forwarding correction

In the first natural S8 native scan after opt-in, the scanner argv contained --omit-csv but did NOT contain --compact-json. The exact-merge source launcher omitted forwarding this flag; the original a6c0f75b deployment therefore only suppressed CSV, not JSON formatting. A scoped correction and exact Git blob pin plus runner-capture regression are in docs/operations/S8_COMPACT_FLAG_FORWARD_FIX_20261101.md. Corrected immutable exact-SHA release ea9bc7cc is now selected by the S8-only systemd unit (source parity PASS, 62 tests PASS), while its full natural native scanner cycle remains UNVERIFIED in the bounded session. Initial a6c0f75b canary was CSV-free but NOT compact JSON. No historical JSON/JSONL removed.

---

## 1 November 2026 — S8 preventive JSON output reduction

Source adds S8-only opt-in compact scanner JSON and CSV omission while leaving JSONL, READY and trading decisions unchanged. Three real runs indicate 38.6–39.3% compact JSON saving; default scanner behavior is preserved and exact S8 scanner/cycle source SHA pins updated. Immutable source-verified S8 release a6c0f75b and opt-in S8 service override were activated without restarting BS; natural-cycle content and downstream acceptance remain pending. See docs/operations/S8_DISCOVERY_COMPACT_OUTPUT_20261101.md; historical ~83GiB S8 JSON/JSONL remains untouched.

## 1 November 2026 — S8 derived CSV exact-regeneration cleanup

Dedicated S8-owner cleanup for two redundant screener/gainer CSV exports requires verified run completion, age >=24h, protection of latest 24 runs, no hardlink/symlink, and SHA256-byte-identical regeneration from retained JSON using immutable scanner flatten_for_csv. Limit <=12 CSV and 256MiB per pass, without modifying JSON, JSONL, BS ledger, READY, PAPER, Telegram, BE, LIVE or runtime code. PR #1863 deployed as a strict source-owner 15-minute systemd timer; 74 CSV exports (513,232,896 allocated bytes) removed across six systemd/manual execution stages plus canary, with exact JSON reconstructions, zero observed errors and unchanged trading authority. Source and operational acceptance: docs/operations/S8_DERIVED_CSV_EXACT_RETENTION_ACCEPTANCE_20261101.md. This is narrow derived-artifact cleanup, NOT broad historical S8 retention or independent backup.

---

## 1 November 2026 — Disposable scratch automatic cleanup

A daily restricted housekeeping unit now deletes only /mnt/spot/ext/tmp entries inactive for 14 days. Strict checks protect Git worktrees, open process files, mounts, symlinks, hardlinks and recently changed contents; 1GiB/500-item per-run cap. Production two-pass acceptance reclaimed ~522MB across 547 scratch entries; zero failures, zero eligible on subsequent dry-run, next scheduled trigger 2026-11-02 03:43:57 CET. This does not delete trading evidence, canonical BS discovery, retained backups or immutable releases. There are no discovery runs older than the requested two-month cutoff of 1 September 2026. Disk pressure from 8–10GiB/day S8 output remains unsolved. Operator evidence and rollback: docs/operations/SAFE_SCRATCH_RETENTION_AUTOMATION_20261101.md.

---

## 1 November 2026 — S8 lossless discovery archive staging

Opt-in S8 archival script implements gzip/tar, SHA256 manifest and complete byte-level restore verification, protects latest 24 runs and minimum 7-day age, and never modifies/deletes raw source. Only runs as source-owner and only archives to a different mounted device. The exact merged archive utility is installed as a standalone inert CLI, but the VPS has no independent data mount: /mnt/spot/backup is the same /dev/sda1 as canonical S8, so nonroot production preflight correctly returns NO_GO_DESTINATION_NOT_INDEPENDENT. Root write attempts are explicitly rejected; no retainer, archive-aware reader or automatic deletion deployed. Disk reached 94% (~27GB remaining) during acceptance. Status and restore prerequisites: docs/operations/S8_DISCOVERY_LOSSLESS_ARCHIVE_GATE_20261101.md.

---

## 1 November 2026 — Discovery daily growth diagnosis

S8 discovery produces roughly 73–82 uncompressed result directories/day (observed 8.3–9.9 GiB/day); biggest file families are incremental JSONL and scanner/gainer JSON+CSV. Sampled gzip level 1 yields only 11–14% of raw size on the six largest files, but **no compression or removal is approved yet** because legacy housekeeping is disabled and targets only old discovery, research retention compresses other logs, and historical readers consume raw files by path. See docs/operations/S5_DISCOVERY_GROWTH_ROOT_CAUSE_20261101.md; verified independent archive and restore plus consumer migration are required before S8 retention can reclaim disk. No BS/PAPER/READY/Telegram/trading changes were made.

---

## 1 November 2026 — S5 discovery retention NO-GO

S8 canonical discovery (about 83GiB, active producer) and legacy discovery (about 47GiB, last Oct21) were audited non-destructively as spotv4bs. 780 plus 457 run directories; hypothetical keep24 and older-than-7-days scenario totals 70,571,954,176 bytes but DOES NOT authorize deletion. The legacy housekeeping timer is disabled and its wrapper has a destructive rm -rf of legacy runs. /mnt/spot/backup uses the same /dev/sda1 filesystem, and only scoped P012B recovery is evidenced; no verified independent backup/full restore of the discovery roots. S8 daily allocation has recently been 8–10GiB, disk 93%, capacity response urgent. New read-only S5 inventory always returns NO_GO_DELETION. No disk data/timers/services/trading authority were modified. Runbook: docs/operations/S5_DISCOVERY_DISK_RETENTION_NOGO_AUDIT_20261101.md.

---

## 1 November 2026 — Web S4 VPS disk/memory/OOM audit and read-only monitor

Audit baseline: root disk 93% used (359 GiB/387 GiB, 29 GiB free), inode utilization 11%, host memory 8.8 GiB available, Web ~457 MiB current/~489 MiB peak with no Web OOM. Four historical cgroup OOM kills on 28–31 Oct were in the restricted 128 MiB CoinGecko/USDT.D egress service, NOT Web. Important owner-scoped data: canonical BS 84 GiB, discovery 47 GiB, research 29 GiB, root P012B archive 21 GiB; no deletion or cgroup-limit changes. S4 read-only root-statvfs/cgroup journal-only probe and 15m systemd timer installed and verified under nobody: first systemd run/journald WARN at 08:45:42 CET and next timer at 09:00:56 CET; Web and transport PIDs unchanged; resource pressure still OPEN. Conservative rollout and limitations: docs/operations/WEB_S4_DISK_MEMORY_OOM_RESOURCE_AUDIT_20261101.md.

---

## 1 November 2026 — Web S3 canonical transient frontend (deployed)

**M37 UI only:** bounded frontend refresh for `/api/v3/live-root` and observational Market Movers. S3 adds single-flight canonical refresh, 8s per-attempt timeout and 3 bounded retries, 5s outage-recovery polling, explicit `UPDATING` last-completed source age/status with disabled bulk-copy controls, plus fail-closed `UNAVAILABLE` clearing and 10s mover-error backoff. It enforces the existing S1 `UPDATING` 600-second valid-cache read model and no decision/execution authority. Backend, M21 READY, PAPER, Telegram, Binance and LIVE are unaffected. PR #1853 merged and exact-source immutable Web release `web-s3-ui-recovery-a8af9d16-20261101` deployed; scoped tests 100 PASS / 4 historical-only exclusions, local/public API and Web asset-parity canary PASS; 24/24 read-only natural-cycle samples for both endpoints observed `UPDATING` -> `FRESH` with authority NONE and no API errors. Deployment and rollback evidence: `docs/operations/WEB_S3_CANONICAL_TRANSIENT_FRONTEND_20261101.md`. No permanent elimination of genuine 503 when data are invalid is claimed.

---

## 1 November 2026 — Web S2 bounded lifecycle shutdown

**Web-only systemd runtime:** after three historical `stop-sigterm` 90-second timeouts / `SIGKILL` events on 31 October, the existing M37 Web service now uses Uvicorn `--timeout-graceful-shutdown 45` via a single late-order unit drop-in while retaining `TimeoutStopSec=90s`, persistent socket fd3, systemd strict/read-only sandbox, S1 cache and read-only authority. Active release at acceptance: `web-paper-accounting-alloc-bb52090e-20261101`. Guarded production restart and local/public endpoints passed; 24h load and real stuck-request cancellation were not stress-tested. See `docs/operations/WEB_S2_UVICORN_SHUTDOWN_LIFECYCLE_20261101.md`.

---

## 1 November 2026 — M37 Web verified last-completed snapshot (presentation-only)

**Web-only production update:** Sesi 1 HTTP 503 has activated the opt-in M37 last-completed Web cache via the existing `fresh-rotation-web.service`. The initial `web-completed-cache-af063f26-20261031` deployment was further corrected by PR #1840, which retries best-effort disk persistence on verified `FRESH` cache hits without widening TTL. The currently staged/activated release is `web-completed-retry-4fe9642b-20261101`. Canonical BS/PAPER code, M21 READY ownership, Telegram, BE and LIVE are unchanged. The cache is bound to the S8 read-only producer root, private to Web root (0700 directory, 0600 file), integrity-checked, and bounded to **600 seconds**. The previously missing Web cache `ReadWritePaths` exception was added on 1 November 2026 to the existing S1 drop-in, keeping `ProtectSystem=strict` and `ProtectHome=read-only`. The latest Web restart, initial API canary, and live automatic disk-cache rollover **PASS** (source advanced 2026-11-01T01:58:48Z -> 01:59:49Z under service sandbox); recovered values show `UPDATING`, not a new READY generation. Missing/expired/invalid evidence still fails closed. Exact Web source parity: 85/85 PASS; focused regression after PR #1840: 97 PASS, 3 historical-only exclusions. See `docs/operations/WEB_S1_LIVE_DEPLOY_ACCEPTANCE_20261101.md` for deployment, cycle canary, rollback and bounded evidence. This status does not claim indefinite HTTP503 elimination or full current release-suite PASS.

---

## 2026-10-31 17:04 WIB — VPS root-owned Git checkout sync RESOLVED

**Status: verified clean checkout; documentation-only operational repair.** At `2026-10-31T10:03:56Z`, the previously detached `/home/bottrade-spot-sync` checkout was successfully reconciled using the SentinelX approved sudo execution path. The preflight required detached HEAD `f3190eec...`, remote `origin/main=48ec88ec...`, only six expected tracked Markdown differences, no staged/untracked files, and byte equality of all six files with the original pre-sync source `5f2b7c9a...`. A root-private tar backup was created before modifying those exact six files. The operator restored only the six known old worktree documents, then switched detached HEAD to `48ec88ecdc9e33a4fa4f7ab0cd77b067965c70b4`. Root read-back: `HEAD=origin/main=48ec88ec...`, `git status --porcelain` empty, six documentation file blobs match HEAD 6/6; **SYNC_PASS**. Older warnings that the VPS checkout remains dirty or inaccessible are historical and **superseded** by this verification.

This correction affects the **separate source checkout only**; immutable Unified BS/PAPER release `e82dba912c4107e4db8b9bac3881c5035c913a5d` and Web `web-primary4-readable-9933475e-20261031` were unchanged. Web `/health` HTTP200. No restart, trade logic, service, unit, credential, database, Telegram delivery, BE/LIVE, ACL chmod, or `git reset --hard` occurred. For documentation commits merged **after** the verified `48ec88ec` point, re-check and fast-forward the detached checkout under the same guarded root procedure; don't treat the dated initial SHA as the permanent main SHA. Normal owner one-fix and exact active-release verification remain mandatory.

---

## CURRENT OPERATING ARCHITECTURE — 31 Oktober 2026, 14:47 WIB (post-P7.6)

**Basis terverifikasi:** GitHub main `9ccec7013bf04278de59b00c346dd4a66fd21bc9` (PR #1814; **83 commits** since 31 Oct 05:33 architecture baseline), read-only SentinelX VPS `vmi3305168` **2026-10-31T07:47:41Z**. Ini ringkasan *current*, bukan perubahan arsitektur/strategi baru. Rincian normatif: `docs/canonical/SYSTEM_CONTRACT.md`, `DATA_CONTRACTS.md`, `sectors/TARGET_EXIT.md`, P7.5/P7.6 runbooks. Snapshot historis 31 Oct pagi dan 30 Oct di bawah tetap disimpan tetapi status versi/release-nya telah tersupersesi.

### Diagram otoritas dan konsumen aktif

~~~text
M03 existing governed Spot market/closed-candle broker
 -> M04 Pure / M05 Fresh / M07 FAST -> M08 exact Opportunity/Episode
 -> M09 BTC+coin+RS required Market Context; M27 Macro optional
 -> M10 causal native structure / M11 signed Stage
 -> M12 single canonical FAST|MEDIUM|SWING Lane + M13/M14 thesis/Generation
 -> M18 Entry -> existing QIN native admission -> M19 Qualification/risk
 -> M20 structural TP1 first NET>=1% -> M21 sole immutable READY
 -> M22 PAPER entry economics + 60/20/Runner20 with Runner V2 overlay
 -> M23 Telegram one public ID SEND then EDIT + M37 Web read-only
 -> M24 BE disconnected / LIVE OFF
~~~

**Lane reference:** FAST 15m bias/5m confirm/optional 1m **OBS ONLY** (P2 canonical promotion BLOCKED due insufficient evidence); MEDIUM 4H/1H/15m; SWING 1W bias/regime → 1D confirmed → fresh 4H trigger (P1 canonical in existing QIN; old 15m/5m SWING observations non-authoritative). P3 pre-arbitration multi-lane diagnostics are research-only and *do not* create independent M19 or READY owners.

### Runner V2 — latest ACTIVE supersession of P5-B V1

**Allocation unchanged:** TP1=60%, TP2=20%, Runner=20% of **original filled quantity** for new canonical plans; historical `FULL_TP1_V1` remains immutable. **Policy changed** after TP2 from `STRUCTURAL_INVALIDATION_ONLY_V1` to `FRESH_STRUCTURE_RATCHET_MAX_HOLD_V2` (#1794–#1799):

| Lane | Runner fresh structural protection | Maximum hold |
|---|---|---|
| FAST | Confirmed closed **5m** after TP2, protection floor=TP2 | **4h** |
| MEDIUM | Confirmed closed **1h** after TP2, floor=TP2 | **same WIB calendar day / no overnight** |
| SWING | Confirmed closed **4h** plus 1D higher-timeframe guard after TP2, floor=TP2 | **30 days** |

For LONG, protection moves only **non-decreasing**, only from causally confirmed evidence with `available_at > TP2 activation`. Runner closes on applicable fresh structure, HTF guard, or max-hold expiry. **No auto trailing, auto BE, stop widening**. TP3+ remain structural objectives/observations (not additional Runner sales). M20 schema **2.1.0**, M21 **3.1.0**, M22 PAPER **4.1.0**; immutable V1 plan hash unchanged under forward-only management overlay. Actual deployment closed seven legacy FAST Runners by max-hold while preserving history. M23 Telegram EDIT includes producer-owned protection/deadline/exit metadata on same message; M37 maps producer terminal `RUNNER_CLOSED` to economic `CLOSED_RUNNER`, excluded from capital-active and active observation counts. Capital-active states only `OPEN | PARTIAL_TP1_60 | RUNNER_ACTIVE_20`.

**P4/P5-A economics remain:** M22 admission demands **TP1 NET>=1%** after BUY 0.1% + SELL 0.1% fee baseline at current executable price, positive drift <3%, intact risk/anti-chase/invalidation. M20 picks first real tick-normalized causal structural TP1 meeting NET>=1%; higher real targets uncapped. Old temporary gross 4% / 2R thresholds do not apply to current standard policy.

### P7/S13 final acceptance — CLOSED, not “pending final testing”

| Stage | Evidence and final disposition |
|---|---|
| P7.0–P7.3 | Frozen baseline, canonical end-to-end, cross-lane, and negative/safety tests PASS; 123/123 primary safety checks recorded P7.3 |
| P7.4 | Current exact distribution PARITY PASS; historic HAEDAL Telegram receipt handled separately |
| P7.4.1 | HAEDAL historical `BS#900001097`: operator found **no positive Telegram receipt**; existing PREPARED/message_id0 retained; no synthetic mapping, resend or ownership. 191 historical outcomes = **190 confirmed + 1 formally closed without positive receipt + 0 unaccounted**; never claim 191 delivered |
| P7.5 | **PASS_EXISTING_DEPLOY_VERIFIED**, exact tracked core **809/809** and Web **82/82** byte-parity; current release test gate **515/515 canonical + 41/41 distribution = 556/556 PASS**; natural BS completed success → subsequent PAPER completed success; M21 sole READY, M22 PAPER_ONLY, BE and LIVE off |
| P7.6 | **P7_S13_CLOSED** PR #1814; documentation closeout only, no new application deploy or automatic P7.7 |
| Known exclusions | Diagnostic historical corpus `6885 PASS / 136 FAIL / 6 SKIP` is *archive mixed-contract debt*, **not** the active 556-test gate. New natural SWING market outcome `NATURAL_PENDING` does not reopen already accepted code; Macro PARTIAL remains separately non-authoritative |

### Exact live VPS snapshot at 14:47 WIB

| Plane | Read-only result |
|---|---|
| Unified BS | active immutable `/opt/bottrade-spot/releases/e82dba912c4107e4db8b9bac3881c5035c913a5d`; timer `active/running`, service `activating/start` *at snapshot* (do not assert this in-progress cycle already finished) |
| M22 PAPER | same `e82dba...` immutable release, timer active/waiting, last oneshot success/exit0 |
| M23 Telegram | existing `spot-s8-telegram-notifier.service` active/running; current P7 mapping audit 894 with no duplicate message owners, separate one historical HAEDAL exception |
| M37 Web | symlink `web-primary4-readable-9933475e-20261031`, Web service/socket active; HTTP200, `ui.status=UPDATING` during writer overlap, source evaluated at `2026-10-31T07:46:48.137408Z`; Primary4 **4/4** no padding; cumulative READY count **304** (not current executable orders) |
| Extras | Sonar nested UI FRESH; Capital Rotation nested UI **STALE** despite outer FRESH, underlying source `2026-10-21T23:03:13Z`; M27 W44 operator macro `MW-2026-W44-OPERATOR-PARTIAL-v1` source_complete=false, roadmap PARTIAL; ETF last service SUCCESS not proof of current source completeness |
| Access | `be_connected=false`, Web decision/execution authority NONE; FAST1m observer flag=1, SWING 1W source flag=1; BE and LIVE never enabled by docs |
| Git checkout | GitHub main `9ccec7013bf04278de59b00c346dd4a66fd21bc9`; local `/home/bottrade-spot-sync` detached HEAD `f3190eec...`, six modified historical **documentation** paths, remote-tracking origin/main `5035bbf0...` stale. Do not `git reset`, relax root ACL, or conflate checkout with immutable release. |

**Operational interpretation:** P7.5 tested previous natural completed cycles and source parity. The above newer sampling of `activating` and Web `UPDATING` is a *point-in-time observation*, not a contradiction or failed regression. Do not convert HTTP200 to FRESH or stale/partial data into READY. Normal **one issue→existing-owner repair→targeted historical/current tests→exact-SHA prod deploy→functional/safety verify→Git docs** applies; future market natural outcome is separate `NATURAL_PENDING` unless a mandatory BE/LIVE safety gate requires it. No new service, shadow, timer, feeder, execution order, or strategy authority.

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

## P7/S13 P7.4 DISTRIBUTION PARITY SNAPSHOT — 31 OCTOBER 2026

A writer-quiescent snapshot proves exact current consumer parity without introducing a new owner. M21 cumulative READY feed count300 is copied byte-for-byte into M22 input. Distribution routing accounts for every READY row: 284 canonical PAPER signals, 6 explicit execution rejections, 10 trigger-only repeat episodes, zero unaccounted. Trigger-only remains a mutation of the existing PAPER owner card only: no second position, no additional capital, no second Telegram identity.

Current capital-active truth is five positions (4 OPEN + 1 PARTIAL_TP1_60). M37 returns exactly those five with exact signal/OID/GID/plan hash, lane, entry, invalidation, exit profile, target identity and PAPER accounting. M23 also matches those five exactly through broker-owned message/public-ID/plan-hash/lifecycle-signature parity. M37 historical replay correctly projects all nine persisted CLOSED_RUNNER rows.

One historical distribution boundary remains unresolved by design: HAEDAL owner `BSP-8d62c80c8921bcd682da1025` was post-cutover and has a public ID but its notifier journal never advanced from PREPARED to CONFIRMED. The broker is at-most-once and explicitly forbids retrying an uncertain send. Therefore current live parity is PASS while full historical Telegram parity remains outcome-uncertain pending operator reconciliation. M21/M22/M37 ownership and BE/LIVE boundaries remain unchanged.

---

## P7/S13 P7.3 SAFETY ACCEPTANCE — 31 OCTOBER 2026

Negative/safety regression is PASS without production runtime change. Identity/causality/risk and Runner guards, delivery ownership, Web fail-closed presentation and OS/live airgap total 123/123 PASS; critical spotlight 15/15 PASS. M21 remains sole READY owner; M22 remains PAPER_ONLY; M23/M37 remain consumers; M24/BE is disconnected.

Production snapshot showed PAPER active positions9 with zero duplicate symbol owners, lifecycle errors0 and no LIVE/BE mutation. Telegram had 893 mappings and no duplicate message owner. Web was HTTP200/FRESH, open_positions9, with explicit READ_ONLY service env. All inspected bottrade-execute units were inactive and no bottrade-execute process existed.

One test-only Web harness repair was needed because its isolated Node snippet did not define the existing `isCapitalActiveState()` helper now used by detail-plan safety. Production JS was already correct; no Web/runtime deploy occurred. Natural fail-closed evidence includes anti-chase entry-drift waits and TP1-consumed PAPER admission rejections without canonical plan mutation.

---

## P7/S13 P7.2 LANE ACCEPTANCE — 31 OCTOBER 2026

P7.2 confirms the canonical lane role map without creating new authority: FAST=15m bias/5m confirmation/1m precision, MEDIUM=4h/1h/15m, SWING=1w/1d/4h. FAST 1m cannot promote; MEDIUM requires 4h+1h; SWING requires closed 1d before fresh 4h and cannot be manufactured by strong 4h or 5m/15m precision alone.

Runner V2 exact e82d runtime rules remain lane-specific: FAST 5m/4h, MEDIUM 1h/same-WIB-day, SWING 4h+1d/30d. Cross-lane core tests 204/204 PASS and critical spotlight 10/10 PASS. Historical READY evidence contains FAST289/MEDIUM11/SWING0; PAPER has nine exact MEDIUM admissions and no SWING. SWING natural production is therefore NATURAL_PENDING while source/causal semantics pass.

P7.2 repaired only one stale test fixture that lacked mandatory causal structural resistance under the current P4/P5 target contract. No production code or runtime changed. A separate Web layout test still asserts the pre-localization English PAPER heading; it belongs to the Web owner and is not a lane defect.

---

## P7/S13 P7.1 REGRESSION STATUS — 31 OCTOBER 2026

P7.1 canonical end-to-end regression is PASS without runtime change. Source/functional regression 375/375 PASS; focused identity/fail-closed negative controls 44/44 PASS. Core M03→M22 source remains identical to immutable e82d relative to the P7.0 main; the separate current M37 adapter is the already-deployed 2c9 Web release.

Current authority remains M21 sole READY. Exact plan assembly is keyed by OID+GID and rejects qualification or MCID mismatch; current M21 reports no duplicate owner, no symbol-only, future, outcome or retrospective join. Production current READY sample resolved 10/10 at M22: 8 exact PAPER admissions, 2 explicit PAPER execution rejections (SPK/ENA TP1 already consumed), zero missing consumers. Admitted M22 identities preserve signal/OID/GID/plan hash. PAPER active positions8 matched Web open_positions8; Telegram existed only for admitted rows in the audited sample. No BE/LIVE path was opened.

Do not interpret latest upstream WAIT after an immutable READY as identity failure. M09/QIN/M19 JSONL is state-change telemetry and can omit refreshed MCIDs when semantic state is unchanged; P7 uses frozen decision-time plan + exact-binding code/tests + transition evidence. P7.2 remains responsible for lane-specific FAST/MEDIUM/SWING acceptance because P7.1 current READY evidence was FAST-only.

---

## P7/S13 P7.0 POINT-IN-TIME ARCHITECTURE FREEZE — 31 OCTOBER 2026 08:51 WIB

P7.0 audit-only baseline is frozen at 2026-10-31T01:51:43Z. Git main `246959ad41c19d1fec326bdc86e9bc064d445b2c`; effective BS/PAPER immutable release `e82dba912c4107e4db8b9bac3881c5035c913a5d`; Web release `runner-v2-parity-2c9ca009-20261031`. Deployed M20/M21/M22/SignalDev/scheduler bytes match e82d and deployed Web adapter matches source `2c9ca009bedc6c3f0dd83d71237c65e3f490ff41`. Git main is newer because later Web/docs commits are component-specific; source/runtime identity must be evaluated per component rather than assuming one global SHA.

Canonical owner chain for P7 is M03 data -> M04/M05/M07 discovery/sensors -> M08 exact Opportunity -> M09 causal context -> M10/M11 structure/stage -> M12 one canonical Lane -> M14 exact Generation -> M18 Entry -> M19 Qualification -> M20 Target/Exit -> M21 sole immutable READY -> M22 PAPER -> M23 Telegram/M37 Web read-only; M24 BE disconnected. Strategy/Profile remain UNPROMOTED; FAST1m observation is not READY; SWING remains 1W/1D/4H. Runner V2 60/20/20 and Session-2 Telegram/Web parity are current pre-P7 contracts.

At freeze BS timer was active and its sampled one-shot still activating; PAPER sampled one-shot exited0; notifier/Web were active. M21 schema3.1 current READY15/registry300; PAPER schema4.1 signals281, active positions8, errors0/PAPER_ONLY/no LIVE/no BE mutation. Web returned HTTP200/UPDATING because BS was writing. Source-health exceptions remain explicit: Capital Rotation nested STALE from 21 Oct, Macro PARTIAL, USDT.D quality IMMATURE on current contexts. No P7.0 runtime mutation or hidden repair occurred.

See `docs/operations/ENTRY_QUALITY_LANE_CONVERSION_V2_SESSION0_BASELINE_20261027.md` top P7.0 section for exact audit freeze and P7.1 gates. P7/S13 is still pending final regression; this section is baseline evidence only.

---

## CURRENT RUNNER V2 DISTRIBUTION PRODUCTION DELTA — 31 Oktober 2026

Runner core remains M20 -> M21 -> M22 with allocation TP1 60% / TP2 20% / Runner 20%; no authority moved into presentation. Current BS/PAPER executable release is `e82dba912c4107e4db8b9bac3881c5035c913a5d`. M23 Telegram remains the existing Signal Dev route and S8 broker: one public signal card, SEND once then EDIT. The Session-2 presentation revision `RUNNER_V2_PARITY_20261031` displays producer-owned Runner protection/source/TF/guard/deadline and close reason without independently deriving risk levels.

Production Telegram proof: five current broker-owned active cards retained exact message IDs 19841/19829/19830/19832/19842 and were refreshed through `EDIT_SIGNAL_DEV`; no new mapping was created (887 before and after). PAPER remained 4.1.0, lifecycle errors0, PAPER_ONLY, live_order_change=false, BE mutation=false. Current notifier stayed active/running with no restart. Future natural protection-ratchet presentation remains NATURAL_PENDING only; causal same-message ratchet tests PASS.

M37 Web consumes the same producer lifecycle. PR #1795 projects `runner_closed_at` into economic `CLOSED_RUNNER`; PR #1798 merge `2c9ca009bedc6c3f0dd83d71237c65e3f490ff41` marks producer observation state `RUNNER_CLOSED` terminal. The latter fixed an exact 8-row active-count mismatch. Actual read-model snapshot: producer/projected 278/278, active16, open positions6, UI FRESH; final production `/api/v3/live-root` HTTP200/FRESH. Active Web release: `runner-v2-parity-2c9ca009-20261031`.

Existing system boundaries remain unchanged: M21 sole READY; M22 PAPER lifecycle; M23/M37 presentation only; M24 BE disconnected. Existing BS/PAPER timers are active. Exact e82d BS cycle 02:11:16–02:18:51 CET completed success. **Runner V2 core and distribution are PASS_DEPLOY_VERIFIED. P7/S13 final system acceptance remains pending and is not implied by this closure.**

---

## CURRENT RUNNER V2 PRODUCTION DELTA — 31 Oktober 2026

M20 -> M21 -> M22 Runner core is now active from exact immutable release `7c84e05c132cfeb35cf2680918d16299f86ae20c` (PR #1794). The existing `STANDARD_60_20_20_REFERENCE_V1` allocation is unchanged: TP1 60%, TP2 20%, Runner 20%. After TP2 the old entry invalidation is retired for Runner management; TP2 is the initial floor; only fresh causal post-activation structure may ratchet LONG protection upward. Lane rules: FAST 5m / 4h max; MEDIUM 1h / same-WIB-day no overnight; SWING 4h with 1D guard / 30d max. TP3+ remain objectives only.

Production evidence: seven legacy FAST Runner positions were all overdue and migrated on first V2 PAPER processing to `CLOSED_RUNNER` / `RUNNER_MAX_HOLD_EXPIRED`; normalized realized fraction 1.0, remaining 0.0, immutable plan hash + TP history + original invalidation preserved. PAPER schema 4.1.0 lifecycle errors 0 and PAPER_ONLY. The exact BS cycle completed success/0; M20 2.1.0 and M21 3.1.0 produced V2 contracts, including natural RLCUSDT CANONICAL_READY with 5m/14400s Runner rule. BE/LIVE unchanged/disconnected.

Presentation is intentionally a separate boundary. PR #1795 merged the minimal Web compatibility projection for `CLOSED_RUNNER`, but production Web cutover did not pass acceptance and was rolled back. Current Web remains `master-v3-p6-71aff916-20261030`. Telegram retained existing message IDs and edited the seven closes, but new detailed Runner fields/labels are not yet implemented. Thus **core Runner lifecycle is deployed; Web/Telegram parity remains Session 2 OPEN**.

---

## CURRENT VERIFIED ARCHITECTURE — 31 Oktober 2026, 05:33 WIB (Master Plan V3 P1–P6)

**Verified baseline:** GitHub `main` `d153a4a3748ea3452b628206cbb3e469a3afdc36` (PR #1792). Read-only SentinelX VPS `vmi3305168` at **2026-10-30T22:33:26Z**. This section **supersedes the 30 October 05:47 WIB and older CURRENT snapshots** for effective release versions, canonical SWING roles, P2/P3 gate status, TP1 economics, exit lifecycle and Web presentation. Older snapshots are historical receipts; do not promote their superseded 4% gross/2R/FULL_TP1 defaults as present-day policy.

### Frozen system data flow / exact authority

~~~text
M03 existing Binance Spot public broker / closed-candle source (+ BTC/USDT.D)
 -> M04 Pure / M05 Fresh / M07 FAST -> M08 exact Opportunity+Episode
 -> M09 BTC+coin+RS context (M27 Macro optional/freshness gated)
 -> M10 closed-bar causal native structure -> M11 signed Stage
 -> M12 single current Lane -> M13 Thesis/Invalidation -> M14 Generation
 -> M18 Entry -> QIN existing lane-native roles + global arbitration
 -> M19 Final Qualification and execution/risk veto
 -> M20 causal structural line targets (first net >= 1% is TP1)
 -> M21 sole immutable canonical READY authority, new-plan 60/20/runner20
 -> M22 Signal Dev PAPER exact-price/fee/exposure lifecycle
 -> M23 Telegram single public ID SEND then EDIT + M37 Web read-only consumer
 -> M24 BE/live connection DISCONNECTED
~~~

**Identity/invariants:** exact OID+GID+MCID, causal candle cutoff, frozen entry/SL, immutable M21 plan hash, PAPER signal ID, Telegram public ID; no symbol-only reuse, hindsight, forced READY, new owner/service/timer/feeder/database, unauthorized order or cross-episode state. Strategy/Profile remain unpromoted. Every transfer fails closed on invalid identity/source age. **BE/LIVE remains explicitly separate**.

### Latest P1–P6 changes / status — no guesswork

| Phase / existing owner | Actual new contract and proof | Do not infer |
|---|---|---|
| **P1 SWING canonical** #1775/#1776 | **1W bias/regime -> 1D closed confirmation -> fresh 4H entry trigger after 1D**, inside existing native QIN/structure owner; 1W persisted bearish LH/LL may permit transition only after downside LL stops extending, no 1W economic stop. 4H then 1D structural invalidation remains; 225/225 targeted tests + natural new-release QIN/M19 PASS, original GTC structural risk 13.8826% remains veto. **P1 PASS_DEPLOY_VERIFIED** | Not “1W only OBS” for SWING anymore; no independent new signal owner. Exact next natural SWING not needed to repeat prior GTC acceptance on every release |
| **P2 FAST 1m** #1777 | Existing conditional 1m observation audited against DODO/BMT/NIL/TREE/OSMO/HUMA/SYN/LSK/ANIME/HAEDAL; valid 15m/5m parent rows 7; only 3/7 exact same-child 1m triggers, all later/more expensive than M19 anchor; negative OSMO resistance preserved. **P2 BLOCKED for canonical 1m promotion** | FAST 1m effective flag ON is **OBS ONLY**, no entry/READY override |
| **P3 multi-lane** #1778–#1780 | QIN stores non-authoritative FAST/MEDIUM/SWING native compatibility before existing global arbitration; TRX exact collision, 200 focused+134 downstream tests; bounded evidence independence **PASS**. | Three simultaneous downstream M19/READY independent owners are NO-GO under freeze/identity design. Global chosen lane remains single |
| **P4 PAPER economics** #1781–#1784 | **FINAL correction** supersedes interim 4% gross/2R hard floors. Existing M22 requires **net TP1 >=1.0%**, fees assumed BUY taker 0.1% + SELL taker 0.1%; `net = (TP1/current_entry)*(1 - sell_fee) - 1 - buy_fee`. At admission prefer valid current Binance Spot ask, fallback lastPrice when ask unavailable/invalid; retain positive entry drift <3%, invalidation, consumed TP1 checks. PAPER schema 3.0.0 supersedes intermediate 2.0.0. | Not fixed TP1 price, not 4% gross, not universal 2R hard floor; no authenticated commission API/new broker |
| **P5-A M20 targets** #1785/#1786 | Causal structural target lines, tick floor, first **net>=1%** line selected as TP1, skipped lower lines audited; higher structural lines remain TP2+ without percentage cap; no qualifying line -> `WAIT_TARGET_ECONOMICS`. M20 schema 1.6.0 | Never shift a target line to force economics |
| **P5-B M20/M21/PAPER exit** #1787/#1788 | **New canonical plans:** TP1 sells **60% of original filled qty**, TP2 **20%**, remaining **20% runner**; state OPEN -> PARTIAL_TP1_60 -> RUNNER_ACTIVE_20 -> exit only existing structural invalidation. TP3+ remain structural observations/objectives, **cannot sell runner**. No auto BE/trailing/stop widening. PAPER normalized original-quantity accounting and fee-aware contribution; same-symbol partial/runner remains capital owner. Historical immutable FULL_TP1 plans keep original lifecycle. M20 schema 2.0, M21 3.0, PAPER 4.0.0. Natural SHELLUSDT TP1/TP2/TP3 with runner preserved, focused regression 122 PASS. **P5 CLOSED** | 60/20/20 is for new plans only, not retroactive closed trades or executable BE orders |
| **P6 Web/Telegram parity** #1791/#1792 | Web recognizes `OPEN | PARTIAL_TP1_60 | RUNNER_ACTIVE_20` as active capital, excludes partial/runner from observation monitoring, projects persisted M22 `TP1_NET_OK` instead of obsolete Web 4%/2R, displays 60/20 residual and guards duplicate entry. Natural SHELL exact M21/PAPER/Telegram/Web parity, public `BS#900001051` Telegram message 19762 SEND + TP1/TP2/TP3 EDIT (single message). 63 focused positive/negative tests. **P6 CLOSED / WEB DEPLOYED** | Web has no READY, PAPER mutation or BE/LIVE authority |
| **Macro Web** #1789/#1790 | Existing M37 shows frozen pre-T0 macro predicted event **direction vs previous** and numeric range separately from verified M2 actual; direction/range accuracy scored independently, BTC BASE UP/DOWN/SIDEWAYS displayed only if frozen source supplied, else UNAVAILABLE. W44 empty forecast rows remain BELUM_BISA_DINILAI | No forecast after official actual; W44 partial cannot become COMPLETE from presentation changes |

**Remaining Master Plan:** P2 fast-1m canonical promotion **evidence insufficient/blocked**; P3 full concurrent multi-lane independent qualification **NO-GO** under freeze; P7 / S13 complete regression and final production acceptance **not yet evidenced** by PR #1792. Do not label whole V3 plan complete because P1/P4/P5/P6 closed. No creation of new “shadow” or service to simulate missing natural opportunity.

### Actual production as observed (non-secret)

| Component | Effective runtime / state |
|---|---|
| Unified BS | immutable `/opt/bottrade-spot/releases/54085c49d215f78fc253cf1271556c59698bc2a3`, active timer, service `activating/start` when sampled (not a completed PASS for that in-progress cycle) |
| M22 PAPER | same release `54085c49d215f78fc253cf1271556c59698bc2a3`, active timer, last oneshot success/exit0 |
| Telegram S8 | `spot-s8-telegram-notifier.service` active/running; no new telegram service |
| Web | `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/master-v3-p6-71aff916-20261030`, `fresh-rotation-web.service/.socket` active |
| Optional observers | `SPOT_V4_FAST_1M_SHADOW_ENABLED=1` observational; `SPOT_V4_SWING_1W_SHADOW_ENABLED=1` uses existing bounded QIN weekly source (SWING canonical roles now promoted, not a separate engine) |
| Web API | `/health` and `/api/v3/live-root` HTTP200/`ui.status=UPDATING` on natural BS writer overlap; latest completed source time `2026-10-30T22:31:47.925737Z`; `primary4 selected=4 eligible=4 empty=0 padding_weak=false`; cumulative `canonical_ready_count=284` **not** 284 currently tradable/live orders |
| Other sensors | Sonar `ui.status=FRESH`; Capital Rotation nested `ui.status=STALE`, source evaluated 2026-10-21T23:03:13Z even when top-level status says FRESH; Macro roadmap `PARTIAL`, W44 operator baseline `MW-2026-W44-OPERATOR-PARTIAL-v1` available but `source_complete=false`; ETF institutional last service success is **not** data-complete proof |
| BE/LIVE | `be_connected=false`, `decision_authority=NONE`, `execution_effect=NONE` in Web; PAPER != live funds |
| Git vs VPS | GitHub `main` `d153a4a3748ea3452b628206cbb3e469a3afdc36`; VPS checkout detached `f3190eec...` with six doc file local modifications (checkout NOT synchronized), remote-tracking origin/main `ff48c17e...` stale; these Git files are **not** the immutable BS or Web release. No destructive `git reset`/root repair or production restart for docs update |

**Verification policy:** `PASS_DEPLOY_VERIFIED` requires tested patch + exact executable deployed SHA + real current VPS function/safety verification + Git docs. Distinguish future natural outcome `NATURAL_PENDING` without blocking already-verified implementation; don't claim a market outcome/realized trade absent evidence. For reading source, prefer GitHub main; for operations, verify *effective* immutable release not untrusted checkout. Read AGENTS.md and canonical CHANGE_CONTROL.md. Binance Spot REST: [official market klines](https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market) and [rate limits](https://developers.binance.com/en/docs/products/spot/rest-api#limits); existing broker only, fail closed on 429/418.

---

## CURRENT — 30 October 2026 05:47 WIB, audited latest production and entry/lane/macro repairs

**Source distinction:** Git current main at start of change-control transaction `5f2b7c9a1d8dd4527ca5623599211c0d0ebce34e` (PR #1773), read-only SentinelX on VPS `vmi3305168` at 2026-10-29T22:47Z. Archived 27-Oct CURRENT paragraphs below are superseded for release, observer flags and outcome status, not rewritten. Sector ownership remains exactly one canonical decision owner (M21); 12 frozen groups, Strategy/Profile UNPROMOTED, BE disconnected.

### Current data/decision architecture

~~~text
Existing Binance Spot public-market broker/cache M03; source BTC, coin, USDT.D/Macro
 -> M04 Pure + M05 Fresh + M07 FAST sensors -> M08 one exact Opportunity/Episode
 -> M09 causal BTC+coin+RS Market Context (Macro M4 W44 optional/read-only PARTIAL)
 -> M10 native S/R + M11 signed Stage + M12 Lane and M13 thesis/invalidation
 -> M14 exact Generation -> M18 Entry -> existing QIN exact lane/compatibility
 -> M19 Qualification/risk -> M20 Target/Exit -> M21 only canonical READY
 -> M22 PAPER / M23 Telegram and M37 Web; BE M24 NOT CONNECTED
                 optional QIN/M19 research:
    FAST closed 1m OBS ONLY; SWING single closed 1W fetch at QIN,
    exact M19 packet reuse, 1W bias/1D confirmation/4H structure OBS ONLY.
~~~

**Never** turn reference 1W/1D/4H or 1m shadow evidence into entry/READY authority by documentation alone. Native risk, 15m/5m timing, actual frozen entry, M19 veto, anti-chase, BTC/RS and causal identity still required.

### Material 28–30 October repairs and status

| Owner/issue | Merged/source-backed evidence | Current scope/limit |
|---|---|---|
| M19/PAPER Entry Quality R1 #1744, #1745 | existing active-generation drift >=3% triggers WAIT_ANTI_CHASE; PAPER fill/admission independent failsafe; negative controls and historical actual DODO/SYN/LSK vs MTL replay | real market profit / future entry opportunity NOT claimed |
| M18 Entry Quality R2 #1748, #1749 | causal S4 resistance, S5 execution, S6 momentum bridge permits active Generation WAIT_RETEST only when all existing checks pass; previous immutable entry and downstream anti-chase retained | do not bypass wrong 15m/5m structure or M19 |
| M13 HUMA #1750, #1751 | fully recovered earlier M13 WAIT can reach new M14 Generation only with current closed-bar evidence; HUMA exact historical cases 5/5 PASS | never force M21 READY |
| M27/M9C forecast-first #1759–#1761 | candidate must include pre-T0 directions UP/DOWN/FLAT + numeric ranges, previous/consensus provenance and BTC BASE/BULL/BEAR; calendar-only invalid | W44 M1 frozen operator partial, source_complete=false; cannot backfill historical forecast or claim W45 provider complete |
| QIN/M19 SWING #1762–#1772 | 1W optional fetch moved to QIN (<=1 per cycle), exact M19 reuse without another fetch; 1W/1D/4H reference alignment in existing owner, local tests passed, BS runtime release `53cc0a33aa5aaa225c7cf01ba2945f20031a0207` | reference structure OBS ONLY, canonical SWING 1W bias/1D confirm/4H trigger NOT fully promoted. Risk veto remains in M19 |
| P1.1/P1.2 PR #1773 | exact natural 1W GTCUSDT source receipt **2026-10-29T11:48:57.819Z** already meets P1.1 (do not demand repeat each release); read-only point-in-time replay P1.2 PEPE/HAEDAL/OSMO/BMT/INIT/ERA/GTC complete | P1.3 contract reconciliation remains open. GTC 4H risk 13.8826% vs SWING cap remained WAIT, no forced signal |

**Active VPS:** BS SHA `53cc0a33aa5aaa225c7cf01ba2945f20031a0207`, BS timer active/service **activating at sample**; PAPER SHA `3ccb559b8dd3fe2dde2859841225300392c1115e` timer active/latest oneshot SUCCESS; Telegram notifier active. FAST 1m and SWING 1W effective flags **both ON as observational**. Existing Web symlink `web-macro-m2-t0-9d123b52-20261027`, /health and /api/v3/live-root HTTP200/FRESH, valid empty Primary-4 0/4, cumulative READY counter 221 *not* orderable live trades; `be_connected=false`. Sonar FRESH; Capital Rotation `ui.status=STALE` from 21 Oct despite old top-level FRESH; Macro roadmap PARTIAL and W44 current M1 `MW-2026-W44-OPERATOR-PARTIAL-v1` source incomplete. Institutional ETF Flow latest service success/0 but source completeness must be checked separately. **No code deploy or service restart in this documentation update.**

### Engineering completion definition — current owner directive

**PASS_DEPLOY_VERIFIED** for a repair: affected existing owner patch + focused current/historical causal + negative tests PASS, exact tested SHA installed on PROD, direct VPS source/service/function/safety and rollback acceptance PASS, existing Git docs updated. **Future natural event/outcome** may remain `NATURAL_PENDING` and is monitored through existing production services/ledgers **without delaying unrelated next issue**. Don't demand a new SWING candidate for each release if exact valid natural evidence (e.g. P1.1 GTC) already proves observation. But do not claim natural performance/strategy success until real evidence. A failed deploy, SHA parity, presently testable behavior or mandatory LIVE safety gate stays BLOCKED/ROLLBACK. Read AGENTS.md and docs/canonical/CHANGE_CONTROL.md for full conditions.

**Canonical SOP:** Library SOP-ANALISIS-CRYPTO-v2.1 (primary), v2.2 timing addendum; Weekly Macro SOP v1.4 forecast-first addendum for M27. [Official Binance Spot REST docs](https://developers.binance.com/en/docs/products/spot/rest-api): IP-weight, 429/418 and Retry-After; existing broker remains mandatory. Detailed 6-part Library snapshot: /BOTTRADE-SPOT/Arsitektur-2026-10-30.

---

## CURRENT architecture and VPS verification — 27 October 2026, 11:57 WIB

**Scope:** documentation-only consolidation after PR #1650. Source Git main baseline `81c70711c6cc4864547927cae33d457753b82375` (140 commits / 60 changed files since `11e66f8cb9...`); exact active service code and Web symlink verified with SentinelX on `vmi3305168` at 2026-10-27T04:57Z. Read this section ahead of earlier point-in-time CURRENT snapshots. Canonical sector owner and owner hard freeze remain unchanged.

### End-to-end current dependency topology

~~~text
M03 existing Binance public/UDS closed-candle market-data broker
  -> M04 Pure BS discovery (S8 workers 12) + M05 Fresh Rotation Top-10 (14)
  -> M07 FAST Strength / M25 Sonar-Micro freshness evidence (not READY)
  -> M08 persistent Unified Opportunity: exact Opportunity/Episode identity
  -> M09 Market Context: required BTC+coin+relative-strength
       <- M27 optional existing W44 operator Macro M4 PARTIAL read-only source
  -> M10 real closed 1D/4H/1H + 15m/5m structure
  -> M11 signed current Stage (24-hour current-vs-history bound)
  -> M12 canonical Lane FAST/MEDIUM/SWING; Strategy/Profile UNPROMOTED
  -> M14 Generation exact owner identity + history closure
  -> M18 Entry policy -> M19 exact qualification/risk
       -> optional post-M19 FAST closed 1m observation ON / SWING closed 1W OFF
  -> M20 Target/Exit -> M21 single canonical immutable READY
  -> M22 Signal Dev PAPER -> existing M23 Telegram notifier and M37 Web read models
  -> M24 BE handoff only after separate authorized cutover (still disconnected)
~~~

**Timestamps/identity:** `opportunity_id`, episode, `market_context_id`, `generation_id`, birth cutoff, plan hash, PAPER signal and Telegram public ID are distinct. No symbol-only binding, current Stage from expired signed receipt, future candle, outcome promotion, strategy/profile auto-promotion, duplicate READY/PAPER owner or LIVE order.

### Latest deployed changes and acceptance boundaries (26–27 Oct)

| Existing owner | Accepted change/receipt | Limitation |
|---|---|---|
| M08/M09/M10 | Exact current opportunity first-seen and lifecycle projection, causal BTC/coin/RS, real 1D/4H/1H HTF structure; historical Stage/READY kept separate | M10 universal 1m/1W structure remains unavailable; do not derive HH/HL from returns |
| M11 | PR #1699/#1700 adaptive Native WATCH Stage sampling 5–8 current Opportunities per cycle, old legacy=5; verified 68/68 seen within twelve cycles, sample 194.131s | Sampling is coverage, not a signed Stage transition or READY |
| M14 | PR #1678 exact Opportunity-owned Generation schema 1.6 and `GENERATION_OWNERSHIP_ENDED` history-only when Opportunity exits | Historical Generations and READY are never resurrected |
| M36 | PR #1693 stagger V1; attempted Pure 14-worker experiment rolled back #1697; timer recovered #1698; PR #1709 stagger **V2** on same parent | V2 Pure pre-heavy trigger 5.5m, Fresh proactive 3m; normal 12m; Pure12/Fresh14. Natural heavy 284.238s PASS, subsequent FAST-enabled heavy 321.632s: universal strict <300s not proven |
| M19/M37 | PR #1703 reverted #1704 for violating existing-only governance (new runtime modules); PR #1705 refolded into existing M19/M10/M37 files, PR #1707 budget and #1709 cadence accepted | Combined optional <=3 GET klines (FAST1m max2, SWING1W max1); 429/418 fail closed; no M19 timeout increase |
| M19 FAST1m | PR #1711 observed SOLVUSDT with exact FAST lane, closed 1m, status `PASS_OBSERVATION_ONLY`, `WAIT_1M_MICRO_BREAKOUT`, projected M37 `EXACT_CURRENT_OBSERVATIONAL` | Effective `SPOT_V4_FAST_1M_SHADOW_ENABLED=1` DEV only; does not change Entry, Qualification or READY |
| M19 SWING1W | PR #1712 audit: historic SWING 42 M19 events (OSMO), one old research-qualified; current natural M19 sample FAST2/SWING0, no lane-rule regression | Effective `SPOT_V4_SWING_1W_SHADOW_ENABLED=0`; wait natural exact current SWING before optional observer, no synthetic lane |
| M22/M23 Telegram | PR #1685–#1687 existing S8 Canonical Signal Dev PAPER→notifier activation, cutover watermark forbids historic backfill; old 703 mappings untouched | Notifier armed/active, no claim historical messages were sent, no BE |
| M37/M39 | M37 lifecycle radar exact Stage/current Generation, Web coherence PR #1690 against M08/M10/M14/M18/M19/M21 and <=600s last-completed grace | Web reads `UPDATING` during BS writer cycle; Primary-4 current 0/4 with weak padding false; Web has no decision authority |
| M09/M27 Macro | Current W44 operator partial baseline `MW-2026-W44-OPERATOR-PARTIAL-v1` now observed via live-root | `AVAILABLE` but `source_complete=false`, `MACRO_CALENDAR_PARTIAL`; historical M9B W44 full-source WAIT_SOURCE should not be confused with this authorized partial operator M1 |

### Actual runtime/API snapshot at 27 Oct 11:57 WIB

- Git main `81c70711c6cc4864547927cae33d457753b82375`; **deployed BS executable** `/opt/bottrade-spot/releases/8e5ad3e782005fdac351fb6912be377aabf8eb12/`; **Web release** `web-m37-inplace-4ae15ca3-20261027`; **PAPER executable** `7b4630fb10839b8288270e72a276db5aa777138b`. Historical RC1.1 `SOURCE_GIT_SHA=851e6ed...` is not the active BS SHA.
- BS timer active, service `activating/start` at sample; PAPER timer active, latest PAPER service successful. Existing `spot-s8-telegram-notifier.service` active/running (Signal Dev retains private/AF_UNIX boundary).
- `/health` HTTP200 **UPDATING**; `/api/v3/live-root` HTTP200 `ui.status=UPDATING`, `decision_authority=NONE`, `execution_effect=NONE`, `be_connected=false`; Primary-4 `selected_count=0`/four EMPTY without padding. Root `canonical_ready_count=112` is aggregate read-model count, NOT 112 orderable trades.
- Sonar API HTTP200/FRESH sample, source 66 rows; Micro writer was still `activating` at sample. Capital Rotation API HTTP200 but **ui.status=STALE** from Oct21. ETF institutional-flow oneshot still **failed/exit1**; Macro roadmap API PARTIAL, W44 M4 operator baseline AVAILABLE/incomplete.
- Runtime direct-dev UDS broker != complete hostwide G1B production IP attestation. Historical global governor HOLD services inactive and not mandatory active architecture.

### Binance/SOP and historical-state safety

Official [Spot REST documentation](https://developers.binance.com/en/docs/products/spot/rest-api) confirms IP-wide weight tracking, 429/418 and Retry-After behavior. Existing Spot public klines remain documented in [Spot Market API](https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market). This audit does **not** modify an endpoint, request weight, rate pacing, credentials, or any runtime file. SOP-ANALISIS-CRYPTO-v2.1 remains main; timing addendum v2.2 observational. Detailed source receipts: `docs/operations/SPOT_V4_M37_S5_GOVERNANCE_ROLLBACK_20261027.md`, `...S6_INPLACE_EXISTING_OWNER...`, `...S7_BROKER_BUDGET...`, `...S8_FAST_ACTIVATION_STAGGER_REPAIR...`, `...S9_FAST_1M_ACCEPTANCE...`, `...S10_SWING_LANE_AUDIT...`. Full six-part audit in user Library `/BOTTRADE-SPOT/Arsitektur-2026-10-27/`.

---

## CURRENT M11 adaptive signed-stage coverage — 27 October 2026

Status: PASS_M11_ADAPTIVE_CAUSAL_COVERAGE_DEPLOYED.

PR #1699 / merge 71b1c5f4f5f5d4c35106d616a27a9cec5134c208 keeps the existing eight-stage taxonomy and M11 owner, but changes S8 Native WATCH sampling from a fixed five rows to an adaptive bounded 5-8 rows per five-minute Unified BS cycle. Legacy/non-native behavior remains exactly five.

The active-Generation and other exact-current cohorts are independently sized for a twelve-cycle target revisit window. Current proof using exact deployed code covered 68/68 eligible Opportunities within twelve cycles, with the last first visit at cycle index 9, approximately 50 minutes. This is observation coverage only; Stage remains unavailable unless a causal signed transition exists.

A fixed 12-row prototype was rejected after an approximately 41-second copy-state benchmark. The adaptive design checked six rows in approximately 26 seconds on copied state and found one valid INITUSDT PRE_GAINER receipt without mutating production state.

Natural production acceptance on release 71b1c5f4f5f5d4c35106d616a27a9cec5134c208: 7 rows checked, 0 signed Stage receipts because no selected row had a new causal transition, Unified BS wall 194.131 seconds, M21 about 188.869 seconds, exit 0/SUCCESS, timer active/enabled. No M19/M21/Primary-4/Telegram/PAPER/BE/LIVE semantics changed.

---

## CURRENT M36 timer recovery after cadence rollback — 27 October 2026

Status: PASS_TIMER_RESTORED_STEADY_CADENCE_RECOVERED.

After the bounded Pure 12->14 worker experiment was rolled back at merge 54ea2be55a93ea8ca22b1df7877690e52b760724, the existing Unified BS timer remained enabled but had been manually stopped during the acceptance workflow. The service itself had last exited 0/SUCCESS.

Operational recovery:
- no unit file or schedule change;
- existing spot-v4-unified-bs-v1.timer was started again;
- timer state is active/enabled;
- runtime remains exact rollback release 54ea2be55a93ea8ca22b1df7877690e52b760724;
- Pure workers remain 12, Fresh workers 14, public broker MAX_ACTIVE 16;
- cadence stagger policy PURE_NEAR_STALE_REFRESH_FRESH_EARLY_V1 remains active.

The first catch-up cycle after roughly 49 minutes of timer downtime was intentionally not treated as steady-state cadence acceptance: both Pure and Fresh were more than one freshness horizon stale and both required full refresh. It completed in 478.431s.

The immediately following natural cycle completed in 127.659s, with M21 evaluated about 121.65s after service start. Pure was TRACKER_FRESH at 3.224m and Fresh was SNAPSHOT_FRESH at 1.913m.

The previously accepted heavy-Pure stagger cycle remains the strict worst-case reference: M21 about 303.629s / full service 309.242s. This leaves a small strict <300s heavy-cycle debt, but the operational blocker and Pure+Fresh collision are closed. The 14-worker experiment is not to be repeated without new evidence; it worsened observed Pure scanner wall time from 153.854s to 203.310s.

Next business focus returns to M11 signed current-stage coverage, then M10 1W structural coverage, then conditional closed-1m FAST micro-trigger work.

---

## CURRENT M36 discovery refresh stagger — 26 October 2026

Status: PASS_COLLISION_REMOVED_CADENCE_TARGET_PARTIAL.

PR #1693 / merge c31b8a8bdf504341c3d296050abce358ef0f744d changes only the existing Unified BS parent scheduler behavior. No service, timer, scanner, worker count, market broker, READY owner or trading authority was added.

Runtime evidence identified a repeatable heavy-cycle collision: Pure Discovery and Fresh Rotation each use a 12-minute freshness window and were executed serially before M08. One collision cycle took 6m15.612s. In another observed cycle Pure refreshed from age 16.666m, then stale Fresh at age 18.779m attempted a second heavy scan and failed closed on an exchangeInfo UDS timeout.

The S8-only repair phase-shifts the existing Fresh Rotation refresh:
- normal Fresh maximum age remains 12 minutes;
- when Pure is PASS, was not refreshed in the current cycle, and is age 9–12 minutes, Fresh is invoked with a temporary conservative maximum age of 8 minutes;
- Fresh at <=8 minutes performs no scan;
- Fresh >8 minutes refreshes one cycle before Pure is expected to become heavy;
- after Pure refreshes, Fresh returns to the normal 12-minute maximum age.

This tightens freshness only. It never extends accepted source age, never changes coverage/admission semantics, and does not parallelize the two heavy scanners.

Natural acceptance after a one-time existing-wrapper bootstrap:
- Pure heavy refresh: PASS, age 16.714m -> near zero;
- Fresh in the same heavy cycle: PASS / SNAPSHOT_FRESH at age 2.774m, no second heavy scan;
- no HTTP 429/418 observed;
- full heavy cycle improved from 375.612s to 309.242s (66.370s / about 17.67%);
- M21 evaluated at approximately 303.629s from service start.

Therefore the serial heavy-refresh collision is fixed, but strict sub-300-second heavy-cycle cadence is NOT yet closed. Residual debt is approximately 3.6s at M21 / 9.2s at full service wall time. Pure remains 12 workers and the public-market broker remains MAX_ACTIVE=16.

---

## CURRENT M36 presentation cycle coherence — 26 October 2026

Status: PASS_M36_PRESENTATION_CYCLE_COHERENCE_DEPLOYED.

Unified BS writers remain sequential and unchanged. The Web presentation now refuses to commit a new producer fingerprint while the canonical cycle is only partially published.

Coherence boundary:
- discovery-side: Pure Discovery, Fresh Rotation, Fast Strength, then M08 Opportunity;
- downstream: M10 Invalidation/Structure, M14 Generation, M18 Entry Policy, M19 Qualification, M21 Canonical READY.

Rules:
- if discovery inputs advance ahead of M08, Web keeps the last completed canonical snapshot;
- if M08 advances while any M10/M14/M18/M19/M21 timestamp remains older than M08, Web keeps the last completed canonical snapshot;
- the existing 600-second commit grace applies;
- with no completed cache, presentation fails closed as CANONICAL_CYCLE_IN_PROGRESS;
- this is presentation-only: decision authority and execution effect remain NONE.

Implementation PR #1690, runtime Web release web-m36-coherence-5fd40ed9-20261026.

Cadence itself is not declared fixed. Audit isolated the intermittent >5-minute cycles to stale-refresh cycles where Pure Discovery and Fresh Rotation both refresh serially before M08. An observed slow cycle was 6m15.612s; the following cycle with fresh discovery sources was 2m12.360s. Scanner concurrency/rate-budget optimization remains separate work.

---

## CURRENT Sesi 11 four-coin regression — 26 October 2026

**Status:** PASS_S11_FOUR_COIN_NEGATIVE_CONTROLS_NO_PRODUCTION_CHANGE.

Sesi 11 closes the roadmap regression for TREE/BMT/DODO/ERA without changing production selection, M18/M19 qualification, M21 READY, Telegram, PAPER, BE, or LIVE behavior.

- TREE remains the large-move false-negative control: later price expansion does not retroactively convert causal WAIT/structural blockers into READY, and extended/rank-1 evidence cannot fill Primary-4.
- BMT historical exact qualification remains a positive control, while a historical READY without a current Opportunity stays HISTORY_ONLY and cannot be symbol-only rebound.
- DODO historical exact qualifications remain positive controls; old external/Sonar evidence cannot bind to a different current Opportunity.
- ERA old exact READY remains valid only for its old Opportunity/Generation. The later exact episode remains independent and WAIT_RETEST is not bypassed because price subsequently expanded.
- Negative controls cover Sonar BUY without valid breakout, transient RS, stale source, incomplete/false breakout, same-symbol new Opportunity, historical READY with current WAIT, extended high-rank candidate, and HTF-bearish/LTF-bounce with structural-reset blocker.
- Exact merged regression suite: 172 PASS. PR #1688 / merge 8c92a2518fbd9ad2bf31fd1661ee5a201569ce97 adds tests only; production runtime files changed = 0.

Historical outcomes are diagnostic only. Future bars/outcomes are not input to decision helpers.

---

## CURRENT Sesi 10 Telegram canonical cutover — 26 October 2026

**Status:** PASS_TELEGRAM_CANONICAL_CUTOVER_ARMED_NO_BACKFILL.

Sesi 10 restores canonical Signal Dev Telegram delivery in S8 while preserving the already deployed Telegram presentation contract byte-for-byte.

- READY authority remains SPOT_V4_CANONICAL_BS_PLAN_READY_V1.
- Telegram consumer remains SPOT_V4_CANONICAL_SIGNAL_DEV_PAPER_V1; no new READY owner, sender plane, service, or timer was introduced.
- Existing presentation remains CANONICAL_BS_SIGNAL_DEV_LIFECYCLE_SEMANTICS_V3: Indonesian Signal Dev wording, BS#..., FAST/MEDIUM/SWING lane labels, Entry plan, Invalid/SL, targets, BTC/USDT.D/RS block, PAPER status, and lifecycle edit-in-place.
- _dev_lifecycle_labels, _apply_dev_lifecycle_labels, _dev_text, and telegram_presentation_v2.py were not changed.
- Existing S8 notifier broker is enabled as the only Telegram network egress. Signal Dev stays private-network/AF_UNIX and does not receive the bot token.
- Cutover watermark blocks historical backfill. A first-time S8 send requires both canonical READY timestamp and PAPER admission timestamp after cutover. Legacy Telegram mappings are not adopted by the new broker.
- Natural cutover created baseline 93 PAPER signals with historical_backfill=false; existing 703 historical message mappings remained untouched; notifier journal remained zero bytes during acceptance because no new post-cutover canonical READY appeared.
- M21 consumer state now publishes PAPER/Telegram connected to the canonical Signal Dev owner; BE remains disconnected.
- Runtime release: 7b4630fb10839b8288270e72a276db5aa777138b.

---

## CURRENT Primary-4 regression — 26 October 2026, Sesi 9

**Status:** PASS_PRIMARY4_REGRESSION_ONLY_NO_SELECTOR_CHANGE.

Sesi 9 did not redesign or modify M37 Primary-4 selection. The deployed selector remains M37_PRIMARY4_TRADEABILITY_V1 with EXACT_CURRENT_M19_TRADEABILITY_LEXICOGRAPHIC_NO_SCORE, padding_weak_candidates=false, and maximum four slots.

Regression locks the current contract:
- generic WATCH, HISTORY_ONLY, STALE_OR_SUPERSEDED, unavailable M19 and exact no-active-generation M19 WAIT do not fill slots;
- only canonical READY, exact M19 qualified NEAR_ENTRY, and exact reclaim REENTRY are eligible;
- 0/4 is valid and empty slots are preserved;
- rank/pump evidence is only a tie-breaker after tradeability and cannot promote an extended candidate.

Production selector source hash remained unchanged at 6d9dd202e78b15090e14f2cfb0002cf8ffce54930e43e1874cd03835394ce1d0. Runtime verification found 68 WATCH rows with 0 selected, 20 HISTORY_ONLY with 0 selected, 28 M19-unavailable rows with 0 selected, and one eligible READY (POWRUSDT) occupying slot 1 while slots 2–4 stayed empty.

---

## CURRENT M37 lifecycle radar — 26 October 2026, Sesi 8

**Status:** PASS_M37_LIFECYCLE_RADAR_DEPLOYED_VERIFIED. M37 remains presentation/read-model authority only (decision_authority=NONE, execution_effect=NONE). Production Web release is web-m37-lifecycle-radar-30f393db-20261026, exact implementation merge 30f393dbe483c3bccbc09d0f6cfa8af1280c28e9.

- M08 first_seen_scope=CURRENT_OPPORTUNITY_EPISODE and per-source first-seen anchors are preserved instead of collapsed to a legacy label.
- Every M37 row now carries the lifecycle radar surfaces needed by the operator: source membership, Opportunity/Episode, Swing 1W/1D/4H, Intraday 4H/1H/15M, FAST 15M/5M/1M, S/R and breakout/retest, Sonar internal/external plus freshness, exact-opportunity observational RS vs BTC, M11 Stage, M19 current qualification, READY, freshness/as-of, WHY/BLOCKER/NEXT.
- 1W and 1M structure remain explicit UNAVAILABLE while M10 does not publish those structure owners; M37 does not synthesize them.
- Exact M19 WAIT_ENTRY_POLICY with no active Generation is now surfaced as EXACT_CURRENT_M19_WAIT_NO_ACTIVE_GENERATION, distinct from generation-bound M19 qualification and therefore not Primary-4 eligible.
- Historical Stage/READY evidence is placed in history_timeline with historical_only=true; old Opportunity READY cannot become current confirmation.
- Primary-4 selector functions are byte-identical to the pre-Sesi-8 source. Production slots were identical before/after cutover: POWRUSDT READY in slot 1; slots 2–4 empty.

---

## CURRENT M18/M19 causal qualification replay — 26 October 2026, Sesi 7

**Status:** PASS_M18_M19_CAUSAL_QUALIFICATION_REPLAY_NO_CODE_CHANGE. Effective Unified BS release remains bacb0e8b3e4a94a6962af3e7d6d9beb64dde08cf; no source, service, timer, threshold, M19 or M21 authority change was made. Full evidence: [26 Oct runtime verification — Sesi 7](operations/BOTTRADE_SPOT_ARCHITECTURE_RUNTIME_VERIFY_20261026.md#sesi-7-m18m19-qualification-replay--26-october-2026).

- **ERA prior exact signal existed:** old exact episode UO-bd74... / UG-d0ec... reached M19 FAST qualification at 22:57:20 WIB 25 Oct and M21 CANONICAL_READY four seconds later. From causal price 0.0756 to the 26 Oct local 0.1001 high was +32.41%. That READY is valid history only after the later episode reset.
- **ERA new episode did not qualify:** new UO-711ca... / UG-6ae2... initialized around 07:10:51 WIB. M18 was initially WAIT_RETEST, became briefly ENTRYABLE at 07:21:15, but M19 evidence at 07:21:16 had no reviewable lane from closed bars (5m cutoff 07:19:59, 15m cutoff 07:14:59). At 07:22:41 M19 remained WAIT_LANE_EVIDENCE / CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE.
- **Independent resistance replay agrees with WAIT:** at 07:20, nearest 15m resistance was 0.0800989–0.0809174 with only ~1.135% room from closed-5m price 0.0792 and gate WAIT_RESISTANCE_REJECTION_RECLAIM. Around 07:29, room was ~0.1115% and the new role-reversal support was ROLE_REVERSAL_TOO_NEW; gate WAIT_BREAKOUT_ACCEPTANCE.
- **Outcome-vs-policy distinction:** ERA's 07:22 WAIT was followed by +25.91% to local high and TREE representative WAIT by +77.35% in 24h, so they are outcome false-negatives. They are **not automatically policy defects**: both had causal blockers at decision time. No hindsight threshold relaxation was applied.
- **Controls:** DODO retained ledger contains five M19-qualified FAST events; representative first qualification reached +4.79% in 24h. BMT retained ledger contains one M19-qualified FAST event; representative qualification reached +30.70% in 24h. TREE has 27 M18-entryable events but zero M19-qualified events; exact M19 evidence exists and progressed from no reviewable lane to later execution/resistance blockers, so an M19 availability/identity defect is not proven.
- **Current availability:** M18 and M19 publish exact rows for ERA/DODO/TREE/BMT. Current rows are fail-closed because Phase5 is not entryable, not because M19 is missing. Historical periods with no exact Opportunity are never force-qualified.
- **QA:** 170 focused M14/M18/M19/lane-timing tests PASS. A broader batch produced 178 PASS and six pre-existing Phase7/Phase8 target-level fixture failures; those are downstream/out of Sesi-7 scope.
- **Authority:** M21 remains the single active READY owner SPOT_V4_CANONICAL_BS_PLAN_READY_V1, duplicate owner false. Web remains FRESH.

---

## CURRENT M14 exact Generation ownership / historical closure — 26 October 2026, Sesi 6

**Status:** `PASS_M14_EXACT_GENERATION_OWNERSHIP`. Source PR #1678 merged and deployed as exact immutable release `bacb0e8b3e4a94a6962af3e7d6d9beb64dde08cf`. Full evidence: [26 Oct runtime verification — Sesi 6](operations/BOTTRADE_SPOT_ARCHITECTURE_RUNTIME_VERIFY_20261026.md#sesi-6-m14-generation--rearm-integrity--26-october-2026).

- **Root cause:** current M14 already joined prior lifecycle by exact `opportunity_id`, so no current symbol-only Generation reuse was found. The defect was historical closure: `classify_generation_changes()` only iterated current rows, so an `ACTIVE_RESEARCH` Generation could disappear together with its owning Opportunity without an explicit ownership-ended event. Audit found 1,388 pre-patch historical event tails with this ambiguous shape.
- **Repair:** M14 schema `1.6.0`; every newly created Generation freezes `owner_opportunity_id`, birth `market_context_id`, birth invalidation ID, and birth market-data cutoff. Declared owner mismatch fails closed with `PHASE4_PRIOR_GENERATION_OWNER_MISMATCH`. Registry publishes `generation_ownership_policy=EXACT_OPPORTUNITY_ID_V1` and `cross_opportunity_generation_reuse=false`.
- **Closure semantics:** when an active Generation's exact Opportunity leaves current state, future cycles emit additive `GENERATION_OWNERSHIP_ENDED`, `HISTORICAL_ONLY`, reason `OPPORTUNITY_NOT_CURRENT`. This records ownership end only; it does not invent thesis/price invalidation and does not rewrite the old ledger.
- **No retroactive fabrication:** the 1,388 historical tails remain immutable historical records. They must not be interpreted as current active Generation merely because their last pre-repair event said `GENERATION_ACTIVE_RESEARCH`.
- **QA:** M14 unit 25 PASS; relevant backend regression 92 PASS; Sonar/canonical-chain unaffected subset 6 PASS. Three downstream Phase8 READY-chain assertions fail identically on pre-patch `fc0fd434...` and remain out of Sesi 6 scope.
- **Production:** two natural post-cutover timer cycles completed successfully from exact `bacb0e8b...`. M14 schema 1.6.0 showed 66 exact current Opportunities with M08↔M14 ID-set parity 66/66 and zero symbol mismatch. Web `/health` and `/api/v3/live-root` were HTTP 200/FRESH and live-root reports the exact `bacb0e8b...` spot root.
- **Fixtures at acceptance:** ERA `UO-cef1...` WAIT_GEOMETRY, DODO `UO-39dc...` THESIS_INVALIDATED_RESEARCH, TREE `UO-9a42...` WAIT_GEOMETRY, BMT `UO-2aba...` WAIT_GEOMETRY; none had an active Generation at the final acceptance snapshot. No historical READY/Generation was borrowed.
- **Authority unchanged:** no rearm threshold, retest, anti-chase, M19/M21, READY, PAPER, Telegram, BE or LIVE authority change.

---

## CURRENT M09 pre-breakout RS/Market Context replay — 26 October 2026, ~14:03–14:14 WIB

**Status:** `PASS_M09_CAUSAL_RS_REPLAY_EVIDENCE_ONLY_NO_CODE_CHANGE`. Unified BS producer remains exact release `fc0fd4346e7f7e1e0b02c395687b2f163fc2b124`; Sesi 5 is a read-only replay/audit and documentation closeout. Full evidence: [26 Oct runtime verification — Sesi 5](operations/BOTTRADE_SPOT_ARCHITECTURE_RUNTIME_VERIFY_20261026.md#sesi-5-m09-rsmarket-context-replay-pra-breakout--26-october-2026-14031414-wib).

- **M09 causal contract verified:** `SPOT_V4_UNIFIED_MARKET_CONTEXT_V1/1.7.0` reconstructs BTC/coin returns and RS from closed Spot candles at an explicit as-of, uses only USDT.D samples at/before that boundary, emits exact `market_context_id`, and keeps `future_source_read=false`, `outcome_source_read=false`, `retrospective_join=false`.
- **ERA movement boundary:** Binance Spot 15m shows the expansion candle starting `2026-10-26T00:15:00Z` (07:15 WIB), O/H/L/C `0.0789/0.0849/0.0787/0.0838`. This retrospective boundary locates the move only; replay features never read future/open bars.
- **Counter-BTC evidence existed early but was not continuous:** at 06:45 WIB ERA had BTC 1H `-0.6098%`, ERA 1H `+0.5051%`, RS1H `+1.1149pp`, RS4H `+0.4240pp`, RS24H `+1.6082pp`, USDT.D 1H UP and BTC stress WEAK. At 07:10 WIB, five minutes before expansion, the newly reset ERA episode had RS1H `-1.2693pp` and was UNDERPERFORMING. By 07:29 WIB closed-5m evidence showed RS1H `+1.4490pp`, RS4H `+3.3309pp`, and counter-market leadership again.
- **Exact episode boundary matters:** ERA reset from `UO-c0f2860c85d3f52628dd` to `UO-711ca3ba3ee7d11ee38b` at `2026-10-26T00:10:15.373104Z`. Therefore the strong 06:30/06:45 evidence is valid historical causal evidence but cannot be symbol-only transferred into the new episode/current generation.
- **Controls at 06:30 WIB under the same BTC_WEAK + USDT.D-rising environment:** ERA RS1H `+0.535pp`; TREE `+1.348pp`; DODO `-11.883pp`; BMT `-2.209pp`. This rejects any claim that the market regime alone mechanically creates an outperformance label.
- **BTC structure ownership:** M09 owns BTC returns/stress, not HH/HL/BOS structure. Existing M10 owner `SPOT_V4_NATIVE_HTF_STRUCTURE_V1` was replayed separately and causally: at 07:10 WIB BTC 1H was BULLISH LH/HL with bullish CHOCH, while 4H was BEARISH LH/LL and 1D BEARISH HH/LL. No structure was synthesized inside M09.
- **Authority:** RS/market-pressure resilience remains evidence/ranking annotation only (`decision_authority=NONE`, `hard_gate=false`, `used_for_decision=false`); USDT.D remains `NOT_APPLIED_TELEMETRY_ONLY_V1`. No BUY/READY authority was added.
- **QA/runtime:** 48 focused M09/causal-context/USDT.D/resilience tests PASS. Current M09 sample at close had 72/72 complete contexts; Web FRESH; no code, producer, service, timer, READY, PAPER, Telegram, BE or LIVE mutation.

---

## CURRENT M11 current/history lifecycle repair — 26 October 2026, ~13:00 WIB

**Git repair:** PR #1675 exact merge `562aa80352506482fb2ed6aef872fdf2e2c0281d`. **Unified BS producer remains:** `fc0fd4346e7f7e1e0b02c395687b2f163fc2b124`; Sesi 4 changed only the existing M37/Web read model for M11 current-vs-history semantics.

- **Old provenance defect did not recur:** signed M11 ledger is `VERIFIED`, preflight is `READ_ONLY_INTEGRITY_PASS`, and current owner cycle remains `PASS_RESEARCH_STAGE_RECEIPT_CYCLE`. Final ledger: 40 signed receipts (`PRE_GAINER=37`, `EARLY_IGNITION=3`), 3 transition receipts and 3 verified context rollovers.
- **Actual defect:** M37 could present an exact Opportunity+episode receipt as current Stage with no age bound. Existing M11 producer continuation allows a prior signed receipt for at most 24h.
- **Repair:** valid receipts remain historical evidence, but only age `<=86400s` can attest current Stage. Older exact-episode receipts become `STALE_CURRENT_OPPORTUNITY_EPISODE_SIGNED_M11`; missing current-episode receipt becomes `UNAVAILABLE_NO_SIGNED_M11_STAGE_CURRENT_EPISODE`; no current Opportunity becomes `UNAVAILABLE_NO_CURRENT_OPPORTUNITY`.
- **Fixtures:** TREE episode 15, DODO episode 9 and ERA episode 13 have current exact Opportunities but no signed M11 receipt for those episodes, so current Stage remains fail-closed. BMT has no current Opportunity and no signed M11 Stage receipt. DODO old episode-2 PRE_GAINER remains history only.
- **Controls:** POWR signed PRE_GAINER older than 24h is now STALE-current with history retained; AIGENSYN recent signed PRE_GAINER remains exact-current.
- **Lifecycle contract:** regression covers `PRE_GAINER → EARLY_IGNITION → ACTIVE_MOVER → HEALTHY_PULLBACK → SECOND_LEG_REACCELERATION → POST_EXPANSION → POST_EXPANSION_REJECTION` plus `FAILED_IGNITION`. Production ledger currently proves only PRE_GAINER/EARLY_IGNITION; other labels are regression coverage, not live claims.
- **Safety:** no M11 producer, BS service/timer, M19/M21, Primary-4, READY, PAPER, Telegram, BE or LIVE authority change.

---

## CURRENT M10 HTF/LTF structure projection — 26 October 2026, ~12:36 WIB

**Git repair:** PR #1670 exact merge `fc0fd4346e7f7e1e0b02c395687b2f163fc2b124`. **Effective Unified BS runtime:** the same immutable release. The first natural timer-launched cycle completed `status=0/SUCCESS`; M10 published schema `1.5.0` with 67/67 current opportunities carrying complete existing-owned 1D/4H/1H structure. Full evidence: [26 Oct runtime verification — Sesi 3](operations/BOTTRADE_SPOT_ARCHITECTURE_RUNTIME_VERIFY_20261026.md#sesi-3-m10-htfltf-structure-projection--26-october-2026-12301236-wib).

- **Root cause:** existing M10 already owned causal HTF structure through `SPOT_V4_NATIVE_HTF_STRUCTURE_V1`, but `SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1` only published 15M/5M to the exact-current read model. M37 therefore displayed 1D/4H/1H as unavailable despite valid owner evidence.
- **Current M10 contract:** 1D/4H/1H come from existing native HTF owner; 15M/5M remain existing M10 LTF; each AVAILABLE timeframe includes closed-bar cutoff, HH/HL/LH/LL, bias, BOS/CHoCH event and existing S/R provenance. 1W and 1M remain explicit `UNAVAILABLE` because M10 has no existing producer for them; returns are never promoted into structure.
- **Lane implication:** Day Trading structure clocks 4H→1H→15M are now represented. Scalping has 15M→5M but 1M trigger structure remains an explicit owner gap. Swing has 1D→4H evidence but 1W bias remains an explicit owner gap; do not call Swing M10 coverage complete.
- **Causality:** M37 projects HTF/LTF only after exact M09↔M10 opportunity/context/as-of checks. BMT remains symbol-only/history and all exact-current M10 timeframes remain unavailable; no symbol-only resurrection.
- **Performance:** existing 14-pattern native HTF path measured 156.633s for the cohort and was rejected for M10. M10 reuses the same owner with pattern scan disabled for this compact structure/SR packet only; existing callers keep default pattern evaluation. HTF delta measured 33.122s; full read-only M10 dry-run 54.267s for 77 opportunities. First production M10 runtime was 36.104673s for 67 opportunities.
- **M36 cadence observation:** the full first post-cutover BS cycle took 355.941s wall clock, above the 300s target. This is recorded as separate M36 cadence debt; Sesi 3 did not alter scheduler/timer behavior.
- **Web:** exact M37 read model and presentation show 1D/4H/1H/15M/5M current evidence and explicit 1W/1M reasons. A later compatible Web release `web-watch4-scroll-96ad799a-20261026` preserves the same M10 candidate-reconciliation source.
- **Safety:** M19/M21, selector authority, READY, PAPER, Telegram, BE and LIVE are unchanged; no new service, timer, scanner or state store.

---

## CURRENT M08 continuity repair delta — 26 October 2026, ~11:52 WIB

**Git repair:** PR #1662 exact merge `e7f2094edcb0a85d0520881d3a8d18f022eeeb98`. **Effective Unified BS runtime:** the same immutable release; one natural timer-launched full cycle completed `status=0/SUCCESS`. Full evidence: [26 Oct runtime verification — Sesi 2](operations/BOTTRADE_SPOT_ARCHITECTURE_RUNTIME_VERIFY_20261026.md#sesi-2-m08-opportunity-continuity-repair--26-october-2026-11391152-wib).

- **M08 continuity:** current rows now declare `first_seen_scope=CURRENT_OPPORTUNITY_EPISODE`. Lineage distinguishes `CURRENT` vs `INACTIVE_HISTORICAL`, records current absence reasons, and emits an exact `OPPORTUNITY_LEFT_CURRENT_UNION` only when the owner actually observes that transition.
- **Historical safety:** pre-repair inactive episodes are not retrospectively reconstructed; unknown historical exit remains `PREPATCH_EXIT_REASON_UNAVAILABLE`. No symbol-only rebind.
- **Fixtures:** DODO episode 9, ERA episode 13 and TREE episode 15 remain exact current opportunities. BMT remains non-current; latest historical lineage episode 19 is retained and its current absence is `FAST_STRENGTH_NOT_PRESENT_CURRENT`.
- **Generation/READY boundary:** DODO/TREE remain WAIT_REQUALIFICATION, ERA WAIT_RETEST_CANDIDATE, BMT NOT_EVALUATED without a current opportunity. M19/M21, READY, PAPER, Telegram, BE and LIVE authority are unchanged.
- **Rollback:** remove the M08 release-selector drop-in and daemon-reload to expose the already retained prior `b4f03051...` selector.

---

## CURRENT source/runtime verification — 26 October 2026, ~07:46 WIB

**Precedence:** latest read-only SentinelX VPS state > dated historical audit paragraphs. Git main at audit `10c7958ded6f57ed1080de3cb87126eb3e474248` (PR #1651 is checkout synchronization, not producer deployment); complete evidence in [26 Oct runtime verification](operations/BOTTRADE_SPOT_ARCHITECTURE_RUNTIME_VERIFY_20261026.md). Frozen M01–M40 component topology / READY authority remains unchanged.

- **M36:** Unified BS timer **active/enabled**, effective release `b4f0305104b93149bba590d48839b3ffd36db9a0`; service `activating` during sample, not yet a completed-cycle attestation. PAPER timer active, latest oneshot success/0. The historical 24-Oct enabled-but-inactive timer observation is not current. End-to-end 300s target remains unproven (accepted heavy receipt 369.837s).
- **M27/M09 Macro W44:** New operator-managed `MW-2026-W44-OPERATOR-PARTIAL-v1` baseline `FROZEN`, generated 26-Oct 03:43 WIB; M09 `macro_context_ref` now points to it with `status=AVAILABLE`, `source_complete=false`, `MACRO_CALENDAR_PARTIAL`. Web 26-Oct Daily is `PUBLISHED` from this partial baseline. This **does not** certify the earlier M9B full original-source `WAIT_SOURCE` gate as PASS, does not imply complete consensus/rates/DXY, and does not grant READY. Earlier statements “W44 not published” applied to their 25-Oct observation time, not this later operator partial publication.
- **M30:** External Intelligence collector remains FRESH (7/9 fresh sources, 0 source errors). **Early Evidence Bridge writer ownership was repaired 26-Oct Sesi 1**: existing state directory owner changed from `root:root` to `spotv4bs:spotv4bs` with mode `0755` preserved; 29 focused tests PASS and two consecutive natural cycles wrote valid current bridge state without `PermissionError`. M37 now projects Early Evidence rows. Separate `EARLY_EVIDENCE_FORWARD_VALIDATION=FAIL_OPEN / EARLY_FORWARD_SOURCE_UNAVAILABLE` remains outside that one-fix repair; no READY/PAPER/Telegram/BE/LIVE authority changed. Closeout: [Early Evidence Bridge section](operations/BOTTRADE_SPOT_ARCHITECTURE_RUNTIME_VERIFY_20261026.md#sesi-1-m30m36-early-evidence-bridge-writer-ownership-repair--26-october-2026-11261133-wib).
- **M27:** ETF Reaction latest service FAILED/`ReactionError`, UI `STALE`; ETF institutional flow also FAILED/STALE. ETF holdings `PARTIAL` 6/12. Exact Macro Daily systemd name is `spot-v4-macro-daily-0700-v1`, timer active, 26-Oct snapshot published. Micro and Sonar writer latest services success/0. Capital Rotation `ui.status=STALE` despite HTTP200.
- **M37:** active Web release `web-btc-route-projection-884a5802-20261025`; health/latest/live-root/Macro/Sonar/Rotation/Candidate routes HTTP200. Primary-4 `M37_PRIMARY4_TRADEABILITY_V1` 0 selected / 4 empty, no weak padding; parent Web FRESH does not imply all cards FRESH.

This is a **documentation-only** verification; no producer/service/timer/network/ACL/credential/READY/PAPER/Telegram/BE/LIVE mutation.

---

## CURRENT architecture update — 25 October 2026, 14:13 WIB

**Evidence/precedence:** Read-only SentinelX actual VPS control-plane at 2026-10-25T07:13Z + Git main ec5b72c1edb764866e7537ddbdded332a0267735, reconciled against docs/canonical/SECTOR_REGISTRY.md, CHANGE_CONTROL.md, architecture freeze and official Binance Spot API docs. Supersedes only conflicting status/date claims in the older audit paragraphs below, not existing sector contracts. All post-PR #1644 Git changes through #1649 were documentation-source evidence in two files only: CHANGELOG.md and docs/SPOT_V4_WEEKLY_MACRO_M9B_CURRENT_HANDOFF_20261008.md; no new trading code was merged.

### Global ownership and data path (no new components)

~~~text
Existing Binance Spot closed bars -> M03 public market broker/cache
   -> M04 Pure Discovery (12 S8 workers) and M05 Fresh Rotation (14 S8 workers)
   -> M08 one Unified Opportunity identity/episode
   -> M09 Market Context: core BTC + coin + RS required, optional M27 current Macro M4
   -> M12 canonical Lane FAST/MEDIUM/SWING, Strategy/Profile UNPROMOTED
   -> M10/M11/M14 signed structure/Stage/generation -> M18 Entry
   -> M19 exact qualification/risk (6 workers default, 8 maximum)
   -> M20 target/exit -> M21 sole immutable Canonical READY
   -> M22 PAPER / M23 Telegram / M37 Web read-only presentations
   -> M24 BE handoff only by separate operator-authorized cutover (currently disconnected)

M27 weekly Macro: official calendars/WSJ poll/FRED/Treasury -> existing M9B W44 PREVIEW
   -> M9B gate WAIT_SOURCE -> W44 M1 NOT_PUBLISHED
   [no current M09 context edge until approved M9C/M9D/M1 publication]
Existing W43 operator M1 baseline -> M4 official read-only source -> M09 optional context.
~~~

The M01–M40 operational map remains functions of the 12 frozen component groups; not 40 new microservices. All stage/market/generation/plan joins must be exact identity and causal closed-candle, no symbol-only join or retrospective backfill. Research/FAST/Macro/Capital Rotation/Web never grant BUY/READY authority.

### Delta since previous Git architecture PR #1644 — Macro source readiness only

| Existing owner | Latest verified Git receipt | Correct status and architecture effect |
|---|---|---|
| M27 / M9B W44 events | PR #1645–#1648, official source schedule research subset now **16 event records** for 26 Oct–1 Nov | PARTIAL, not approved full US seven-day inventory or weekend catalyst closure |
| M27 / M9B consensus | One Dow Jones/WSJ 23-Oct survey: **13 forecast metrics for only 7 of those 16 events** | PARTIAL; not actual data, uniform nowcast, or operator-approved complete consensus |
| M27 / FRED | PR #1646: one successful existing root-owned FRED cache refresh on 25 Oct | Cache updated; **observation dates** remain DGS2/DGS10 22 Oct, WTI 20 Oct, broad-dollar index 16 Oct; no intraday rate/DXY promotion |
| M27 / Treasury | PR #1649: original U.S. Treasury official XML verified for 23 Oct: 2Y 4.69%, 10Y 5.00% | Historical FRED 22 Oct 2Y 4.65%, 10Y 4.96%; M9B correctly refuses misaligned source with WAIT_LATEST_TREASURY_DATE_NOT_ALIGNED |
| M27 / M9B gate | Exact preview flags: CORE_CROSS_MARKET_UNAVAILABLE; WEEKEND_EVENT_INVENTORY_UNVERIFIED; REASONING_CORE_MACRO_CLUSTER_INPUTS_INCOMPLETE; REASONING_CORE_CONSENSUS_NOWCAST_INPUTS_INCOMPLETE | **W44_M9B_GATE=WAIT_SOURCE**, W44 frozen M1 **NOT_PUBLISHED**, auto-publish remains disabled |
| M09/M27 current | W43 M1 pointer **MW-2026-W43-PRE_RELEASE-OPERATOR-v2** unchanged | M4 current Macro AVAILABLE but source_complete=false, MACRO_CALENDAR_PARTIAL and REACTION_PENDING_FOR_EVENT |
| M03/M04/M05/M19/M21/M37 | No new implementations merged since #1644 | Previously verified cache/worker/canonical READY / Web architecture preserved; 300-second BS end-to-end cadence still unverified / heavy receipt 369.837s |

**Source identity warning:** FRED DTWEXBGS is NOT ICE DXY, historical Treasury yields are NOT synchronized intraday US2Y/US10Y. Existing M9B CLI dry runs and test receipts in PR #1645–#1649 do not equal published W44 baseline or an actionable Macro forecast. Full current M9B source dossier: docs/SPOT_V4_WEEKLY_MACRO_M9B_CURRENT_HANDOFF_20261008.md.

### VPS exact snapshot at 14:13 WIB

- BS executable from /opt/bottrade-spot/releases/b4f0305104b93149bba590d48839b3ffd36db9a0; Unified BS timer ACTIVE and service ACTIVATING/START at sample, so the in-progress cycle was **not** yet proven to have finished successfully. PAPER timer active, latest PAPER service success.
- Web release web-btc-route-projection-884a5802-20261025, fresh-rotation-web.service/socket active. /health and /api/v3/live-root HTTP200; root status FRESH, BE connected false, execution/decision authority NONE.
- M37 Primary-4 tradeability read model selected **0/4 slots**, 4 EMPTY with NO_QUALIFIED_CURRENT_CANDIDATE and no weak padding. Canonical READY count 65 is aggregate view metadata, **not** 65 live BUY orders.
- /api/v3/macro-roadmap HTTP200 status PARTIAL; /api/v3/live-root W43 current Macro AVAILABLE, source_complete=false, not W44. /api/v2/sonar source FRESH at sample but independent producer cadence applies; /api/v2/capital-rotation/health HTTP200, ui.status STALE despite old top-level FRESH.
- ETF institutional-flow service FAILED/exit1, independent from the restored ETF Reaction timer. Micro and Sonar latest oneshots success; Macro Daily 07 WIB, ETF Reaction and Wall Street native timers active. These service results do not attest each underlying source's completeness.

**No operation performed on producer code, VPS/systemd, Binance clients, W44 M1 pointer, Canonical READY, PAPER, Telegram or BE/LIVE.** Binance current market-data reference: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market and rate-limit/429/418 rules: https://developers.binance.com/en/docs/products/spot/rest-api. This is a docs-only inventory update; detailed six-section archive in Library /BOTTRADE-SPOT/Arsitektur-2026-10-25-1412-WIB.

---

## CURRENT architecture audit — 25 October 2026, 08:21 WIB

> **Newer runtime snapshot, documentation-only.** This section supersedes conflicting old CURRENT-status paragraphs below. Git baseline 6bc48335c3b8d97833c5aaf97eba1046f89ad810; VPS vmi3305168 read through SentinelX. Canonical sector authority stays in docs/canonical/SYSTEM_CONTRACT.md and SECTOR_REGISTRY.md; final frozen 12-sector topology and 24-Oct existing-only hard freeze remain in force.

### Global live architecture

~~~text
Binance Spot public OHLCV / BTC / coin relative-strength / macro observations
  -> M03 existing S8 BS public market broker + closed candle in-memory cache
     -> M04 Pure BS native discovery, S8 worker=12
     -> M05 Fresh Rotation Top-10, S8 worker=14
     -> M07 FAST Strength (read-only Sonar/Micro input, freshness-gated)
  -> M08 Unified Opportunity exact episode identity / provenance
  -> M09 Market Context: BTC+coin+RS required, Macro M4 W43 optional RO
  -> M12 Lane FAST/MEDIUM/SWING (Strategy/Profile still UNPROMOTED)
  -> M10/M11/M14/M15 Structure + signed Stage + exact Generation/Parent Thesis
  -> M18 Entry/Timing -> M19 Qualification/Risk (6 default / max8 workers)
  -> M20 Target/Exit -> M21 SINGLE immutable canonical READY authority
  -> M22 PAPER -> M23 Telegram and M37 Web presentation/observation
  -> M24 BS-to-BE handoff only after separate authorized cutover (not connected)
Web M37 reads upstream exact evidence plus M25 Sonar/M26 Rotation/M27 Macro;
Web/Sonar/FAST/Rotation/Research cannot mint READY, mutate BS plans, or order.
~~~

The 40 operational module labels M01–M40 map onto the existing 12 frozen groups, not 40 new services. Opportunity ID, Generation ID, plan hash, PAPER signal ID and Telegram ID are distinct; symbol-only cross-generation joins forbidden. Strategy Matrix 14 cells and movement profiles remain unpromoted; current canonical rules for TP1, full exit, anti-chase, risk and Lane are unaffected by these repairs.

### Verified repair deltas since 24 October

| Existing area | Verified evidence | Current meaning |
|---|---|---|
| M04 Pure BS | PR #1622/#1623, 12 S8 workers, 276.850s natural refresh vs historical median 379.2s | Coverage/admission unchanged; observed ~26.99% less runtime |
| M05 Fresh Rotation | PR #1624/#1625, S8 workers=14, natural refresh 116.397s | Top-10 admission unchanged; no separate READY |
| M03 public broker | PR #1630/#1631/#1633, closed-candle KLINES reuse across Pure to Fresh; row count and candle-bucket guards | 15m TTL <=600s and 122 raw rows; 1h/4h/1d TTL <=3600s and 262 rows; max 2048 entries |
| M36 total cycle | PR #1634 production receipt: heavy cycle 499.454s to 369.837s | Faster, but five-minute (300s) end-to-end cadence **NOT MET** |
| M19 qualification evidence | PR #1618/#1619, default 6 workers / hard max8 for independent evidence only | Exact identity validation and final publication remain serial; no new READY authority |
| M09/M27 M4 Macro | PR #1629/#1635, existing systemd BindReadOnlyPaths to W43 official Macro source | 67/67 macro_context_ref AVAILABLE on accepted natural cycle; source_complete=false, reaction/calendar PARTIAL |
| M37 Web + M39 deploy | PR #1607/#1611/#1615–#1616/#1626–#1628 | Signed Stage/current M19 Primary-4; atomic Web read; BTC singleton WS projection on current root, latest and Candidate routes |
| M27 native daily/market observers | PR #1636/#1637/#1638 | Existing Macro Daily 07 WIB, Wall Street session and ETF Reaction native timers recovered |
| M27 incomplete source | PR #1639/#1640/#1641 | Farside 23 Oct issuer HODL only 14/15; preserve fully validated 22 Oct. M3 W43 missing strict M9F checkpoint, no retrospective lookahead. W43/W44 weekend information must remain source-truth STALE/BLOCKED |

### VPS snapshot (25 October ~08:21 WIB)

- Unified BS effective executable: /opt/bottrade-spot/releases/b4f0305104b93149bba590d48839b3ffd36db9a0; BS timer active/waiting and last sampled oneshot inactive/dead, success/0. Old SOURCE_GIT_SHA=851e6ed... identifies historical root RC1.1, **not** this deployed S8 release or current Git main.
- PAPER timer active; Micro UID980 latest oneshot success/0; Sonar writer latest success/0 after earlier separate exec-condition cycle (writer status and API source freshness must be checked independently).
- ETF institutional-flow service failed/exit1 despite ETF Reaction being restored. W43 Macro source available but partially complete; M3 reaction still blocked. Existing optional G1B global-governor HOLD blueprint services are inactive, not required production owners.
- Web release symlink: /home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-btc-route-projection-884a5802-20261025. Loopback health, live-root, Sonar, Macro and Capital Rotation APIs returned HTTP200; Capital Rotation UI remains STALE (source dated 21 Oct). Root API FRESH does not imply each source fresh.
- Web M37 Primary-4: **READY > exact M19 NEAR_ENTRY > reclaim-only REENTRY**, at most 4 slots, no weak padding. NEAR_ENTRY is NOT READY. M37 builds only stable fingerprint snapshots; while BS is writing, validated last completed snapshot may display UPDATING for <=600s only, else fail-closed.
- Existing one BTC market WebSocket singleton is projected across /api/latest, /api/v3/live-root and /api/v2/candidate-workspace/{symbol}; no new stream/REST feed. Private /api/v2/research/evidence and /api/v2/observation HTTP401 unauthenticated is by design. BE live handoff still disconnected.

Official Binance current public [Spot REST Market](https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market) lists GET /api/v3/klines (IP request weight 2, max 1000, UTC start/end) and [Spot WebSocket Streams](https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/ws-streams/~) separately. This docs-only change makes no request/endpoint or rate-limit changes.

**Cross-references:** docs/operations/BOTTRADE_SPOT_MODULE_ACCESS_RUNBOOK_20261024.md (M01–M40 current delta) and docs/canonical/RUNTIME_COMPONENT_INVENTORY_V1.md (effective service snapshot). Complete six-document review is separately retained in user Library /BOTTRADE-SPOT/Arsitektur-2026-10-25. Existing Git operational closeouts remain the source for per-repair verification and rollback; the current section is a consolidated index.

---

## 2026-09-20 — Global Signal Inventory + Full-Plan Integrity Audit V1

- P2 V3 scope is expanded from `CONTINUATION_V4` to all current BS signal/evidence owners.
- Canonical MSP ledger: 370 signals = 161 `CONTINUATION_V4` + 209 `MACRO_SCALP_V1`.
- Under the current same-plan entry/SL/TP contract, 167/370 are full-plan PASS and 203 are plan-integrity defect rows.
- Strategy Matrix remains a separate namespace: 14 cells, 791 BUY_ALL registrations, 144 P3/P4 owner routes, 37 row-level planner artifacts, and 5 Final Signal Contract V2 PAPER READY contracts.
- All 37 available P3/P4 planner artifacts and all 5 final Strategy Matrix contracts pass the current full-plan integrity audit.
- Aggregate Strategy Matrix +4% rates remain movement evidence, not trade win rate.
- Cross-layer counts must not be summed as independent opportunities.
- Next gate: `P2 V3.1 MULTI-STRATEGY POINT-IN-TIME FULL-PLAN DATASET FREEZE`.
- See `docs/SPOT_V4_GLOBAL_SIGNAL_INVENTORY_FULL_PLAN_AUDIT_V1.md`.

## 2026-09-20 — P2 Target Geometry Correction + Candidate Invalidation V1

- Legal forward cohort: 28 decisive rows, 28/28 replay integrity PASS.
- Candidate V4 had reused baseline TP1 to score later successor entries.
- Corrected successor TP1 is anchored to actual successor entry as `max(4%, 2R)`; planner selection is unchanged.
- Corrected development: 3/6 TP1, 50% positive-control retention.
- Corrected holdout: 0/3 TP1, 0/2 controls retained.
- Corrected forward: 2/5 TP1, 2/3 controls retained.
- Cumulative independent: 2/8 TP1 = 25%; retention 2/5 = 40%.
- P2 candidate is invalidated; P3 and production promotion are prohibited.
- Six independent failures remain `UNRESOLVED`; no blocker/alternate/management profile is promoted.
- See `docs/SPOT_V4_P2_TARGET_GEOMETRY_CORRECTION_AND_INVALIDATION_V1.md`.

# BOTTRADE-SPOT Architecture

Status: **CURRENT ARCHITECTURE MAP — NON-DUPLICATING**

Normative sector semantics are defined only in `docs/canonical/`. This file shows topology and active-vs-research separation; it does not redefine trading rules.

**Operational repair map:** detail M01–M40, owner OS, code/runtime path, service/timer, ACL/read-write boundary, network/secret boundary, root requirement, verification, dan larangan tersedia di [BOTTRADE_SPOT_MODULE_ACCESS_RUNBOOK_20261024.md](operations/BOTTRADE_SPOT_MODULE_ACCESS_RUNBOOK_20261024.md). Gunakan runbook itu sebagai titik awal repair; canonical docs tetap pemilik semantik.

**Latest verified runtime delta — 25 Oktober 2026:** repair baseline terbaru yang diaudit adalah `a96a3d75c65fe04454c97855e0672e150e81b9ee`. Unified BS sekarang berjalan dari immutable release `f56f86f582727c1281263211f477ea8f8a24a070` setelah PR #1618/#1619 membatasi concurrency M19 Final Qualification Evidence: exact identity validation tetap serial sebelum worker pool, evidence calculation saja yang parallel (default 6, hard max 8), lalu identity freeze/sort/publication kembali serial. Controlled production acceptance 11 entryable candidates selesai 38.114453s tanpa Binance 429/418 atau TimeoutExpired; audit natural terbaru melihat 8 candidates selesai 30.410317s. Qualification semantics/READY/PAPER/Telegram/BE/LIVE tidak berubah. M37 Primary-4 tradeability dan atomic Web read tetap active pada `web-canonical-snapshot-stability-a34f32a0-20261024`. External Intelligence collector masih melaporkan source fresh, tetapi audit current juga melihat `spot_v4_early_evidence_bridge_v1.py` gagal atomic temp-write karena permission sehingga forward-validation/Sonar lineage cycle tersebut di-skip; ini blocker M30/M36 terpisah. Micro UID980 dan ETF institutional-flow juga tetap source-specific FAILED. **Runtime scheduler correction:** `spot-v4-unified-bs-v1.timer` saat verifikasi akhir masih `enabled` tetapi `inactive/dead` sejak 2026-10-24 19:38:19 CEST; last trigger 19:36:36 CEST. Cycle terakhir `spot-v4-unified-bs-v1.service` selesai sukses (`ExecMainStatus=0`) pada 19:39:25 CEST. Dokumentasi tidak menyalakan timer; ini open M36 scheduler-state issue terpisah.

**Klarifikasi arsitektur aktif — 24 Oktober 2026:** Eksperimen pengaturan kuota shared-IP dan dua service HOLD yang telah dihentikan **bukan komponen, owner, ataupun dependency wajib** dari arsitektur BOTTRADE-SPOT. S8 tetap berada dalam Market Data & Intelligence yang sudah ada; broker BS/PAPER yang aktif menggunakan mode `direct`. Unified BS, Canonical Signal Dev Paper, Macro Daily, dan Web UI tetap independen. Rancangan historis tetap tersimpan hanya untuk audit/rollback dan tidak boleh dianggap sebagai roadmap atau syarat promosi production. Ini klarifikasi dokumen, bukan klaim semua kode/drop-in eksperimen sudah dihapus dari VPS.

### Status Web UI / lifecycle projection terbaru — 24 Oktober 2026

- **M11 Stage provenance owner sehat di produksi.** Repair PR #1601 / `a5ce67a3995ba555c8dd113470c0a82358d1acd1` tetap menghasilkan natural bounded `PASS_RESEARCH_STAGE_RECEIPT_CYCLE` tanpa synthetic Stage, READY, PAPER, BE, Telegram, atau LIVE mutation.
- **Sesi 2 M37 lifecycle projection selesai dan deployed.** PR #1607 / `092fdf87ccf42307c676fdb79701f689959c1e32` memproyeksikan exact-current lifecycle evidence ke existing Candidate Reconciliation; PR #1608 / `a056a3e88786ddb351a74ee1bc567fd119bbd6a4` mempertahankan existing live alert parity sebelum cutover.
- **Current Stage sekarang bersumber dari signed M11 Stage**, hanya bila diagnostics current PASS, `opportunity_id + episode_index` exact match, dan receipt chain valid. Historical Stage tetap history-only; M37 tidak membuat Stage dari symbol-only join.
- **Current 15M/5M structure sekarang berasal dari existing M10** `SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1` dengan exact Opportunity, symbol, Market Context, as-of dan causal-boundary match. Yang diproyeksikan mencakup HH/HL/LH/LL, last structure direction, execution readiness, S/R room/resistance gate dan momentum/flow state. Packet M10 ini belum menerbitkan D1/4H/1H swing labels, sehingga HTF tersebut harus tampil **UNAVAILABLE**, bukan diinferensikan dari return.
- **Current qualification M19 diproyeksikan hanya dengan exact chain** M09 Market Context = M14 alive Generation = M19 Generation + Market Context. Producer skew/stale cycle menghasilkan `UNAVAILABLE_EXACT_CURRENT_M19`, bukan reuse packet lama.
- **Pure BS continuity ikut diproyeksikan**: first-seen/source lineage, current move, peak move, current blocker dan NEXT dari existing source. Return 24H/4H/1H/15M/5M boleh tetap tampil sebagai `RETURN OBS`, tetapi synthetic fields `setup/htf_momentum/ltf_momentum/intraday_relevance` sudah dihapus dari M37 karena return bukan struktur.
- **Sesi 3 M37 Primary-4 tradeability selesai dan tetap active.** PR #1611 / `aef0558081b821191c0db83218807a048d490f3f` mengganti protected-discovery eligibility dengan exact-current trade-review eligibility. Setelah repair atomic-read PR #1615, active presentation berpindah ke `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-canonical-snapshot-stability-a34f32a0-20261024`; Primary-4 rules sendiri tidak berubah.
- **Generic `WATCH_BUILDING` tidak lagi cukup untuk Primary-4.** Non-READY slot memerlukan exact-current M19. Eligible hanya `QUALIFIED_RESEARCH_CANDIDATE` atau `WAIT_EXECUTION_READINESS` yang blocker exact-nya tinggal `WAIT_5M_RECLAIM_OR_HL` / `WAIT_15M_RECLAIM`; structural reset, bearish structure, active resistance, better-entry/risk, lane evidence, anti-chase, `WAIT_ENTRY_POLICY`, M19 unavailable, CAPTURED/INVALID/STALE/HISTORY tidak memakai slot.
- **Ordering sekarang tradeability-first tanpa opaque score:** Canonical READY > exact M19 QUALIFIED > exact M19 reclaim-only REENTRY; Pure BS/Fresh/FAST/source rank hanya tie-break setelah evidence tier. Slot tidak dipaksa penuh. M37 tetap `decision_authority=NONE` / `execution_effect=NONE`; M18/M19/READY/PAPER/BE/LIVE owner tidak berubah.
- **Atomic canonical Web read sekarang aktif.** M37 hanya commit rebuilt snapshot bila producer fingerprint stabil sebelum/sesudah read. Saat Unified BS sedang menulis generation baru, last completed validated canonical snapshot boleh ditampilkan sebagai `UPDATING / LAST_COMPLETED_CANONICAL` maksimum 600 detik berdasarkan `ui.source_evaluated_at`; mixed generation tidak di-commit, dan tanpa cache valid atau grace expiry Web tetap fail-closed. Detail operasional: `docs/operations/SPOT_V4_WEB_ATOMIC_CANONICAL_READ_20261024.md`.
- **M19 Final Qualification Evidence bounded concurrency sekarang aktif.** PR #1618 / release `f56f86f582727c1281263211f477ea8f8a24a070` mem-paralelkan hanya independent evidence calculation setelah exact `opportunity_id + generation_id` validation. Default 6 worker, hard max 8; shared `BinancePublicClient` tetap owner pacing/exact-as-of cache. Identity freeze, retained-generation handling, deterministic sorting/event classification dan publication tetap serial. Controlled production smoke 11 candidates = 38.114453s; audit current 8 candidates = 30.410317s. Semantik qualification dan seluruh downstream authority tidak berubah.
- **External BF BTC-context route adalah consumer boundary, bukan modul baru.** Existing GET `/api/v3/macro-roadmap` dipublikasikan via operator-managed Cloudflare hostname `btc-context.frixcore.com`, dengan WAF exact-host/path/GET/source-IPv4/API-key gate. Unauthorized smoke dari BS VPS = 403; authorized BF IPv4 smoke tercatat 200. Secret tidak disimpan di Git/docs. `bot.frixcore.com` public macro route tetap terpisah.
- **Current unresolved runtime observations:** External Intelligence source collector sendiri fresh, tetapi Early Evidence Bridge temp-write terkena permission error sehingga downstream forward-validation/Sonar lineage cycle itu SKIP; Micro UID980 dan ETF institutional-flow tetap FAILED; Unified BS masih dapat menjalankan cycle lebih lama dari nominal timer. Ini masing-masing issue owner terpisah.


## Final Unified BS architecture — FROZEN (2026-10-09)

**This is the normative target topology, not a claim of completed runtime integration.** The permitted components and no-new-component/no-parallel-owner rule are frozen in [Final Unified BS Architecture Freeze V1](canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md). Current owner/promotion status is defined by [Sector Registry](canonical/SECTOR_REGISTRY.md) and exact deployed runtime receipts.

~~~text
EXISTING MARKET EVIDENCE / INTELLIGENCE / SHARED HISTORY
                         |
                         v
UNIFIED DISCOVERY (Pure BS / Fresh Rotation / FAST Strength;
existing Sonar, mover, external and rotation evidence)
                         |
                         v
PERSISTENT UNIFIED OPPORTUNITY + IDENTITY / SOURCE PROVENANCE
                         |
                         v
MARKET CONTEXT / WINDOW / RANKING
                         |
                         v
LANE -> STRATEGY -> MOVEMENT PROFILE
                         |
                         v
STRUCTURE / SETUP / GENERATION / REQUALIFICATION
                         |
                         v
ENTRY PLANNER / REMAINING MOVE / REALISTIC CAPTURE
                         |
                         v
FINAL QUALIFICATION / TARGET / EXIT
                         |
                         v
ONE CANONICAL READY OWNER -> IMMUTABLE BS PLAN
                         |
                 +-------+-------+
                 v               v
          SIGNAL DEV PAPER    BE HANDOFF
          / TELEGRAM / UI     (separate authorization)
                 |               |
                 +-------+-------+
                         v
EXISTING OBSERVATION / RESEARCH / PERFORMANCE OUTCOME
                         |
                         v
       REVIEW -> REPAIR / PROMOTE / KEEP / RETIRE
              (same existing sectors)
~~~

**Freeze rule:** future repairs may complete, integrate, consolidate or optimize existing components only. No new logical subsystem, independent screener, permanent shadow, READY/PAPER owner, scheduler or competing executor. Existing research is evidence, not a new decision engine. Strategy/Profile and experimental exit/expected-move policies are NOT promoted by this documentation.

## Historical pre-Phase9C topology (preserved for audit; superseded as current map)

```text
                         BINANCE SPOT PUBLIC DATA
                                  │
                                  ▼
                          V4 NATIVE DISCOVERY
                                  │
                                  ▼
                    TRACKER / ADMISSION / GENERATION
                                  │
                    ┌─────────────┴─────────────┐
                    │                           │
                    ▼                           ▼
        CANONICAL V4 RC1 PAPER PATH     RESEARCH / CHALLENGERS
        active decision authority       no READY authority
                    │                           │
                    ▼                           ├─ Strategy Matrix
             CANONICAL READY                    ├─ Rise Profile
                    │                           ├─ Entry/Timing research
            ┌───────┴────────┐                  ├─ Persistent Opportunity
            ▼                ▼                  └─ Exit/quality research
        Telegram        Immutable BS feed
                              │
                              ▼
                    BOTTRADE-EXECUTE (BE)
```

## Canonical target dependency graph

See [docs/canonical/SYSTEM_CONTRACT.md](canonical/SYSTEM_CONTRACT.md).

## Authority map

See [docs/canonical/SECTOR_REGISTRY.md](canonical/SECTOR_REGISTRY.md).

Important migration fact: the current V4 RC1 paper path still owns several sectors as one active runtime path. G0 does **not** pretend future modular owners are already deployed. Promotion must explicitly replace authority.

## Runtime versus Git

```text
Git reviewed state ≠ automatically deployed state
```

Running behavior is established by exact deployed SHA, deployment receipt and runtime parity. Repository HEAD may be newer because of documentation/research work.

## Research plane rule

Scheduled research components may collect evidence in production telemetry, but:

```text
RESEARCH DATA ≠ CANONICAL DECISION AUTHORITY
```

No research component may write canonical READY unless promoted under [CHANGE_CONTROL.md](canonical/CHANGE_CONTROL.md).

## BS → BE boundary

BS ends at the immutable plan. BE owns exchange mechanics only. See [docs/canonical/sectors/BE_HANDOFF.md](canonical/sectors/BE_HANDOFF.md).



## Planned read-only account-observability plane — A0

Account/performance reporting is intentionally separate from both canonical BS
decision authority and BE execution.

~~~text
BINANCE ACCOUNT
      |
      | READ ONLY
      v
BINANCE READ-ONLY ACCOUNT INTELLIGENCE
      |
      +--> actual balance / NAV
      +--> fills / fees
      +--> deposit / withdrawal / internal-transfer ledger
      +--> daily / weekly / monthly reports
      +--> optional exact BS capture attribution
      |
      v
WEB UI / REPORTING ONLY
~~~

This is a planned non-authoritative component. It may not create/cancel orders,
transfer/withdraw funds, mutate READY or influence BE execution. It is also
distinct from the existing Signal Performance calendar, which measures
BS/PAPER/signal evidence rather than actual Binance account cash flow.

See `docs/BINANCE_READ_ONLY_ACCOUNT_INTELLIGENCE_V1.md`.

## Shared historical market-data plane — H1

Historical/replay market data is not owned by Spot, Futures, Alpha-Coin, or BE.

```text
BINANCE PUBLIC MARKET DATA
          ↓
/mnt/bottrade-data
          ↓
read-only consumers
├─ Spot BS research/replay
├─ Futures/BF research
├─ Bottrade Execute/BE research
└─ Alpha-Coin research
```

The producer is write-controlled; consumers are read-only. Raw Spot 1m is the
historical source layer and higher timeframes are derived deterministically.
The shared layer has no trading authority. See
`docs/SHARED_MARKET_DATA_CONTRACT_V1.md`.


## Historical architecture detail

Pre-G0 architecture text is preserved at the exact pre-G0 commit referenced in [archive/PRE_G0_TOP_LEVEL_DOCUMENTATION_POINTERS.md](archive/PRE_G0_TOP_LEVEL_DOCUMENTATION_POINTERS.md). Feature-specific historical/research documents remain under `docs/`.

## Point-in-time profile-research boundary — 2026-09-20

P2 V3.1 establishes the research dataset boundary:

```text
source opportunity
→ one independence cluster
→ point-in-time features
→ causal owner/provenance layers
→ same-plan geometry
→ FREEZE
→ only then outcome join
```

Strategy Matrix downstream artifacts are linked by `detection_id` and do not
create additional independent observations. `CONTINUATION_V4` uses
`generation_id` because no retrospective detection-id join is permitted.

Post-decision paper `fill_price` is execution evidence, not a point-in-time
classifier feature.

## Owner-aware outcome separation — 2026-09-20

P2 V3.2 establishes that outcome authority follows the owner identity:

```text
MSP signal_id
→ full-plan lifecycle outcome

Strategy Matrix detection_id
→ 24h movement outcome

Strategy Matrix EPLR plan
→ requires exact EPLR plan outcome
→ detection movement alone is insufficient
```

Outcome data is joined only after the V3.1 causal feature snapshot is frozen.
A downstream detection movement must not be reinterpreted as a planner fill or
planner TP/SL result.

## Macro minimum-target tick normalization — 2026-09-20

A price-normalization role must preserve the semantic direction of its
constraint.

For a LONG canonical minimum target:

```text
raw TP1 is a lower bound
→ exchange tick normalization may not move TP1 below that bound
→ use ceil-to-tick
```

This is distinct from later structural/research targets, which retain the
existing floor-to-tick behavior.

Signal identity remains source-owned and version-independent for dedup:
`strategy_id | symbol | source_identity`.

## Continuation character-profile V3 preregistration — 2026-09-20

Profile identity for the current Continuation research must be computed from
frozen point-in-time structure before outcome is joined.

The first pre-registered causal axis is event order:

```text
15M setup BOS → later 5M internal BOS = HTF_SETUP_THEN_LTF_REACCEL
5M internal BOS → later 15M setup BOS = LTF_LEADS_HTF_CONFIRMATION
```

Missing or incomplete provenance is not backfilled retrospectively. It is
excluded from profile acceptance rather than inferred from later candles.

## Continuation Character Profile V3 outcome — 2026-09-20

Chronological scoring rejects BOS event ordering as a standalone profile
classifier. `HTF_SETUP_THEN_LTF_REACCEL` was only modestly better than its
same-window baseline and failed the frozen absolute-rate and uplift gates in
both development and holdout.

Architecture therefore remains:

```text
15M structure authority
→ 5M execution refinement
→ additional entry-location / acceptance geometry still required
```

No production profile classifier exists.

## Strategy Matrix exact EPLR lifecycle authority — 2026-09-20

Strategy Matrix detection movement and planner lifecycle are separate evidence
domains.

```text
DETECTION:<detection_id>
  movement outcome
    !=
EPLR-<plan identity>
  frozen entry / invalidation / target lifecycle
```

The exact planner bridge must preserve `entry_plan_id`, `plan_sha256` and the
frozen plan levels. Blocked/non-reviewable planners may produce diagnostic
counterfactual path evidence but cannot become executable because of their
later market outcome.

## Strategy Matrix exact EPLR outcome bridge result — 2026-09-20

The evidence graph now has an exact lifecycle edge for every frozen P3/P4
planner identity:

```text
DETECTION
→ owner route
→ EPLR frozen plan
→ exact frozen-plan 5M lifecycle
```

This does not make every plan executable. Planner admission is a decision-time
property and remains frozen independently of later outcome. Current research
coverage is 37/37 exact identities, of which only 10 were planner-admissible.

## Exact EPLR failure attribution boundary — 2026-09-20

Post-stop failure attribution is downstream of exact frozen plan identity.
`STOP_FIRST` is not sufficient to infer wrong direction. The existing 48-hour
forensic contract must first test whether the same frozen EPLR TP1 is reached
after stop. Incomplete windows remain unresolved. Early Setup/Profile Forward
V1.1 cannot be historically backfilled into this cohort.

## Exact EPLR failure-attribution result — 2026-09-20

The exact-plan evidence chain now separates lifecycle outcome from failure
interpretation:

```text
EPLR frozen plan
→ exact first-touch lifecycle
→ bounded 48h post-stop recovery
→ descriptive failure attribution
```

Current planner-admissible evidence contains one confirmed
`REPAIR_LATE_OR_TIGHT_EXECUTION` case (SKLUSDT), four unresolved STOP rows and
zero mature direction-failure candidates. No classifier or canonical behavior
is promoted from this sample.

## Planner Refresh origin observability — 2026-09-20

Planner Refresh signal-time surrogates and source-discovery provenance are now
explicitly separated in the mutable refresh summary:

```text
raw Early Entry source
→ source checkpoint / source detection move
→ signal-time planner surrogate
→ exact EPLR entry reference
→ origin_observability
```

`origin_observability` is diagnostic only. Immutable EPLR plans and P4
admission remain unchanged.

## Focused Position Intelligence FPI-8 event boundary — 2026-10-05

Focused Position state remains SHADOW advisory. FPI-8 adds a presentation-only event edge:

`FPI compact observer -> material transition projector -> bounded focused event store -> existing Live Alert feed`

Only SECOND IGNITION, PROTECT, EXIT WARN, EXIT, and DATA STALE are event-worthy. The first observed state is a baseline, not an event, and equal material-state families are deduplicated. Every projected row is marked `FOCUSED POSITION · MANUAL`, with Telegram disabled and no Canonical Signal / Signal Dev identity.

The projector reuses the existing 60-second Web observer and existing evidence sources. It introduces no systemd timer, new market collector, browser Binance connection, READY/PAPER mutation, BE path, or live-order authority.

## WATCH_ONLY WOF-5 event/presentation boundary — 2026-10-06

WATCH_ONLY uses a separate presentation event edge from existing-holder FPI:

WOF-3 watch state -> WATCH material-transition projector -> existing Live Alert feed.

Material WATCH events are only IGNITION_READY, IGNITION_ACTIVE,
SETUP_DEGRADED, and evidence-state DATA_STALE. WATCHING and SETUP_BUILDING are
non-material. A stale compact observer transport does not synthesize a
holder-style FOCUSED_DATA_STALE event for WATCH_ONLY; observer transport
staleness is presented separately as WATCH ONLY · OBSERVER STALE.

Existing-holder SECOND IGNITION / PROTECT / EXIT WARN / EXIT / DATA STALE
semantics remain unchanged. Both branches remain SHADOW/UI-only with no
READY/PAPER/Telegram/BE/LIVE authority.
