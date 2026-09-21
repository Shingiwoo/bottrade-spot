# Telegram Presentation V2.1 + Public Signal ID V1

Status: **DEPLOYED / RUNTIME VALIDATED / CLOSED**

Date: 2026-09-21

## Scope

Presentation-only upgrade for BOTTRADE-SPOT Telegram.

Public Telegram identity:

```text
canonical internal signal_id = MSP-...
public presentation id      = BS#400001, BS#400002, ...
```

Canonical signal IDs remain unchanged in:
- signal state;
- decision/update packets;
- research/audit evidence;
- BS -> BE handoff;
- logs and internal provenance.

## Public ID contract

```text
MODEL            = SPOT_V4_PUBLIC_SIGNAL_ID_V1
PREFIX           = BS#
INITIAL_SEQUENCE = 400001
MONOTONIC        = YES
IMMUTABLE        = YES
REUSED           = NEVER
PERSISTENT       = YES
```

Existing history is bootstrapped in decision_at ascending order with canonical
signal_id as deterministic tie-breaker. Future IDs are allocated atomically.

Public episode aliases inherit the public ID of the first-publication owner.
They do not expose a second public identity for the same Telegram card.

## Telegram copy buttons

Telegram Presentation V2.1 adds inline CopyTextButton controls for:

```text
PUBLIC_ID
SYMBOL
ENTRY
SL
TP1..TP10
```

Button layout is compact:
- row 1: public ID + symbol;
- row 2: entry + SL;
- remaining rows: target buttons in pairs.

The copied payload is the exact value only, not the label.

## Single-message lifecycle

The existing lifecycle remains:

```text
one public episode
-> one SIAP ENTRY message
-> TP / RUNNER / CLOSED / INVALID edit the same message
```

On lifecycle edits, the same copy keyboard is supplied again so copy controls
remain attached to the active card.

Existing public cards are not mass rewritten. An old card migrates only when
that exact episode is legitimately touched by the lifecycle, or by an explicit
controlled presentation migration.

## Report presentation

Signal Performance Report V1.2 retains canonical first/last signal IDs in its
JSON evidence and adds:

```text
first_public_signal_id
last_public_signal_id
```

Telegram report rendering prefers BS# IDs when available.

## Safety boundary

```text
STRATEGY_CHANGE      = NO
ENTRY_CHANGE         = NO
TARGET_POLICY_CHANGE = NO
READY_CHANGE         = NO
P3_PROMOTION         = NO
BE_CHANGE            = NO
LIVE_ORDER_CHANGE    = NO
```

This change has presentation authority only.


## Runtime ownership hardening

Production bootstrap of public_signal_ids_v1.json must run as root, matching the
Multi-Strategy systemd service identity. This prevents a non-root bootstrap from
leaving a lock inode that the runtime cannot reopen under host ACLs.

Legacy mapped cards without an SOP decision snapshot are not repaired
retrospectively. They are suppressed as:

NOOP_LEGACY_DECISION_SNAPSHOT_UNAVAILABLE

A V3.1-native card with a missing required decision snapshot remains a hard
error. This preserves fail-closed behavior for new canonical presentation.


## Deployment closeout

Deployment and hotfix are complete.

Implementation merge SHA:
a76fc3b2e144e7982778b53c726d92c44be6e66c

Runtime hardening merge SHA:
f7542e58cf8d6c9763977fef37e6337a47ed0180

Final runtime source parity against f7542e58cf8d6c9763977fef37e6337a47ed0180:
PASS

Production Public Signal ID registry:
- assignments: 422
- next sequence: BS#400423
- registry owner: root:root

Live Telegram API acceptance:
- ARUSDT -> BS#400415 -> message 16859
- FTTUSDT -> BS#400418 -> message 16861
- HMSTRUSDT -> BS#400419 -> message 16862
- SYRUPUSDT legacy card migrated in place -> BS#400422 -> message 16831
- ARUSDT and FTTUSDT later lifecycle events edited the same message ID.
- TP update new-message count remains zero.

The successful send/edit operations used the V2.1 reply_markup containing
copy_text buttons, so Telegram API acceptance of the copy controls is verified.

Final Multi-Strategy acceptance:
- service result: SUCCESS
- error_count: 0
- legacy decision snapshot unavailable suppressed: 9
- Multi-Strategy timer: active

Current report messages were refreshed in place to short IDs:
- DAILY message 16445: BS#400357 -> BS#400385
- WEEKLY message 16446: BS#400335 -> BS#400385
- report packet errors: 0
- duplicate report message: no

Detailed machine-readable evidence:
docs/releases/TELEGRAM_PRESENTATION_V2_1_PUBLIC_ID_COPY_V1_CLOSEOUT.json
