## Sesi 8 extension — Lifecycle Radar 2026-10-26

Sesi 8 extends the existing projection without turning M37 into a decision engine. Current schema is 1.5.0.

The operator-facing row now exposes the full current lifecycle directly in Primary-4 and Watch/Reentry cards: first-seen/source identity, Opportunity/Episode, three requested MTF context groups, S/R + breakout/retest, Sonar internal/external, observational RS vs BTC, Stage, WHY/BLOCKER/NEXT, M19 qualification, READY, and freshness/as-of. Missing owners stay explicit UNAVAILABLE.

M08 episode scope is preserved as CURRENT_OPPORTUNITY_EPISODE. A current exact M19 WAIT_ENTRY_POLICY with no active Generation is displayable as EXACT_CURRENT_M19_WAIT_NO_ACTIVE_GENERATION; this status is intentionally distinct from EXACT_CURRENT_M19_QUALIFICATION and cannot qualify Primary-4. Historical READY/Stage evidence is copied only into an explicit historical timeline and cannot mutate current confirmation.

Primary-4 selection is outside this repair. Its four selector functions were byte-identical across Sesi 8 and production slots were unchanged at cutover.

---

# M37 Lifecycle Projection — Production Cutover 2026-10-24

## Scope

Sesi 2 hanya memperbaiki **M37 Candidate Reconciliation lifecycle projection**.

Target:
- Candidate yang ditemukan Pure BS tetap terlihat selama exact current Opportunity masih ada.
- Lifecycle dibaca sebagai `first_seen -> signed Stage -> current structure -> current qualification -> blocker/NEXT`.
- Return 24H/4H/1H/15M/5M tidak lagi diklasifikasikan menjadi synthetic HTF structure / continuation / pullback.
- Tidak mengubah Primary-4 eligibility, sort, selection, Canonical READY, PAPER, Telegram, BE, atau LIVE order authority.

Sesi 3 tetap pemilik perubahan Primary-4 eligibility.

## Production defect

Sebelum repair, SAHARAUSDT adalah exact current Pure BS Opportunity
`UO-4c974c82c1ea93477673`, tetapi M37 mengeluarkan:

```text
movement_stage_current = null
movement_stage_status  = UNAVAILABLE_SOURCE_NOT_PUBLISHED
```

Padahal M11 sudah mempunyai signed Stage receipt exact Opportunity + episode dengan Stage
`PRE_GAINER`.

Pada saat yang sama `mtf_presentation` mengubah return menjadi label seperti
`BULLISH_HTF_LTF_CORRECTION`. Label itu bukan HH/HL/LH/LL, BOS/CHoCH atau structural
producer evidence.

## Repair

Implementation PR: **#1607**  
Merge SHA: `092fdf87ccf42307c676fdb79701f689959c1e32`.

Deployment parity PR: **#1608**  
Final deploy SHA: `a056a3e88786ddb351a74ee1bc567fd119bbd6a4`.

### Stage

M37 memproyeksikan latest signed M11 Stage sebagai current lifecycle state hanya bila:

- current M11 cycle diagnostics = `PASS_RESEARCH_STAGE_RECEIPT_CYCLE`;
- exact Opportunity ID + episode match;
- signed receipt chain valid;
- no READY/PAPER/BE/LIVE mutation authority.

Legacy Stage history tetap history-only secara default. Current S8 path memakai explicit trusted
owner UID 979. Current-lifecycle reader boleh mempertahankan seluruh bounded ledger sampai 1,500
records sehingga Stage kandidat yang lama tidak hilang hanya karena 64 global event terbaru berasal
dari coin lain. UI tetap membatasi history per row/global.

### Structure

Exact-current structure berasal dari existing M10
`SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1` dengan exact:

```text
Opportunity ID
+ symbol
+ current Market Context ID
+ market_data_as_of
+ causal boundary
```

Yang diproyeksikan termasuk actual 15M/5M HH/HL/LH/LL, last structure direction,
execution readiness, S/R room/resistance gate, dan momentum/flow state.

M10 saat ini tidak mempublikasikan D1/4H/1H swing labels pada packet tersebut.
M37 menampilkan HTF itu sebagai **UNAVAILABLE**, bukan menyimpulkannya dari return.

### Qualification

Current qualification berasal dari M19 hanya bila exact current chain:

```text
M09 Market Context
= M14 current alive Generation
= M19 Generation + Market Context
```

Retrospective/symbol-only/future/outcome joins ditolak fail-closed. Selama producer phases sedang
skew di tengah cycle, qualification menjadi `UNAVAILABLE_EXACT_CURRENT_M19` dan kandidat tetap
terlihat; M37 tidak memakai packet cycle lama sebagai current truth.

### Pure BS continuity

Exact Unified Opportunity provenance sekarang juga memproyeksikan Pure BS
`current_move_pct`, `peak_move_pct`, source timestamp, current blocker dan NEXT tanpa membuat
decision authority baru.

