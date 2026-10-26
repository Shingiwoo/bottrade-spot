## Sesi 9 regression closeout — 2026-10-26

Sesi 9 is regression-only. No selector code or runtime release was changed.

Regression PR #1683 (750971eec9ff3ad90713e920dea6d81890ad512e) adds an explicit matrix for the current selector contract and refreshes one stale UI assertion from the pre-Sesi-8 English labels to the current Indonesian operator labels.

Verified:
- generic WATCH -> excluded;
- HISTORY_ONLY -> excluded;
- STALE_OR_SUPERSEDED -> excluded;
- UNAVAILABLE_EXACT_CURRENT_M19 -> excluded;
- EXACT_CURRENT_M19_WAIT_NO_ACTIVE_GENERATION -> excluded;
- canonical READY -> eligible;
- exact M19 QUALIFIED -> NEAR_ENTRY eligible;
- exact M19 reclaim-only wait -> REENTRY eligible;
- 0/4 -> valid;
- weak padding -> absent;
- extended rank-1/pump candidate -> cannot displace lower-ranked valid tradeability.

Focused suite: **38 PASS**. Production selector SHA256 remains 6d9dd202e78b15090e14f2cfb0002cf8ffce54930e43e1874cd03835394ce1d0.

Natural VPS evidence at closeout:

    rows                    = 93
    WATCH                   = 68, selected 0
    HISTORY_ONLY            = 20, selected 0
    M19 unavailable         = 28, selected 0
    eligible/current        = POWRUSDT READY
    selected_count          = 1
    empty_slot_count        = 3
    padding_weak_candidates = false

No deployment was required because runtime code was unchanged.

---

# M37 Primary-4 Tradeability Eligibility — Production Cutover 2026-10-24

## Scope

Sesi 3 hanya mengubah **existing M37 Candidate Reconciliation Primary-4 eligibility/sort**.

Tujuan:
- generic `WATCH_BUILDING` / Pure BS / Fresh Rotation / FAST Strength tidak cukup untuk Four Priority;
- Four Priority menjadi maksimum empat kandidat yang paling dekat untuk **operator trade review**, bukan empat discovery candidate teramai;
- current execution/qualification evidence dari existing M19 menjadi pembeda;
- kandidat WATCH/REENTRY/CAPTURED/NOT NOW tetap ada di Candidate Reconciliation dan tidak dihapus;
- slot boleh kosong;
- Web tetap read-only dan tidak membuat BUY/READY authority.

Implementation PR: **#1611**  
Deploy SHA: `aef0558081b821191c0db83218807a048d490f3f`.

## Source and governance checked

SOP canonical tetap `SOP-ANALISIS-CRYPTO-v2.1`.

Addendum V2.2 tetap observational/shadow: `RECHECK_ENTRY_NOW` bukan BUY. Alur tetap:

```text
Discovery
-> Movement Stage
-> Lane
-> First Detection
-> Timing Recheck
-> Final Qualification
-> Canonical READY
```

Canonical M19 Qualification tetap owner gate. M37 **tidak** menghitung ulang risk, resistance, momentum/flow atau entry policy.

Official Binance Spot REST Market documentation juga diperiksa pada 2026-10-24:
`https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market`.

Sesi ini tidak mengubah Binance API/order behavior.

## Defect sebelum repair

Production snapshot sebelum cutover mempunyai empat Primary-4:

```text
SAHARAUSDT  WATCH_BUILDING
ZKPUSDT     WATCH_BUILDING
BARDUSDT    WATCH_BUILDING
HYPERUSDT   WATCH_BUILDING
```

Sebagian candidate:
- exact M19 unavailable;
- execution gate false;
- masih WAIT structure/reclaim;
- atau hanya unggul discovery rank.

Jadi existing selector masih memilih protected discovery visibility, bukan current trade-review proximity.

## New read-only tradeability states

M37 sekarang menerbitkan:

```text
READY
NEAR_ENTRY
REENTRY
WATCH
CAPTURED
NOT_NOW
```

Ini **presentation eligibility**, bukan trading decision authority.

### READY

Eligible bila existing exact Canonical READY current masih valid.

Tidak ada perubahan ke READY producer/registry.

### NEAR_ENTRY

Eligible hanya bila exact-current M19 menghasilkan:

```text
qualification_status = QUALIFIED_RESEARCH_CANDIDATE
qualification_pass   = true
entry_policy_status  = ENTRYABLE_RESEARCH_CANDIDATE
lane                 = FAST / MEDIUM / SWING
```

Ini tetap research-qualified review state sampai Canonical READY benar-benar terbit.

### REENTRY

Eligible hanya untuk exact-current M19:

```text
qualification_status = WAIT_EXECUTION_READINESS
entry_policy_status  = ENTRYABLE_RESEARCH_CANDIDATE
lane                 = FAST / MEDIUM / SWING
execution gate       = false
```

dan blocker exact hanya salah satu:

```text
WAIT_5M_RECLAIM_OR_HL
WAIT_15M_RECLAIM
```

Execution state harus sama dengan M19 `reason_codes`, serta tidak boleh berada di active resistance.

Ini berarti slot hanya dipakai saat upstream qualification sudah melewati gate sebelumnya dan tinggal reclaim trigger, bukan karena rank discovery.

## Explicit exclusions

Tidak boleh masuk Primary-4 bila:

```text
M19 exact unavailable
generic WATCH_BUILDING
WAIT_ENTRY_POLICY
WAIT_15M_STRUCTURE_RESET
WAIT_5M_BEARISH_STRUCTURE
WAIT_ACTIVE_RESISTANCE
WAIT_BETTER_ENTRY
WAIT_RISK_POLICY
WAIT_INVALIDATION_AUTHORITY
WAIT_SUPPORT_SAFE_INVALIDATION
WAIT_THESIS_INVALIDATION / WAIT_THESIS_RESET
WAIT_LIQUIDITY
WAIT_OWNER_CONFLICT
WAIT_LANE_EVIDENCE
CHASE_PREMIUM_WITHOUT_REBASE
CAPTURED_BUT_EXTENDED
CURRENTLY_INVALID
STALE_OR_SUPERSEDED
HISTORY_ONLY
ambiguous exact Opportunity identity
```

M37 tidak menambah minimum room percentage baru. Existing M19/M10 gate tetap source truth.

## Ordering

Semantic order:

```text
1. READY
2. NEAR_ENTRY — exact M19 QUALIFIED
3. REENTRY — exact M19 reclaim-only wait
4. discovery evidence/rank only as tie-break
```

REENTRY tie-break:
`WAIT_5M_RECLAIM_OR_HL` sebelum `WAIT_15M_RECLAIM`.

Tidak ada opaque score baru.

Selector metadata:

```text
phase = M37_PRIMARY4_TRADEABILITY_V1
selection_method = EXACT_CURRENT_M19_TRADEABILITY_LEXICOGRAPHIC_NO_SCORE
padding_weak_candidates = false
```

## Candidate continuity

Primary-4 exclusion **tidak menghapus candidate**.

Pre-deploy shadow terhadap production source membuktikan:

```text
protected rows before = 67
protected rows after  = 67
exact identity set    = identical
```

Pada shadow snapshot tidak ada candidate exact-current yang memenuhi rule, sehingga Primary-4 menjadi 0/4. TREE dan BMT tetap ada sebagai WATCH dan mempunyai explicit exclusion reason.

## Tests

Exact source targeted suite:

```text
25 PASS
Python compile PASS
app.js syntax PASS
git diff --check PASS
```

Regression mencakup:
- generic WATCH tidak mengisi slot;
- WAIT_ENTRY_POLICY tetap WATCH meskipun copied execution state terlihat ready;
- BMT/TREE-style structural reset tidak masuk;
- 5M/15M reclaim-only exact M19 boleh menjadi REENTRY;
- exact M19 QUALIFIED menjadi NEAR_ENTRY;
- Canonical READY tetap tertinggi;
- active resistance, bearish structure, anti-chase dan extended tidak masuk;
- empty slot tetap empty;
- discovery rank hanya tie-break setelah tradeability tier;
- lifecycle projection Sesi 2 tetap PASS.

Satu legacy K3 suite tidak dipakai sebagai acceptance karena baseline test tersebut sudah stale terhadap current production layout/helper sebelum Sesi 3. Tidak dilakukan repair unrelated.

## Controlled production cutover

Old Web release:

```text
/home/coin_screener_v4_0_0_rc1_1/presentation/releases/a056a3e88786ddb351a74ee1bc567fd119bbd6a4
```

New Web release:

```text
/home/coin_screener_v4_0_0_rc1_1/presentation/releases/aef0558081b821191c0db83218807a048d490f3f
```

Hanya `fresh-rotation-web.service` direstart.

Production receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/presentation/deployments/m37_primary4_tradeability_20261024/deploy.receipt.txt
```

Final receipt:

```text
TARGETED_TESTS=25_PASS
PYTHON_COMPILE=PASS
JS_SYNTAX=PASS
SOURCE_PARITY=PASS
WEB_API_READY=PASS
WEB_SERVICE_ACTIVE=YES
WEB_SOCKET_ACTIVE=YES
RUNTIME_CWD_EXACT_RELEASE=YES
GENERIC_WATCH_PRIMARY4=BLOCKED
M19_UNAVAILABLE_PRIMARY4=BLOCKED
STRUCTURAL_RESET_PRIMARY4=BLOCKED
BEARISH_STRUCTURE_PRIMARY4=BLOCKED
ACTIVE_RESISTANCE_PRIMARY4=BLOCKED
ANTI_CHASE_PRIMARY4=BLOCKED
M19_QUALIFIED_PRIMARY4=ELIGIBLE
M19_RECLAIM_ONLY_PRIMARY4=ELIGIBLE
DISCOVERY_RANK_TIEBREAK_ONLY=YES
WEAK_SLOT_PADDING=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
VPS_VERIFY=PASS
FINAL_VERDICT=PASS_CONTROLLED_WEB_DEPLOY
```

## Natural post-cutover snapshot

Immediately after production cutover, market/current producer state yielded:

```text
Primary-4 selected_count = 1
empty_slot_count         = 3

#1 MEGAUSDT
tradeability             = REENTRY
M19 qualification        = WAIT_EXECUTION_READINESS
execution blocker        = WAIT_5M_RECLAIM_OR_HL
reason                   = M19_WAIT_5M_RECLAIM_OR_HL
```

The other three slots remained empty rather than being filled by generic WATCH candidates.

This symbol list is snapshot evidence only and changes naturally with the market.

## Safety

Verified production safety:

```text
decision_authority       = NONE
execution_effect         = NONE
canonical_ready_mutation = false
paper_mutation           = false
telegram_mutation        = false
be_mutation              = false
live_order_change        = false
```

No scanner, producer, scheduler, strategy, M18/M19 rule, Canonical READY owner, PAPER, BE or LIVE execution path was changed.

## Final status

```text
REPAIR PASS
TEST PASS
DEPLOY PASS
VPS VERIFY PASS
GIT DOCS UPDATED BY THIS RELEASE NOTE
```

Sesi 3 M37 Primary-4 tradeability eligibility selesai.
