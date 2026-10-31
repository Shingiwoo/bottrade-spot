## P7/S13 P7.4.1 HAEDAL RECONCILIATION — 31 OCTOBER 2026

P7.4.1 is **BLOCKED_EXTERNAL_RECEIPT_REQUIRED / SERVER_SIDE_READY / NO_PRODUCTION_MUTATION**. HAEDAL owner `BSP-8d62c80c8921bcd682da1025` / public ID `BS#900001097` is pinned to notifier send key `aecb8ca0789f7efde900c3294ad8400bb80187a822144b693d2e7c7def12a522`, packet SHA `5a768651c95cc76e82f6a9b92d6bf47453896d6865774123e689fc11018fcfad`, journal state PREPARED/message_id0 with no CONFIRMED. Root-private evidence checkpoint: `/mnt/spot/backup/p741-haedal-telegram-20261031T042947Z`.

Telegram Bot API cannot provide a general outbound-history lookup after a lost `sendMessage` response, and no authenticated Telegram-history connector is available. No message ID is guessed or inferred. Existing broker reconciliation primitive was regression-tested: externally confirmed PREPARED->CONFIRMED for the identical key+packet digest replays without a network resend. Broker tests 13 PASS (+6 subtests); focused PAPER/Telegram tests18 PASS; copied HAEDAL journal dry-run PASS; production journal unchanged.

Positive operator receipt is the only remaining gate: locate `BS#900001097` in the configured Signal Dev topic and obtain its real Telegram message link/message_id. Only then may existing journal ownership be imported and the verified original card force-edited to current CLOSED_INVALID state. No historical resend is allowed.

Runbook: `docs/operations/P7_S13_P741_HAEDAL_TELEGRAM_RECONCILIATION_20261031.md`.

---
## 2026-10-31 — P7.4 Telegram distribution parity audit

P7.4 confirms current economic Signal Dev parity for all five capital-active PAPER positions: each has a broker-owned message, exact public ID, exact plan hash, `RUNNER_V2_PARITY_20261031` revision and current normalized lifecycle signature. Trigger-only episodes remain edits to the existing owner identity and never create a second position or card.

Cutover-wide audit found 191 PAPER signals after the S8 Telegram cutover: 190 have confirmed/mapped broker ownership; one does not. HAEDAL owner `BSP-8d62c80c8921bcd682da1025` / public `BS#900001097` has notifier journal state PREPARED only, message_id=0, with no later CONFIRMED row. Its HAEDAL trigger `BSP-ffe519ef873ad2429d62fdf9` consequently recorded `TRIGGER_TELEGRAM_EDIT_ERROR`.

This is not permission to resend. It is the broker's documented ambiguous-outcome case: PREPARED without CONFIRMED must be treated as OUTCOME_UNCERTAIN and reconciled by the separate operator-controlled Telegram receipt process. P7.4 does not invent ownership, infer message IDs from neighboring messages, or retry the send. Historical exact Telegram parity therefore remains pending while current parity is PASS.

---

## 2026-10-31 — RUNNER V2 SIGNAL DEV PRESENTATION PARITY

Current Signal Dev Runner presentation revision: `RUNNER_V2_PARITY_20261031` from PR #1797 / exact BS-PAPER release `e82dba912c4107e4db8b9bac3881c5035c913a5d`.

The existing delivery contract is unchanged: one canonical Signal Dev episode uses one public BS# identity and one Telegram message. First delivery is SEND; all material lifecycle transitions are EDIT on that same message. Runner V2 fields are now material to the existing lifecycle signature so a changed protection level/source/deadline/close triggers EDIT rather than a new card.

Presentation reads M22/M21 producer values only:
- READY: TP1 60%, TP2 20%, Runner 20%; Runner activates after TP2; show lane management TF/max-hold where available.
- PARTIAL_TP1_60: TP1 60% sold, 40% remaining; TP2 20% and Runner 20% waiting.
- RUNNER_ACTIVE_20: current protection, protection source, previous protection if ratcheted, management TF, optional HTF guard, activation time, max-hold rule and persisted deadline.
- CLOSED_RUNNER: max-hold / structural / HTF-guard reason, exit price/time, realized=100%, remaining=0%.

Lane wording: FAST 5M + 4 JAM SEJAK TP2; MEDIUM 1H + HARI YANG SAMA / NO OVERNIGHT; SWING 4H + Guard 1D + 30 HARI SEJAK TP2. Telegram must never calculate a different invalidation/deadline.

Production acceptance: active broker-owned cards kept the same message IDs TLM19841, ROBO19829, BIO19830, SOPH19832, PENDLE19842; all were updated via `EDIT_SIGNAL_DEV`; message mapping count remained 887. Existing notifier stayed active/running, no restart. Historical terminal cards are not mass-refreshed. Future natural active-Runner ratchet is NATURAL_PENDING only.

---

## 2026-10-26 — S8 canonical Signal Dev Telegram cutover

Status: **ACTIVE_ARMED_NO_BACKFILL**

Sesi 10 reconnects the existing canonical Signal Dev presentation to Telegram through the already designed S8 Unix notifier broker. It does not replace or redesign the Telegram presentation.

Presentation invariants remain:

    READY                     -> SIGNAL BARU / DEV-PAPER
    OPEN pre-TP1              -> SIGNAL AKTIF / MENUNGGU TP1
    CLOSED_PRE_TP1_FAILURE    -> PRE-TP1 FAILURE / DITUTUP
    CLOSED_TP1                -> UPDATE TP1 / POSISI DITUTUP
    post-exit TP2+            -> OBSERVASI PASCA-EXIT / TPn
    CLOSED_INVALID            -> SIGNAL DITUTUP / INVALID

The existing fields/order, BS# public identity, FAST/MEDIUM/SWING lane wording, Entry/Invalid/TP geometry, BTC/USDT.D/RS context block, PAPER mode and Plan Authority: CANONICAL BS READY remain unchanged.

### S8 cutover firewall

