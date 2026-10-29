
## OWNER ADDENDUM — FORECAST-FIRST DAN PREDIKSI ARAH (29 Oktober 2026)

**Normative:** Library `SOP-Weekly-Macro-BTC-v1.4.md`, addendum 29 Oktober 2026, dan `AGENTS.md` berlaku untuk modul existing M1–M9 / M27 / M37. Dokumen plan lama yang menyebut `M1–M8 DONE` adalah status kapabilitas kode pada tanggalnya, **bukan bukti weekly forecast lengkap telah diterbitkan**. Tidak mengganti arsitektur, tidak membuat source/timer baru.

### Kewajiban sebelum rilis (M9A/B/C/D → M1)
- **Deadline target:** source preflight Minggu 17.00 WIB; reasoning sejak 19.00; target publikasi 19.00–22.00; retry terakhir 23.30. Emergency Senin 05.30 adalah **LATE**, bukan sukses Minggu. Jika gate gagal, tandai `PARTIAL`/`WAIT_SOURCE`/`FAIL_CLOSED`; tidak boleh menyatakan prediksi mingguan lengkap.
- **M9B** kumpulkan event schedule berikutnya, previous original/revised, consensus beserta sumber dan `as_of`, sejarah, clusters, kondisi BTC, DXY/yields, liquidity, flow, weekend/global catalysts beserta completeness/freshness.
- **M9C** hasilkan prediksi **arah setiap high-impact indicator NAIK / TURUN / STABIL terhadap previous**, **arah surprise** DI_ATAS / DI_BAWAH / DEKAT consensus secara terpisah, **kisaran low–high dengan unit/confidence dan alasan**. Jika arah tidak dapat dipertanggungjawabkan, status `ARAH_BELUM_TERKONFIRMASI` menjadi blocker forecast, bukan diam-diam diganti `STABIL`.
- **BTC weekly path** wajib menyebut bias arah **BASE NAIK/TURUN/SIDEWAYS**, skenario BULL/BEAR bersyarat, path harian berurutan, confirmation US2Y/US10Y/DXY/technical close-retest/flow, path switch, invalidation, area target dan % dari harga referensi.
- **M1/M9D** validasi dan publish hash-verified immutable baseline **sebelum T0**. `PUBLISHED` atau kalender lengkap tanpa arah forecast tidak berarti weekly prediction lengkap. `forecast_generated_before_release=true` dengan 0 row tidak dapat diterima sebagai klaim sukses prediksi.

### Tabel pre-release → post-release wajib di M37
| Previous (original/revised) | Consensus referensi, source/as-of | Prediksi **ARAH + kisaran/unit/confidence** | Official actual + source | Evaluasi **arah + kisaran** |
| --- | --- | --- | --- | --- |
| 40 | 39, verified before T0 | **TURUN**, 33–38 poin, MEDIUM | 35 poin official verified | **SESUAI** arah & kisaran |
| — | UNVERIFIED | ARAH & RANGE BELUM TERSEDIA | actual resmi tersedia | **BELUM BISA DINILAI** |

**Tabel hanya ilustrasi dan angkanya bukan data pasar.** Tampilkan release WIB, indikator, status revisi, surprise, dan penjelasan confirmation BTC. Consensus adalah baseline ekspektasi publik, bukan forecast model. Range saja tidak memenuhi kriteria prediksi. Makro NAIK tidak berarti BTC harus NAIK.

### Verification dan integrity
- Setelah T0, **M2 official** hanya dari publisher yang diverifikasi. Hitung akurasi arah terhadap previous yang dibekukan dan akurasi range terhadap actual secara **terpisah**, beserta surprise vs point-in-time consensus. Jangan beri `SESUAI` hanya dari range tanpa prediksi arah sah.
- **M3** ukur transmisi DXY/yields/flow, BTC closed-bar reaction dan timing; **M7** KEEP/MINOR_REVISE/REBASE/FAILED berdasarkan evidence baru, tidak mengubah frozen forecast; **M8** audit terpisah DATA DIRECTION, RANGE, SURPRISE, TRANSMISSION, BTC DIRECTION/TIMING/MAGNITUDE.
- **No hindsight:** actual yang terbit setelah baseline kosong tidak boleh digunakan untuk mengisi forecast W41–W44. Revisi ke depan harus immutable, diberi timestamp dan tidak mengklaim dibuat sebelum rilis lama.
- **Precedence:** SOP owner + `AGENTS.md` → canonical contract → exact runtime → documented plans. M2 coverage adalah pekerjaan bawahan forecast-first; `M9E PASS` saja tidak boleh menandai M9 weekly COMPLETE.
- **Status W44 yang diaudit:** baseline Senin 26 Oktober 03.43 WIB, `forecast_actual_ranges=[]`, tidak ada reasoning M9C W44; actual M2 bisa masuk namun score forecast `BELUM BISA DINILAI`. Ini **catatan kegagalan** untuk pemulihan proses minggu berikutnya; dokumentasi ini bukan perbaikan fungsi runtime.

---

# Spot V4 — Weekly Macro M9 Full Automation V1

Status: **IMPLEMENTATION-READY PLAN / DOCUMENTATION ONLY / NO RUNTIME CHANGE**

Date: **2026-10-04**

Repository: Shingiwoo/bottrade-spot

Planning base SHA: dc19c5c288e39d8b74804463c70b2bacb612ec45

Canonical methodology:
- SOP-Weekly-Macro-BTC.md V1.1 / CANONICAL / LATEST
- SOP-ANALISIS-CRYPTO-v2.1.md
- docs/plans/SPOT_V4_WEEKLY_MACRO_CONTEXT_V1_20261003.md
- docs/canonical/SYSTEM_CONTRACT.md
- docs/canonical/PRIMARY_SYSTEM_OBJECTIVE_V1.md
- docs/canonical/CHANGE_CONTROL.md

Current completed Weekly Macro stack at planning time:

~~~text
M0  Planning                  DONE
M1  Weekly Baseline           DONE
M2  Official Event State      DONE
M3  Reaction / Transmission   DONE
M4  Current Macro Context     DONE
M5  Live Presentation         DONE
M6  Alert Context             DONE
M7  Revision / Reforecast     DONE
M8  Accuracy Audit            DONE
M9  Full Automation           IN PROGRESS / M9D COMPLETE / NEXT M9E
~~~

M9 turns the existing M1-M8 capabilities into a scheduled, event-aware,
fail-safe automation pipeline. It does not create a new trading system and
does not grant macro trading authority.

---

# 1. Primary objective

The desired operator experience is:

~~~text
1. Build Weekly Macro
2. Verify data/source
3. Build SPOT_V4_MACRO_BASELINE_V1
4. Validate
5. Publish
6. Verify baseline_id + content_hash
7. Observe a natural Unified BS cycle
8. Verify CURRENT_MACRO_CONTEXT
9. Verify Live UI / alert context can read macro
10. Verify macro still has no READY/Paper/BE/LIVE authority
~~~

All ten steps should run automatically on schedule or when a macro event becomes due.

During the week:

~~~text
official macro release
    ↓
automatic M2 event state
    ↓
automatic M3 transmission/reaction checkpoints
    ↓
M4 current context
    ↓
Unified Market Context
    ↓
Unified BS
~~~

When evidence materially conflicts with the active weekly thesis:

~~~text
M7 REFORECAST_REQUIRED
    ↓
scheduled reasoning request
    ↓
validated immutable MACRO_REVISION_n
    ↓
active revision pointer
    ↓
new CURRENT_MACRO_CONTEXT
~~~

At week end:

~~~text
settled realized evidence
    ↓
automatic M8 post-week audit
    ↓
separated DATA / TRANSMISSION / BTC / PATH metrics
~~~

No manual copy/paste should be required in the normal healthy path.

---

# 2. Non-negotiable authority boundary

M9 automates orchestration only.

Throughout M9:

~~~text
decision_authority = NONE
ready_effect       = NONE
execution_effect   = NONE

NEW_READY_OWNER              = NO
NEW_CANDIDATE_ENGINE         = NO
NEW_ALERT_ENGINE             = NO
AUTO_ALTCOIN_BUY             = NO
AUTO_ALTCOIN_REJECT          = NO
PAPER_MUTATION               = NO
CANONICAL_TELEGRAM_MUTATION  = NO
BE_MUTATION                  = NO
LIVE_ORDER_CHANGE            = NO
LEGACY_MACRO_SHADOW_REVIVAL  = NO
~~~

A macro automation failure must degrade only the macro plane.

~~~text
MACRO_FAIL
!=
BS_CORE_FAIL
~~~

The existing rule remains:

~~~text
MACRO CANNOT TURN A TECHNICAL FAIL INTO BUY.
~~~

---

# 3. Current runtime facts that M9 must preserve

The canonical Unified BS timer currently runs every five minutes:

~~~text
deploy/spot-v4-unified-bs-v1.timer

OnCalendar=*-*-* *:00/5:00
Persistent=true
RandomizedDelaySec=10
~~~

The canonical service remains:

~~~text
spot-v4-unified-bs-v1.service
    ↓
scripts/spot_v4_strategy_matrix_shadow_v1.py
~~~

The runner name contains historical strategy_matrix_shadow wording, but it is
the accepted Unified BS orchestrator.

M4 is already consumed by:

~~~text
scripts/spot_v4_unified_market_context_v1.py
    ↓
build_current_macro_context_from_state_root(...)
~~~

M1-M8 already provide:

~~~text
M1  immutable baseline publication
M2  verified event state publication
M3  causal reaction snapshot publication
M4  point-in-time current macro context
M5  live presentation
M6  alert-context binding
M7  immutable revision chain / reforecast request
M8  separated post-week accuracy audit
~~~

M9 must reuse these implementations instead of creating replacements.

---

# 4. Important current automation gaps

The existence of M1-M8 capabilities does not mean full end-to-end automation already exists.

Current gaps to close:

~~~text
A. Weekly reasoning is not yet autonomously scheduled from the repo.
B. Weekly source packet construction / completeness gate is not yet one automatic job.
C. M1 publisher is callable but not automatically driven by weekly reasoning output.
D. M2 CLI is callable but official-actual acquisition is not fully orchestrated.
E. M3 CLI is callable but checkpoint scheduling and evidence preparation are not fully orchestrated.
F. M7 can request reforecast but reasoning/publication is not fully automatic.
G. M8 exists but post-week realized-packet assembly/publication is not fully automatic.
H. End-to-end activation verification is not one canonical state machine.
I. Retry / dead-letter / recovery / run ledger is not yet unified.
~~~

M9 exists specifically to close these gaps.

---

# 5. Design principle — event driven, not continuous heavy reasoning

Full automation does not mean running the full Weekly Macro model every five minutes.

Forbidden:

~~~text
every 5 minutes
→ rebuild Weekly Macro
→ hit every macro source
→ run heavy reasoning
~~~

Required:

~~~text
local scheduler check
→ nothing due
→ exit quickly
~~~

Only due work is executed:

~~~text
weekly build window
event pre-pricing checkpoint
official release polling
reaction checkpoint
reforecast request
post-week audit
~~~

This keeps the system light and avoids unnecessary source traffic.

---

# 6. Target architecture

~~~text
                       MACRO AUTOMATION ORCHESTRATOR
                                  │
               ┌──────────────────┼──────────────────┐
               │                  │                  │
               ↓                  ↓                  ↓
        WEEKLY PIPELINE      EVENT PIPELINE     POST-WEEK PIPELINE
               │                  │                  │
               ↓                  ↓                  ↓
       SOURCE PACKET        DUE CHECKPOINTS      REALIZED PACKET
               │                  │                  │
               ↓                  ↓                  ↓
       REASONING BRIDGE      M2 / M3 / M4             M8
               │                  │                  │
               ↓                  ↓                  ↓
       M1 BASELINE           CURRENT CONTEXT       AUDIT
               │
               ↓
       ACTIVATION VERIFIER

M7 REFORECAST_REQUIRED
               │
               ↓
       REASONING BRIDGE
               │
               ↓
       MACRO_REVISION_n
               │
               ↓
       CURRENT CONTEXT
~~~

Unified BS remains the downstream consumer.

---

# 7. M9 automation models

Introduce automation-only schemas that do not replace M1-M8 objects.

Recommended models:

~~~text
SPOT_V4_MACRO_AUTOMATION_STATE_V1
SPOT_V4_MACRO_AUTOMATION_RUN_V1
SPOT_V4_MACRO_DUE_JOB_V1
SPOT_V4_MACRO_REASONING_REQUEST_V1
SPOT_V4_MACRO_REASONING_RESULT_V1
SPOT_V4_MACRO_ACTIVATION_VERIFICATION_V1
SPOT_V4_MACRO_POSTWEEK_REALIZED_PACKET_V1
~~~

These are orchestration/control-plane objects only.

They must not become trading evidence unless the resulting M1-M8 object is
successfully validated and published.

---

# 8. Automation state root

Use the existing Weekly Macro namespace.

Recommended additions:

~~~text
research/spot_v4_weekly_macro_context_v1/
    automation/
        runs/
        due_jobs/
        reasoning_requests/
        reasoning_results/
        dead_letter/
        locks/
        latest_automation_state.json
        latest_weekly_run.json
        latest_activation_verification.json
        latest_postweek_run.json
~~~

Do not mutate:

~~~text
research/spot_v4_macro_context_v1/
~~~

That is the legacy namespace and still contains historical/current USDT.D dependencies.

---

# 9. Canonical top-level state machine

Weekly automation:

~~~text
IDLE
  ↓
PRECHECK
  ↓
SOURCE_COLLECT
  ↓
SOURCE_VERIFY
  ↓
READY_FOR_REASONING
  ↓
REASONING
  ↓
BASELINE_VALIDATE
  ↓
BASELINE_PUBLISH
  ↓
WAIT_NATURAL_BS_CYCLE
  ↓
VERIFY_CURRENT_CONTEXT
  ↓
VERIFY_PRESENTATION
  ↓
VERIFY_AUTHORITY_BOUNDARY
  ↓
ACTIVE
~~~

Failure branches:

~~~text
WAIT_SOURCE
DEGRADED
RETRY_SCHEDULED
DEAD_LETTER
FAILED
~~~

No failure state may fabricate a baseline.

---

# 10. Weekly scheduling policy

Default M9 behavior should use a configurable Sunday WIB build window.

Suggested configuration, not hard-coded business logic:

~~~text
weekly_preflight_wib          = SUN 17:00
weekly_reasoning_not_before   = SUN 19:00
weekly_publish_target_wib     = SUN 19:00-22:00
weekly_last_retry_wib         = SUN 23:30
weekly_emergency_deadline_wib = MON 05:30
~~~

All scheduler storage remains UTC.

All operator display remains WIB.

Configuration must be environment/config driven.

M9 must never assume U.S. release times are permanently fixed in WIB because
DST changes source-local to WIB conversion.

---

# 11. Weekend blocking-catalyst policy

