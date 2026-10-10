# BOTTRADE-SPOT — P8-S28 Canonical READY → Signal Dev PAPER → Web Exact Identity and Lifecycle Audit

**Date:** 2026-10-10 WIB, read-only forensic QA session (maximum 20 minutes).
**Disposition:** **SEMANTIC AND ADMISSION BOUNDARY IDENTIFIED; NO PRODUCER/WEB BUG PATCH JUSTIFIED; RELEASE REMAINS BLOCKED.**

## 1. Scope, Git and governance

- Repository: `Shingiwoo/bottrade-spot`. P3 Draft PR #1060 exact starting SHA **`cc1a5f3da2817558a35699d1ae3ffaedeba7ebdf`**, base P2 Draft #1058 `14471495d91c55b36e201577c5e965bc7f9bde32`, upstream P1 Draft #1057 `d327930a8894b5c59de05d5d58b21aee4ea2f81b`, `main` `1b589bf4b06f613958e9875bc47627138b9cc4e6`. All three PRs Draft, no merge or deploy.
- Governance: `docs/canonical/CHANGE_CONTROL.md`, `docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md`, P8-S27 READY evidence receipt. BS **alone** owns selection and immutable Canonical READY; Signal Dev PAPER has independent admission/lifecycle, Web has observational presentation, BE alone executes exchange orders. No admission/READY suppression waiver, synthetic signal, new pipeline, scheduler, backfill, Web runtime cutover, BE integration or live order.
- Exact source read: `spot_v4_web/adapter.py::snapshot`, `_economic_position_projection`, `_consumer_state_explanation`, `spot_v4_web/candidate_reconciliation.py::build_candidate_reconciliation`, `screener_v33/spot_v4/fast_admission_lifecycle_v1.py`, `scripts/spot_v4_canonical_signal_dev_paper_v1.py`.
- VPS: `vmi3305168`, production presentation `GET http://127.0.0.1:8877/api/latest` and `/api/v3/live-root` **HTTP 200**, no writes. Read source artifacts under `/home/coin_screener_v4_0_0_rc1_1/research/` by their original owner. **No** root, restart, DB write, snapshot mutation, scheduler control, Telegram, order, or production source edit.

## 2. Distinguish five different domains, never compare their totals as one funnel

| Surface | Meaning / observed number around 10:13 WIB |
|---|---|
| Unified Opportunity | **74** currently retained opportunity contexts, NOT admitted PAPER trades |
| BS `latest.json` contexts | **4** `canonical_ready=true AND plan_status=CANONICAL_READY` **at its own evaluated_at `03:05:59Z`**; latest immutable BS generation plan, not a present-tense executable BUY quote |
| BS `ready_feed.json` | **2,561** accumulated immutable READY feed signals, NOT current READY count; latest feed evaluated `03:05:59Z` |
| Signal Dev PAPER `latest_status.json` | **701** persisted post-activation PAPER signals, **0 newly admitted in the sampled consumer cycle**, **0 active economic PAPER positions**, **1 observation-active signal** (SANTOS); evaluated around `03:12:48Z` |
| FAST gate and admission lifecycle | **1,721 FAST candidates evaluated/suppressed in that cycle**, `gate_admitted=0`. FAST *active-strength* coverage **4/4**, not four BS READY and not 4/1,721. It uses a separate denominator: `LATEST_FAST_READY_GENERATION_WITH_FRESH_CURRENT_FAST_STRENGTH_EPISODE` |
| Web `ready_pending_positions` / `open_positions` | **0 / 0**; arrays projected **only** from persisted active PAPER signals whose **economic `position_state` is `READY` / `OPEN`**, respectively |
| Web Candidate Reconciliation | One AEVO `canonical_ready=true` displayed as `PRIORITY_NOW`; this is **current BS/early evidence** presentation, not an independently active PAPER READY owner or entry authorization |

All values are **snapshot-dependent**. In the user's earlier 09:57 WIB observation the four BS names included **XAI**. During the 10:08–10:14 audit, four BS contexts were **AEVO, FTT, LINEA, RAD**, while XAI's *current* opportunity was `WAIT_TARGET_EXIT_PLAN`; XAI's older immutable READY records remained in the accumulated feed under other opportunity/generation IDs. This is a **real producer-cycle membership change**, not an indication that one of four READY records vanished from Web.

