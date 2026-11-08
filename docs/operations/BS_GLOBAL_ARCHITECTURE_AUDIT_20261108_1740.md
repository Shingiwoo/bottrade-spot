# BS Global Architecture — Read-only verification 8 November 2026 17:40 WIB

Scope: architecture/ownership and production-source observation only. GitHub main + source checkout SHA at audit: d4ed590eabe3bcde6d687f45ee9802e5e12701fb. Host vmi3305168. This report does not deploy code, modify a VPS Git checkout, change service configuration, restart units, create timers, or activate BE/LIVE.

## 1. Canonical global BS topology and authority

Existing governed public Binance Spot broker / S8 discovery -> M03–M08 exact candidate / Opportunity-Episode -> M09 required BTC+coin+relative strength -> M10 causal structure / M11 signed Stage -> M12 single FAST|MEDIUM|SWING lane -> M13 thesis/M14 generation -> M18 entry and existing QIN -> M19 safety veto -> M20 first valid structural TP1 NET >=1% after estimated taker fees -> M21 ONLY immutable CANONICAL_READY -> M22 PAPER-only 60/20/Runner20 V2 -> M23 same-public-ID Telegram SEND/EDIT + M37 read-only Web.

M24 BE remains DISCONNECTED, LIVE orders OFF. FAST 15m/5m with optional 1m observation only, MEDIUM 4H/1H/15m, SWING 1W/1D/4H. P3 multi-lane qualification research must not create independent READY writers. Runner V2 after TP2: FAST fresh 5m max 4h, MEDIUM fresh 1h same WIB calendar day, SWING fresh 4h with 1D guard max 30d. Immutable historical plans retain original contract.

## 2. Read-only VPS runtime snapshot (8 Nov 2026 17:39–17:41 WIB)

| Area | Verified read-back | Evidence scope |
|---|---|---|
| Git source | GitHub main and VPS /home/bottrade-spot-sync HEAD both d4ed590eabe3bcde6d687f45ee9802e5e12701fb; root read-only git status clean | Source checkout is NOT executable BS/PAPER/Web release |
| OS/control-plane | Kernel 7.0.0-43-generic; reboot 7 Nov 16:33:52 WIB; SentinelX 0.23.59, zero failed systemd units | Point-in-time only |
| BS M01–M21 | timer active; last sampled service 8 Nov 17:35:24–17:39:19 WIB Result=success Exit0; executable ea9bc7ccd95d000cc5dd79e54be3f4f28ca97251 | Last cycle completed, not proof of universal opportunity quality |
| PAPER M22 | timer active; last sampled service 17:38:46–17:39:14 WIB Result=success Exit0; executable e82dba912c4107e4db8b9bac3881c5035c913a5d | PAPER only; no Binance live orders |
| Web M37 | release web-s3-ui-recovery-a8af9d16-20261101; local health/live-root/macro-roadmap/capital-health all HTTP200; live-root ui.status=FRESH, authority NONE, execution NONE, be_connected=false | Web is consumer only; NO UI code or UX audit/change |
| M21/M22 counters | canonical_ready_count=522 CUMULATIVE; economic open_positions=2; ready_pending=0; market candidate pool=31 | Cumulative READY does not represent current open orders |
| Storage M36 | root 387G, used 183G, available 205G; storage-housekeeping and S4 resource-guard timers active | Local archive same filesystem is not offsite DR |
| Capital Rotation M26 | HTTP200, top-level status FRESH but nested ui.status=STALE; evaluated_at 2026-10-21T23:03:13Z | Still OPEN; do not confuse wrapper health with producer freshness |
| W45 active Macro | MW-2026-W45-LATE-RECOVERY-v2 AVAILABLE, source_complete=false; M37 roadmap PARTIAL, 9 events, 7 day paths, weekend update STALE | Frozen W45 remains historically incomplete; do not retroactively change |

## 3. FRED M27: first natural production cycle acceptance