A high-impact weekend catalyst can be unresolved during the preferred Sunday
publish window.

Examples:

~~~text
OPEC decision
geopolitical escalation
emergency Fed communication
material Treasury / fiscal announcement
~~~

Required policy:

~~~text
BLOCKING_WEEKEND_EVENT = true
AND official result unavailable
→ WAIT_SOURCE
→ bounded retry
~~~

At the configured deadline the automation must choose only a documented policy:

~~~text
A. FAIL_CLOSED_NO_BASELINE
or
B. PUBLISH_PARTIAL_WITH_WAIT_OFFICIAL
~~~

The policy must be explicit in configuration and recorded in the run ledger.

It may not silently invent the event result.

---

# 12. Weekly source packet automation

M9 must build the full input packet required by SOP Weekly Macro V1.1.

Minimum automated packet families:

~~~text
BTC current state
verified seven-day macro calendar
historical macro series
macro cluster state
consensus / nowcast inputs
US2Y / US10Y / DXY
oil / energy when relevant
liquidity context
institutional / ETF context when verifiable
BTC technical geometry
BTC spot/futures flow
pre-pricing state
event clusters
source manifest
completeness
~~~

Source failures remain explicit:

~~~text
COMPLETE
PARTIAL
UNAVAILABLE
WAIT_OFFICIAL
REQUIRES_EXTERNAL_VERIFICATION
~~~

No reasoning worker may receive a packet that hides missing evidence.

---

# 13. Source hierarchy

Preserve SOP source authority.

Official actual/revision:
- BLS
- BEA
- Census
- Federal Reserve
- U.S. Treasury
- Department of Labor
- other official source appropriate to the indicator

Consensus:
- approved market-calendar provider
- provider provenance mandatory
- consensus_as_of mandatory

BTC/crypto:
- reuse existing Binance collection and caches
- do not create duplicate Binance full-market collectors

Cross-market:
- US2Y / US10Y / DXY / oil / equities
- source, value, as_of, fetched_at, freshness and error mandatory
- delayed sources must remain marked delayed

---

# 14. Reasoning provider contract

The repository currently has no canonical autonomous ChatGPT/OpenAI reasoning provider contract.

M9 must add an abstraction rather than hard-code one provider into M1-M8.

Required interface:

~~~text
reasoning_request
    ↓
approved reasoning provider
    ↓
reasoning_result
    ↓
deterministic validator
    ↓
M1 baseline or M7 revision
~~~

Supported deployment modes may include:

~~~text
EXTERNAL_CHATGPT_AUTOMATION
APPROVED_OPENAI_API_PROVIDER
OPERATOR_FALLBACK
~~~

Implementation must not commit API keys.

Any OpenAI/API integration requires a separate secret/config review.

The M9 plan itself does not authorize a new paid API dependency.

---

# 15. Reasoning request schema

Minimum SPOT_V4_MACRO_REASONING_REQUEST_V1:

~~~text
request_id
request_type:
  WEEKLY_BASELINE
  REFORECAST_REVISION

created_at
cutoff_at
week_id
sop_version

input_packet_path
input_packet_hash
source_manifest_hash

current_baseline_id
current_revision_id
source_macro_context_id
source_macro_context_as_of
source_event_state_id
source_reaction_snapshot_id

required_output_schema
deadline_at

decision_authority = NONE
ready_effect = NONE
execution_effect = NONE
~~~

The reasoning provider receives only evidence available at or before cutoff_at.

---

# 16. Reasoning result schema

Minimum SPOT_V4_MACRO_REASONING_RESULT_V1:

~~~text
request_id
provider
provider_run_id
started_at
completed_at
input_packet_hash
source_cutoff

output_schema
output_payload
output_payload_hash

reasoning_provenance
status
error

decision_authority = NONE
ready_effect = NONE
execution_effect = NONE
~~~

The result itself is not production-active.

It becomes active only through the existing deterministic M1/M7 validation and publication path.

---

# 17. Automatic M1 weekly publication

Healthy path:

~~~text
reasoning result
→ extract SPOT_V4_MACRO_BASELINE_V1
→ M1 prepare/validate
→ publish_baseline(...)
→ immutable body
→ content hash
→ macro_baseline_active.json
→ audit receipt
~~~

M9 must not create a second baseline publisher.

Duplicate publish must remain idempotent.

A conflicting second baseline for the same week must fail closed.

---

# 18. Activation verifier

After M1 publish, automation must not immediately declare success.

Required sequence:

~~~text
M1 publish PASS
    ↓
capture baseline_id + content_hash + activated_at
    ↓
wait for a natural Unified BS cycle after activated_at
    ↓
read CURRENT_MACRO_CONTEXT
    ↓
verify baseline_id
    ↓
verify macro status
    ↓
verify Unified Market Context macro ref
    ↓
verify Live presentation can read same macro identity
    ↓
verify authority boundary
    ↓
ACTIVATION PASS
~~~

Default timeout should be configurable.

Because Unified BS runs every five minutes, a suggested initial activation
timeout is 12 minutes.

Do not restart Unified BS merely to force acceptance unless a separate
deployment plan explicitly authorizes it.

---

# 19. Correct safety verification semantics

Do not require raw READY count to remain numerically identical before and after
activation.

READY count can legitimately change because market data changes during a natural cycle.

Instead verify:

~~~text
macro decision_authority == NONE
macro ready_effect == NONE
macro execution_effect == NONE

no macro-owned READY mutation path exists
no macro-owned Paper mutation path exists
no macro-owned BE path exists
no macro-owned LIVE order path exists
~~~

Optional before/after counts are telemetry only, not acceptance equality gates.

---

# 20. Event-aware dispatcher

M9 should not poll every source continuously.

The dispatcher reads the frozen baseline calendar and builds due jobs.

Checkpoints:

~~~text
T-24H
T-4H
T-1H
T-30M
T0
T+5M
T+15M
T+1H
T+4H
~~~

Each due job has:

~~~text
job_id
event_id
event_cluster_id
checkpoint
due_at
not_before
expires_at
attempt
max_attempts
status
source_requirements
~~~

The dispatcher is idempotent.

The same event/checkpoint may not create duplicate causal snapshots.

---

# 21. Scheduler topology

Initial M9 preference:

~~~text
NO NEW HEAVY STANDALONE MACRO DAEMON
~~~

Default implementation:

~~~text
existing Unified BS 5-minute cadence
    ↓
lightweight local Macro Automation tick
    ↓
nothing due → immediate exit
    ↓
due work → bounded job
~~~

If production evidence shows the five-minute cadence is insufficient for
required reaction timing, a separate one-minute local dispatcher timer may be
proposed later only with measured missed-checkpoint evidence, resource budget,
failure isolation, separate implementation PR, deployment receipt and rollback.

M9 planning does not pre-authorize that timer.

---

# 22. T0 official-actual polling

At release time:

~~~text
T0 job
→ approved official source
→ actual unavailable
→ WAIT_OFFICIAL
→ bounded retry/backoff
~~~

Do not block the entire Unified BS process for a long network wait.

If the official source is unavailable:

~~~text
event state = WAIT_OFFICIAL
macro plane = DEGRADED / unresolved
BS core = continue
~~~

---

# 23. Automatic M2 publication

Once official actual is verified:

~~~text
official actual
+ previous original/revised
+ consensus provenance
+ event identity
    ↓
existing M2 builder
    ↓
SPOT_V4_MACRO_EVENT_STATE_V1
    ↓
immutable publish
~~~

M9 must preserve:

~~~text
forecast != actual
official actual precedence
previous revisions preserved
unknown actual != guessed actual
~~~

---

# 24. Automatic M3 reaction checkpoints

For every due checkpoint:

~~~text
existing BTC/SOP packet
+ cross-market evidence
+ technical acceptance
+ event state
    ↓
existing M3 builder
    ↓
SPOT_V4_MACRO_REACTION_SNAPSHOT_V1
~~~

M9 must automate preparation of the input files currently passed to the M3 CLI.

Checkpoint time gating remains mandatory.

Forbidden:

~~~text
write T+1H before T+1H exists
write T+4H before T+4H exists
backfill later market state into an earlier snapshot
~~~

---

# 25. Pre-pricing capture

Pre-event checkpoints must capture market state causally.

Required:

~~~text
BTC
US2Y
US10Y
DXY
oil when relevant
OI
funding
taker
technical location
~~~

The system should distinguish:

~~~text
PRE_PRICED
INSTANT
DELAYED
SECOND_ORDER
FADE_REVERSAL
NO_REACTION
MIXED
~~~

No 5M-only conclusion may become weekly direction authority.

---

# 26. M4 automatic current-context refresh

M4 remains the single Current Macro Context builder.

M9 does not create a parallel current-context object.

After every accepted M2/M3/M7 state transition:

~~~text
current state changed
→ next Unified Market Context cycle
→ build_current_macro_context_from_state_root(...)
~~~

---

# 27. M5 / M6 behavior

M5 and M6 remain consumers.

M9 may verify them but must not create alternate UI/alert systems.

~~~text
M5
→ show macro status / event risk / freshness

M6
→ attach current macro context to an already-triggered alert
~~~

Macro-only notification must not become a canonical trading signal.

---

# 28. Automatic M7 reforecast handling

M7 already evaluates REFORECAST_REQUIRED conservatively.

M9 healthy path:

~~~text
CURRENT_MACRO_CONTEXT.reforecast_required = true
    ↓
deduplicate exact trigger identity
    ↓
build REFORECAST reasoning request
    ↓
approved reasoning provider
    ↓
SPOT_V4_MACRO_REVISION_V1 candidate
    ↓
existing M7 validator
    ↓
publish_revision(...)
    ↓
active revision
    ↓
new CURRENT_MACRO_CONTEXT
~~~

M9 may automate reasoning and publication only after all deterministic M7 guards pass.

---

# 29. No blind AUTO_REBASE

Full automation does not mean:

~~~text
catalyst failed
→ hard-coded REBASE
~~~

Required:

~~~text
reforecast trigger
→ reasoning
→ revision candidate
→ deterministic validation
→ activation
~~~

M7's existing rule remains:

~~~text
REFORECAST_REQUIRED
!=
AUTO_REBASE
~~~

If reasoning cannot produce a valid revision:

~~~text
AUTO_REVISION_HOLD
→ keep current valid baseline/revision
→ mark degraded
→ retry/escalate
~~~

---

# 30. Automatic revision safety gates

Before activation, an automated revision must satisfy all existing M7 rules and
additional automation checks:

~~~text
active baseline matches
week_id matches
revision number sequential
parent revision id matches
parent content hash matches
source Macro Context exists
source as-of <= revision generated_at
trigger event/reaction identity matches
no future evidence
reasoning request hash matches reasoning result
output schema valid
authority fields all NONE
~~~

Any failure is fail-closed for revision publication.

The current active revision remains unchanged.

---

# 31. Post-week automatic M8 audit

M8 should run automatically only after the weekly baseline has matured.

Suggested:

~~~text
valid_until
+ configurable settlement grace
→ build realized evidence packet
→ validate cutoff
→ run M8
→ immutable audit publish
~~~

Missing evidence remains UNAVAILABLE.

Do not fabricate a complete post-week packet.

---

# 32. M8 accuracy remains separated

Automatic audit must retain the existing M8 rule:

~~~text
DATA
TRANSMISSION
BTC_REACTION
TECHNICAL_PATH
~~~

No single combined overall score.

No hindsight baseline rewriting.

A failed forecast remains visible as failed.

---

# 33. Run ledger

Every automation attempt must create an immutable run receipt.

Minimum:

~~~text
run_id
run_type
started_at
completed_at
status

week_id
baseline_id
revision_id
event_id
checkpoint

input_hashes
output_hashes
source_cutoff

attempt
retry_reason
error_class
error_summary

decision_authority
ready_effect
execution_effect
~~~

Recommended statuses:

~~~text
PASS
NOOP_NOT_DUE
WAIT_SOURCE
DEGRADED
RETRY_SCHEDULED
FAIL_CLOSED
DEAD_LETTER
~~~

---

# 34. Single-writer / lock contract

Only one automation writer may mutate pointers at a time.

Use a bounded local lock.

Recommended scope:

~~~text
weekly publish lock
event/checkpoint lock
revision publish lock
post-week audit lock
~~~

Lock acquisition failure:

~~~text
NOOP_LOCK_HELD
~~~

Existing immutable file creation and atomic pointer replacement in M1/M7 remain
the canonical persistence pattern.

---

# 35. Idempotency

The following must be idempotent:

~~~text
weekly preflight
weekly reasoning request identity
baseline publish
event-state publish
reaction checkpoint publish
revision request identity
revision publish
post-week audit publish
activation verification
~~~

A process restart must not create duplicate causal evidence.

---

# 36. Retry policy

Retries must be source-aware.

Examples:

~~~text
network timeout
→ exponential/bounded retry

official actual not yet posted
→ WAIT_OFFICIAL + scheduled retry

invalid source payload
→ fail closed, no inference

reasoning provider unavailable
→ keep current valid macro state
→ retry later

validation failure
→ dead-letter exact payload
→ never partially activate
~~~

---

# 37. Dead-letter policy

Invalid or repeatedly failed jobs go to:

~~~text
automation/dead_letter/
~~~

Store job, error, attempt history, source references, payload hashes and last attempted_at.

Dead-letter content must not become production evidence.

---

# 38. Freshness policy

Automation must define source-specific maximum ages.

Do not use one global TTL.

Families include:

~~~text
BTC spot/futures
US2Y / US10Y
DXY
oil
equity risk
calendar metadata
official actual
ETF/institutional
historical series
~~~

If a required live source exceeds its maximum age, keep it STALE.

---

# 39. Resource budget

M9 must be lightweight when idle.

Required operational goals:

~~~text
idle automation tick:
  local state only
  no broad network fan-out

due event:
  fetch only sources required by that event/checkpoint

weekly build:
  bounded one-time source collection

no duplicate Binance full-market collection
no all-source-per-minute polling
one active writer per job identity
~~~

Implementation PR must include measured runtime and memory impact.

---

# 40. Feature flags

M9 must be deployable dark.

Recommended flags:

~~~text
SPOT_V4_MACRO_AUTOMATION_ENABLED=0
SPOT_V4_MACRO_WEEKLY_AUTO=0
SPOT_V4_MACRO_EVENT_AUTO=0
SPOT_V4_MACRO_REACTION_AUTO=0
SPOT_V4_MACRO_REFORECAST_AUTO=0
SPOT_V4_MACRO_POSTWEEK_AUTO=0
SPOT_V4_MACRO_AUTO_PUBLISH=0
~~~

No implementation PR may silently enable every flag.

---

# 41. Staged implementation roadmap

## M9A — Orchestrator core / run ledger

Implement:
- automation state
- due-job scheduler
- locks
- run ledger
- retry/dead-letter
- feature flags
- no production publish

Acceptance:
- idle tick PASS
- no network when no job due
- no pointer mutation
- no new trading authority