## 3. Exact four-field identity join — four cases, zero admission

The 10:13:38 WIB independent receipt compared **`(symbol, opportunity_id, generation_id, signal_id, plan_hash)`** on each current BS context and the corresponding canonical READY feed signal. Full exact identifiers and SHA256 are preserved **only in the private VPS JSON receipts**. The producer file size/mtime pair was identical before and after reading each artifact; individual producer timestamps are also recorded to avoid pretending the files were atomically captured across asynchronous services.

| BS symbol at 10:13 | Age of *original READY decision* | BS↔feed full identity | Matching admitted PAPER file | Current FAST Strength episode | FAST admission state / direct reason |
|---|---:|---|---|---|---|
| **AEVOUSDT** | ~135 minutes | MATCH | **NO** | **NO** | `HISTORICAL_GENERATION_INACTIVE` / `SONAR_DECISION_MISSING` |
| **FTTUSDT** | ~158 minutes | MATCH | **NO** | **NO** | `HISTORICAL_GENERATION_INACTIVE` / `SONAR_DECISION_MISSING` |
| **LINEAUSDT** | ~42 minutes | MATCH | **NO** | **NO** | `HISTORICAL_GENERATION_INACTIVE` / `SONAR_DECISION_MISSING` |
| **RADUSDT** | ~12 minutes | MATCH | **NO** | **NO** | `HISTORICAL_GENERATION_INACTIVE` / `SONAR_DECISION_MISSING` |

**Finding:** the BS→immutable READY Feed join **works for all 4**. Signal Dev has **no admitted signal file** with any of those exact `(signal_id, opportunity_id, generation_id, plan_hash)` identities; corresponding FAST gate rows show `gate_admitted=false`, **missing current Fast Strength episode**, and `SONAR_DECISION_MISSING`. The absence of PAPER entries is therefore an **upstream admission decision**, **not** a missing Web queue join. No producer policy was altered to force a signal.

**Nuance:** `fast_admission_lifecycle_v1.py` defines `HISTORICAL_GENERATION_INACTIVE` when there is **no current active FAST Strength episode**, even if `is_latest_generation_for_symbol=true`. It must **not** be simplified as “generation already superseded”. The separate admission 4/4 active coverage counts **other** current FAST Strength episode-qualified candidates; it is **not** the coverage rate for these four BS READY plans. Both missing Sonar decision and absent active strength are observable constraints, not proof of a malformed plan.

Also, the BS READY **original decision timestamps** for all four were older than five minutes at this sample, and a recent `canonical.evaluated_at` refresh does **not** reset the immutable decision age. **Do not conflate these ages with P3's freshness test:** current `decisionActionForReady` checks `ui.source_evaluated_at` and exact reconciliation-owner `evaluated_at` (five-minute limit), plus observational quote capture age (two-minute limit); it does **not** directly reject solely by `plan.decision_at` age. The decisive independently observed P8 blockers here are **no active PAPER READY counterpart**, failed FAST admission, and no executable Binance best ask/available depth. No `ENTRY NOW` may be inferred.

## 4. Why Signal Dev `active_signal=OPEN` for SANTOS but Web `open_positions=0`

Exact SANTOS chain (producer source file, canonical feed and Web projection) agrees on immutable signal/opportunity/generation/plan hash identity; Signal Dev's observation lifecycle and the economic PAPER position are **separate state machines**:

| SANTOSUSDT field | Observed (UTC) |
|---|---|
| Signal Dev `state` / Web `lifecycle_state` | `OPEN` (observation continues; **not** economic position OPEN) |
| Signal Dev `observation_state` | `OPEN` |
| PAPER first causal `fill_at` | `2026-10-09T22:01:00Z` |
| `pre_tp1_failure_exit_at` / `position_closed_at` | `2026-10-09T22:31:00Z` |
| Persisted `position_state` | `CLOSED_PRE_TP1_FAILURE` |
| Web `economic_position_state` / `economic_terminal` | `CLOSED_PRE_TP1_FAILURE` / **true** |
| Web `economic_close_reason` | `PRE_TP1_FAILURE_EXIT` |
| Web `active_signals` / `observation_monitoring` | Included in both as observation; **not** an open economic PAPER position |
| Web `open_positions` | **No SANTOS row**, correctly filters `position_state == OPEN` |