### Return presentation

Raw verified closed-candle returns masih boleh ditampilkan sebagai **RETURN OBS**.
Fields synthetic structure berikut dihapus dari M37 projection:

```text
setup
htf_momentum
ltf_momentum
intraday_relevance
```

Return tidak lagi menjelaskan struktur.

## Tests

Exact merged source sebelum deploy:

```text
Focused Candidate/M37/Stage tests = 24 PASS
Python compile                    = PASS
app.js syntax                     = PASS
candidate-workspace.js syntax     = PASS
```

Primary-4 functions terbukti byte-identical terhadap pre-repair base:

```text
_primary4_eligibility
_primary4_sort_key
_apply_primary4_selection
```

Additional Web regression yang dapat dijalankan pada test environment menghasilkan 17 PASS.
Satu legacy CW2 test memiliki assertion cache-key lama yang sudah tidak cocok dengan current
`main` sebelum M37; test tersebut tidak diubah sebagai bagian repair ini.

## Existing runtime parity preservation

Pre-cutover menemukan production `static/app.js` memiliki existing Custom Plan / entry-recheck
presentation hotfix yang belum ada di Git. Deploy M37 langsung akan meregresi behavior live itu.

PR #1608 membawa **exact existing production diff** tersebut ke Git di atas M37 sebelum cutover.
Ini parity preservation, bukan fitur baru Sesi 2. Marker existing
`liveAlertEntryDecision` dan `liveAlertVisibleServerRows` tetap aktif sesudah deploy.

Perbedaan production `app.py` terhadap Git hanya komentar dan tidak perlu dipreservasi sebagai
behavior.

## Deployment

Web-only immutable release:

```text
/home/coin_screener_v4_0_0_rc1_1/presentation/releases/a056a3e88786ddb351a74ee1bc567fd119bbd6a4
```

Hanya `fresh-rotation-web.service` direstart. S8 BS, Canonical READY, PAPER, Telegram, BE dan
LIVE services tidak diubah.

Deployment attempt pertama rollback otomatis karena `/health` sudah 200 sementara Candidate
Workspace masih fail-closed 503 menunggu background Binance `exchangeInfo` universe.
Journal kemudian membuktikan EXCHANGEINFO HTTP 200 dan route kembali 200. Attempt kedua menunggu
health + `/api/latest` + Candidate Workspace semuanya ready sebelum acceptance.

Binance Spot Market Data documentation diperiksa sebelum repair:
`https://developers.binance.com/docs/binance-spot-api-docs/rest-api/market-data-endpoints`.
Repair ini tidak mengubah Binance trading/order API.

## VPS verification

Production receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/presentation/deployments/m37_lifecycle_projection_20261024/deploy.receipt.txt
```

Final receipt:

```text
TARGETED_TESTS=24_PASS
SOURCE_PARITY=PASS
WEB_API_READY=PASS
WEB_SERVICE_ACTIVE=YES
WEB_SOCKET_ACTIVE=YES
RUNTIME_CWD_EXACT_RELEASE=YES
M11_STAGE_PROJECTION=PASS
M10_STRUCTURE_PROJECTION=PASS
M19_QUALIFICATION_PROJECTION=PASS
PURE_BS_CONTINUITY=PASS
RETURN_STRUCTURE_CLASSIFICATION_REMOVED=YES
PRIMARY4_SELECTOR_CHANGE=NO
LIVE_ALERT_RUNTIME_PARITY_PRESERVED=YES
READY_MUTATION=NO
PAPER_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
VPS_VERIFY=PASS
FINAL_VERDICT=PASS_CONTROLLED_WEB_DEPLOY
```

SAHARAUSDT production evidence during acceptance:

```text
first_seen_at             = 2026-10-21T22:36:02.318654Z
Stage current             = PRE_GAINER
Stage history count       = 1
15M structure             = HH / HL / BULLISH
5M structure              = LH / HL / BULLISH
qualification_status      = WAIT_ACTIVE_RESISTANCE
execution_readiness       = EXECUTION_READY_REACCELERATION
current_blocker           = PHASE7_NOT_COMPLETE
Pure BS current move      = +7.161458%
Pure BS peak move         = +9.947644%
```

Primary-4 snapshot immediately before/after the Web cutover stayed identical:

```text
DOLOUSDT
ETHFIUSDT
METUSDT
OPENUSDT
```

This is evidence that Sesi 2 did not alter selector behavior; the selected symbols remain market
state, not a permanent expected list.

## Final status

```text
REPAIR PASS
TEST PASS
DEPLOY PASS
VPS VERIFY PASS
GIT DOCS UPDATED BY THIS RELEASE NOTE
```

M37 lifecycle projection Sesi 2 is complete. Primary-4 eligibility remains deferred to Sesi 3.