New first-time Telegram delivery in S8 is allowed only when:
1. the message has no prior S8 broker-owned mapping;
2. canonical READY timestamp is later than the Telegram cutover watermark;
3. PAPER admission/execution-eligible timestamp is later than the same watermark;
4. explicit Signal Dev chat/thread matches notifier policy;
5. delivery uses a stable S8 delivery key through the restricted Unix broker.

Otherwise the first-time send is fail-closed as NOOP_PRE_CUTOVER_NOT_BROKER_OWNED.

Legacy mappings are not adopted for S8 edits. Historical terminal cards are not mass-refreshed.

### Runtime cutover

Implementation:
- PR #1685 / merge a9b1f81dae92f96e6aaba25d41c32cae43547951;
- hardening PR #1686 / runtime merge 7b4630fb10839b8288270e72a276db5aa777138b.

Runtime:
- Signal Dev --telegram-mode live;
- notifier spot-s8-telegram-notifier.service active/enabled;
- Signal Dev has AF_UNIX-only network surface and no bot token;
- notifier is the only HTTPS Telegram egress;
- M21 reports canonical Signal Dev as PAPER and Telegram consumer;
- BE remains disconnected.

Natural cutover baseline was 93 PAPER signals. Existing 703 historical mappings were untouched and the notifier journal remained empty because no new canonical READY occurred during acceptance. No synthetic public Telegram message was sent for validation.

## 2026-10-24 — Web canonical snapshot atomic-read repair impact

The Web-only repair `SPOT_V4_WEB_ATOMIC_CANONICAL_READ_20261024` does **not**
change this Telegram contract. It only stabilizes the existing Web
presentation/read boundary while Unified BS writes a new canonical generation.

Telegram inputs, routing, public IDs, lifecycle edits, READY authority and
execution boundaries are unchanged. No Telegram service, timer, sender,
message schema, deduplication rule or publication ownership is modified.

# Telegram Presentation Contract

OWNER: `V4 Telegram presentation adapter`

INPUT: canonical READY/monitoring artifacts.

OUTPUT: human-readable alerts/messages.

AUTHORITY: presentation only.

MAY NOT: decide READY, choose strategy/profile, alter entry/SL/TP, promote research, or make an execution decision.

Internal provenance may remain in evidence storage even when Telegram uses a concise operational format.


## Telegram Presentation V2 + Lifecycle V3 deployment candidate

Status: **ACTIVE_DEPLOYED_V2_1_V3_1**

Telegram Presentation V2 + Lifecycle V3 is active in the deployed paper runtime at deee836937b8229590930b1ca392e1996b4416a0. Natural post-cutover READY/TP evidence remains event-gated.

V2 public topics:

```text
👀 DETEKSI
🟠 PEMANTAUAN
🔥 SIAP ENTRY
📊 LAPORAN
⚙️ SISTEM
```

Lifecycle V3 semantics:

```text
one public episode
→ one SIAP ENTRY message
→ TP / RUNNER / CLOSED / INVALID edit the same message
```

The existing `PUBLIC_EPISODE_FIRST_PUBLICATION_WINS` arbitration remains mandatory.

`MAJOR_MOVER_CANDIDATE` remains internal classification/evidence. Its current public Telegram route is not retired until the controlled deployment transaction.

Telegram V2 may read market context only from a causal SOP Decision Packet. It may not fetch current BTC/USDT.D to repair old signals.

Packet timestamps remain UTC; rendering is Asia/Jakarta/WIB only.

Additional lifecycle invariants:

~~~text
READY creates/adopts entry_message_id once
TP1..TP10/RUNNER/CLOSED/INVALID edit entry_message_id
new update_message_id = forbidden
pre-cutover public episodes = no mass rewrite
secondary strategy aliases = cannot rewrite public owner message
~~~

The existing PUBLIC_EPISODE_FIRST_PUBLICATION_WINS arbitration is unchanged.

This presentation promotion does not change READY, strategy, entry, target,
profile, paper settlement, BE authority, or live-order eligibility.


## Telegram Presentation V2.1 + Public Signal ID V1

Status: **ACTIVE_DEPLOYED_VALIDATED**

Public Telegram cards may use short immutable presentation IDs:

```text
BS#400001
BS#400002
...
```

The canonical internal `MSP-...` identity remains unchanged and authoritative
for signal state, audit, research, BS -> BE handoff, and logs.

Public ID allocation is persistent, monotonic, and non-reusing. Public episode
aliases inherit the ID of the first-publication owner so one Telegram card has
one public identity.

Telegram V2.1 adds inline `copy_text` buttons for:

```text
public ID
symbol
entry
SL
TP1..TP10
```

The copied payload contains only the operational value. Existing public cards
are not mass rewritten; migration is lifecycle/event driven or explicitly
controlled.

Signal Performance Report V1.2 preserves canonical coverage IDs in JSON while
Telegram rendering prefers the mapped `BS#...` IDs.

No strategy, entry, target, READY, BE, or live-order authority is added.


### Public ID V1 runtime hardening

Production bootstrap for the public-ID registry must run under the same root
identity as the Multi-Strategy runtime. A non-root production bootstrap is
rejected before it can create registry or lock ownership drift.

Legacy mapped Telegram cards that predate SOP decision snapshots fail closed as
NOOP_LEGACY_DECISION_SNAPSHOT_UNAVAILABLE. This does not retrospectively
reconstruct causal data and does not modify the existing public card.

V3.1-native cards still require their decision snapshot and retain hard-error
behavior if that invariant is violated.


## Telegram BF-style presentation V2.2 / Lifecycle V3.2

Status: **ACTIVE_DEPLOYED_VALIDATED**

The public READY card adopts the proven Bottrade Futures Telegram presentation
surface while preserving Spot semantics.

```text
one public episode
→ one SIAP ENTRY card
→ TP / RUNNER / CLOSED / INVALID edit the same card
```

Presentation rules:

```text
public identity = BS#NNNNNN
canonical identity = MSP-... (internal only)

Entry / SL / TP values = Telegram HTML <code>...</code>
inline copy_text keyboard = disabled
Telegram parse_mode = HTML
market context = retained in causal Decision Packet, not rendered in READY card
```

