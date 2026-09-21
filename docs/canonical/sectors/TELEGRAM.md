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

Status: **ACTIVE_DEPLOYED_RUNTIME_VALIDATED**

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


### Deployment closeout — 2026-09-21

- exact deployed Git SHA: `6b0399d4d662ba333334bfdad0e8a2af655b15bc`;
- runtime/source hash parity: **PASS** for all four deployed Telegram modules;
- final repository regression: **1636/1636 PASS**;
- natural runtime summary: `error_count=0`;
- active lifecycle: `SPOT_V4_TELEGRAM_SIGNAL_LIFECYCLE_V3_2`;
- active contract: `ONE_PUBLIC_EPISODE_ONE_READY_MESSAGE_EDIT_IN_PLACE_BF_STYLE_V1`;
- `copy_text=false`, `inline_keyboard=false`, `parse_mode=HTML`;
- controlled production render verified using real MINAUSDT / `BS#400394`;
- forced edit of an already-existing Telegram card remains **pending root-only
  Telegram EnvironmentFile access** and is not claimed complete.

The timer is active. Future new cards use the BF-style surface immediately;
existing cards switch on their next material lifecycle edit, which also clears
any legacy inline keyboard explicitly.