- Existing repaired timer spot-v4-fred-daily-v1.timer actually triggered on 8 Nov **12:20:46 WIB**, existing service ran through 12:20:47 and exited **0/SUCCESS**. Next native trigger sampled: 9 Nov 12:23:09 WIB.
- Read-only root inspection of the existing isolated latest.json shows as_of_utc **2026-11-08T05:20:47.587790+00:00**, status DAILY_CACHE_AVAILABLE, source_count=4 and snapshot_path snapshots/2026-11-08/b0273e4acb66d2e71d85c36d60a71ae6a4aa55da495dbdbbcc40cf8a27dd9ccf.json.
- The referenced snapshot was read in place: 13,473 original bytes, computed SHA256 **b0273e4acb66d2e71d85c36d60a71ae6a4aa55da495dbdbbcc40cf8a27dd9ccf**, equal to pointer SHA; snapshot status VALIDATED_DAILY_CACHE; series_ids exactly DCOILWTICO, DGS10, DGS2 and DTWEXBGS. Pointer flags canonical_macro_pointer_mutation=false and m9f_reaction_eligible=false. Original 4–7 Nov HTTP400 remains historical.
- Correct status: **NATURAL_RUN_EXIT0_AND_FOUR_SERIES_CACHE_SHA_VERIFIED / INCIDENT_RECURRENCE_NOT_OBSERVED_ON_FIRST_REPAIRED_RUN**. This is stronger than old NATURAL_NEXT_PENDING but does not prove indefinite future availability, independent source dates per series, or weekly W45 source completeness. No alternative data provider introduced.

## 4. Macro source architecture: P0-4/P0-5 and W46

- GitHub latest PR #1908 at d4ed590eabe3bcde6d687f45ee9802e5e12701fb records source-only M9B P0-5 original issuer-source checks. Existing M9B source checkout has new publisher adapters; the protected application-release M9B script is explicitly NOT proven updated by these Git commits. Do not claim running Macro scheduler imported P0-5 code.
- Source-only P0-5 verified: BLS/DoL/ADP; first-party Fed Board event/source calendar including crossmonth; U.S. Treasury refunding and TreasuryDirect rolling auctions; China NBS 2026 CPI/PPI multi-week schedules; OPEC/FinCEN/OFAC original context. Original bytes and source cutoff are guarded and SHA-backed. TreasuryDirect rolling feed W46: 6 announced+3 tentative; W47: 0 announced+5 tentative; W48: 0 listed IS NOT verified empty. Announced vs tentative times/amount must remain distinct. Latest relevant macro test receipt: 18 files 386/386 PASS, publisher-source 62/62 PASS (recorded in docs; not rerun in this audit).
- P0-4 primary survey point-in-time proof still blocked for survey-grade independent consensus. Free public BiQuote/ShowMyTrades forecast conflict for CPI MoM 0.3 versus 0.5 cannot become consensus COMPLETE by editorial choice. Qwen remains optional research advisory and does not make source approval decisions.
- W46 M9B remains **SOURCE_ONLY_PARTIAL/WAIT_SOURCE** for full calendar, weekend/global source coverage and consensus. M9C forecast-first/M9D activation/M1 canonical weekly publication are **NOT VERIFIED**; existing Sunday 19:00 WIB weekly automation has not yet naturally executed after new instruction at 17:40 WIB. W45 is immutable PARTIAL; new FRED daily cache does not backfill its pre-cutoff evidence.

## 5. Cross-cutting contracts and owner work

- S8 compact-json natural acceptance, Web macro exact blob parity, narrow S4 monitoring governance exception and Performance UI USER_VERIFIED_PASS are prior CLOSED observations. Performance UI operator attestation is not an independent authenticated browser suite; Web is never an order authority.
- M01–M40 owner freeze intact. No new module, service, timer, shadow, route, TradingView provider, exchange order path or out-of-band READY authority authorized by documentation.
- Next owned work: monitor FRED ordinary next natural run without forced retry; M9B P0-4 original-survey PIT gate and P0-5 global/weekend remaining source completeness; M9C/M9D/M1 actual weekly run after 19:00; Capital Rotation nested UI stale timestamp. One defect per owner, prove causal source/ID/cutoff and keep fail closed.

## Evidence pointers

- docs/SPOT_V4_FRED_DAILY_ISOLATED_AUTO_REFRESH_20261008.md (manual service canary and original incident)
- docs/SPOT_V4_WEEKLY_MACRO_M9B_CURRENT_HANDOFF_20261008.md (PR1900–PR1908 source-only native receipts)
- docs/canonical/CHANGE_CONTROL.md; docs/canonical/sectors/TARGET_EXIT.md
- docs/operations/BS_GLOBAL_ARCHITECTURE_RECONCILIATION_20261108.md (older 00:44 as-of snapshot)
- Immutable Library snapshots /BOTTRADE-SPOT/Arsitektur-2026-11-07 and /BOTTRADE-SPOT/Arsitektur-2026-11-08

Audit update discipline: document-only GitHub PR plus separate Library snapshot; **no VPS checkout sync by this audit**. The VPS HEAD reported here is a point-in-time observation before this PR; a later GitHub docs merge is not proof that the VPS checkout followed it.