The public ID registry remains canonical for presentation identity only.
This change does not alter strategy, lane, READY authority, entry geometry,
invalidation, target policy, paper settlement, BS→BE contract, or live-order
eligibility.


### Legacy inline-keyboard removal hardening

When an existing Telegram card is migrated or edited under Lifecycle V3.2, the
transport must explicitly send an empty inline keyboard:

```json
{"inline_keyboard":[]}
```

This is required so a V2.1 `copy_text` keyboard cannot survive a BF-style text
migration. New cards are sent without `reply_markup`. This is presentation
cleanup only and does not change public ownership, READY, entry, SL, target,
paper settlement, BE, or LIVE semantics.


### Runtime closeout — 2026-09-21

Final deployed source authority:

```text
Git SHA      = 6b0399d4d662ba333334bfdad0e8a2af655b15bc
Targeted     = 45/45 PASS
Full repo    = 1636/1636 PASS
Runtime hash = PASS
Timer        = ACTIVE
error_count  = 0
```

A live V3.2 READY card was accepted as `BS#400429` / Telegram message
`16916` for `MASKUSDT`. New cards have no inline keyboard; legacy V2.1
copy keyboards are explicitly removed on the next material V3.2 edit.

See `docs/releases/TELEGRAM_BF_STYLE_V2_2_RUNTIME_CLOSEOUT.md`.


## Telegram INVALID compact contract V2.3

Status: **ACTIVE_DEPLOYED_VALIDATED**

When a paper signal becomes INVALID, the same Telegram entry card is edited in
place into a compact terminal card:

```text
🔥SIGNAL ID BS#NNNNNN
━━━━━━━━━━━━━━━━━━
🛑 PAPER TRADE CLOSED — INVALID
Symbol: $BASE/USDT
Side: LONG — SPOT
Strategy: <strategy>
Lane: <lane>
Entry: <entry>
Waktu: <entry WIB>
SL: <sl> ❌ <invalid WIB>
━━━━━━━━━━━━━━━━━━
Status: ❌ INVALID / CLOSED
Mode: PAPER TRADE
```

Contract rules:

- use the immutable public presentation ID, never the internal `MSP-...` ID;
- INVALID cards do not print TP rows, including unreached-target commentary;
- exactly one separator appears between the SL row and terminal status;
- entry/SL values remain Telegram HTML `<code>` values;
- the lifecycle keeps the original `entry_message_id`; no duplicate terminal
  message is created;
- this is presentation-only and does not change invalidation logic, READY,
  strategy, entry, targets, BE, or execution.


### Pre-cutover decision-snapshot retry hardening

A mapped Telegram episode with `MSP_DECISION_SNAPSHOT_NOT_FOUND` is suppressed
as `NOOP_LEGACY_DECISION_SNAPSHOT_UNAVAILABLE` when either:

- it still carries a legacy/non-V3 presentation contract; or
- its immutable `decision_at` is earlier than the Telegram V3 activation
  cutover, even if the mapping was later stamped with the V3 contract.

Post-cutover V3-native signals still hard-error when their decision snapshot is
missing. This prevents four historical 17–18 Sep retry rows from failing every
dispatcher cycle without reconstructing causal evidence or mutating trading
state.


### INVALID V2.3 runtime closeout — 2026-09-21

Final runtime source authority:

```text
Repository  = Shingiwoo/bottrade-spot
INVALID PR  = #179
RETRY PR    = #180
Merge SHA   = 8efca6abe294b14ee976c55286de8218ef244442
Presentation= TELEGRAM_PRESENTATION_V2_3
```

Validation and runtime evidence:

```text
INVALID targeted regression = 46/46 PASS
Retry targeted regression   = 12/12 PASS
Docs/wrapper regression     = 22/22 PASS
Full repository regression  = 1638/1638 PASS
Runtime source parity       = PASS
Dispatcher error_count      = 0
Delivery-retry error_count  = 0
Timer                       = ACTIVE
```

Real production-data acceptance used FTTUSDT / `BS#400435`:

```text
Telegram message_id = 17056
State               = INVALID
TP rows              = omitted
duplicate separator = absent
public MSP id        = absent
SL invalid timestamp = rendered in WIB
```

The historical FTT Telegram card is already terminal and was not retroactively
rewritten. New INVALID lifecycle events use V2.3 automatically.

Runtime receipt:

```text
/mnt/spot/ext/tmp/spot_v4_telegram_invalid_v2_3_8efca6a.deploy.receipt.json
```


## Telegram TP-hit layout + price precision V2.4

Status: **ACTIVE_DEPLOYED_VALIDATED**

TP hit rows use two lines:

```text
TP1: 0.00855 (+4.00%)
✅ 22:00 WIB
```

The hit marker/time is rendered on the line immediately below the target. Same-
day TP hit timestamps use `HH:MM WIB`; cross-day hits retain the date and use
minute precision.

Operational price display is entry-aware. SL and TP1..TP10 are rounded only for
Telegram presentation, using the Entry precision plus a minimum significant-
digit floor so coarse/integer entries do not collapse valid levels.

Examples:

```text
Entry: 147.47
TP1 raw: 157.572846568
TP1 Telegram: 157.57

Entry: 0.02782
SL raw: 0.02758691
SL Telegram: 0.02759
TP1 raw: 0.02893456
TP1 Telegram: 0.02893
TP2 raw: 0.0300871
TP2 Telegram: 0.03009
```

Trailing zeroes are not added. A naturally shorter value remains short, for
example `0.00855` rather than `0.008550`.

Target percentages remain sourced from immutable `return_pct` and are not
recomputed from rounded Telegram prices. This is presentation-only: canonical
entry, SL, target prices, target-hit detection, READY, strategy, BE, paper
settlement, and execution are unchanged.


### V2.4 runtime closeout — 2026-09-21

