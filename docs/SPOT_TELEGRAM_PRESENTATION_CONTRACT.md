# SPOT Telegram Presentation Contract

Status: **cross-version invariant**

This document is part of the release contract.  A Spot strategy/runtime upgrade
must not silently change the user-facing Telegram presentation.  If a future
release intentionally changes this UX, it requires an explicit presentation
version change, dedicated tests, and explicit user approval.

## Canonical contract

```text
presentation_contract = INDONESIAN_SIMPLE_V4_WITH_STRICT_FIREWALL_V5_R1
presentation_version  = HM_TELEGRAM_INDONESIAN_SIMPLE_V4
strict_firewall       = HM_TELEGRAM_STRICT_SIMPLE_V5_R1
```

Canonical Telegram topics:

```text
🚀 PEMANTAUAN AWAL
🔥 SIAP ENTRY
⚙️ SISTEM
```

Internal route names remain:

```text
HM_EARLY_WATCH
HM_SMC_CONFIRMED
SYSTEM
```

## PEMANTAUAN AWAL

Every user-facing pre-READY message must use the compact Indonesian shape:

```text
🚀 PEMANTAUAN AWAL

$COIN/USDT
Status: 🔵 MENUNGGU TRIGGER
# or: 🟠 MENUNGGU KONFIRMASI

Harga deteksi : ...
Harga sekarang: ...
Move saat ini : ...
HM score awal : .../100
Struktur      : ...
Room          : ...
Support       : ...

Signal entry: BELUM
```

The user-facing early/watch topic must not contain internal diagnostics such as:

```text
V4 RC1 PEMANTAUAN
V4 RC1 ARMED
Generation:
Version: 4.0.0...
paper signal owner aktif
HM CONTINUATION
UPDATE #
TRACK / WATCH ONLY
Class:
Stage:
raw blocker/debug strings
```

Detailed generation IDs, blockers, lineage data, version ownership, and audit
fields belong in state/log/audit artifacts, not the trading topic.

## SIAP ENTRY

Only the canonical complete READY contract may use the SIAP ENTRY topic.
Expected shape begins:

```text
🔥 SIAP ENTRY #<SIGNAL_ID>

$COIN/USDT
LONG — SPOT
```

and carries executable paper geometry when available:

```text
Entry
Invalid / SL
TP1..TPn
Risk
R:R TP1
Trigger TF
Trigger
Trigger closed
Status: ✅ READY
Mode: PAPER TRADE
```

A strategy version may improve how READY is qualified, but it must not invent a
new READY notification layout unless this presentation contract itself is
versioned intentionally.

## Delivery behavior

The canonical behavior is one editable message per coin/topic/episode.  Material
changes edit the canonical message when Telegram permits it.  Outcome milestones
remain internal unless a separately approved presentation contract says
otherwise.

## V4 RC1 regression and hotfix

`4.0.0-rc1-paper` correctly replaced v3.3.35 as the paper decision owner, but its
initial V4 paper wrapper accidentally replaced the approved formatter with a
hard-coded `V4 RC1 ... / Generation / Version` alert.  That was a presentation
regression, not a strategy requirement.

The presentation-only runtime patch is:

```text
runtime_patch_version = 4.0.0-rc1.1-paper
strategy_version      = 4.0.0-rc1-paper
runtime_patch          = SPOT_V4_RC1_TELEGRAM_CONTRACT_HOTFIX_V1
```

The strategy cohort and qualification semantics stay RC1.  The patch restores
this document's canonical Telegram contract and routes WATCH/ARMED to
`HM_EARLY_WATCH` and READY to `HM_SMC_CONFIRMED`.

### Frozen-app import bootstrap invariant

Versioned runtime wrappers are executed directly from the frozen app snapshot,
for example `.../app/scripts/spot_v4_paper_rearm_rc1_1.py`.  Direct Python script
execution puts the `scripts/` directory on `sys.path`, not the frozen app root.
Therefore any wrapper importing `screener_v33` must explicitly bootstrap its own
frozen app root before package imports.  It must not depend on pytest, current
working directory, inherited `PYTHONPATH`, or the mutable Git workspace.

RC1.1 preflight must fail closed if this invariant is broken.  The 2026-08-13
preflight exposed this exact failure as `ModuleNotFoundError: No module named
'screener_v33'`; the wrapper bootstrap and regression test are part of this
hotfix contract.

## Mandatory release gate for future Spot versions

Every versioned Spot cutover must verify all of the following before activation:

1. `HM_TELEGRAM_INDONESIAN_SIMPLE_V4` is still the approved presentation version.
2. `HM_TELEGRAM_STRICT_SIMPLE_V5_R1` is still the strict outbound firewall.
3. WATCH renders `🚀 PEMANTAUAN AWAL`.
4. ARMED renders `🟠 MENUNGGU KONFIRMASI` inside `🚀 PEMANTAUAN AWAL`.
5. READY renders `🔥 SIAP ENTRY #...` and is routed only as READY.
6. Internal version/generation/debug text does not leak into the user trading topic.
7. A presentation-only patch does not change risk, room, SMC, anti-chase, READY qualification, paper settlement, or live-order safety.
8. Every frozen-app wrapper can import its own `screener_v33` package without relying on external `PYTHONPATH` or the Git workspace.

Source and tests are authoritative together with this document.  A release is not complete when code changes but the corresponding contract documentation and regression tests are not updated.