## M9B — Weekly source packet / verification

Implement:
- seven-day calendar packet
- source manifest
- historical packet
- BTC/cross-market packet
- completeness gate
- weekend blocking-event gate

No reasoning/publish yet.

## M9C — Reasoning bridge / weekly baseline candidate

Implement:
- reasoning request/result contract
- approved provider adapter
- SPOT_V4_MACRO_BASELINE_V1 output extraction
- deterministic M1 validation
- AUTO_PUBLISH initially off

## M9D — Weekly auto-publish / activation verifier

Implement:
- M1 publish
- baseline_id/hash receipt
- natural-cycle wait
- M4/UMC verification
- M5 presentation verification
- authority-boundary verification

Canary one real weekly baseline before broad enablement.

## M9E — Event dispatcher / automatic M2

Implement:
- due checkpoints
- T0 official polling
- WAIT_OFFICIAL
- official actual verification
- M2 publish

## M9F — Automatic M3 reaction checkpoints

Implement:
- T-24H/T-4H/T-1H/T-30M
- T0/T+5M/T+15M/T+1H/T+4H
- cross-market packet
- BTC/flow packet reuse
- M3 publish

## M9G — Automatic M7 reforecast reasoning

Implement:
- REFORECAST_REQUIRED consumer
- dedupe trigger identity
- reasoning request
- validated REVISION_n candidate
- M7 publication
- blind AUTO_REBASE remains forbidden

Enable only after baseline/event/reaction automation has natural production evidence.

## M9H — Automatic M8 post-week audit

Implement:
- settlement scheduler
- realized evidence packet
- M8 publish
- post-week receipt

## M9I — End-to-end production closeout

Require:
- one full weekly baseline cycle
- at least one real official event
- at least one real M3 reaction sequence
- one M7 no-op or real reforecast path
- one settled M8 audit
- no macro authority leak
- resource budget PASS
- rollback PASS

---

# 42. Reasoning provider failure boundary

If scheduled reasoning is unavailable:

~~~text
existing baseline valid
→ keep it

new week has no valid baseline
→ MACRO_STATUS remains UNAVAILABLE / DEGRADED

BS core
→ continues
~~~

Never activate a fabricated baseline merely because the reasoning provider is down.

---

# 43. External ChatGPT automation mode

If the first production reasoning provider is scheduled ChatGPT automation,
the transport must be explicit.

Recommended contract:

~~~text
VPS emits immutable reasoning request
    ↓
scheduled/approved ChatGPT automation reads request
    ↓
ChatGPT builds SOP-compliant result
    ↓
restricted publication bridge
    ↓
VPS validates hash/schema/cutoff
    ↓
M1 or M7 publication
~~~

ChatGPT automation must never write directly into arbitrary runtime paths.

Only the restricted macro publication path is allowed.

A future approved API-native provider may replace the transport without changing
M1-M8 schemas.

---

# 44. API-native provider option

If an API-native reasoning provider is later approved:

~~~text
API key in environment/secret manager
never Git
bounded timeout
bounded retries
request/response hash
model/provider provenance
cost/rate budget
no browser exposure
~~~

This requires a separate implementation/security review.

The M9 planning PR does not create or request credentials.

---

# 45. Point-in-time / no-future-leak contract

Every automated object must carry an evidence cutoff.

For a BS decision at time t:

~~~text
macro_context_as_of <= t
~~~

Forbidden:
- future actual backfilled into earlier decision
- future T+1H reaction attached to T+15M context
- future revision attached to earlier plan
- post-week realized packet used in live reasoning

M9 tests must explicitly enforce these cases.

---

# 46. Event cluster behavior

Close releases must remain one causal cluster when appropriate.

Example:

~~~text
NFP
unemployment
AHE
same release window
→ one cluster
~~~

Conflicting components:

~~~text
cluster_state = MIXED / WHIPSAW_RISK
~~~

The dispatcher may not generate competing independent narratives that ignore the cluster identity.

---

# 47. Geopolitical / energy handling

Geopolitical headlines do not automatically dictate BTC direction.

Automation flow:

~~~text
headline
→ source verification
→ oil/energy confirmation
→ US2Y/US10Y
→ DXY
→ equities/risk
→ BTC technical location
→ BTC flow
~~~

If transmission is not confirmed:

~~~text
UNRESOLVED / MIXED
~~~

not a fabricated macro direction.

---

# 48. Technical acceptance contract

Automation must preserve:

~~~text
wick != accepted breakout
touch != accepted breakout
close alone may still fail
~~~

Preferred accepted path:

~~~text
resistance breaks
→ candle closes above
→ retest
→ level holds
→ acceptance
~~~

Failure:

~~~text
wick above, close below
→ fake breakout

close above, retest fails
→ continuation invalidated
~~~

---

# 49. Natural-cycle verification

M9 must verify the real scheduler, not only unit tests.

For a baseline activation:

~~~text
publish_at = P
natural Unified BS cycle observed_at > P
CURRENT_MACRO_CONTEXT baseline_id == published baseline_id
Unified Market Context macro_context_ref baseline_id == published baseline_id
~~~

For a revision activation:

~~~text
revision activated_at = R
natural cycle observed_at > R
active_revision_id == revision_id
~~~

No manual backdated cycle counts as acceptance.

---

# 50. Authority leak detector

Add a deterministic guard to M9 verification.

Fail if any macro object or macro automation output reports:

~~~text
decision_authority != NONE
ready_effect != NONE
execution_effect != NONE
~~~

Also fail if implementation introduces a direct call from M9 into:
- READY mutation
- Paper execution
- canonical signal mutation
- BE execution
- LIVE order submission

unless a future separate authority PR explicitly changes the architecture.

---

# 51. Production health summary

Recommended latest_automation_state.json:

~~~json
{
  "schema": "SPOT_V4_MACRO_AUTOMATION_STATE_V1",
  "status": "HEALTHY",
  "week_id": "YYYY-MM-DD/YYYY-MM-DD",
  "baseline_id": "MW-...",
  "active_revision_id": null,
  "current_macro_status": "AVAILABLE",
  "next_event_id": "EV-...",
  "next_due_job_at": "...",
  "reforecast_required": false,
  "postweek_audit_status": "PENDING",
  "last_successful_run_id": "MAR-...",
  "degraded_components": [],
  "decision_authority": "NONE",
  "ready_effect": "NONE",
  "execution_effect": "NONE"
}
~~~

This is operational status, not a trading signal.

---

# 52. Failure notification policy

Notify only when operator action is useful.

Examples:
- weekly baseline failed by deadline
- official source unresolved beyond retry window
- reasoning provider unavailable beyond deadline
- validation dead-letter created
- activation verifier failed
- revision publication failed
- post-week audit failed
- authority leak detected

Do not spam on normal NOOP_NOT_DUE cycles.

Use an existing approved operational notification integration.

Do not create a second candidate alert engine.

---

# 53. Recovery after reboot

The automation must reconstruct work from persisted state.

On startup:

~~~text
read active baseline
read active revision
read latest event/reaction
read due jobs
read run ledger
recompute overdue jobs
deduplicate completed identities
resume pending work
~~~

No future checkpoint may be synthesized with a fake old timestamp.

---

# 54. Missed checkpoint policy

If the process was down across a checkpoint, classify it as one of:

~~~text
MISSED_NO_CAUSAL_SNAPSHOT
RECOVERABLE_WITH_TIMESTAMPED_SOURCE
UNAVAILABLE
~~~

Do not create a fake T+5M snapshot from T+40M market state.

