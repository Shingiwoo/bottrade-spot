# Spot V4 — K2 Omission Guard + Primary Four Selector

Status: **PRODUCTION RUNTIME CUTOVER PASS**  
Date: **2026-10-03**

## Scope

K2 consumes the K1 candidate reconciliation union and adds presentation-only
shortlist semantics.

```text
TARGET_SLOTS = 4
PADDING_WEAK_CANDIDATES = NO
OMISSION_GUARD = ACTIVE
NEW_TRADE_SCORE = NO
```

Eligible presentation states are:

```text
PRIORITY_NOW
NEAR_ENTRY
REENTRY_WATCH
qualified WATCH_BUILDING
```

The selector excludes invalid, extended/chase, stale/superseded and history-only
rows from Primary-4. Market-mover-only WATCH rows cannot fill a slot without an
exact current opportunity and current Canonical Plan context.

Ordering is deterministic semantic lexicographic ordering, not a confidence or
trade score:

```text
disposition
→ current READY
→ Fast Strength presence
→ Fresh Rotation presence
→ Pure BS presence
→ Early Evidence presence
→ source ranks as tie-breakers
→ symbol/opportunity stable tie-break
```

Every protected candidate not selected receives an explicit
`exclusion_reason`. Qualified candidates beyond capacity receive
`EXCLUDED_PRIMARY4_CAPACITY`.

When fewer than four candidates qualify, remaining slots are emitted as:

```text
state = EMPTY
reason = NO_QUALIFIED_CURRENT_CANDIDATE
```

No weak candidate is promoted merely to fill a visual slot.

## Deterministic regression

The frozen ONE/SAND/GLMR/AI fixture proves:

```text
ONE  = CURRENTLY_INVALID        → excluded
SAND = CAPTURED_BUT_EXTENDED    → excluded
GLMR = REENTRY_WATCH            → selected
AI   = HISTORY_ONLY             → excluded

selected = 1
empty slots = 3
```

## Live-data predeploy validation

Read-only execution against current VPS data:

```text
protected rows = 88
target slots = 4
selected = 4
omitted without reason = 0

#1 GUNUSDT  NEAR_ENTRY
#2 EDUUSDT  NEAR_ENTRY
#3 BICOUSDT NEAR_ENTRY
#4 GTCUSDT  NEAR_ENTRY
```

Current reconciliation examples during the validation snapshot:

```text
ONEUSDT  CAPTURED_BUT_EXTENDED → excluded
SANDUSDT NEAR_ENTRY            → capacity exclusion at this snapshot
GLMRUSDT CAPTURED_BUT_EXTENDED → excluded
AIUSDT   WATCH_BUILDING market-mover-only → excluded
```

These live states are dynamic and are not used as frozen test expectations.

## Validation

```text
PY_COMPILE = PASS
K1 + K2 ASSERT TESTS = 10/10 PASS
ONE/SAND/GLMR/AI REGRESSION = PASS
OMITTED_WITHOUT_REASON = 0
PRIMARY4_SLOTS = 4
NEW_SCORE = NO
```

## Safety

```text
DECISION_AUTHORITY = NONE
EXECUTION_EFFECT = NONE
CANONICAL_READY_MUTATION = NO
PAPER_MUTATION = NO
TELEGRAM_MUTATION = NO
BE_MUTATION = NO
NEW_SCHEDULER = NO
NEW_MARKET_FETCH = NO
```

K2 only changes the Web presentation read model. K3 owns Live UI rendering and
window-aware grouping.

## Production runtime acceptance

```text
DEPLOY_SHA=b2b6eb9714166df3809d5002ea6c92cc4b434c16
OLD_PRESENTATION=a251aaecf316671e49a30a8df9306f1a8f6ed765
CURRENT_PRESENTATION=b2b6eb9714166df3809d5002ea6c92cc4b434c16
RELEASE_HASH_PARITY=40/40_PASS
PY_COMPILE=PASS
HTTP_LIVE_ROOT=200
POSTDEPLOY_ROWS=86
POSTDEPLOY_SELECTED=4
POSTDEPLOY_EMPTY_SLOTS=0
POSTDEPLOY_OMITTED_WITHOUT_REASON=0
POSTDEPLOY_PRIMARY4_ACTIVE=YES
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
SERVICE_ACTIVE=PASS
FINAL_STATUS=PASS_K2_PRIMARY4_RUNTIME_CUTOVER
```