```text
Repository      = Shingiwoo/bottrade-spot
PR              = #182
Merge SHA       = a4ade7c6ae53a49e12efebdd22552f0dbd29a4f1
Presentation    = TELEGRAM_PRESENTATION_V2_4
Targeted tests  = 33/33 PASS
Full repo       = 1641/1641 PASS
Docs/governance = 22/22 PASS
Runtime parity  = PASS
error_count     = 0
retry errors    = 0
Timer           = ACTIVE
```

Runtime numeric acceptance:

```text
147.47 / 157.572846568 -> 157.57
0.02782 / SL 0.02758691 -> 0.02759
0.02782 / TP1 0.02893456 -> 0.02893
0.02782 / TP2 0.0300871 -> 0.03009
```

Signal Dev production-like acceptance later confirmed the shared renderer with
PENGU `BS#900000033`:

```text
TP1: 0.00855 (+4.00%)
✅ 22:00 WIB
```

Runtime receipt:

`/mnt/spot/ext/tmp/spot_v4_telegram_v2_4_a4ade7c.deploy.receipt.json`


## Telegram Indonesian Presentation V2.5 + Signal Entry Refresh V3.3

Status: **DEPLOYMENT_CANDIDATE**

Public Signal Entry cards use Indonesian presentation labels while preserving
trading identifiers and canonical values.

Time contract:

```text
Entry timestamp:
Waktu: DD-MM-YY | HH:MM WIB

Example:
Waktu: 22-09-26 | 04:06 WIB

Same-day TP/invalid event:
✅ 22:00 WIB
Invalid / SL: ... ❌ 11:45 WIB

Cross-day event:
DD-MM-YY | HH:MM WIB
```

Public labels:

```text
Symbol      -> Simbol
Side        -> Arah
Strategy    -> Strategi
Lane        -> Jalur
SL          -> Invalid / SL
PAPER TRADE ACTIVE -> PAPER TRADE AKTIF
PAPER TRADE CLOSED -> PAPER TRADE DITUTUP
RUNNER ACTIVE -> RUNNER AKTIF
READY -> SIAP ENTRY
SIGNAL ID -> ID SINYAL
Market -> Pasar
```

Trading identifiers remain unchanged where they are contractual terms:
`LONG`, `SPOT`, `FAST`, strategy IDs, `TP1..TP10`, `SL`, `BS#...`,
and `PAPER TRADE`.

### Signal Entry presentation revision refresh

Lifecycle V3.3 records the shared renderer revision
(`TELEGRAM_PRESENTATION_V2_5`) in the Telegram mapping.

A non-terminal Signal Entry card is eligible for an in-place presentation
refresh only when:

- it already has an `entry_message_id`;
- its public identity is a short production `BS#...` ID;
- its stored presentation revision differs from the current shared renderer.

Presentation refresh:

- edits the same Telegram message ID;
- does not require a new TP/INVALID lifecycle event;
- does not create a second message;
- does not mass-rewrite legacy `MSP-...` or `V4R1-...` public cards;
- skips terminal historical cards;
- changes presentation only.

No strategy, READY, entry, SL, target, hit-detection, invalidation, BE, paper
settlement, or LIVE-order semantics are changed.


### INVALID setelah TP tercapai

Jika PAPER TRADE menjadi INVALID setelah satu atau lebih TP tercapai, kartu
terminal tetap mempertahankan bukti TP yang benar-benar sudah tercapai.

Contoh:

```text
🔥ID SINYAL BS#400448
━━━━━━━━━━━━━━━━━━
🛑 PAPER TRADE DITUTUP — INVALID
Simbol: $NIL/USDT
Arah: LONG — SPOT
Strategi: MACRO_SCALP_V1
Jalur: FAST
Entry: 0.06526
Waktu: 21-09-26 | 15:13 WIB
Invalid / SL: 0.0644 ❌ 18:06 WIB
━━━━━━━━━━━━━━━━━━
TP1: 0.06788 (+4.01%)
✅ 15:24 WIB
TP2: 0.06902 (+5.76%)
✅ 16:28 WIB
TP3: 0.06976 (+6.90%)
✅ 16:51 WIB
━━━━━━━━━━━━━━━━━━
Status: ❌ INVALID / DITUTUP
Mode: PAPER TRADE
```

Aturan:

- hanya TP yang sudah tercapai yang ditampilkan pada kartu INVALID;
- TP yang belum tercapai dihilangkan;
- persentase TP tetap berasal dari kontrak target canonical;
- waktu hit tetap berasal dari lifecycle evidence;
- INVALID tanpa TP hit tetap memakai kartu terminal compact tanpa blok TP;
- tidak ada perubahan pada urutan target, hit detection, invalidation, atau PnL.


## Telegram causal market block V2.6

Status: **ACTIVE_DEPLOYED_VALIDATED**

All Signal Entry public cards include the causal market context captured in the
immutable Decision Packet. The block is presentation of decision-time evidence,
not a live market re-query performed when Telegram is edited.

Public format:

```text
Pasar
BTC    : NETRAL
USDT.D : NAIK
RS     : LEMAH
```

Supported Indonesian labels include:

```text
NEUTRAL          -> NETRAL
RISING           -> NAIK
FALLING          -> TURUN
STABLE           -> STABIL
STRONG           -> KUAT
WEAK             -> LEMAH
STRONGER_THAN_BTC-> KUAT
WEAKER_THAN_BTC  -> LEMAH
INLINE_WITH_BTC  -> SEARAH
```

Placement:

```text
Entry / Waktu / Invalid-SL
━━━━━━━━━━━━━━━━━━
Pasar
BTC / USDT.D / RS
━━━━━━━━━━━━━━━━━━
TP rows or terminal Status
```

If immutable causal market context is unavailable, Telegram explicitly shows:

```text
Pasar
⚠️ Konteks kausal presisi tidak tersedia
```

No post-decision or current-market substitution is allowed. This preserves
causal provenance and prevents a later Telegram edit from changing the market
conditions associated with the original decision.

The V2.6 presentation revision automatically refreshes active modern
`BS#...` Signal Entry cards through Lifecycle V3.3. Terminal historical cards
and legacy public identities remain excluded from bulk presentation refresh.