`adapter.py` explicitly implements `active_signals = not terminal` **observation lifecycle**, whereas `open_positions` filters **economic** `position_state == OPEN`. `_economic_position_projection` verifies persisted state against the first causal close event. This is **PASS semantic separation**, **not** a lost or unclosed position, and **must not be patched** by mapping `observation_state=OPEN` to a PAPER position.

## 5. Why reconciliation says `canonical_ready=true` for AEVO without `ENTRY NOW`

`candidate_reconciliation.py` merges: Unified Opportunities → current canonical contexts → active PAPER ready plans → early evidence → historical signals, retaining exact opportunity identities. The early-evidence merge can set `row.canonical_ready = bool(evidence.current_ready) OR row.canonical_ready`, causing the **AEVO current BS/early evidence** `canonical_ready=true` and `PRIORITY_NOW` even with no PAPER READY peer. The row's source membership included `EARLY_EVIDENCE`, `CURRENT_CANONICAL_PLAN`, `PURE_BS`, `COINSONAR_V2`; it did **not** include `CURRENT_CANONICAL_READY` sourced from a PAPER-ready peer.

The stronger `current_ready_identity_source=EXACT_ACTIVE_BS_AND_PAPER_READY`, immutable plan `signal_id`, `plan_hash`, and exact canonical lane provenance are set **only after** a separate match to exactly one current PAPER READY plan, context + generation + signal/hash authority. Accordingly AEVO's Web row retained `current_ready_identity_source=null`, `signal_id=null`, `plan_hash=null`, `canonical_lane_source=null`; it **cannot** satisfy P3's fail-closed decision guard. This is a distinction between **BS READY status** and **immediately actionable PAPER-backed plan**, not proof of unsafe execution.

The AEVO `early_evidence_candidates[].consumer_state` read-model directly exposed `paper_signal_present=false`, `paper_admission_state=PAPER_ADMISSION_SUPPRESSED`, `paper_rejection_reasons=[SONAR_DECISION_MISSING]` and `current_fast_strength_episode_id=null` on a stable cycle. During another asynchronous producer window, optional explainability temporarily returned `CONSUMER_EXPLAIN_SNAPSHOT_MISMATCH` with `UNKNOWN_EXACT_CONSUMER_STATE`; this **fails closed** and is not evidence of a persistent new defect. Do not overinterpret single cross-cycle reads.

**Version constraint:** S27 demonstrated production `/static/app.js`, `index.html`, and `candidate-workspace.js` have **3/3 different SHA256** from PR #1060's newer P3 source. The current production Web was **not** cut over to P3 and its field/asset contract must not be assumed identical to the unmerged PR. Absence of P3-specific source fields in older runtime is not independently a producer bug.

## 6. QA, receipts, determination

- Seven existing test suites (Candidate Reconciliation K1/K2, canonical PAPER Signal Dev, FAST Admission Lifecycle, FAST Strength-first gate, Phase9D Presentation, Consumer State S5R) run **122 PASS, 0 FAIL, 1 environment deprecation warning**, unchanged source, QA-only isolated dependencies. `git diff --check` PASS.
- The previous S27 full repository outcome remains **5,025 PASS / 1 FAIL**, sole historical **frozen S7 exact source hash**; no S7 waiver, fixture edit, new holdout or independent successor approval occurred here. No full regression was necessary for a documentation-only, no-behavior-change S28.
- Exact local machine receipt 1: `/mnt/spot/ext/tmp/spot-live-ui-p8-s28-20261010/s28_exact_identity_join_receipt.json` (SHA256 `3c5c17a8f306c118c7678e92a25d5c16bc59b1c9d3f7f57db255bd71b40cb45a`).
- Receipt 2: `/mnt/spot/ext/tmp/spot-live-ui-p8-s28-20261010/s28_cross_component_identity_lifecycle_receipt.json` (SHA256 `61681aea0220e623e3275ee19ca7bf98c89ee562fc4b5ba1a48993e23d7b2cf2`), source mtime/size stable across reads, plus timestamped `/api/latest` observations.
- Focused pytest log: `/mnt/spot/ext/tmp/spot-live-ui-p8-s28-20261010/s28_identity_lifecycle_targeted.log`.