Deployment receipt: `/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_K2_PRIMARY4-b2b6eb97-20261003T120937Z/deploy.receipt.txt`.

The selected symbols are dynamic by design. Runtime acceptance is based on the
selector contract, omission guard, slot semantics, provenance, and safety
boundaries rather than any frozen current-market symbol list.


## 24 Oktober 2026 — Primary-4 MTF source clarification (Web repair)

**Scope:** Perbaikan informasi di empat kartu Primary-4 existing. Tidak mengubah selector, urutan, exclusion/empty slots, READY, Telegram, S8, ataupun retired G1B.

**Akar masalah:** Primary-4 hanya menunjukkan disposition, FIRST SEEN dan sumber; current MOVEMENT STAGE/SMC masih UNAVAILABLE karena canonical owner belum menerbitkan struktur current. Operator tidak dapat membedakan momentum HTF dan 15M/5M. Persentase kenaikan tidak cukup membuktikan breakdown, BOS, atau CHoCH.

**Patch:**
- Pakai Market Context original BS yang sudah exact-source validated, dengan closed-bar returns 24H/4H/1H/15M/5M dari original coin_context; tidak menambah Binance request.
- Tampilkan rebound TF kecil ketika HTF melemah; potensi continuation ketika HTF menguat; koreksi kecil dengan pemulihan 5M; dan MIXED/WAIT dengan persentase serta as-of.
- Jika identitas, cutoff, data atau provenance gagal: UNAVAILABLE, bukan kesimpulan karangan.
- 24H return bukan struktur 1D. Momentum positif tidak otomatis berarti bullish market structure. Hasil ditandai VERIFIED_RETURNS_ONLY, structural_trend_verified=false, ready_authority=false.
- MAXIMUM empat eligible; kandidat tidak dipaksa memenuhi empat slot; primary selection dan trading authority tetap tidak berubah.

**Batas:** Label status intraday masih momentum-observation, bukan jaminan pump hari ini atau prediksi 1–2 hari yang terkalibrasi. Confirmation struktur BOS/CHoCH dan horizon belum tersedia di source exact yang ada; jangan menandainya confirmed.

**Verifikasi:** Python compile + JS syntax dan focused positive/negative regression di worktree. Ini bukan klaim WEB PRODUCTION DEPLOY PASS. Exact source SHA, release/rollback, dan aktual GET/API verification harus tercatat setelah cutover R1 sebelum status diubah.


### Production R1 live closeout — 24 Oktober 2026

**DEPLOY PASS / VPS VERIFY PASS** untuk klasifikasi momentum observasional pada kartu Primary-4, *bukan* bukti validitas bullish/bearish struktur multi-TF ataupun prediksi pump.