No strategy, READY, entry, SL, target, target-hit, invalidation, BE, settlement,
or LIVE-order semantics are changed.


### V2.6 runtime closeout — 2026-09-22

```text
Repository      = Shingiwoo/bottrade-spot
PR              = #187
Merge SHA       = 2b63613cf61f7cb5ff97394142bcf78b3fdb70be
Presentation    = TELEGRAM_PRESENTATION_V2_6
Targeted tests  = 45/45 PASS
Full repo       = 1647/1647 PASS
Docs/governance = 26/26 PASS
Runtime parity  = PASS
error_count     = 0
Active refresh  = 18/18
Timer           = ACTIVE
```

Live Signal Entry acceptance:

```text
Public ID  = BS#400477
Message ID = 17805

Pasar
BTC    : KUAT
USDT.D : TURUN
RS     : KUAT
```

The existing Telegram message ID was preserved by Lifecycle V3.3 presentation
refresh. No duplicate Signal Entry message was created.

Runtime receipt:

`/mnt/spot/ext/tmp/spot_v4_telegram_v2_6_2b63613.deploy.receipt.json`


## Telegram lossless READY queue public-episode gate V1

Status: **ACTIVE_DEPLOYED_VALIDATED**

Incident evidence on RENDERUSDT showed two public READY cards for one underlying
generation:

```text
generation_id = SG-004afda67834d9abbd9a
canonical lifecycle owner = BS#400477 / MSP-959988e2c296b39d23e9fc43
legacy canonical presentation = V4R1-0f8478b136c3c8f4af
entry = 1.846
invalid = 1.8080872654
```

The cause was delivery-path asymmetry. The direct Telegram presentation path
already enforced `PUBLIC_EPISODE_FIRST_PUBLICATION_WINS` through
`active_public_owner_for_stage_event()`, but the RC1.1 lossless stage queue
called its own delivery loop and did not invoke that gate before
`HM_SMC_CONFIRMED` publication.

The lossless queue must now apply the same read-only public-episode arbitration
before rendering/sending any `V4_SHADOW_READY` item:

```text
V4_SHADOW_READY
→ lossless queue
→ active_public_owner_for_stage_event()
   ├─ owner absent  → canonical READY delivery may continue
   └─ owner present → DEDUPLICATED / queue item consumed / no network send
```

Invariants:

- WATCH/ARMED delivery behavior is unchanged;
- READY qualification, strategy, entry, invalidation and target values are unchanged;
- no existing `BS#...` owner is replaced;
- suppression is delivery-only and is counted as
  `public_episode_suppressed`;
- a suppressed queue item is consumed so it cannot retry indefinitely;
- LIVE order eligibility remains unchanged.

The historical duplicate cleanup is a separate one-shot operator action and
does not mutate trading state.

Pre-deploy isolated runtime-venv regression for the RENDER collision case:

```text
attempted                  = 1
sent                       = 0
deduplicated               = 1
public_episode_suppressed  = 1
queued_after               = 0
Telegram network send      = 0
verdict                    = PASS
```

Runtime closeout:

```text
Implementation PR           = #191
Fix merge SHA               = 6024dbba11c0dd318dd9a60f6df44b3fbf421e20
Deploy SHA                  = 962869aa689ead51ae088e58345eb272f0d9f8c8
Runtime hash parity         = PASS
Targeted regression         = 12/12 PASS
Full repository regression  = 1664/1664 PASS
Natural cycle error_count   = 0
Natural duplicate_ready     = 0
Natural tp_update_new_msg   = 0
Timer                       = ACTIVE
Service restart             = NO
```

The post-deploy closeout window did not contain a new cross-path collision.
Therefore the deterministic collision regression is the acceptance evidence for
suppression behavior, while the natural cycles establish runtime health after
deployment.

Closeout evidence:
`docs/releases/TELEGRAM_LOSSLESS_READY_PUBLIC_EPISODE_GATE_V1_RUNTIME_CLOSEOUT.md`

## Phase 8D isolation boundary — 2026-09-22

READY-authority promotion does not change Telegram presentation or routing.

The Unified BS READY feed is not consumed by Telegram during Phase 8D.

```text
TELEGRAM_MUTATION = NO
NEW_UNIFIED_READY_TELEGRAM_CONSUMER = NOT CONNECTED
```

The user-facing Signal Dev/Telegram cutover remains a later presentation phase.
Existing Indonesian/WIB presentation contracts remain unchanged until then.


## Phase 9D canonical presentation consumer boundary — 2026-09-23

Status: **IMPLEMENTED / DEPLOYMENT_PENDING**

The Fresh Rotation web surface is migrating to
`SPOT_V4_CANONICAL_PRESENTATION_V1`. It may read Unified BS discovery,
Canonical READY, and Canonical Signal Dev/PAPER outputs only. It remains
presentation-only.

Invariants:

```text
decision_authority = NONE
execution_effect = NONE
BE_CONSUMER_CONNECTED = NO
LIVE_ORDER_CHANGE = NO
LEGACY_STATIC_RUNTIME_FALLBACK = FORBIDDEN
```

The adapter preserves opportunity, generation, and plan identity and fails
closed on stale, corrupt, mismatched, pre-activation, duplicate, or
inconsistent producer data. Lane, strategy, and profile remain null while
their sectors are unpromoted. The UI is not a BUY, READY, or execution
decision owner.


## Market Mover Rotation V2 Web presentation boundary — 2026-09-24

The 1H / 4H / 24H Market Mover Gainer/Loser panel is a **Web-only**
read-only presentation surface.

This release does not change Telegram contracts, routing, lifecycle messages,
public Signal IDs, target updates, topic/thread selection, or delivery
semantics.

```text
MARKET_MOVER_TELEGRAM_OUTPUT = NONE
TELEGRAM_CHANGE              = NO
READY_SOURCE_CHANGE          = NO
SIGNAL_DEV_CHANGE            = NO
GENERAL_FALLBACK_CHANGE      = NO
```

If Market Mover telemetry is ever sent to Telegram, that requires a separate
reviewed presentation contract and cannot be inferred from the Web UI.


