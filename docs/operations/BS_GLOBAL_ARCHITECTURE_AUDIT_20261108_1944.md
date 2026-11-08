# Arsitektur Global BS — Audit 8 November 2026 19:45 WIB

**Scope:** audit read-only GitHub/VPS, perubahan **dokumentasi saja**. Tidak ada perubahan checkout VPS, source Python, Web UI, aplikasi/release, timer, unit, konfigurasi, API key, restart, deploy, BE atau LIVE. GitHub dan VPS checkout sebelum pembaruan dokumen ini sama-sama `0aa1fce90540f28bf0f646bf0a8011a25d8052a0` (sudah termasuk PR #1915). Audit VPS pada 19:43–19:44 WIB. Setiap penambahan commit dokumentasi GitHub setelah audit **tidak** berarti checkout VPS ikut disinkronkan.

## A. Kepemilikan dan topologi M01–M40 yang tetap berlaku

```text
Binance Spot public data / governed S8 discovery
 -> M08 exact Opportunity/Episode -> M09 BTC+coin+RS context
 -> M10 causal native HTF/LTF structure -> M11 signed Stage
 -> M12 one selected FAST|MEDIUM|SWING Lane
 -> M13 thesis / M14 generation -> M18 Entry + native QIN
 -> M19 veto risk -> M20 structural first TP1 NET >=1% after estimated buy/sell fee
 -> M21 ONE immutable CANONICAL_READY
 -> M22 PAPER-only TP1 60% / TP2 20% / Runner20 V2
 -> M23 same-public-ID Telegram SEND/EDIT and M37 READ-ONLY consumer
M24 BE disconnected; LIVE exchange orders OFF.
M25–M27 FRED, Capital Rotation, Macro = observational/evidence-only owners.
M36 existing timers, S8 storage and S4 incident monitor = operations, no READY authority.
```

FAST 15m/5m + 1m OBS only; MEDIUM 4H/1H/15m; SWING 1W/1D/4H. P3 multi-lane experimental diagnostics cannot mint READY. Historical signal identity and causal cutoff must remain immutable; no symbol-only/future-data join. M37/Web is downstream-only; no Web UI change or UX task follows from this architecture audit.

## B. Source/build/runtime separation

| Item | Observed value | Interpretation |
|---|---|---|
| GitHub main & VPS source checkout | `0aa1fce90540f28bf0f646bf0a8011a25d8052a0` before docs PR | Exact match; detached protected source tree, not running production app |
| Ubuntu / SentinelX | kernel `7.0.0-43-generic`, agent `0.23.59`, 0 systemd failed units | Point-in-time read-only sample |
| BS immutable executable | `ea9bc7ccd95d000cc5dd79e54be3f4f28ca97251` | BS timer active; BS service `activating` at 19:43 during cycle; do not mislabel failure |
| PAPER immutable executable | `e82dba912c4107e4db8b9bac3881c5035c913a5d` | PAPER timer active; 19:42:45–19:42:55 cycle exit0 |
| Web executable | `web-s3-ui-recovery-a8af9d16-20261101` | HTTP 200; data reader only |
| FRED | 8 Nov 12:20:46–12:20:47 WIB natural cycle exit0 + four-series cache SHA PASS | `NATURAL_RUN_AND_CACHE_VERIFIED` for one production cycle, not 100% future SLA |
| Macro daily | 8 Nov 07:02 WIB service exit0; timer active | Does not imply W46 weekly macro publication |
| M36 storage/S4 | timers active; root 387G total, 183G used, 205G available | Monitoring/storage as before; no new timer |
| Live-root | `ui.status=UPDATING`, cumulative READY **525**, PAPER economic positions **2**, pending **0**, BE=false | Updating was sampled during BS cycle; cumulative READY is not live order count |
| Macro M1/M4 | W45 `MW-2026-W45-LATE-RECOVERY-v2` remains `PUBLISHED_FROZEN`, Web `source_complete=false`, roadmap PARTIAL, 9 events + 7 paths | Do not retroactively modify W45 |
| Capital Rotation | HTTP200 outer `FRESH`, nested UI `STALE`, source evaluated_at `2026-10-21T23:03:13Z` | **OPEN** producer freshness, outer HTTP200 not proof of fresh score |

## C. Weekly Macro W46 — natural Sunday operator run completed, canonical M1 NOT published

Existing weekly ChatGPT task on 8 Nov ran **19:20:00–19:24:40 WIB**, completed as an **operator-side PARTIAL evidence report**. This is a real natural operator task run, **not** the native M9B→M9C→M9D→M1 end-to-end pipeline.

Verified read-only on VPS:
- W46 operator report `operator-partial-8e2721c4dc7a196b090fffe5b54c398307ab32d04b6265e710708d156732d6b3.json`, computed SHA256 `8e2721c4dc7a196b090fffe5b54c398307ab32d04b6265e710708d156732d6b3`.
- Immutable receipt SHA256 `79230a1c6b5b9079fb7316394033e877108eb8225ede01ff5898b4d0248ac019`; `status=IMMUTABLE_OPERATOR_PARTIAL`.
- `source_provider_raw_sha_verified_count=14` source-provider archive records, not 14 canonical calendar events.
- `m9b_gate=WAIT_SOURCE`, `m9c=BLOCKED_NO_VALID_M9B`, `m9d=BLOCKED_NO_VALID_M9C`, `m1=NOT_PUBLISHED`, `status=NOT_CANONICAL_M1`.
- Five explicit blockers: `WEEKLY_CALENDAR_UNAVAILABLE`, `CORE_CROSS_MARKET_UNAVAILABLE`, `WEEKEND_EVENT_INVENTORY_UNVERIFIED`, `REASONING_CORE_MACRO_CLUSTER_INPUTS_INCOMPLETE`, `REASONING_CORE_CONSENSUS_NOWCAST_INPUTS_INCOMPLETE`.
- CPI MoM 2026-10 proxy disagreement persists: BiQuote 0.5% vs ShowMyTrades 0.3%; the secondary TD reference 0.3% does **not** prove original Bloomberg survey PIT or resolve independent consensus.
- Required missing evidence includes event-specific original Bloomberg survey PIT, full-week official US/global calendar, complete weekend/global sweep, Treasury/FRED 2Y/10Y daily reconciliation, true DXY (not DTWEXBGS), ETF/institutional evidence, causal closed bars and original/revised per event.

## D. Latest M9B source-only extension (Git PR #1912–#1915)

- Census official calendar contributes **two source-only W46 rows**: 9 Nov Wholesale Trade, 12 Nov Business Formation Statistics. Existing M9B CLI source checkout canary 66/66 targeted PASS.
- NY Fed original-owned releases contribute **three source-only rows**: 9 Nov Survey of Consumer Expectations, 10 Nov Consumer Credit Panel, 13 Nov ET Staff Nowcast (14 Nov 00:45 WIB). Preview 70/70 focused PASS.
- The existing M9B source-only preview now projects BLS3 + DoL1 + ADP1 + Census2 + NYFed3 = **10 PARTIAL rows**. Other separate Fed speeches, TreasuryDirect rolling auctions, NBS, OPEC/FinCEN/OFAC are independent source families; DO NOT sum them into 10 admitted canonical releases.
- The Sunday operator source capture occurred **before** NYFed source-checkout installation. Its 14-record archive is one older immutable cutoff; the subsequent NYFed preview must **not be retroactively appended** to that archive or interpreted as a single PIT packet.
- Protected application Macro executable `/home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_macro_weekly_source_packet_v1.py` remains an older protected file, historical reported SHA256 `5a3a8369ca37ff10612619ef7153255c7c57498ecc5fe8bc968d56dc5691f777`, not proven to import Git preview changes. Git source checkout synchronization performed by other prior work is **not** production Macro deployment.
- Native weekly auto / autopublish flags remain false in latest M9B owner receipt. Neither this documentation audit nor an operator report authorizes toggling them.
- Overall **M9B calendar PARTIAL / consensus PARTIAL / WAIT_SOURCE**; P0-4 original survey PIT, P0-5 global weekend and P0-6 end-to-end publish remain **OPEN**.

## E. Safe acceptance gates / next owner work

1. Existing M9B owner: verify primary original survey contributor/PIT, full US+global/weekend calendar and cross-market evidence before cutoff, without false completeness or per-event future leakage.
2. Existing M9C/M9D/M1 owners: only accept a completed, verified M9B packet before forecasting, activation and immutable canonical publication. Never use a GPT operator note as a canonical baseline.
3. Existing Capital Rotation owner: address nested `ui.status=STALE` (source 21 Oct) and prove producer freshness; Web wrapper health must not be reported as source recovery.
4. Existing FRED owner: continue normal timer observation. First repaired natural cycle already has 4-series validated SHA proof; no alternate provider is needed for this architecture documentation.
5. Keep M21 the sole READY authority, M22 PAPER only, M24 BE and LIVE OFF; no duplicate owner/service/timer or Web/UI modification.

This report is a historical evidence snapshot **at 19:43–19:44 WIB**. The earlier 17:40 report remains historical, not the latest status. The Git documentation PR and any Library snapshot are the only persistent intended changes in this session.
