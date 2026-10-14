# BOTTRADE-SPOT

## ⛔ NO PAID GITHUB ACTIONS — LOCAL VPS CI ONLY

**BERLAKU UNTUK SEMUA CHAT, PR, DAN SESI:** jangan meminta GitHub Actions berbayar, GitHub plan upgrade, spending-limit increase, pembaruan pembayaran, hosted runner, atau infrastruktur CI berbayar. Semua enam workflow GitHub diparkir (tanpa auto trigger; job manual juga `if: ${{ false }}`). GitHub dipakai untuk Git/PR; **pytest + governance + documentation-sync wajib dijalankan lokal di VPS menggunakan exact source SHA**. Catat receipt; jangan mengklaim hosted CI hijau. Periksa aturan branch dan seluruh trading safety gate sebelum merge/deploy. Aturan lengkap: [Canonical Change Control](docs/canonical/CHANGE_CONTROL.md#2026-10-11--zero-paid-github-ci-policy-canonical-repository-wide).

## GitHub merge access and safety handoff — required

**GitHub access exists:** the linked ChatGPT GitHub connector and authenticated VPS `gh`/SSH are available for authorized repository work. **An individual merge may still be declined** by platform safety checks or GitHub rules. Classify the cause: transient connector failure, explicit tool safety denial, real GitHub branch/review/check requirement, or source QA failure. A technical connector outage may use an already-authorized GitHub CLI workflow only when **no safety denial occurred**. A platform safety denial must **not** be bypassed using VPS CLI/SSH, another token or direct `main` push; hand off for independent human review in the GitHub PR UI. `MERGEABLE/CLEAN` and missing paid Actions checks alone do not prove approval or blocking. Record exact head SHA, local test receipt, merge result SHA and a single real next action. **Git merge never grants PAPER/LIVE runtime deployment authorization.** [Permanent GitHub merge access and safety handoff runbook](docs/operations/GITHUB_MERGE_ACCESS_AND_SAFETY_HANDOFF_20261012.md).

## Shared audit receipts — no long log pastes (all Chat A/B/C)

For lengthy VPS system checks, regression runs and operator receipts, **save reviewed non-secret results under the stable root-controlled** `/mnt/spot/research/ops_audit_receipts/`: `root/` for root-owned sanitized receipts (SentinelX read-only) and `agent/` for SentinelX-produced sanitized reports. **After the one-time root directory setup, the operator may simply reply "sudah"; ChatGPT MUST read back the receipt itself via SentinelX, verify the file SHA256 and permission/state, and report a short PASS/FAIL/BLOCKER.** Do not ask the user to paste full output unless the connector is genuinely unavailable. Use the bounded receipt helper `scripts/ops/spot_v4_audit_receipt_store_v1.py` for vetted non-secret output; never publish raw secrets, tokens, `.env`, private Telegram/PAPER state or unrestricted privileged logs. No chmod-777, no new cron, no LIVE/BE mutation. [Full setup command, access checks and readback policy](docs/operations/SPOT_V4_SHARED_AUDIT_RECEIPTS_SENTINELX_V1_20261012.md).

## Fast deployment path R0/R1/R2 — required

[Fast Deployment Runbook](docs/operations/SPOT_V4_FAST_DEPLOYMENT_PATH_RUNBOOK_20261012.md) (`SPOT_V4_FAST_DEPLOYMENT_PATH_RUNBOOK_V1_20261012`): classify real changed files plus transitive writers; R0 isolated (not deployed), R1 independent read-only observation, R2 shared root BS/Stage/PAPER. Reuse exact-SHA evidence and one 20-minute release transaction, not repetitive scans/PRs. No Chat B/C mutual signoff; actual source/rollback/S7/S8/PAPER/LIVE/operator gates remain. No secret access or paid Actions.

## Deployment policy: PAPER epoch rollover vs real-money LIVE

**Mandatory:** [PAPER Epoch & PROD LIVE Deployment Policy V1](docs/canonical/DEPLOYMENT_POLICY_PAPER_EPOCH_AND_LIVE_V1_20261012.md), change `SPOT_V4_PAPER_EPOCH_LIVE_DEPLOY_POLICY_V1_20261012`. If PAPER has zero active signals/positions at cutover, permit a **new isolated PAPER epoch after immutable legacy archive**, preserving historic read access, Telegram public IDs/dedup and no retroactive admissions. Do not reset historical journals. For **PROD LIVE**, never reset order/position/ledger; use exact reviewed Git SHA/tag, exchange/OMS reconciliation, idempotent execution, approved reversible cutover and full postdeploy acceptance. Follow R0/R1/R2 transitive-source scope; no repetitive audits or secrets; root commands are operator-executed. BotTrade repo is a *reference only*.

## Evidence depth and secret boundary (all BOTTRADE chats)

**Required:** [Evidence Depth, Historical Data and Causal Replay Rules V1](docs/canonical/EVIDENCE_DEPTH_AND_CAUSAL_REPLAY_RULES_V1_20261011.md). When an approved task lacks data, deepen relevant NON-SECRET read-only Git/VPS/history/replay/public market evidence without waiting for a new audit instruction. No shallow single-winner generalization; no secret access to API keys, tokens, .env, SSH private keys or Telegram routing values. If sudo/root is needed, create an exact safe command for the operator to run. Do not invent irrelevant gates or delay a proven minimal repair. The existing GOAL LOCK, 20-minute engineering sessions, frozen architecture, real S8 safety gates and zero-paid GitHub Actions remain binding.

# 🚨🚨🚨 GLOBAL WARNING — STOP DEVELOPMENT ABADI / NO SCOPE CREEP 🚨🚨🚨

> [!CAUTION]
> **BERLAKU UNTUK SEMUA PR, SEMUA BRANCH, SEMUA SEKTOR, SEMUA DEVELOPER/AI, DAN SEMUA SESI.**
>
> **TUJUAN PERBAIKAN HARUS SELESAI. DILARANG MEMPERLUAS PEKERJAAN TANPA BATAS.**
>
> **JANGAN UBAH BUG FIX MENJADI REFACTOR BESAR, PROYEK KEAMANAN BARU, RESEARCH ABADI, ATAU RANGKAIAN PR TAMBAHAN YANG TIDAK DIPERLUKAN UNTUK TUJUAN AWAL.**
>
> **BANYAK TES PASS, DOKUMEN, AUDIT, PR MERGED, ATAU SHADOW TIDAK SAMA DENGAN PERBAIKAN SELESAI.**

**THIS IS A REPOSITORY-WIDE WORK RULE, NOT A SINGLE-PR EXCEPTION.** Every PR must follow the existing [Primary System Objective](docs/canonical/PRIMARY_SYSTEM_OBJECTIVE_V1.md), [Change Control](docs/canonical/CHANGE_CONTROL.md), and the requirements below. Canonical trading authority/safety is not weakened by this rule.

### 🔒 GOAL LOCK — WAJIB SEBELUM MENULIS KODE ATAU MEMBUAT PLAN

Every PR MUST state, in its description/checkpoint, **ONE bounded objective**:

1. **MASALAH NYATA:** what is broken, with reproducible evidence and affected component.
2. **HASIL AKHIR YANG DIMINTA:** what must work for the user/operator at the end, using the existing canonical flow.
3. **ALLOWED SCOPE:** the minimum files/owners/contracts that must change to achieve that result.
4. **EXPLICIT NON-GOALS:** features, new strategy, refactors, security architecture, observability, side quests and extra services not essential to this fix.
5. **DEFINITION OF DONE:** exact tests plus a verifiable outcome. For a runtime change: reviewed Git SHA -> safe deploy -> runtime parity -> natural/controlled acceptance evidence; for docs/research-only work: the explicitly requested deliverable and declared review boundary.
6. **ROLLBACK AND SAFETY:** preserve PAPER/LIVE/order authority, existing quality gates, and a workable rollback.

**If a task cannot be connected directly to that objective and Definition of Done, DO NOT ADD IT TO THIS PR.**

### ⛔ STOP SCOPE CREEP — NO MORE ENDLESS PLANNING

- **NO** adding new features, architecture projects, strategy tuning, research lanes, dashboards, security programs, or PR chains while a scoped fix remains unfinished.
- **NO** automatic expansion after a test PASSES. Close its gate. Do not invent the next unrequested gate.
- **NO** treating one research fixture, a speculative risk, or a newly imagined improvement as a deployment blocker without showing an **actual affected code/execution path, credible failure mode, and why the existing isolation/rollback cannot contain it**.
- **NO** rewriting already completed unrelated systems or re-running closed tests without new contradicting evidence.
- **NO** massive documentation/fixture accumulation in place of delivering the working change.
- **NO** relaxing valid entry/RS/flow/anti-chase/invalidation/PAPER/LIVE safety gates just to force a PASS.
- **NO** reusing a known unsafe cutover command; replace it only with a minimal reviewed safe path.

When a NEW issue appears, classify it strictly:

- **DIRECT BLOCKER (P0):** demonstrably prevents the scoped goal or creates material security/data/trading risk on the actual proposed path. **STOP that path, state the evidence and one smallest corrective action.** Prefer a safe bypass/isolation of optional dependencies over expanding the whole architecture.
- **UNRELATED OR OPTIONAL:** record it as a separate future backlog item, not a new prerequisite; **do not implement it inside this PR**.
- **UNCERTAIN:** investigate only enough to decide whether it actually blocks the proposed path. An unproven hypothesis is not automatically a P0 blocker.

**Any scope change requires explicit user/operator approval with its impact on delivery. Do not silently convert the current PR into a different project.** A proven immediate safety risk must block unsafe execution, but it does **not** authorize unlimited unrelated development.

### 📌 ENAM ATURAN WAJIB SETIAP PR — BERLAKU GLOBAL DI SELURUH REPOSITORY

**Berlaku untuk semua scope**: BS, Spot, Capital Rotation, A2, Macro, UI, signal, research, infra, ops, deployment, serta integrasi downstream. Ini melengkapi GOAL LOCK, STOP SCOPE CREEP, batas 20 menit, dan [canonical change control](docs/canonical/CHANGE_CONTROL.md) di atas — **bukan** kebijakan khusus Capital Rotation.

1. **FOKUS SCOPE DAN HASIL AKHIR.** Setiap PR memiliki satu tujuan nyata dan Definition of Done yang disepakati. Pekerjaan lain yang muncul **tidak otomatis menjadi bagian scope atau roadmap**. Bedakan `DIRECT_BLOCKER` yang terbukti dari `OPTIONAL_BACKLOG`; perluasan scope memerlukan persetujuan eksplisit pengguna/operator.
2. **REUSE FIRST — HINDARI CODING ULANG.** Audit modul, dataset, collector, helper, service, dan kontrak yang sudah tersedia di Spot/BS; gunakan implementasi Futures yang sesuai sebagai referensi/parity bila relevan. Prioritas: `AUDIT → REUSE → ADAPTER → EXTEND → BUILD ONLY IF MISSING`. Jangan membuat engine/collector/service baru jika sumber yang ada sudah memadai; jangan membuat Spot bergantung langsung pada runtime Futures tanpa desain dan persetujuan terpisah.
3. **1 SESI IMPLEMENTASI = MAKSIMAL 20 MENIT = MAKSIMAL 1 PR TERFOKUS.** Termasuk pemeriksaan, perubahan, tes, dan laporan akhir. Jangan merangkai beberapa PR atau fase baru dalam satu sesi. Jika ada blocker atau waktu habis: **STOP**, laporkan bukti, perubahan yang sudah/ belum selesai, SHA, status deploy, dan satu langkah terkecil berikutnya. Sesi audit-only atau cutover yang tidak membutuhkan perubahan source tidak wajib membuat PR kosong.
4. **DATA HILANG TETAP UNAVAILABLE, BUKAN ANGKA REKAAN.** Jangan mengisi candle, harga, indikator, fundamental, hasil outcome, atau evidence yang hilang dengan angka palsu, `0` semu, proxy tidak sah, atau data masa depan. Gunakan `null / UNAVAILABLE / STALE / PARTIAL` dengan freshness, denominator, dan provenance. **Satu sumber opsional yang unavailable tidak boleh otomatis menghentikan seluruh proyek** jika jalur lain aman dan tetap dapat divalidasi; bagian yang memerlukan data itu harus fail-closed.
5. **PISAHKAN GIT, DEPLOY, DAN VALIDASI NYATA.** Selalu laporkan secara terpisah: `SOURCE_TESTED → PR_MERGED → RUNTIME_DEPLOYED_EXACT_SHA → RUNTIME_PARITY_PASS → ACCEPTANCE_VERIFIED`. `MERGED` tidak berarti aktif di VPS; tes PASS tidak berarti kualitas strategi/profitabilitas terbukti. Jangan mengulang audit atau menambah PR dokumentasi tanpa keputusan tindakan/penutupan yang jelas. Jika menunggu data/kejadian alami, gunakan status `WAIT_DATA` / `WAIT_NATURAL_EVIDENCE` dan sebutkan review gate.
6. **JAGA BATAS OTORITAS READY / PAPER / TELEGRAM / BE / LIVE.** Setiap PR wajib menyatakan komponen yang **boleh berubah** dan yang **harus tetap**. Jangan mengubah READY, PAPER, Telegram, BE, LIVE/order, atau strategi **di luar scope yang disetujui**. PR research/discovery/observability tetap tanpa trading/execution authority hingga melewati review dan promotion canonical terpisah. PR yang memang secara eksplisit ditujukan mengubah komponen tersebut hanya boleh melakukannya dengan change-control, tes, rollback, dan persetujuan yang sesuai; **LIVE tetap diblokir kecuali ada otorisasi tersendiri**.

**Aturan penutup:** `DONE` harus dinilai terhadap **tujuan PR yang terkunci**, bukan jumlah PR, audit, atau fitur sampingan yang ditambahkan. Masalah unrelated masuk backlog terpisah; jangan menjadikannya blocker otomatis terhadap tujuan utama.

### ⏱️ HARD SESSION LIMIT — MAKSIMAL 20 MENIT

**ALL implementation/review/debug/deploy sessions are max 20 minutes wall-clock, including tests, Git changes, and checkpoint.** One goal per session.

- Minutes 0–3: verify exact goal, current HEAD/runtime, and one blocker.
- Minutes 3–14: implement/verify the smallest action that addresses that blocker.
- Minutes 14–18: targeted regression / safety verification.
- Minutes 18–20: checkpoint with DONE / NOT DONE / BLOCKER / Git SHA / runtime status / next smallest action. **STOP at minute 20.**
- If a gate cannot complete in time: report **WAIT/FAIL/PARTIAL**, preserve safety and continue only in a clearly scoped next session. **Do not invent extra phases or promise a natural market event within 20 minutes.**

### ✅ WHAT COUNTS AS FINISHED?

For **runtime/behavior repairs**:

    evidence of defect
    -> minimum reviewed code fix
    -> targeted regression + relevant cross-contract safety
    -> exact Git SHA safe deployment and rollback
    -> runtime source/hash parity
    -> actual acceptance of the intended behavior
    -> receipt, close

If natural market conditions are needed and absent, report **WAIT_NATURAL_EVIDENCE** honestly; do not claim PASS, fabricate events, or start an unrelated architecture project while waiting.

For **research-only / documentation-only PRs**, finish the requested artifact with explicit limits; do not pretend they deployed runtime logic.

**FINAL STATUS MUST NAME REALITY:** DONE_DEPLOYED_AND_VERIFIED / DONE_DOCS_ONLY / DONE_RESEARCH_ONLY / WAIT_NATURAL_EVIDENCE / BLOCKED_WITH_ONE_PROVEN_CAUSE / NOT_DONE. **NO MORE DEVELOPMENT ABADI.**

---


Binance Spot decision engine / producer (**BS**).

> **Current first objective:** make BS detect useful opportunities early enough,
> decide what is worth trading, estimate the remaining move that is realistically
> capturable, create the complete immutable trade plan, and use forward/actual
> outcomes to improve or retire the rule that produced the decision.
>
> Canonical objective:
> [docs/canonical/PRIMARY_SYSTEM_OBJECTIVE_V1.md](docs/canonical/PRIMARY_SYSTEM_OBJECTIVE_V1.md)

Normative trading rules do not live in this README. Canonical authority is
defined under [docs/canonical/](docs/canonical/README.md).

## Primary System Objective — Program Priority P0

The project is not considered successful merely because it produces many
signals or accumulates large research datasets.

BS must ultimately answer:

```text
1. MARKET LAYAK?
2. KAPAN WINDOW TERBAIK?
3. COIN MANA?
4. ENTRY SEKARANG / TUNGGU / SKIP?
5. BERAPA EXPECTED REMAINING MOVE?
6. BERAPA REALISTIC CAPTURE?
7. DI MANA INVALIDATION, TARGET, DAN EXIT POLICY?
```

The intended closed loop is:

```text
MARKET EVIDENCE
→ EARLY OPPORTUNITY
→ MARKET / WINDOW DECISION
→ COIN SELECTION
→ ENTRY NOW / WAIT / SKIP
→ EXPECTED REMAINING MOVE
→ REALISTIC CAPTURE
→ STRATEGY + PROFILE
→ ENTRY / INVALIDATION / TARGET / EXIT
→ CANONICAL READY
→ IMMUTABLE BS PLAN
→ EXECUTION / OPERATOR ACTION
→ ACTUAL OUTCOME / CAPTURE
→ RESEARCH REVIEW
→ PROMOTE / REPAIR / KEEP TO DECLARED GATE / RETIRE
→ BETTER BS DECISION
```

**Signal count is not the primary KPI.**

Research and engineering should improve at least one of:

```text
EARLIER         detection / visibility / entry timing
BETTER          precision / selection / false-positive & false-negative quality
MORE CAPTURABLE expected remaining move / realistic capture
SAFER           MAE / invalidation / anti-chase / room quality
FASTER CAPITAL  time-to-profit / holding efficiency / capital recycling
MORE REAL       actual capture efficiency / realized result after costs
```

Every active research program must have a decision target, independent unit,
maturity/review gate, and an explicit promotion / repair / retirement path.
`KEEP_COLLECTING` without a declared review boundary is not a valid end-state.

## Current operating mode

```text
ACTIVE_STRATEGY = 4.0.0-rc1-paper
ACTIVE_RUNTIME  = /home/coin_screener_v4_0_0_rc1_1
EXECUTION_MODE  = PAPER_ONLY
LIVE_TRADING    = false
BLOCK_LIVE_ORDER= true
```

The active runtime is a frozen snapshot. A Git merge does not by itself change
running behavior.

## Project boundary

```text
MARKET INTELLIGENCE / SENSORS
  observe what is happening
        ↓
BOTTRADE-SPOT / BS
  decides WHAT is tradable
  + WHEN the plan is valid
  + expected remaining move / realistic capture
  + complete immutable trade plan
        ↓
BOTTRADE-EXECUTE / BE
  decides HOW an already-approved plan is executed
```

Web UI is read-only operator decision support. Research/observability and the
planned Binance Account Intelligence plane do not obtain trading authority from
their evidence.

## Current design capture objectives

For new design/calibration work, use
[Lane Capture Objectives V2](docs/canonical/LANE_CAPTURE_OBJECTIVES_V2.md):

```text
FAST   ~2–12h   ~+4% to +10%
MEDIUM ~1–2d    ~+20% to +40%
SWING  <=~7d    ~+50% to +100%+
```

These are business calibration objectives, not guaranteed returns or fixed TP
prices. The relevant decision quantity is the **causal remaining move from the
proposed entry**.

## Current program priorities

```text
P0  protect causal / authority / runtime integrity

P1  earlier useful detection and visibility
P2  better opportunity and entry selection
P3  causal expected remaining move / realistic capture
P4  strategy/profile/target/exit calibration
P5  independent forward validation and promotion/repair/retirement
P6  actual account capture / capital-efficiency measurement
P7  presentation refinement that helps the operator use the above
```

## Canonical navigation

- **Primary system objective:** [docs/canonical/PRIMARY_SYSTEM_OBJECTIVE_V1.md](docs/canonical/PRIMARY_SYSTEM_OBJECTIVE_V1.md)
- System contract: [docs/canonical/SYSTEM_CONTRACT.md](docs/canonical/SYSTEM_CONTRACT.md)
- Lane capture objectives: [docs/canonical/LANE_CAPTURE_OBJECTIVES_V2.md](docs/canonical/LANE_CAPTURE_OBJECTIVES_V2.md)
- Sector owners: [docs/canonical/SECTOR_REGISTRY.md](docs/canonical/SECTOR_REGISTRY.md)
- Global invariants: [docs/canonical/GLOBAL_INVARIANTS.md](docs/canonical/GLOBAL_INVARIANTS.md)
- Data contracts: [docs/canonical/DATA_CONTRACTS.md](docs/canonical/DATA_CONTRACTS.md)
- Change control: [docs/canonical/CHANGE_CONTROL.md](docs/canonical/CHANGE_CONTROL.md)
- Machine registry: [docs/canonical/canonical_registry.json](docs/canonical/canonical_registry.json)
- Architecture map: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- **Primary-objective research roadmap:** [docs/plans/SPOT_V4_PRIMARY_OBJECTIVE_RESEARCH_ROADMAP_V1_20261002.md](docs/plans/SPOT_V4_PRIMARY_OBJECTIVE_RESEARCH_ROADMAP_V1_20261002.md)
- Active engineering handoff: [docs/plans/SPOT_V4_ACTIVE_STRATEGY_WORKFLOW_HANDOFF.md](docs/plans/SPOT_V4_ACTIVE_STRATEGY_WORKFLOW_HANDOFF.md)
- Current release state: [RELEASE_MANIFEST.md](RELEASE_MANIFEST.md)
- Historical chronology: [CHANGELOG.md](CHANGELOG.md)

## Current research boundary

Research/shadow components are evidence only unless explicitly promoted through
canonical change control.

Their purpose is to improve one of the Primary System Objective decisions.
Current examples include Early Evidence, false-negative review, A2
multi-horizon outcomes, Expected Move calibration, consumed-plan
requalification, R4/R4.1 exact outcomes/target profiles, and R5 promotion
cohorts.

A research producer being `FRESH` is an operational-health fact, not proof that
its hypothesis is valuable or ready for promotion.

## Source of truth

For what is actually running:

```text
deployed exact Git SHA
→ deployment receipt + runtime parity
→ current runtime evidence
```

For intended canonical rules in Git:

```text
docs/canonical/
→ reviewed implementation
→ release record
```

Pre-G0 top-level documentation is preserved in Git history and indexed at
[docs/archive/PRE_G0_TOP_LEVEL_DOCUMENTATION_POINTERS.md](docs/archive/PRE_G0_TOP_LEVEL_DOCUMENTATION_POINTERS.md).

## BS research storage retention

The existing hourly Spot storage-housekeeping owner performs bounded research
evidence retention via `scripts/spot_v4_research_storage_retention_v1.py`.
Large append-only FAST strength audit evidence is rotated under the Signal Dev
lock and retained in compressed form with checksums; stale scheduler logs are
compressed only after age/size/open-file guards pass.

This changes no trading authority or A2 disk guard. See
[docs/releases/SPOT_V4_RESEARCH_STORAGE_RETENTION_V1.md](docs/releases/SPOT_V4_RESEARCH_STORAGE_RETENTION_V1.md).

## Preserved historical README notes

The entries below are retained for chronology. They are not canonical authority.
Use `docs/canonical/` and exact deployed runtime evidence for current behavior.

## 2026-09-30 — FAST consumed-plan requalification shadow V1 deployed

- Exact merged/deployed SHA: `2c230cd489cb42b03ea734058263a9a38929250c`; runtime module/runner parity PASS.
- First natural Signal Dev cycle: sidecar PASS, lifecycle errors 0, 5 consumed-plan registrations, 0 fresh shadow plans frozen because current qualification gates still required WAIT.
- Research-only: decision authority NONE, no historical backfill/new scheduler/automatic promotion, and no admission/READY/PAPER/Telegram/BE/LIVE mutation.
- See `docs/releases/SPOT_V4_FAST_CONSUMED_PLAN_REQUALIFICATION_SHADOW_V1.md`.

## 2026-09-30 — FAST consumed-plan requalification shadow V1 candidate

- Adds a forward-only research shadow for FAST candidates suppressed because the immutable old plan is already consumed before admission.
- A fresh shadow plan can freeze only after the existing current Sonar qualification/Entry Decision gates are actionable; WAIT/RS/flow/anti-chase/resistance/risk semantics are unchanged.
- No historical backfill, no new scheduler, no automatic promotion, and no READY/PAPER/Telegram/BE/LIVE mutation.
- Predeploy targeted zero-argument regression completed 76/76 PASS through the available non-pytest boundary; current-state dry-run registered 4 consumed-plan cases and froze 0 plans because all four still failed current qualification gates.
- See `docs/releases/SPOT_V4_FAST_CONSUMED_PLAN_REQUALIFICATION_SHADOW_V1.md`.

## 2026-09-24 — Active Signal web Trigger xN deployed

- Signal Dev Active web table adds a Trigger column: x1 initial, x2/x3/x4/... repeat confirmation.
- Last trigger time is shown for repeat-trigger owners.
- API projection validates trigger count/identity parity and remains read-only.
- No BS decision, Canonical READY, BE, sizing, or LIVE-order mutation.
- Production release: `3ac53379fb4506a2d7ab5ab35b848ae4bbc4d6b6`; HTTP acceptance and runtime parity PASS.
- Deployment acceptance observed natural `SAGAUSDT x2`; after the owner later closed INVALID, it correctly left the unpinned active table while x2 remained in persisted history.
- See docs/releases/SPOT_V4_SIGNAL_DEV_TRIGGER_SONAR_EVALUATION_V1.md.


## 2026-09-24 — Trigger Sonar natural-cohort V1.1 deployed

- x2/x3/x4 are always explicit evaluation buckets with EMPTY / WAIT_OUTCOME / OBSERVATIONAL status.
- Future trigger events freeze richer trigger-time context for causal review.
- Trigger outcome changes are append-only in the evaluation event ledger; unchanged cycles do not duplicate events.
- Evaluation remains observational only: no automatic promotion, sizing, BE, or LIVE-order authority.
- Exact deployed SHA: 332400b249427f2d06b2cb5d198c51c8ea388244; runtime parity and natural-cycle acceptance PASS.
- Current forward cohort: x2=1 WAIT_OUTCOME, x3=0 EMPTY, x4=0 EMPTY; no quality conclusion yet.
- Outcome transition ledger dedupe verified on the next natural cycle.
- See docs/releases/SPOT_V4_SIGNAL_DEV_TRIGGER_SONAR_EVALUATION_V1.md.

## 2026-09-24 — Signal Dev Trigger Sonar + Evaluation V1 deployed

- Repeat same-symbol READY while the PAPER owner is active remains trigger-only with zero additional capital.
- The existing owner Telegram card is edited to show Trigger x2/x3/x4/...; no second entry card is sent.
- Forward evaluation groups exact post-activation trigger events by multiplier and measures TP1 vs INVALID outcomes; pre-activation triggers are frozen as baseline-only.
- Evaluation is observational only; no automatic promotion, BE mutation, or LIVE-order change.
- Final deployed SHA: cfe1becba450a071d3394372acd3f1e1565681be; exact runtime parity PASS.
- Natural cycle PASS with lifecycle errors 0; evaluation activation froze 1 pre-activation trigger as baseline and started the forward cohort at sample_count=0.
- See docs/releases/SPOT_V4_SIGNAL_DEV_TRIGGER_SONAR_EVALUATION_V1.md.

## 2026-09-24 — Active-symbol exposure trigger guard deployed

- Same-symbol Canonical READY no longer implies another Signal Dev PAPER position while an earlier position is economically active.
- Later READY identities become one-shot SIGNAL_DEV_TRIGGER_ONLY evidence with additional_capital=0.
- FULL_TP1_V1 now exposes a separate position_state; TP1 closes PAPER exposure while TP2+ lifecycle observation can continue.
- Existing historical concurrent PAPER signals are not rewritten.
- Canonical READY/entry/SL/TP, Strategy/Profile, BE and LIVE-order authority are unchanged.
- Exact deployed SHA: a59852a2cb9388c3369b0474e64cc76edcdf43f3; runtime parity PASS.
- Natural post-deploy Signal Dev cycle: schema 1.2.0, status PASS, lifecycle errors 0.
- See docs/releases/SPOT_V4_ACTIVE_SYMBOL_EXPOSURE_TRIGGER_V1.md.

## 2026-09-22 — Unified Invalidation Research V1 Phase 3 deployed

- Phase 3 consumes `SPOT_V4_UNIFIED_MARKET_CONTEXT_V1` and separates research evidence for 5M generation invalidation from 15M thesis invalidation.
- PR #201 deployed source: `c6946009d2a77ca32fdd47a90ef9d5901cc327aa`.
- Phase 1+2+3 targeted regression: 20/20 PASS; runtime Git-blob parity 3/3 PASS.
- Natural systemd cycle: success / exit 0; 70 opportunities processed, 53 complete geometry, 17 safe structural waits, zero errors.
- Micro-invalidation bands and the 3% thesis-risk ceiling are telemetry only; stop widening is forbidden.
- No new timer and no opportunity/context/strategy/entry/invalidation/READY/paper/Telegram/BE/LIVE mutation.
- See `docs/releases/SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1_RUNTIME_CLOSEOUT.md`.

## 2026-09-22 — Unified Market Context V1 Phase 2 deployed

- Phase 2 now consumes `SPOT_V4_UNIFIED_OPPORTUNITY_V1` and attaches causal BTC / USDT.D / coin / relative-strength context to the unchanged `opportunity_id`.
- Final implementation source: `c806168ce87fd4cd0668f04ebd0a0f7b63fd178f` after PR #198 plus the PR #199 exclusive runner-lock closeout.
- Targeted staging regression: 18/18 PASS.
- Runtime verification: 70/70 contexts complete with zero context/global errors; observed Phase-2 runtime was about 8.6–14.9 seconds per 70-opportunity cycle across staging/manual/natural verification.
- No new timer: the existing 5-minute Strategy Matrix research scheduler runs Phase 1 then Phase 2 as fail-open sidecars.
- No opportunity/provenance/strategy/READY/paper/Telegram/BE/LIVE mutation; Phase 2 has `decision_authority=NONE` and `execution_effect=NONE`.
- See `docs/releases/SPOT_V4_UNIFIED_MARKET_CONTEXT_V1_RUNTIME_CLOSEOUT.md`.

## 2026-09-22 — Telegram causal market block V2.6 deployed

- Restores BTC / USDT.D / relative-strength context to Signal Entry cards.
- Public values are Indonesian: NETRAL, NAIK, TURUN, KUAT, LEMAH, SEARAH.
- Context comes from the immutable Decision Packet, never a live re-query.
- Missing causal context is shown explicitly.
- Lifecycle V3.3 presentation revision refreshes active modern BS# cards in place.
- Full repository regression: 1647/1647 PASS.
- No trading-logic or canonical-value mutation.
- Exact deployed SHA: `2b63613cf61f7cb5ff97394142bcf78b3fdb70be`; runtime parity PASS; `error_count=0`; active Signal Entry refresh 18/18.

## 2026-09-22 — Telegram Indonesian V2.5 + Signal Entry Refresh V3.3 candidate

- Entry time: `Waktu: DD-MM-YY | HH:MM WIB`.
- Public Signal Entry labels are Indonesian.
- TP/SL event timestamps use minute precision.
- Lifecycle V3.3 refreshes active modern `BS#...` cards in place when the presentation revision changes.
- Legacy public identities and terminal historical cards are not mass-rewritten.
- Full repository regression: 1644/1644 PASS.
- No trading-logic or canonical-price mutation.

## 2026-09-21 — Telegram TP-hit + price precision V2.4 deployed

- TP hit time moves to a second line: `✅ HH:MM WIB`.
- TP percentages remain unchanged.
- SL/TP prices are rounded for Telegram only using entry-aware precision.
- Long values such as `157.572846568` become `157.57` when Entry is `147.47`.
- Low-price examples preserve needed precision, e.g. `0.02893456 → 0.02893` for Entry `0.02782`.
- No canonical price, target-hit, READY, strategy, BE or LIVE-order mutation.
- Exact deployed SHA: `a4ade7c6ae53a49e12efebdd22552f0dbd29a4f1`; runtime parity PASS; `error_count=0`.

## 2026-09-21 — Telegram pre-cutover snapshot retry hardening

- Historical mapped episodes with missing decision snapshots fail closed as a legacy NOOP.
- V3-native post-cutover signals still hard-error if causal decision evidence is missing.
- No retrospective causal reconstruction and no trading-state mutation.
- Regression: targeted 12/12 PASS; full repository 1638/1638 PASS.

## 2026-09-21 — Telegram INVALID compact card V2.3 deployed

- INVALID lifecycle cards use `🔥SIGNAL ID BS#...`.
- TP rows are omitted after invalidation.
- SL shows the invalid event marker/time.
- Duplicate separators are removed.
- Existing single-message lifecycle remains unchanged.
- Presentation-only; no strategy/READY/entry/target/BE/LIVE mutation.
- Exact deployed source SHA: `8efca6abe294b14ee976c55286de8218ef244442`.
- Runtime dispatcher `error_count=0`; legacy snapshot retry drift fixed by PR #180.

## 2026-09-21 — Telegram BF-style presentation V2.2 deployed

- Final source SHA: `6b0399d4d662ba333334bfdad0e8a2af655b15bc`.
- Spot READY now uses the established Bottrade Futures Telegram surface: HTML `<code>` for Entry/SL/TP, no inline keyboard on new cards, one card edited through lifecycle.
- PR #176 explicitly clears legacy V2.1 inline keyboards on the next material V3.2 edit.
- Public cards keep `BS#...`; canonical `MSP-...` identity remains internal/auditable.
- Live acceptance: `BS#400429` / `MASKUSDT` / Telegram message `16916`.
- Runtime hash parity PASS; targeted 45/45 PASS; full repository 1636/1636 PASS; natural runtime `error_count=0`; Multi-Strategy timer ACTIVE.
- No strategy, READY, entry, target, paper-settlement, BE or LIVE-order behavior change.
- See `docs/releases/TELEGRAM_BF_STYLE_V2_2_RUNTIME_CLOSEOUT.md`.

## 2026-09-20 — Early Setup/Profile V1.1.1 latency + fairness patch

- Natural post-deploy cycle PASS at 2026-09-20T08:15:15Z: schema 1.1.1, 5/5 active WATCH episodes scanned, AXL re-observed, error_count=0; no promotion.

- Existing V1.1 forward observer had a scheduler starvation defect: newest-first + 3-symbol truncation left AXLUSDT unobserved while newer WATCH episodes occupied the budget.
- V1.1.1 keeps the same observer/path, orders unresolved episodes by unseen/least-recently-observed, and uses a bounded auto-burst up to six symbols when needed for same-cycle coverage.
- Added explicit detection→break→entry-open→observer latency decomposition; legacy `entry_latency_seconds` remains compatible.
- No new shadow, no historical backfill, and no Entry/READY/Telegram/BE/LIVE authority change.
- See `docs/SPOT_V4_EARLY_SETUP_PROFILE_FORWARD_V1_1_1_LATENCY_FAIRNESS.md`.

## 2026-09-20 — SKL FAST_MOMENTUM entry/invalidation repair diagnostic V1

- Track D's single confirmed execution-repair case was preregistered into a bounded counterfactual study.
- SKL causal FAST geometry used only data through 2026-09-17T22:32:38Z but was materialized ~12.71 minutes later, after the first usable 0.00370 touch.
- Same frozen early geometry (0.00370 / 0.00361689 / 0.00390) scores TP1_FIRST when materialized at detection; exact late EPLR (0.00403 / 0.00399594 / 0.00424) remains STOP_FIRST.
- Carrying the old stop to the late entry would require 10.25% risk and is rejected ex-ante; stop widening is not the repair.
- Result supports early causal-geometry materialization research only; no production/READY/Telegram/BE/LIVE change and no new shadow.
- See `docs/SPOT_V4_SKL_FAST_MOMENTUM_ENTRY_INVALIDATION_REPAIR_V1.md`.

## 2026-09-20 — Planner Refresh origin/chase observability hardening

- Planner Refresh V1.2 now separates source detection move from actual planner-entry chase in its mutable summary.
- Existing immutable `EPLR-*` plan attempts are not rewritten.
- SKL illustrates the defect: source detection move +6.25%, but true planner entry chase from original checkpoint +14.488636% and planner-entry drift from detection +7.754011%.
- Staging replay produced 39/39 byte-identical shared immutable plans and zero mismatches.
- No entry/SL/TP/blocker/P4/READY/Telegram/BE/LIVE change and no new shadow.
- See `docs/SPOT_V4_PLANNER_REFRESH_ORIGIN_OBSERVABILITY_V1.md`.

## 2026-09-20 — Exact EPLR Failure Attribution V1 result

- Track D is complete at a valid partial-maturity boundary.
- 10 planner-admissible EPLR plans classify as 4 winner controls, 1 execution-repair candidate, 4 unresolved STOP rows, and 1 ambiguity.
- SKLUSDT FAST_MOMENTUM is the single `REPAIR_LATE_OR_TIGHT_EXECUTION` row: original frozen TP1 arrived 975 minutes after stop and post-stop MFE reached +39.95%.
- None of the five STOP rows has a completed 48h post-stop window yet, so direction-failure count remains zero.
- No Early Setup V1.1 backfill, classifier promotion, production repair, runtime deploy or new shadow.
- See `docs/SPOT_V4_EPLR_FAILURE_ATTRIBUTION_V1.md`.

## 2026-09-20 — Exact EPLR Failure Attribution V1 preregistered

- Track D freezes the 10 pre-outcome planner-admissible `EPLR-*` plans before opening post-stop recovery evidence.
- Reuses existing Entry Timing Forensic V1 policy: 48h post-stop window and +2% partial-recovery floor.
- Historical Early Setup/Profile Forward V1.1 backfill is forbidden; current clean forward V1.1 cohort remains separate.
- No classifier, production repair, READY, Telegram, BE, runtime or LIVE mutation.
- See `docs/SPOT_V4_EPLR_FAILURE_ATTRIBUTION_V1.md`.

## 2026-09-20 — Strategy Matrix exact EPLR outcome bridge complete

- Pre-outcome contract was frozen first at `38a7b161954b22451e9a21182acc30238930e0a8`.
- Exact `EPLR-*` settlement coverage is now 37/37 with zero market-fetch errors and no legacy `EPL-*` or detection-movement outcome substitution.
- Frozen observation: 2026-09-20T04:56:18Z; 26 plans have complete 24h horizons and 11 remain younger than 24h.
- Pre-registered planner-admissible cohort: 10 rows → 4 TP1_FIRST / 5 STOP_FIRST / 1 same-5M entry-invalidation ambiguity; 9 decisive, TP1-first 44.44%.
- The other 27 remain diagnostic-only regardless of favorable path because they were blocked/non-reviewable at freeze time.
- Track C closes the outcome-identity gap but authorizes no promotion, runtime change or new shadow.
- See `docs/SPOT_V4_STRATEGY_MATRIX_EPLR_PLAN_OUTCOME_BRIDGE_V1.md`.

## 2026-09-20 — Strategy Matrix EPLR outcome bridge preregistered

- Track C freezes exact `EPLR-*` planner identity before any market settlement.
- 37/37 planner files and plan hashes match frozen V3.1; 37 unique EPLR identities.
- Entry types: 19 CURRENT_PRICE / 8 PENDING_PULLBACK / 10 PENDING_RETEST.
- Planner-admissible cohort is 10; 27 blocked/non-reviewable plans remain diagnostic-only.
- Settlement is frozen to closed 5M, 24h evidence horizon, pre-fill invalidation, fill-bar exclusion and explicit same-bar ambiguity.
- Detection movement and legacy `EPL-*` outcomes are not accepted as `EPLR-*` lifecycle outcomes.
- No runtime/READY/Telegram/BE/LIVE mutation and no new shadow.
- See `docs/SPOT_V4_STRATEGY_MATRIX_EPLR_PLAN_OUTCOME_BRIDGE_V1.md`.

## 2026-09-20 — Track B Continuation Character Profile V3 complete

- Preregistration was frozen first at `fd61d180c9f2d725b7bb6dea3717571475d392bf`; V3.2 outcomes were opened only afterward.
- Strict causal/full-plan cohort: 77 rows, split 24 development / 53 holdout.
- Same-window baseline TP1_FIRST: 20.83% development and 19.23% holdout.
- Pre-registered `HTF_SETUP_THEN_LTF_REACCEL` scored 25.00% development (+4.17pp) and 26.92% holdout (+7.69pp); it failed both 65% absolute-rate and +10pp uplift gates.
- No profile passed; no blocker promoted; P3 remains HOLD.
- BOS ordering alone is rejected as a sufficient Continuation entry profile. Next independent evidence must add entry-location/pullback/acceptance/extension geometry before outcome.
- Runtime/READY/Telegram/BE/LIVE are unchanged; no new shadow and no deploy.
- See `docs/SPOT_V4_CONTINUATION_CHARACTER_PROFILE_DISCOVERY_V3.md`.

## 2026-09-20 — Continuation Character Profile Discovery V3 preregistered

- Track B restarts profile discovery from corrected V3.1/V3.2 evidence; the superseded old profile candidate is not reused.
- Outcome-free V3.1 eligibility: 163 generations → 139 full-plan PASS → 77 strict causal-profile rows.
- Chronological split frozen at 2026-09-16T00:00:00Z: 24 development / 53 holdout.
- Only `HTF_SETUP_THEN_LTF_REACCEL` has pre-outcome sample >=10 in both windows: 12 development / 26 holdout.
- Frozen acceptance: >=10 routed and >=8 decisive per window, TP1_FIRST >=65% in both windows, and >=+10pp uplift over the same-window eligible structured Continuation baseline.
- Outcome is not read in preregistration; no runtime/READY/Telegram/BE/LIVE mutation.
- See `docs/SPOT_V4_CONTINUATION_CHARACTER_PROFILE_DISCOVERY_V3.md`.

## 2026-09-20 — Macro Target Tick Ceiling V1 deployed

- PR #152 merged at `80aef864256ddc87399c9ff0414669d1d7ca4a28`.
- Active PAPER runtime module hash matches merged source: `a722b8ff5084d3eb7a7074e489c47e76871fecc8d5c5a358001d18767dcfc6d0`.
- Natural post-deploy systemd cycle: exit 0 / result success / errors 0 / signal_count 373.
- No service/timer restart, historical rewrite, Continuation change, BE change or LIVE-order change.
- Deployment receipt SHA: `3f9d714af6e9719c0ad3975f3df2ea65b36c2c6665236ebdc91d33eb2749b979`.
- See `docs/SPOT_V4_MACRO_TARGET_TICK_CEILING_V1.md`.

## 2026-09-20 — Macro Target Tick Ceiling V1

- Root cause of V3.2 Macro target defects is fully decomposed: 43 policy-1.0 legacy rows + 3 policy-2.0 transitional rows + 160 policy-2.1 tick-floor rows = 206 defects.
- All 163 current policy-2.1 raw plans satisfy `TP1 >= max(4%,2R)`; generic target floor normalization reduced 160 below the minimum after tick normalization.
- Candidate `TARGET_MINIMUM -> ROUND_CEILING` restores 163/163 current-policy rows while preserving entry 163/163, stop 163/163, and changing TP1 by at most one tick.
- Future Macro signals align to intended `1.2.1-paper`; historical 1.1/1.2 signals remain immutable.
- Continuation, room, risk, anti-chase, BE and LIVE semantics are unchanged.
- Pre-merge validation: 43/43 targeted and 113/113 broad regression PASS.
- See `docs/SPOT_V4_MACRO_TARGET_TICK_CEILING_V1.md`.

## 2026-09-20 — P2 V3.2 Owner-Aware Outcome Join + Failure Decomposition

- V3.1 feature matrix remains immutable; V3.2 joins outcomes only by exact identity.
- 409 owner plans decomposed: 39 GOOD, 230 TARGET_GEOMETRY_DEFECT, 7 ENTRY_GEOMETRY_DEFECT candidates, 133 UNRESOLVED, 0 PROFILE_BLOCKER.
- Exact full-plan lifecycle outcome exists for 372 MSP plans; 37 Strategy Matrix planners remain outcome-scope-limited because no exact `EPLR-*` outcome exists.
- 794/794 frozen detection clusters join Early Entry movement outcome; 694 are complete at 24h and 100 remain WAIT_HORIZON.
- Macro Scalp split: 1.1 = 43/43 target-geometry defect; 1.2 = 163/166 target-geometry defect, 1 GOOD, 2 unresolved.
- Continuation: 38 GOOD, 24 target-geometry defect, 7 entry-geometry candidates, 94 unresolved.
- 13 secondary management-profile candidates require TP1-only followed by later invalidation.
- Next work split: Macro target-geometry reconciliation; Continuation character-profile discovery; exact Strategy Matrix EPLR plan-outcome bridge.
- See `docs/SPOT_V4_P2_V3_2_OWNER_AWARE_OUTCOME_FAILURE_DECOMPOSITION_V1.md`.

## 2026-09-20 — P2 V3.1 Multi-Strategy Point-in-Time Dataset Freeze

- Frozen 957 independent units: 794 `detection_id` clusters + 163 `CONTINUATION_V4` generation clusters.
- Outcome sources are excluded; `fill_price` is excluded because all 372 frozen MSP fills occurred after their decision timestamp.
- Exact Macro Context coverage: 767/794 detections.
- Native causal structure: 85 Strategy Matrix owner signals + 116 Continuation generations.
- P3/P4 planner evidence: 37/37 decision-time full-plan PASS.
- Decision-time plan geometry: Continuation 139/163 PASS, Macro Scalp 3/209 PASS, Matrix planner 37/37 PASS. These are plan-integrity labels, not trading outcomes.
- Restored active Strategy Matrix classifier/runner source to Git using byte-identical runtime/staging files; no runtime file changed and no deploy/restart occurred.
- Next gate: `P2 V3.2 OWNER-AWARE OUTCOME JOIN + WITHIN-OWNER FAILURE DECOMPOSITION`.
- See `docs/SPOT_V4_P2_V3_1_MULTI_STRATEGY_POINT_IN_TIME_DATASET_FREEZE_V1.md`.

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