## Market Mover table fit V1 Web-only correction — 2026-09-24

The Market Mover column-width correction is limited to the canonical Web Live
Monitor CSS/cache layer.

```text
TELEGRAM_LAYOUT_CHANGE = NO
TELEGRAM_CONTENT_CHANGE = NO
TELEGRAM_ROUTING_CHANGE = NO
```

The correction does not alter Telegram messages, signal lifecycle, public IDs,
topics, delivery, or trading authority.

## Major-Mover FAST provenance badge — 2026-09-28

A newly admitted FAST Signal Dev card may display:

~~~text
⚡ MAJOR MOVER FAST · <SUBTYPE>
~~~

where subtype is one of FRESH_IGNITION, REACCELERATION, SECOND_LEG, SQUEEZE,
or CATALYST_BREAKOUT.

The badge is rendered only from persisted major_mover_fast provenance on the
admitted PAPER signal. Presentation cannot create it from price change, cannot
upgrade WAIT/CHASE/INVALID into an entry, and cannot fetch independent market
data to infer it.

Normal FAST signals remain labeled simply FAST. MEDIUM/SWING presentation is
unchanged.


## Crypto-only transport alignment — RLUSD exclusion

Status: **CANONICAL**

Telegram transport consumes the shared `is_excluded_spot_symbol` crypto-only
eligibility gate. `RLUSD` is a stablecoin base asset and is included in the
canonical `STABLECOINS` exclusion set.

Therefore:

```text
RLUSDUSDT -> NOOP_EXCLUDED_ASSET
```

This is exact base-asset membership, not a suffix heuristic. Eligible crypto
symbols are unaffected. Telegram remains presentation/lifecycle transport only
and gains no READY, strategy, entry, BE, or live-order authority from this
filter alignment.


## Web presentation health semantics alignment

Status: **CANONICAL PRESENTATION CONTRACT**

The web presentation layer may expose Signal Dev/Paper health telemetry, but
expected admission-gate blocked rows are not lifecycle failures.

Health mapping:

```text
lifecycle_error_count > 0
→ web UI DEGRADED

rejected_count > 0 AND lifecycle_error_count = 0
→ web UI FRESH
→ blocked rows reported separately as admission-gate filtering
```

This presentation mapping does not change Telegram lifecycle semantics,
admission decisions, READY, Paper execution, BE authority, or live-order
eligibility.

## Weekly Macro M5 presentation boundary — 2026-10-04

MACRO-M5 exposes Current Macro Context only on the existing web Live Monitor.
It does not change Telegram message generation, routing, topic ownership,
trigger conditions, suppression, edit semantics, or Canonical READY snapshot
semantics.

Macro warning/context is not a Telegram trigger in M5.

TELEGRAM_MUTATION=NO
NEW_TELEGRAM_TOPIC=NO
NEW_ALERT_ENGINE=NO
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE


M5 production cutover is presentation-only. Its root cutover script is allowed
to restart only `fresh-rotation-web.service`; it does not restart or mutate the
Custom Signal/Telegram evaluator and verifies the Custom Signal timer remains
active/enabled.

## Weekly Macro M6 triggered-alert context — 2026-10-04

M6 changes only the informational content of future Custom Signal/P7 event
notifications.

Contract:
- existing P7 evaluator remains the only alert trigger owner;
- macro is captured only after trigger_count increases;
- macro_context_at_trigger is a frozen causal snapshot;
- event risk and next event are informational notification context;
- missing macro remains explicitly UNAVAILABLE;
- macro is not part of the Telegram material-change signature;
- macro-only changes cannot send or edit a message;
- pre-M6 triggered alerts are not backfilled;
- Canonical READY Telegram remains unchanged.

CUSTOM_SIGNAL_EVENT_TEXT_CHANGE=YES
CANONICAL_TELEGRAM_SIGNAL_MUTATION=NO
SECOND_ALERT_ENGINE=NO
MACRO_TRIGGER_AUTHORITY=NONE
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE

## Live UI WIB + Macro Compact V1 — presentation-only non-change — 2026-10-05

The Live Monitor WIB/macro compact repair changes browser presentation only.

Unchanged:
- canonical Telegram message generation;
- Custom Signal Telegram delivery;
- event-only alert semantics;
- trigger signatures;
- READY authority;
- Paper / BE / LIVE execution.

TELEGRAM_MUTATION=NO


## Live UI WIB + Macro Compact V1 closeout — Telegram unchanged — 2026-10-05

Production cutover of the browser presentation completed successfully at exact
SHA 20781e48e9461814fff7513fb2d3c4479aaafe42.

CANONICAL_TELEGRAM_MUTATION=NO
CUSTOM_SIGNAL_RELEASE_UNCHANGED=YES
ALERT_CONDITION_CHANGE=NO


## Arti Istilah V2 — Telegram non-change — 2026-10-05

The sectorized glossary explains Telegram topics and delivery semantics but
does not change message generation, routing, trigger signatures, lifecycle
editing, or canonical READY ownership.

CANONICAL_TELEGRAM_MUTATION=NO


## M9E Automatic M2 — Telegram non-change — 2026-10-05

Automatic official-event collection does not create Telegram alerts, READY
messages, or a second alert engine.
CANONICAL_TELEGRAM_MUTATION=NO

## Signal Dev Lifecycle Semantics VNext — 2026-10-05

Status: **ACTIVE_DEPLOYED_VALIDATED**

Signal Dev keeps the Lifecycle V3 transport invariant: one canonical episode uses one Telegram message and lifecycle changes edit that same message.

Presentation classes now follow the actual PAPER economic state:

- `READY` → `🔥 SIGNAL BARU · DEV/PAPER`
- `OPEN` before TP1 → `📘 SIGNAL AKTIF · MENUNGGU TP1`
- `CLOSED_PRE_TP1_FAILURE` → `🟠 PRE-TP1 FAILURE · DITUTUP`
- `CLOSED_TP1` at TP1 → `✅ UPDATE TP1 · POSISI DITUTUP`
- later TP2+ after `CLOSED_TP1` → `📊 OBSERVASI PASCA-EXIT · TPn`
- `CLOSED_INVALID` → `🛑 SIGNAL DITUTUP · INVALID`