- Git authoritative `main` (source patch): `43ea6bd99a4ffb5ec14945fefdd7d90184bf9bd3` (PR #1599).
- Exact production Web release (hybrid, mempertahankan perubahan Web produksi yang tidak ada di Git `app.js`): `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/primary4-mtf-43ea6bd-20261024`.
- Rollback exact previous release: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/macro-pmi-html-nostore-3699b7cd-20261024`. Rollback: atomic symlink switch `presentation/current` to old release, restart `fresh-rotation-web.service` only; original release unchanged.
- Three modified production files versus old: `spot_v4_web/candidate_reconciliation.py`, `comparative_market_rs.py`, `static/app.js`. All other source/assets preserved; `__pycache__` regenerated by Python (non-source). No changes to S8/G1B, READY/PAPER/Telegram/BE/LIVE, timers, Binance client or trading credentials.
- SHA256 production files: `candidate_reconciliation.py` = `2fea24cc31db2f03f3afff2b877a5ee0c7c467f2ec41343520aeaa44cf87e681`; `comparative_market_rs.py` = `ae790270c29fffbb89b9fd374a24808b7c9b14eb5d4394833a67f82ea11f`; `static/app.js` = `ebe499a48787751d75625b90bd82fa541d5fa30e7e43681468e48ce8ac1dc6cc`. JS hash differs from Git because existing live Web changes were preserved intentionally.
- Regression: Python compile PASS; `node --check` PASS; **37** targeted Python test functions PASS (stdlib direct execution; pytest executable was not available in the SentinelX worktree); `git diff --check` PASS. Negative checks cover unavailable/wrong-cutoff/stale/identity and no artificial READY.
- Read-only existing S8 snapshot used for Web candidate acceptance: 71 reconciliation rows, 60 rows with exact-source verified closed-candle 24H/4H/1H/15M/5M momentum, 11 explicitly UNAVAILABLE; exactly four selected cards with visible per-TF status and no changed Primary-4 selection. Original S8 source briefly returned `SOURCE_STALE` before its normal refresh and produced HTTP 200 again; no unrelated S8 configuration changed.
- Post-cutover: `fresh-rotation-web.service` active; `/health`, `/api/latest`, `/candidate` all HTTP 200; served `/static/app.js` HTTP 200 and includes `primaryMtfFacts`; API safety `decision_authority=NONE`, `execution_effect=NONE`, `canonical_ready_mutation=false`, `paper_mutation=false`, `telegram_mutation=false`, `be_mutation=false`, `live_order_change=false`.
- Example during verification: AIGENSYNUSDT / EULUSDT had positive higher-period momentum but lower-TF correction; FUSDT / MIRAUSDT had mixed higher-period momentum while 15M+5M rising. **These are snapshots, not timeless trading recommendations.**

**Unresolved user objective**: actual HTF bearish breakdown vs bullish structure and verified 15M/5M *structural* reversal/continuation cannot be proven by percentage return alone. `movement_stage_current` and native structure source currently remain unpublished/unverified in this precise projection; do not label structural reversals or expected 1–2 day timing as confirmed. Need repair *existing* authoritative input/projection in a subsequent approved session, not another scanner. The above R1 repair is complete for verified-return MTF presentation only.


### Post-M11 + Web resilience architecture sync — 24 Oktober 2026

Dokumen ini tetap mempertahankan kronologi repair Primary-4 MTF di atas. Status arsitektur terkini setelah repair lanjutan adalah:

- Existing **M11 Stage provenance** telah diperbaiki dan diverifikasi di produksi melalui PR #1601 / `a5ce67a3995ba555c8dd113470c0a82358d1acd1`. Current diagnostics kembali `PASS_RESEARCH_STAGE_RECEIPT_CYCLE`; writer memeriksa bounded cohort secara natural tanpa synthetic Stage atau mutation ke READY/PAPER/BE/LIVE.
- Perbaikan M11 **belum** otomatis mengisi `movement_stage_current` pada `candidate_reconciliation`. Web tetap harus mengikat Stage current melalui exact opportunity/generation/source/as-of contract. Historical Stage atau Native WATCH observasional tidak boleh dipromosikan menjadi current Stage untuk menutup gap presentasi.
- Active Web release sekarang adalah `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-live-root-resilience-fd491827-20261024`, yang mempertahankan Primary-4 MTF repair dan menambahkan retry terbatas pada existing live-root fetch. Exact immediate rollback untuk release Web ini adalah `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/primary4-mtf-43ea6bd-20261024`.
- Live-root retry hanya menangani transport failure serta HTTP `502/503/504`, maksimum tiga attempt dengan delay 250 ms lalu 750 ms. Setelah exhausted, UI tetap fail-closed dan tidak memakai stale canonical payload. JavaScript render exception dipisahkan sebagai `UI render error`, bukan lagi salah dilabel `API unavailable`.
- Verifikasi read-only saat sinkronisasi dokumentasi: `fresh-rotation-web.service=active`, `spot-v4-unified-bs-v1.timer=active`, dan localhost `/health`, `/api/v3/live-root`, `/candidate`, `/static/app.js` semuanya HTTP 200. M11 diagnostics current `status=PASS_RESEARCH_STAGE_RECEIPT_CYCLE`, `checked=5`, `native_watch_appended=3`, seluruh mutation flags false.
- **Primary-4 selection contract belum berubah.** MTF return presentation tidak menjadikan selector sebagai trade-suitability rank. Current selector tetap maksimum empat eligible protected candidates dan tidak boleh dipresentasikan sebagai “empat coin pasti pump”.
- **Unresolved objective setelah M11 repair:** exact current structural Stage + HTF/LTF structure masih perlu diproyeksikan ke existing M37 Web read-model, lalu current M18/M19 entry/qualification evidence dipakai untuk membedakan kandidat siap trade vs WATCH/REENTRY/CAPTURED/NOT NOW. Ini harus dilakukan sebagai repair existing owner; tidak membuat scanner, strategy, service, timer, atau READY owner baru.

### Sesi 2 M37 lifecycle projection complete — 24 Oktober 2026

**Status:** REPAIR PASS / TEST PASS / DEPLOY PASS / VPS VERIFY PASS. Implementation PR #1607 (`092fdf87ccf42307c676fdb79701f689959c1e32`), deployment-parity PR #1608 (`a056a3e88786ddb351a74ee1bc567fd119bbd6a4`), production release note `docs/operations/SPOT_V4_M37_LIFECYCLE_PROJECTION_20261024.md`.

Perubahan authoritative terhadap catatan sebelumnya:

- `movement_stage_current` tidak lagi selalu unavailable. M37 membaca signed M11 Stage sebagai **current** hanya bila cycle diagnostics PASS dan exact `opportunity_id + episode_index`/receipt-chain valid. Historical Stage tetap history-only.
- Struktur current memakai existing M10 `SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1` dengan exact Opportunity + symbol + Market Context + `market_data_as_of` + causal boundary. M37 sekarang dapat menampilkan actual 15M/5M HH/HL/LH/LL, last structure direction, execution readiness, S/R room/resistance gate dan momentum/flow state.
- D1/4H/1H swing labels belum dipublikasikan oleh packet M10 exact-current tersebut; Web harus tetap menampilkan HTF itu `UNAVAILABLE`, bukan mengubah return menjadi struktur.
- M19 qualification hanya current bila M09 Market Context = M14 alive Generation = M19 Generation + Market Context. Mid-cycle skew menghasilkan `UNAVAILABLE_EXACT_CURRENT_M19`; packet lama tidak dipakai sebagai current truth.
- Pure BS lifecycle projection sekarang membawa current/peak move, source timestamp, current blocker dan NEXT bersama first-seen/source provenance.
- Raw 24H/4H/1H/15M/5M return tetap presentation observation saja. Synthetic return-based structure fields `setup`, `htf_momentum`, `ltf_momentum`, `intraday_relevance` telah dihapus dari M37.
- Primary-4 selector **sengaja tidak berubah pada Sesi 2**. `_primary4_eligibility`, `_primary4_sort_key`, `_apply_primary4_selection` terbukti byte-identical terhadap pre-repair base. Sesi 3 tetap owner perubahan trade-suitability/eligibility.

Runtime verification saat documentation sync:

```text
presentation/current = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/a056a3e88786ddb351a74ee1bc567fd119bbd6a4
fresh-rotation-web.service = active
spot-v4-unified-bs-v1.timer = active
/health = 200
/api/latest = 200
/api/v3/live-root = 200
/candidate = 200
M11 status = PASS_RESEARCH_STAGE_RECEIPT_CYCLE
candidate reconciliation rows = 72
Primary-4 selected_count = 4
selection_method = SEMANTIC_LEXICOGRAPHIC_NO_SCORE
```

Snapshot selected symbols pada titik verifikasi adalah ZKPUSDT, BARDUSDT, SAHARAUSDT dan HYPERUSDT, seluruhnya `WATCH_BUILDING`. Daftar ini **dinamis** dan hanya menunjukkan bahwa selector K2 belum diubah; bukan rekomendasi permanen.

**Next:** Sesi 3 harus menggunakan exact-current Stage/M10/M18/M19 yang sekarang sudah tersedia di M37 untuk memisahkan WATCH/REENTRY/CAPTURED/NOT NOW dan membatasi Primary-4 pada kandidat yang benar-benar siap atau tinggal menunggu trigger valid. Tidak membuat scanner, module, service, timer, score engine atau READY owner baru.
