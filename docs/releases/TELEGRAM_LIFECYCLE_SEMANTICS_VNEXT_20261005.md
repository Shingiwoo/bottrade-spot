# Telegram Lifecycle Semantics VNext

Date: 2026-10-05
Status: ACTIVE_DEPLOYED_VALIDATED

## Scope

Presentation-only correction for Signal Dev lifecycle identity, PRE-TP1 terminal visibility, TP1 economic close versus post-exit observation, and Custom Signal non-canonical authority visibility.

## Signal Dev

- `🔥 SIGNAL BARU · DEV/PAPER`
- `📘 SIGNAL AKTIF · MENUNGGU TP1`
- `🟠 PRE-TP1 FAILURE · DITUTUP`
- `✅ UPDATE TP1 · POSISI DITUTUP`
- `📊 OBSERVASI PASCA-EXIT · TPn`
- `🛑 SIGNAL DITUTUP · INVALID`

`FULL_TP1_V1` closes PAPER exposure at TP1, so `RUNNER AKTIF` is forbidden once the position state is `CLOSED_TP1`.

## Custom Signal

Custom Signal must lead with `NON-CANONICAL` and `BUKAN CANONICAL SIGNAL · NO EXECUTION AUTHORITY`. The prior `SIGNAL · BS ENTRY` wording is retired and replaced by `CUSTOM ALERT · BS READY · NON-CANONICAL`.

## Invariants

One episode remains one Telegram message; lifecycle changes edit that message. No BS strategy/qualification, Canonical READY, entry, invalidation, SL, targets, hit detection, PAPER settlement, BE, or LIVE-order logic changes.

Production acceptance and exact merge SHA will be appended after cutover.

## Active-only migration

Presentation revision refresh is limited to active Signal Dev (`READY`/`OPEN`) cards and active Custom Signal notifications. Historical terminal cards are not mass-rewritten. This prevents deployment from generating a large edit burst while still correcting currently actionable surfaces.

## Production acceptance — 2026-10-06

Implementation PR: **#835**  
Exact merge SHA: `613481d775cc82382cacc448ae4098aa40b9bfe7`

### Signal Dev

- exact runtime SHA-256 parity: PASS;
- runtime SHA-256: `3536dc2fd1e9456f5f746731c11d188882a4326c457c5fbb0487b6c753da5f7d`;
- natural cycle remained healthy with `lifecycle_error_count=0`;
- presentation model active: `CANONICAL_BS_SIGNAL_DEV_LIFECYCLE_SEMANTICS_V3`;
- no service restart.

Receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_signal_dev_paper_v1/deployments/TELEGRAM_LIFECYCLE_SEMANTICS_VNEXT-613481d7-20261005T083029Z/deploy.receipt.json
```

### Custom Signal

Root cutover selected immutable release:

```text
/home/coin_screener_v4_0_0_rc1_1/custom_signal/releases/613481d775cc82382cacc448ae4098aa40b9bfe7
```

Source/runtime SHA-256:

```text
61365378c08524beb0fd17aef5b69114a2c6a7fc7b779ef81b5e98c3f453505c
```

Natural post-cutover cycle at `2026-10-06T01:51:46Z` produced a healthy feed with three active notifications. Existing message IDs were preserved while active Custom Plan cards migrated presentation:

- SAGA / `CS#000033` / TP2 / message `19419`;
- BIO / `CS#000034` / TP3 / message `19422`.

Both Telegram mappings persist `presentation_model=SPOT_V4_CUSTOM_SIGNAL_TELEGRAM_SEMANTICS_V2`.

Final verdict:

```text
SIGNAL_DEV_PRESENTATION = PASS
CUSTOM_SIGNAL_PRESENTATION = PASS
ACTIVE_ONLY_MIGRATION = PASS
ONE_EPISODE_ONE_MESSAGE = PRESERVED
BS_READY_MUTATION = NO
PAPER_SETTLEMENT_MUTATION = NO
BE_MUTATION = NO
LIVE_ORDER_CHANGE = NO
FINAL_STATUS = PASS_TELEGRAM_LIFECYCLE_SEMANTICS_PRODUCTION
```