`FULL_TP1_V1` is an economic close at TP1. Therefore a Signal Dev card whose PAPER exposure is already `CLOSED_TP1` must never render `RUNNER AKTIF`. Observation may continue after economic close, but later TP2+ or INVALID observations are explicitly labeled as post-exit observation.

The footer `READY Kanonik: YA` is retired because it can be misread as the current lifecycle state after closure. It is replaced by `Plan Authority: CANONICAL BS READY`, which states provenance rather than current position state.

### Custom Signal semantic firewall

Custom Signal remains a separate manual/advisory plane with `decision_authority=NONE`, `execution_effect=NONE`, and `canonical_ready=false`.

Every Custom Signal Telegram card must identify `NON-CANONICAL` and `BUKAN CANONICAL SIGNAL · NO EXECUTION AUTHORITY` near the top. The ambiguous phrase `SIGNAL · BS ENTRY` is retired from Custom Signal and replaced by `CUSTOM ALERT · BS READY · NON-CANONICAL`.

Presentation revision refresh is bounded to currently active Signal Dev (`READY`/`OPEN`) and active Custom Signal notifications. Historical terminal cards are not mass-rewritten; they adopt the new semantics only on a future material lifecycle edit.

This revision is presentation-only. It does not change BS decision authority, Canonical READY, entry/SL/TP geometry, PAPER settlement, BE, or live orders.

### Production acceptance — 2026-10-06

Implementation PR: **#835**

Exact merge SHA:

```text
613481d775cc82382cacc448ae4098aa40b9bfe7
```

Signal Dev runtime acceptance:

```text
runtime SHA-256 parity = PASS
runtime SHA-256        = 3536dc2fd1e9456f5f746731c11d188882a4326c457c5fbb0487b6c753da5f7d
service restart        = NO
lifecycle_error_count  = 0
presentation model     = CANONICAL_BS_SIGNAL_DEV_LIFECYCLE_SEMANTICS_V3
```

Custom Signal immutable-release acceptance:

```text
current release = /home/coin_screener_v4_0_0_rc1_1/custom_signal/releases/613481d775cc82382cacc448ae4098aa40b9bfe7
SHA-256         = 61365378c08524beb0fd17aef5b69114a2c6a7fc7b779ef81b5e98c3f453505c
presentation    = SPOT_V4_CUSTOM_SIGNAL_TELEGRAM_SEMANTICS_V2
service restart = NO
```

Natural post-cutover evidence at `2026-10-06T01:51Z`:

- Custom Signal feed updated successfully with `active_notification_count=3`;
- SAGA (`CS#000033`, TP2) edited existing Telegram message `19419`;
- BIO (`CS#000034`, TP3) edited existing Telegram message `19422`;
- both mappings persisted `SPOT_V4_CUSTOM_SIGNAL_TELEGRAM_SEMANTICS_V2`;
- Signal Dev cycle remained `PASS_WITH_BLOCKED_ROWS` with `lifecycle_error_count=0`;
- no duplicate lifecycle Telegram message was created by the presentation revision.

Production rollout remains presentation-only. BS/READY geometry, PAPER settlement, BE and LIVE-order semantics are unchanged.


## P8-S30 Draft Web UI governance sync — Telegram runtime NON-CHANGE (2026-10-10)

Draft P3 PR #1060 includes historical Telegram/presentation test files in its
source-only review diff. This documentation synchronization makes **no change**
to Telegram alert trigger conditions, destination forum threads, message
construction/edit semantics, active PAPER economic lifecycle, canonical READY,
or exchange orders. The Phase9E.0 `HM_EARLY_WATCH` / legacy Deteksi Awal topic
remains **retired permanently**; it must not be restored for UI acceptance.
Existing canonical Signal Dev route and its one-message-per-episode lifecycle
remain preserved. No Telegram was sent, edited or deployed by P8-S30.

CANONICAL_TELEGRAM_MUTATION=NO
TELEGRAM_RUNTIME_DEPLOY=NO
P8_SOURCE_ONLY_DRAFT=YES
P8_RELEASE_APPROVED=NO

## S8 Candidate Telegram UDS Delivery Identity and Durable Broker V1 — 2026-10-12

Status: **SOURCE ONLY — NOT INSTALLED — S8 PAPER NO-GO**. This is a candidate transport and delivery-safety contract. The active Signal Dev Telegram lifecycle, public signal ID mapping, presentation, Ready/Paper authority and Binance LIVE separation remain unchanged.

The S8 candidate sends notifications exclusively over a dedicated Unix socket to a distinct nonroot Telegram-only broker. Its request must contain:
- `operation`: exactly `sendMessage` or `editMessageText`;
- `payload`: the existing exact Telegram HTML and chat/thread/message fields;
- `delivery_key`: 64 lowercase hexadecimal SHA256 characters derived by Signal Dev from **canonical signal identity** for send, and from signal identity, previous Telegram message ID, lifecycle signature, plan hash and actual presentation text for edit.

The candidate broker checks the Unix peer UID via `SO_PEERCRED`, accepts only the externally configured chat/thread, refuses extra fields/operations/Binance endpoints, and reads the Telegram token only from a private 0600 broker-owned credential file. Signal Dev/Unified BS may not inherit or read that token. For edits, the broker additionally requires that the target Telegram message ID is present in its **CONFIRMED** private ownership journal. No arbitrary edits and no assumption that legacy message IDs are already registered.

Delivery safety:
1. Before network send, the broker appends `PREPARED` to a private fsynced journal; a confirmed Telegram message result is appended as `CONFIRMED`.
2. An exact confirmed duplicate yields the same message ID without another remote send. A changed payload under a reused key is blocked.
3. A crashed or timed-out `PREPARED` record is **UNCERTAIN** and must not be retried automatically. It requires a separate operator-controlled Telegram reconciliation procedure. This is at-most-once safety, NOT guaranteed-delivery or exactly-once behavior.
4. Existing Signal Dev PAPER message and public ID registry entries must be reconciled with the broker journal before any controlled cutover; neither an empty journal nor a synthetic fixture can authorize first-publication or editing existing messages.