This distinction is mandatory for M8 accuracy.

---

# 55. Test requirements — orchestrator

At minimum:
- idle tick performs no external work
- weekly due detection
- week rollover
- WIB/UTC/DST correctness
- blocking weekend event gate
- retry schedule
- dead-letter
- single-writer lock
- duplicate run idempotency
- reboot recovery
- overdue checkpoint classification
- feature flags default disabled

---

# 56. Test requirements — source / reasoning

At minimum:
- missing official actual → WAIT_OFFICIAL
- consensus provenance required
- stale market source remains stale
- reasoning cutoff blocks future source
- input packet hash mismatch rejected
- reasoning result hash mismatch rejected
- invalid output schema rejected
- reasoning provider timeout keeps current valid macro state
- no fabricated fallback

---

# 57. Test requirements — M1/M2/M3 integration

At minimum:
- M1 real publisher path reused
- same-week conflicting baseline rejected
- M2 official actual precedence
- M2 previous revision preservation
- M3 checkpoint time gating
- M3 duplicate checkpoint idempotency
- M3 event identity exact match
- M3 reaction without causal event rejected

---

# 58. Test requirements — M7 automation

At minimum:
- reforecast false → no reasoning request
- same trigger consumed → no duplicate request
- new reaction identity → new request allowed
- revision number cannot skip
- parent id/hash must match
- future source context rejected
- invalid revision does not move active pointer
- reasoning failure does not auto-rebase

---

# 59. Test requirements — M8 automation

At minimum:
- audit cannot run before valid_until
- settlement grace observed
- post-week cutoff valid
- future realized evidence rejected
- UNAVAILABLE not counted as MISS
- combined overall score remains forbidden
- audit publish idempotent
- baseline/revision bodies unchanged

---

# 60. End-to-end test

A production-like fixture must prove:

~~~text
Sunday weekly packet
→ reasoning result
→ M1 baseline
→ activation verifier
→ M2 event
→ M3 T+5/T+15/T+1H/T+4H
→ M4 context
→ M7 reforecast request
→ valid revision
→ new M4 context
→ week settlement
→ M8 audit
~~~

At every step:

~~~text
decision_authority = NONE
ready_effect = NONE
execution_effect = NONE
~~~

---

# 61. Production acceptance evidence

Before full enablement require real evidence:

~~~text
1 real Weekly Macro baseline auto-published
1 natural activation verification
1 real official macro event auto-verified
1 real reaction sequence with >= T+1H checkpoint
1 fail/degraded source case handled without BS failure
1 M7 trigger path either NOOP correctly or valid revision
1 post-week M8 audit
0 future leaks
0 duplicate causal objects
0 authority leaks
~~~

---

# 62. Resource acceptance

Each implementation closeout must report:

~~~text
idle tick duration
due-event tick duration
weekly build duration
max RSS delta
network call count by source family
duplicate Binance collection = 0
Unified BS cycle timeout regression = 0
~~~

If the five-minute Unified BS cycle becomes materially slower, move heavier
work out of the synchronous path before production enablement.

---

# 63. Rollback

M9 rollback must be simple:

~~~text
disable SPOT_V4_MACRO_AUTOMATION_ENABLED
~~~

After rollback:
- M1-M8 manual/operator capabilities remain intact
- active baseline remains immutable
- active revision remains immutable
- CURRENT_MACRO_CONTEXT can still read existing valid state
- Unified BS continues normally

Do not delete production evidence during rollback.

---

# 64. Change-control boundary

This planning PR:

~~~text
CHANGE_TYPE=DOCUMENTATION_ONLY
RUNTIME_MUTATION=NO
SCHEDULER_CHANGE=NO
SERVICE_RESTART=NO
DEPLOYMENT=NO

READY_MUTATION=NO
PAPER_MUTATION=NO
CANONICAL_TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
~~~

Future M9 implementation PRs must declare exact affected files, scheduler
behavior, deployment SHA, runtime parity and rollback.

---

# 65. Implementation file map — proposed

New modules may include:

~~~text
screener_v33/spot_v4/macro_automation_v1.py
screener_v33/spot_v4/macro_reasoning_bridge_v1.py
screener_v33/spot_v4/macro_source_packet_v1.py
screener_v33/spot_v4/macro_activation_verifier_v1.py
screener_v33/spot_v4/macro_postweek_automation_v1.py

scripts/spot_v4_macro_automation_v1.py
scripts/spot_v4_macro_reasoning_request_v1.py
scripts/spot_v4_macro_activation_verify_v1.py
~~~

Existing modules to reuse, not duplicate:
- macro_baseline_v1.py
- macro_event_state_v1.py
- macro_reaction_snapshot_v1.py
- current_macro_context_v1.py
- macro_revision_v1.py
- M8 accuracy-audit module
- spot_v4_unified_market_context_v1.py

Actual filenames must be reconciled against main at each implementation PR.

---

# 66. Unified BS orchestrator integration

Preferred initial integration point:

~~~text
scripts/spot_v4_strategy_matrix_shadow_v1.py
~~~

Add a fail-open, bounded Macro Automation sidecar in the accepted Unified BS orchestrator.

Conceptual order:

~~~text
0. Macro Automation local tick
   - schedule only
   - do only bounded due work
   - fail-open to BS core

1. Pure BS discovery
2. Fresh Rotation
3. Unified Opportunity
4. Unified Market Context
5. downstream BS stages
~~~

If weekly reasoning is too heavy for the synchronous five-minute cycle, enqueue
work instead of holding the full BS cycle.

No implementation may insert a multi-minute external reasoning call directly
into the hot BS path.

---

# 67. Async work rule

Heavy jobs:
- weekly reasoning
- large historical source collection
- post-week audit packet assembly

must not block the canonical BS cycle.

The five-minute tick should enqueue due work and return.

If a new worker/service becomes necessary, that requires an explicit subphase
PR and resource review. It is not silently authorized by this plan.

---

# 68. Weekly human output remains available

Full automation does not remove the human report.

Every successful weekly baseline should produce:
- human Weekly Macro summary
- machine baseline
- baseline_id
- content_hash
- activation status
- next high-risk event

Machine state remains the canonical input to BS.

---

# 69. Definition of done

M9 is complete only when:

~~~text
weekly scheduled build                    = YES
source verification                       = YES
machine baseline generation               = YES
M1 automatic validation                   = YES
M1 automatic publication                  = YES
baseline_id/hash receipt                  = YES
natural-cycle activation verification     = YES

event-aware scheduler                     = YES
automatic M2                              = YES
automatic M3 checkpoints                  = YES
M4 automatic consumption                  = YES
M5 verification                           = YES
M6 context continuity                     = YES

M7 reforecast request automation          = YES
reasoning request/result contract         = YES
validated automatic revision publication  = YES
blind AUTO_REBASE                         = NO

automatic post-week M8                    = YES
hindsight rewriting                       = 0
future leak                               = 0
duplicate causal objects                  = 0

idle broad source polling                 = NO
duplicate Binance collector               = NO
new candidate engine                      = NO
new READY owner                           = NO
new alert engine                          = NO

decision_authority                        = NONE
ready_effect                              = NONE
execution_effect                          = NONE

READY mutation                            = NO
Paper mutation                            = NO
Canonical Telegram mutation               = NO
BE mutation                               = NO
LIVE order mutation                       = NO

rollback tested                           = YES
runtime parity                            = PASS
natural production evidence               = PASS
~~~

---

# 70. Explicit non-actions

