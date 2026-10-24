## ATURAN UTAMA: SATU PERBAIKAN SAMPAI PRODUKSI (OWNER 24 OCT 2026)
- [ ] AUDIT: satu gejala aktual, bukti awal, akar masalah, acceptance.
- [ ] REPAIR: perubahan terkecil di komponen existing; tanpa sistem, fitur atau syarat baru.
- [ ] TEST: hasil tes minimal positif dan negatif terkait perbaikan.
- [ ] DEPLOY: acceptance lulus → langsung deploy melalui jalur existing; sertakan versi produksi.
- [ ] VPS VERIFY: buktikan dari VPS aktual masalah awal sudah teratasi; jika gagal, perbaiki lingkup sama atau rollback.
- [ ] GIT DOCS UPDATED: perbarui berkas dokumentasi Git existing setelah hasil VPS terverifikasi.
- [ ] BATAS SESI 20–30 MENIT: jika belum tuntas, nyatakan BLOCKED dan gate terakhir yang lulus.

DONE hanya jika REPAIR PASS → TEST PASS → DEPLOY PASS → VPS VERIFY PASS → GIT DOCS UPDATED.
PR merged atau tes lulus saja BUKAN selesai. Tidak boleh beralih ke masalah lain sebelum tuntas.
**Bukti:** satu gejala awal; file/perbaikan; hasil tes; commit/release produksi; verifikasi VPS; rollback; tautan dokumentasi Git.
**Pengecualian hanya untuk policy/docs murni:** deploy = aturan merged ke Git authoritative dan terbaca di checkout VPS; tidak perlu restart aplikasi.
**NO-GO:** fitur/sistem/modul/service/timer/gateway/feeder baru tetap dilarang, meskipun dengan persetujuan.

---
## HARD STOP — OWNER BAN ON NEW SYSTEMS, FEATURES AND WORKAROUNDS (24 OCT 2026)

- [ ] **EXISTING-ONLY:** Every changed runtime component, feature, service, timer, provider, storage and data path already existed before the change. Name each exact existing component and current operational failure below.
- [ ] **NO NEW ANYTHING:** No new feature/module/service/timer/feeder/gateway/pipeline/DB/dashboard/signal owner, parallel read-model or alternate workflow is proposed or deployed, even with approval. If any is needed, **REJECT / NO-GO**.
- [ ] **FIX ROOT CAUSE:** Existing log/API/market-data/READY blocker identified, minimum in-place patch demonstrated, negative tests and production verification included.
- [ ] **READY INTEGRITY:** Do not fake READY or relax entry/risk guardrails to improve signal counts; preserve LIVE/OMS/S7/S8 safety.
- [ ] **NO EXCEPTION VIA APPROVAL:** Operator approval of a new out-of-system feature is NOT an exemption. Do not offer it. Fix existing modules first.

**Missing/failed checkbox above = PR must not merge or deploy.** Policy source: \`AGENTS.md\` and \`docs/canonical/CHANGE_CONTROL.md\`.

## Scope

Describe the exact change and why it is needed.

## Canonical change manifest

```text
CHANGE_ID:
PLAN:
SECTOR_OWNER:
CHANGE_TYPE: RESEARCH | BUGFIX | CANONICAL_PROMOTION | RETIREMENT | GOVERNANCE
CANONICAL_BEHAVIOR_CHANGE: YES | NO

DIRECTLY_AFFECTED:
INDIRECTLY_AFFECTED:
EXPLICITLY_UNCHANGED:

INPUT_CONTRACT_CHANGE: YES | NO
OUTPUT_CONTRACT_CHANGE: YES | NO
SCHEMA_VERSION_BEFORE:
SCHEMA_VERSION_AFTER:

RESEARCH_EVIDENCE:
HOLDOUT:
FORWARD_VALIDATION:

REPLACED_RULE:
RETIRED_COMPONENTS:
ROLLBACK_TARGET:

DEPLOY_SHA:
RUNTIME_PARITY:
DOCUMENTATION_UPDATED: YES
```

## Documentation impact

- [ ] `DOC_IMPACT=MATERIAL`
- [ ] `DOC_IMPACT=DOC_ONLY`
- [ ] `CHANGELOG.md` updated for material implementation changes
- [ ] canonical sector/system contract updated if canonical behavior changes
- [ ] release state updated if ownership/runtime/promotion changes
- [ ] research docs remain explicitly non-authoritative when not promoted

## Safety invariants

- [ ] `LIVE_TRADING=false`
- [ ] `BLOCK_LIVE_ORDER=true`
- [ ] research cannot write canonical READY
- [ ] crypto-only exact-membership boundary preserved
- [ ] BS decides WHAT + immutable plan
- [ ] BE decides HOW to execute only
- [ ] frozen evidence/cohorts preserved unless explicitly versioned

## Verification

```text
SOURCE_GIT_SHA=
DOC_SYNC_CHECK=
CANONICAL_GOVERNANCE_CHECK=
TARGETED_TESTS=
FULL_REGRESSION=
PREFLIGHT=
CUTOVER=
VERIFY=
```

Do not describe software PASS as proof of trading profitability.

## Deployment

- [ ] reviewed exact SHA used
- [ ] no blind `git pull` deployment contract
- [ ] runtime parity/receipt recorded when runtime-affecting
- [ ] rollback target recorded