The candidate's private notifier server, state/socket DACL, nonroot principal, egress restrictions, public-market broker and broker-to-legacy message ownership migration are **NOT deployed**. The existing legacy `_s8_telegram_post` fallback HTTPS path remains unchanged only when the exact S8 opt-in is **not** set.

No canonical READY, strategy, lane, TP/SL, lifecycle state, research promotion, economic PAPER ledger or BE/live-order authority is changed by this source-only contract.

Implementation/reference: `docs/operations/SPOT_V4_S8_TELEGRAM_DURABLE_UNIX_BROKER_SOURCE_ONLY_20261012.md`. All production switch gates remain fail-closed.

## 2026-10-20 — P0/P2-A Web candidate READY identity wording guard

The existing Web Candidate Reconciliation is a read-only operator-facing surface under the Presentation sector. For a `PRIORITY_NOW` discovery slot, Web text may claim **"Canonical READY aktif"** only after the exact current BS opportunity, generation, Signal ID and immutable plan hash agree with the active READY identity source. A discovery `canonical_ready` hint without that complete proof is presented as `CURRENT_READY_IDENTITY_UNVERIFIED` / `WAIT_EXACT_CURRENT_READY`, not an entry instruction.

The ordinal Primary-4 discovery shortlist and upstream evidence flags remain unchanged. This correction **does not alter Telegram card routing, recipient/thread, publication dedup, Signal Dev admission, READY authority, risk, entry/SL/TP, BE or LIVE**. Web does not manufacture a trading instruction when the current exact identity is absent. See `docs/operations/SPOT_V4_P0_P2A_CURRENT_READY_EXPLANATION_GATE_20261020.md`.


## 2026-10-20 — P2-A optional P6 exact-generation research-only Web display
P2-A Web comparator may show original BS P6 entry policy / 15M–5M readiness as non-authoritative evidence only with exact current Opportunity, Generation, Market Context and closed-bar provenance. It may not fabricate BUY, WAIT from unrelated snapshots, risk/TP/SL plans or executable READY. Missing evidence remains unavailable, not synthesized from historical/symbol-only sources. Web and Telegram presentation authority remains NONE; no Telegram recipient, route, delivery, lifecycle, PAPER, BE or LIVE change. See docs/operations/SPOT_V4_P2A_EXACT_GENERATION_P6_ENTRY_EVIDENCE_20261020.md.


## 2026-10-20 — P2-A Trade Decision Board research WAIT presentation
The existing Web Board may display an exact-current original BS P6 research WAIT as additional presentation-only evidence, labeled RESEARCH with SL/RR still unapproved. No entry, READY, price, immutable plan, order, trading ranking, Telegram recipient/delivery or event routing is created. Exact active READY requires independent original BS/PAPER immutable signal/plan identity, not the discovery canonical_ready flag. No changes to Telegram, PAPER, BE or LIVE operations. See docs/operations/SPOT_V4_P2A_TRADE_DECISION_BOARD_P6_WAIT_EVIDENCE_20261020.md.


## 2026-10-20 — P2-A static JavaScript cache version in existing Web
Because static/app.js carries an immutable cache header, the original Web HTML script query must change when deploying the read-only P6 WAIT presentation, otherwise old browsers may retain stale JS. This modifies only presentation asset delivery, not canonical entry decisions, public Telegram messages, PAPER, BE, LIVE or order execution. See docs/operations/SPOT_V4_P2A_TRADE_DECISION_BOARD_P6_WAIT_EVIDENCE_20261020.md.


## 2026-10-30 — P5-B partial-exit / runner presentation semantics

Status: **ACTIVE_DEPLOYED_VALIDATED FOR NEW PLANS**

For `STANDARD_60_20_20_REFERENCE_V1`, Signal Dev presentation follows actual PAPER capital state:

```text
READY              -> SIGNAL BARU / SIAP ENTRY
OPEN               -> MENUNGGU TP1
PARTIAL_TP1_60     -> TP1 TERCAPAI / 60% JUAL / SISA 40%
RUNNER_ACTIVE_20   -> TP2 TERCAPAI / 20% JUAL / RUNNER 20% AKTIF
terminal invalid   -> residual 20% or 40% closes at structural invalidation
```

The card reports normalized PAPER accounting:

- realized fraction;
- remaining fraction;
- realized net contribution to initial notional;
- current economic net contribution;
- runner net return while the 20% runner is active.

TP3+ may be shown as structural milestones while runner remains active; they must not be rendered as another automatic 20% sale. Historical `FULL_TP1_V1` cards retain the older `CLOSED_TP1` semantics and are not mass-rewritten.

Runner does not authorize auto trailing or auto break-even. Structural invalidation remains the runner's economic close rule.


## 2026-10-30 — Master Plan V3 P6 exact Telegram/Web/PAPER parity

Status: **ACTIVE DEPLOYED / PRESENTATION ONLY**.

P6 does not introduce a new Telegram route or message episode. The exact natural SHELLUSDT signal `BSP-57916ab8c175a344cdf9d232` retained public ID `BS#900001051` and Telegram message ID `19762`: admission sent once, then TP1 `PARTIAL_TP1_60`, TP2 `RUNNER_ACTIVE_20`, and TP3 observation edited the same message.

Web now projects those producer-owned PAPER states without reinterpreting them:
- `OPEN`;
- `PARTIAL_TP1_60`;
- `RUNNER_ACTIVE_20`.

All three are economic-capital-active for presentation and duplicate-entry prevention. Partial/runner are not post-exit observations. Web reads `paper_position_accounting` and persisted P4 `TP1_NET_OK`; it does not recreate the obsolete 4%/2R execution rule.

M21 remains sole READY authority. Telegram and Web remain presentation/read-only consumers; Web does not write READY, PAPER, Telegram, BE or LIVE state.