**Decision:** `EXPLAINED_VALID_CROSS_COMPONENT_SEMANTICS_AND_GATE_SUPPRESSION`. Do **not** patch READY producer, admission gate or PAPER/Web read-model merely to equalize numerators. There is no evidence of a dropped **admitted** PAPER signal or a phantom economic OPEN. The upstream Sonar/FAST gate intentionally prevents new admission from these exact four; future source-aligned natural ready must still be evaluated under original risk rules. A future UI naming refinement (e.g., distinguish `BS PLAN READY` versus `PAPER ADMITTED/EXECUTABLE`) is an optional presentation proposal requiring separate review, **not** part of S28 and **not** permission to enable ENTRY NOW.

### Remaining blockers

1. Historical S7 immutable source drift: proceed via owner-approved successor/independent holdout **P8-S29**; no silent fixture changes.
2. No natural active PAPER READY and no fresh Binance Spot executable quote/depth; `ENTRY NOW` positive acceptance still unverified.
3. P1/P2/P3 Draft; P3 100/100 Chromium staging GET-only PASS S26 but not production exact SHA. P8-S30 integration review and P8-S31 controlled Web-only cutover **only after** required gates and explicit approval; do not merge/deploy now.

## Change-control declaration

```text
CHANGE_ID=SPOT_V4_LIVE_UI_P8_S28_CROSS_COMPONENT_READY_IDENTITY_LIFECYCLE_FORENSIC_20261010
PLAN=P8_EXISTING_BS_PAPER_WEB_READ_ONLY_SOURCE_PROVENANCE_AUDIT
SECTOR_OWNER=EXISTING_CANONICAL_READY_SIGNAL_DEV_PAPER_AND_WEB_PRESENTATION_READ_MODEL
CHANGE_TYPE=READ_ONLY_FORENSIC_AND_DOCUMENTATION_RECONCILIATION
CANONICAL_BEHAVIOR_CHANGE=NO
DIRECTLY_AFFECTED=THIS_RELEASE_DOCUMENT_AND_VPS_READ_ONLY_QA_RECEIPTS
INDIRECTLY_AFFECTED=P8_RELEASE_BLOCKER_CLASSIFICATION_AND_NEXT_SESSION_SCOPE
EXPLICITLY_UNCHANGED=CANONICAL_BS_READY,ADMISSION,PAPER_LIFECYCLE,WEB_RUNTIME,BE,TELEGRAM,SCHEDULERS,STRATEGY,PROFILE,S7_PR916_FIXTURES,LIVE_ORDER
INPUT_CONTRACT_CHANGE=NO
OUTPUT_CONTRACT_CHANGE=NO
SCHEMA_VERSION_BEFORE=UNCHANGED
SCHEMA_VERSION_AFTER=UNCHANGED
RESEARCH_EVIDENCE=EXACT_FOUR_FIELD_BS_READY_FEED_JOIN_AND_PAPER_WEB_SNAPSHOT_WITH_SEPARATE_CAUSAL_TIMESTAMPS
HOLDOUT=NOT_COMPLETED
FORWARD_VALIDATION=NO_NEW_FORWARD_VALIDATION
REPLACED_RULE=NONE
RETIRED_COMPONENTS=NONE
ROLLBACK_TARGET=cc1a5f3da2817558a35699d1ae3ffaedeba7ebdf
DEPLOY_SHA=NOT_DEPLOYED
RUNTIME_PARITY=NOT_CLAIMED
DOCUMENTATION_UPDATED=YES
```

**FINAL STATUS: PASS_S28_SEMANTIC_JOIN_FORENSIC_ONLY; NO_PRODUCTION_CHANGES; P8_RELEASE_BLOCKED.**