~~~text
DO NOT rebuild Weekly Macro every five minutes.
DO NOT poll every macro source every minute.
DO NOT duplicate Binance collectors.
DO NOT hard-code U.S. event times in WIB.
DO NOT invent official actual.
DO NOT fill missing cross-market data by inference.
DO NOT rewrite a frozen baseline.
DO NOT overwrite an old revision.
DO NOT backfill future evidence.
DO NOT create fake missed checkpoints.
DO NOT convert REFORECAST_REQUIRED directly into REBASE.
DO NOT create a new trading signal engine.
DO NOT create a new READY owner.
DO NOT create a second alert engine.
DO NOT modify Paper/BE/LIVE order paths.
DO NOT revive the legacy macro shadow.
DO NOT commit API keys.
DO NOT put heavy reasoning in the synchronous BS hot path.
~~~

---

# 71. Final target

The production target is:

~~~text
Sunday
→ Weekly Macro builds itself
→ verifies itself
→ publishes itself
→ BS consumes it

Monday-Friday
→ official data updates itself
→ BTC/rates/DXY/oil reaction updates itself
→ BS receives newest causal context

material conflict
→ reforecast request
→ validated revision
→ active context updates

week end
→ accuracy audit publishes itself

operator
→ only intervenes on degraded/failure cases
~~~

The automation removes repetitive manual operation while preserving:

~~~text
MACRO = upstream evidence
UNIFIED BS = trading-decision owner
~~~

---

# 72. Implementation handoff

Recommended next execution order:

~~~text
M9A Orchestrator core
→ M9B source packet
→ M9C reasoning bridge
→ M9D weekly auto-publish/verification
→ M9E automatic M2
→ M9F automatic M3
→ M9G automatic M7 reforecast
→ M9H automatic M8
→ M9I production closeout
~~~

Each subphase must be independently mergeable and rollback-safe.

---

# 73. M9A implementation status — 2026-10-04

M9A Orchestrator Core / Run Ledger has been implemented.

Implemented:
- automation state/run/due-job schemas;
- feature flags default disabled;
- local scheduler / Sunday weekly-preflight due detection;
- upcoming-week rollover identity;
- WIB/UTC and source-time DST conversion helper;
- non-blocking single-writer flock;
- immutable run ledger;
- deterministic due-job identity;
- retry/backoff and immutable dead-letter;
- reboot recovery;
- missed-checkpoint classification;
- fail-open local sidecar before Unified BS core;
- no network/source work in M9A.

Validation:
- M9A targeted 17/17 PASS;
- relevant M1-M9A regression 127/127 PASS;
- idle internal tick below 1 ms in isolated smoke;
- due scheduling internal tick about 2 ms;
- network calls 0.

Production feature flags remain disabled. M9A does not authorize or execute
M9B source packet, M9C reasoning, M9D publish, M9E M2, M9F M3, M9G M7,
M9H M8, or M9I closeout.

NEXT=M9B_WEEKLY_SOURCE_PACKET

---

# 74. M9A final controlled-deploy closeout — 2026-10-04

M9A Orchestrator Core / Run Ledger is complete and controlled-deployed from
exact SHA 59cb6fe3aa275fc2c205335f7a97dc0640c03c05.

Acceptance:

- targeted M9A 17/17 PASS;
- relevant M1-M9A regression 127/127 PASS;
- stage parity 3/3 PASS;
- runtime parity 3/3 PASS;
- direct dark-mode smoke PASS;
- natural Unified BS cycle PASS with systemd Result=success / exit 0;
- all M9 feature flags remain disabled;
- no automation state root was created while disabled;
- network call count 0;
- Live Root, Candidate and Custom Signal endpoints HTTP 200;
- Unified BS and Custom Signal timers remain active/enabled;
- legacy Macro Shadow remains inactive/disabled;
- no new service, timer or daemon;
- no M1-M8 publication;
- no READY, Paper, canonical Telegram, BE or LIVE mutation.

Runtime receipt:

/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_WEEKLY_MACRO_M9A_FINAL-59cb6fe3-20261004T022434Z/deploy.receipt.txt

M9A is closed. The next allowed implementation phase is M9B Weekly Source
Packet / Verification. M9B must not imply M9C reasoning or M9D publication.

M9A=COMPLETE
NEXT=M9B_WEEKLY_SOURCE_PACKET


---

# 75. M9B implementation predeploy — 2026-10-04

M9B Weekly Source Packet / Verification source implementation is complete.

Implemented:
- SPOT_V4_MACRO_WEEKLY_SOURCE_PACKET_V1;
- seven-day WIB calendar validation;
- schedule/consensus provenance and freshness;
- historical macro-series source records;
- macro-cluster and consensus/nowcast inputs;
- US2Y / US10Y / DXY / oil / equity-risk evidence contract;
- liquidity and institutional context;
- BTC technical / spot-futures evidence reuse from existing
  SOP_ANALYSIS_DATA_PACKET_V2;
- event-cluster validation;
- source-specific freshness policies;
- explicit source errors;
- completeness/gate state;
- weekend blocking-event WAIT_SOURCE/deadline policy;
- immutable automation source-packet persistence;
- reasoning-only fields forced to REQUIRES_REASONING/null.

Validation:
- M9B targeted 24/24 PASS;
- relevant M1-M9B regression 151/151 PASS;
- Python compile PASS;
- git diff --check PASS;
- live existing BTC collector smoke PASS;
- observed network calls: Spot 12, USD-M 7, CoinGecko 1;
- weekly BTC source probe 3.72 s / 33,052 KB max RSS;
- source errors 0.

No M9 feature flag is enabled by this change.
No M1 publish or reasoning request is executed.

M9A=COMPLETE
M9B=COMPLETE
M9C=NOT_STARTED

---

# 76. M9B final controlled-deploy closeout — 2026-10-04

M9B Weekly Source Packet / Verification is complete and controlled-deployed
from exact SHA f46ee6a2348761c137729c43cb18e29b1236452f.

Acceptance:
- targeted M9B 24/24 PASS;
- relevant M1-M9B regression 151/151 PASS;
- stage parity 2/2 PASS;
- runtime parity 2/2 PASS;
- isolated immutable source-packet publish PASS;
- deployed CLI live BTC reuse smoke PASS;
- production source packet publication NO;
- production source pointer creation NO;
- M9 environment flags set 0;
- duplicate Binance collector NO;
- Unified BS and Custom Signal timers unchanged;
- legacy Macro Shadow remains inactive;
- Live Root, Candidate and Custom Signal endpoints HTTP 200;
- no service/timer/restart;
- no M1 publish or M1-M8 pointer mutation;
- no READY/Paper/canonical Telegram/BE/LIVE mutation.

The capability is deployed dark. A real production source packet remains gated
on verified provider inputs rather than being fabricated from missing calendar
or cross-market evidence.

Runtime receipt:

/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_WEEKLY_MACRO_M9B-f46ee6a2-20261004T025459Z/deploy.receipt.txt

M9A=COMPLETE
M9B=COMPLETE
M9C=NOT_STARTED
NEXT=M9C_REASONING_BRIDGE


---

# 77. M9C implementation predeploy — 2026-10-04

M9C Reasoning Bridge / Weekly Baseline Candidate implementation is complete.

Implemented:
- SPOT_V4_MACRO_REASONING_REQUEST_V1;
- SPOT_V4_MACRO_REASONING_RESULT_V1;
- SPOT_V4_MACRO_BASELINE_CANDIDATE_V1;
- provider-envelope abstraction;
- EXTERNAL_CHATGPT_AUTOMATION restricted-file transport;
- OPERATOR_FALLBACK transport;
- API-native provider approval boundary without network implementation;
- exact input-packet/source-manifest hash binding;
- cutoff/deadline validation;
- provider retry result identities;
- source/event provenance anti-hallucination checks;
- deterministic existing M1 prepare_baseline() validation;
- immutable request/result/candidate persistence;
- AUTO_PUBLISH forced off.

Validation:
- M9C targeted 31/31 PASS;
- relevant M1-M9C regression 182/182 PASS;
- local bridge probe 500 iterations / 0.606333 ms per cycle;
- provider network call count 0;
- Python compile PASS;
- git diff --check PASS.

Current OpenAI documentation was reviewed. Structured Outputs / JSON Schema is
the preferred future machine-output contract, but API-native execution remains
a separate security/config change.

M9A=COMPLETE
M9B=COMPLETE
M9C=COMPLETE
M9D=NOT_STARTED

---

# 78. M9C final controlled-deploy closeout — 2026-10-04

M9C Reasoning Bridge / Weekly Baseline Candidate is complete and
controlled-deployed from exact SHA 3de712f6803594fa384cd7bb6c34a7f7b8d31916.

Acceptance:
- targeted M9C 31/31 PASS;
- relevant M1-M9C regression 182/182 PASS;
- stage parity 2/2 PASS;
- runtime parity 2/2 PASS;
- isolated restricted reasoning-bridge acceptance PASS;
- provider network call count 0;
- API-native execution inside M9C NO;
- production reasoning request/result/candidate creation NO;
- M1 active pointer creation NO;
- AUTO_PUBLISH NO;
- M9 environment flags set 0;
- no service/timer/restart;
- no M1 publish or M1-M8 pointer mutation;
- no READY/Paper/canonical Telegram/BE/LIVE mutation;
- legacy Macro Shadow remains inactive;
- Live Root, Candidate and Custom Signal endpoints HTTP 200.

Runtime receipt:

/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_WEEKLY_MACRO_M9C-3de712f6-20261004T031340Z/deploy.receipt.txt

M9A=COMPLETE
M9B=COMPLETE
M9C=COMPLETE
M9D=NOT_STARTED
NEXT=M9D_WEEKLY_AUTO_PUBLISH_ACTIVATION_VERIFIER


---

# 79. M9D implementation predeploy — 2026-10-04

M9D Weekly Auto-Publish / Activation Verifier implementation is complete.

Implemented:
- exact candidate-specific canary authorization;
- existing M1 publish_baseline() reuse;
- immutable baseline_id/hash activation receipt;
- AUTO_PUBLISH default-off guard;
- wait for baseline valid_from;
- natural UMC-cycle verification;
- M4 baseline identity and authority verification;
- UMC additive-only / mutation-boundary verification;
- M5 presentation-only verification via bounded localhost call;
- hard-failure active-pointer rollback;
- immutable rollback evidence;
- broad auto-publish lock until verified real canary;
- M9A integration only when SPOT_V4_MACRO_AUTO_PUBLISH=true.

Validation:
- M9D targeted 30/30 PASS;
- relevant M1-M9D regression 212/212 PASS;
- disabled probe 0.003800 ms/tick across 1000 calls;
- zero network calls when disabled;
- Python compile PASS;
- git diff --check PASS.

No production candidate exists yet, therefore no real baseline canary is
fabricated in this phase.

M9A=COMPLETE
M9B=COMPLETE
M9C=COMPLETE
M9D=DEPLOYED_DARK_CANARY_PENDING
M9E=NOT_STARTED

---

# 80. M9D dark controlled-deploy closeout — 2026-10-04

M9D activation capability is controlled-deployed from exact SHA 5a824eb4d170b19fd43be14fdb19429ed0000942.

Dark acceptance:
- targeted M9D 30/30 PASS;
- relevant M1-M9D regression 212/212 PASS;
- stage/runtime parity 3/3 PASS;
- direct disabled-mode smoke PASS;
- one natural Unified BS cycle PASS;
- pre cycle 93.951177 s;
- post cycle 96.976880 s;
- delta +3.025703 s;
- all M9 env flags remain unset;
- AUTO_PUBLISH OFF;
- no production canary authorization/candidate/M1 pointer;
- zero dark-mode network calls and pointer mutations;
- no new service/timer/restart;
- legacy Macro Shadow remains inactive;
- Live Root, Candidate and Custom Signal endpoints HTTP 200;
- no READY/Paper/canonical Telegram/BE/LIVE mutation.

Runtime receipt:

/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_WEEKLY_MACRO_M9D-5a824eb4-20261004T033340Z/deploy.receipt.txt

M9D is not yet COMPLETE because the plan requires one real weekly baseline
canary before broad enablement. No canary is fabricated from missing production
M9B/M9C artifacts.

M9A=COMPLETE
M9B=COMPLETE
M9C=COMPLETE
M9D=DEPLOYED_DARK_CANARY_PENDING
M9E=NOT_STARTED


---

# 81. M9D real-canary final closeout — 2026-10-05

The required first real Weekly Macro baseline canary is complete.

~~~text
M9A=COMPLETE
M9B=COMPLETE
M9C=COMPLETE
M9D=COMPLETE
M9E=NOT_STARTED
NEXT=M9E_AUTOMATIC_M2
~~~

Acceptance evidence:

~~~text
baseline_id=MW-2026-W41-CANARY-v1
activation_id=MAV-35cd23173d2cb5f5b28053ba
event_state_id=MES-d87e6bff216be48071c6e666
reaction_snapshot_id=MRS-e2f8fcdfa35dd55827f6d3a8
M7_reforecast_required=false
M7_revision_published=NO
verification_id=MAVR-8e1729d2193346bccaf5ebff
M9D_verify_status=PASS_ACTIVATION_VERIFIED
broad_auto_publish_unlocked=true
~~~

Broad-auto eligibility is now unlocked by evidence, but no M9 feature flag was
enabled by this closeout. M9E remains a separate implementation phase.


---

# 82. M9E Automatic M2 implementation predeploy — 2026-10-05

M9E Event Dispatcher / Automatic M2 implementation is complete.

Implemented:
- deterministic T0 jobs from the active frozen baseline;
- no official polling before T0;
- M9D verified-canary prerequisite;
- explicit BEA international-trade official adapter;
- explicit Federal Reserve FOMC Minutes official adapter;
- WAIT_OFFICIAL publication and bounded retry;
- verified actual reuse of existing M2 builder/publisher;
- unsupported-source fail-closed behavior;
- event-work integration into existing M9A run ledger;
- no new service/timer.

Validation:
M9E + M9A + M9D + M2 = 77/77 PASS
relevant M2/M3/M4/M7/M8/M9A/M9D/M9E = 124/124 PASS
disabled overhead approximately 0.0012 ms/tick
disabled network calls 0
disabled pointer mutation false

M9E remains feature-flag OFF until exact-SHA controlled activation.

Planned activation:
AUTOMATION_ENABLED=1
EVENT_AUTO=1
WEEKLY_AUTO=0
REACTION_AUTO=0
REFORECAST_AUTO=0
POSTWEEK_AUTO=0
AUTO_PUBLISH=0

After activation M9E waits for real W41 BEA trade (6 Oct 19:30 WIB) and FOMC
Minutes (8 Oct 01:00 WIB). M9E is not COMPLETE until natural production evidence
proves a real T0 official-event path.

M9A=COMPLETE
M9B=COMPLETE
M9C=COMPLETE
M9D=COMPLETE
M9E=IMPLEMENTED_PREDEPLOY
M9F=NOT_STARTED
