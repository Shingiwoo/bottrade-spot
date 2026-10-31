## Runner V2 Signal Dev addendum — 31 October 2026

This addendum applies to the existing canonical Signal Dev Telegram route; it does not replace the monitoring-topic contract below and introduces no route/topic/bot. Source PR #1797 / production BS-PAPER SHA `e82dba912c4107e4db8b9bac3881c5035c913a5d`; presentation revision `RUNNER_V2_PARITY_20261031`.

Signal Dev lifecycle keeps one public BS# card: SEND once, then EDIT the same message. READY must state 60% TP1 / 20% TP2 / 20% Runner and that Runner activates after TP2. PARTIAL_TP1_60 states 60% realized and 40% remaining. RUNNER_ACTIVE_20 renders producer-owned Runner protection/source, prior protection after ratchet, management TF/guard, activation timestamp, max-hold rule and persisted deadline. CLOSED_RUNNER renders human-readable max-hold/structural/HTF-guard reason plus exit price/time and final realized/remaining. FAST wording is 5M/4 hours; MEDIUM 1H/same day no overnight; SWING 4H + 1D guard/30 days.

Runner fields are included in the existing material lifecycle signature so a protection ratchet produces EDIT on the same message. Production acceptance retained exact message IDs 19841, 19829, 19830, 19832, 19842 for five broker-owned current cards; mapping count stayed 887. No terminal-history mass refresh, no READY/risk/execution mutation, and no direct Telegram decision logic. Future natural active-Runner ratchet remains NATURAL_PENDING; causal same-message tests already PASS.

---

# SPOT Telegram Presentation Contract

Status: **cross-version presentation contract**

This document is part of the release contract. Telegram presentation changes require explicit versioning, regression tests, synchronized documentation, exact source provenance, and deployment evidence. Presentation code must not create READY or alter strategy/risk/execution semantics.

## Current canonical contract — V5 monitoring context

```text
presentation_contract = INDONESIAN_SIMPLE_V5_MONITORING_CONTEXT_WITH_STRICT_FIREWALL_V5_R1
presentation_version  = SPOT_V4_TELEGRAM_MONITORING_CONTEXT_V5_3
base_presentation      = HM_TELEGRAM_INDONESIAN_SIMPLE_V4
strict_firewall        = HM_TELEGRAM_STRICT_SIMPLE_V5_R1
runtime_patch          = SPOT_V4_RC1_TELEGRAM_MONITORING_CONTEXT_V5
```

Canonical Telegram topics remain unchanged:

```text
🚀 PEMANTAUAN AWAL
🔥 SIAP ENTRY
⚙️ SISTEM
```

Internal routes remain unchanged:

```text
HM_EARLY_WATCH
HM_SMC_CONFIRMED
SYSTEM
```

## Scope and safety

V5 is **presentation / observability only**.

```text
STRATEGY_CHANGE        = NO
READY_POLICY_CHANGE    = NO
COHORT_RESET           = NO
RISK_CHANGE            = NO
ROOM_CHANGE            = NO
SMC_CHANGE             = NO
ANTI_CHASE_CHANGE      = NO
PAPER_SETTLEMENT_CHANGE= NO
LIVE_ORDER_CHANGE      = NO
```

V5 reads point-in-time facts already present in the V4 stage event / forward observation. Missing causal structure must render as unavailable; the presentation layer must never invent CHoCH, BOS, trigger timestamps, strategy, lane, or profile.

## PEMANTAUAN AWAL — V5

Every pre-READY message must keep the first detection facts distinct from mutable current observation facts.

Expected shape:

```text
🚀 PEMANTAUAN AWAL

$COIN/USDT
Status: 🔵 MENUNGGU TRIGGER
# or: 🟠 MENUNGGU KONFIRMASI

📍 DETEKSI AWAL
Harga : <immutable checkpoint / first-detection price>
Waktu : <first_discovered_at / checkpoint_at in Asia/Jakarta>

📊 KONDISI SEKARANG
Harga : <latest observed price>
Move  : <move from detection checkpoint>
Umur  : <elapsed detection -> current observation>
Update: <last_observed_at in Asia/Jakarta>

🔎 SETUP
Lifecycle: <presentation lifecycle>
Lane     : <only when causally available>
Strategy : <only when causally available>
Profile  : <only when causally available>

Struktur:
CHoCH <TF>: <time>       # only when present
BOS <TF>  : <time>       # only when present
Trigger <TF>: <type/time># only when present
# otherwise:
Struktur causal: BELUM TERSEDIA

HM score awal: .../100
Struktur     : ...
Room         : ...
Support      : ...

Signal entry: BELUM
Menunggu: <human-readable presentation reason>

⚠️ Pemantauan, bukan signal entry.
```

### Temporal ownership

The presentation must preserve these concepts separately:

```text
first_detected_at / checkpoint_at    immutable opportunity time
checkpoint_price                     immutable detection reference price
last_observed_at                     mutable market observation time
last_price                           mutable current observed price
Telegram first_sent_at               delivery metadata only
Telegram last_edited_at              delivery metadata only
```

Telegram delivery time is never a substitute for market detection time.

### Lifecycle labels

Presentation mapping only:

```text
V4_WATCH        -> STRUCTURE_FORMING
V4_ARMED        -> ENTRY_WINDOW_FORMING
V4_SHADOW_READY -> READY
```

This mapping has no qualification effect.

### Causal structure rendering

Recognized evidence can come from flat stage-event fields or a `structure_provenance` mapping, for example:

```text
first_choch_tf / first_choch_at
first_bos_tf   / first_bos_at
entry_trigger_tf / entry_trigger_type / entry_trigger_at
trigger_timeframe / trigger_source / trigger_at
```

If those fields are absent, the message must say `Struktur causal: BELUM TERSEDIA`. It must not infer a 15M CHoCH/BOS from a generic structure score.

## Status meaning

```text
🔵 MENUNGGU TRIGGER
Coin is monitored; final entry trigger has not formed.
Not an entry signal.

🟠 MENUNGGU KONFIRMASI
Setup is closer to qualification but final confirmation/retest/acceptance is still pending.
Not an entry signal.

🔥 SIAP ENTRY #<SIGNAL_ID>
Only the canonical complete READY contract may use this topic.
PAPER eligible only while Live remains hard-blocked.
```

## SIAP ENTRY

READY presentation remains inherited from the approved base formatter. V5 does **not** rewrite canonical execution geometry.

Expected content remains:

```text
🔥 SIAP ENTRY #<SIGNAL_ID>
$COIN/USDT
LONG — SPOT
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

## Delivery behavior

The canonical behavior remains one editable message per coin/topic/episode. Material changes edit the canonical message when Telegram permits it. Delivery state keeps message ID, first-send/edit timestamps, deduplication, debounce and delivery history separately from the market facts shown to users.

The V5 presentation version is part of material identity so an existing eligible message can be refreshed once after the presentation cutover even when market state is otherwise unchanged.

## User-facing firewall

User-facing messages must not contain internal diagnostics. Pre-READY messages must not leak internal diagnostics such as:

```text
V4 RC1 PEMANTAUAN
V4 RC1 ARMED
V4 RC1 PAPER READY
Generation:
Version: 4.0.0
paper signal owner aktif
HM CONTINUATION
UPDATE #
TRACK / WATCH ONLY
raw generation/debug blocker strings
```

Detailed generation IDs, lineage data, version ownership and audit-only fields remain in state/log/audit artifacts.

## Historical V4 base presentation

The previous approved contract was:

```text
presentation_contract = INDONESIAN_SIMPLE_V4_WITH_STRICT_FIREWALL_V5_R1
presentation_version  = HM_TELEGRAM_INDONESIAN_SIMPLE_V4
runtime_patch          = SPOT_V4_RC1_TELEGRAM_CONTRACT_HOTFIX_V1
```

It corrected the original RC1 presentation regression and established the compact Indonesian topics/status meanings. V5 intentionally keeps those routes, READY format, strict firewall and editable-message delivery behavior while adding detection-time/current-time/age and optional causal monitoring context to pre-READY messages.

Historical cutovers:

```text
strategy cohort cutover = 2026-08-13T08:08:14Z
V4 base presentation    = 2026-08-13T09:53:46Z
```

The V5 deployment must record its own exact Git SHA, activation time, runtime hash parity and deployment receipt without resetting the strategy cohort.

## Mandatory release gate

Before V5 activation:

1. targeted V5 presentation tests pass;
2. existing Telegram presentation/compaction regression remains green;
3. documentation sync checker passes;
4. `PEMANTAUAN AWAL` contains detection price + detection time + current observation + age;
5. missing structure is not invented;
6. `SIAP ENTRY` remains canonical READY only;
7. internal debug/generation text remains blocked;
8. strategy/READY/risk/room/SMC/anti-chase/paper/live behavior is unchanged;
9. deployment uses the reviewed exact SHA;
10. runtime source/hash parity and deployment receipt are recorded.

See [`DOCUMENTATION_SYNC_POLICY.md`](DOCUMENTATION_SYNC_POLICY.md).


## SPOT V4 Telegram Initial Detection V1 — 2026-09-11

`SPOT_V4_TELEGRAM_INITIAL_DETECTION_V1` adds an auxiliary `🔎 DETEKSI AWAL` observability topic sourced from the immutable forward high-mover tracker. It uses `symbol + episode_id` durable deduplication, first-activation `BOOTSTRAP_NO_BACKFILL`, and at-most-one provider attempt per episode to prevent Telegram spam. It is polled independently by the existing RC1.1 cadence and does not replace or mutate `🚀 PEMANTAUAN AWAL`, canonical `🔥 SIAP ENTRY`, discovery, strategy, risk, room, SMC, anti-chase, settlement, or Live-order policy. Full contract: `docs/SPOT_V4_TELEGRAM_INITIAL_DETECTION_V1.md`.


### INITIAL_DETECTION_ACTIVE_CANARY_HOOK_V1 — 2026-09-11

The live RC1.1 cron enters through `spot_v4_paper_rearm_rc1_1_canary_v1.py`, which calls `RC11.BASE.main()` directly. The initial-detection notifier is therefore invoked explicitly and fail-open from that active wrapper before the existing paper-owner cycle. This is an observability routing correction only: `PEMANTAUAN_AWAL_CHANGE=NO`, `READY_POLICY_CHANGE=NO`, `STRATEGY_CHANGE=NO`, `LIVE_ORDER_CHANGE=NO`. Anti-spam remains `BOOTSTRAP_NO_BACKFILL` plus at-most-one provider attempt per `symbol + episode_id`.


### INITIAL_DETECTION_DECIMAL_PRICE_V1 — 2026-09-11

`🔎 DETEKSI AWAL` now renders immutable `checkpoint_price` as plain fixed-point decimal text and never scientific notation. Micro-priced symbols such as PEPE/SHIB therefore display `0.00000334` / `0.0000051` instead of `3.34e-06` / `5.1e-06`. The formatter change is presentation-only: `PEMANTAUAN_AWAL_CHANGE=NO`, `READY_POLICY_CHANGE=NO`, `STRATEGY_CHANGE=NO`, `ANTI_SPAM_CHANGE=NO`, `LIVE_ORDER_CHANGE=NO`.


### INITIAL_DETECTION_LATENCY_STRUCTURE_V1 — 2026-09-12

Initial detection delivery now prioritizes fresh episodes, defaults to 15 sends/cycle, and suppresses never-sent episodes older than 900s instead of emitting hours-late alerts. A separate internal causal 15m snapshot is recorded per `symbol+episode_id` using Binance Spot klines strictly closed before `first_discovered_at`, with existing `screener_v33.smc` owning pivot/CHoCH/BOS semantics. Historical Telegram messages are not backfilled. `PEMANTAUAN_AWAL_CHANGE=NO`, `READY_POLICY_CHANGE=NO`, `STRATEGY_CHANGE=NO`, `LIVE_ORDER_CHANGE=NO`.


### INITIAL_DETECTION_ELLIOTT_WAVE_PROFILE_V1 — 2026-09-12

Spot V4 initial-detection research snapshots now include a deterministic, research-only Elliott-style state machine over causal closed 15M candles: `EW_PRE_RECLAIM`, `EW_W1_RECLAIM`, `EW_W2_FIB_0383`, `EW_W2_FIB_0500`, `EW_W2_DEEP`, `EW_W3_CANDIDATE`, `EW_INVALID`, and `EW_NO_SETUP`. The model anchors Wave-1 from the latest causal LL through the prior-LH reclaim and measures Wave-2 retracement from that LL to the post-reclaim impulse high. Fib 0.383/0.500 and early-structure profile tags are observability/replay metadata only. `DISCOVERY_CHANGE=NO`, `STRATEGY_CHANGE=NO`, `ENTRY_PLANNER_CHANGE=NO`, `READY_POLICY_CHANGE=NO`, `RISK_CHANGE=NO`, `ROOM_CHANGE=NO`, `TELEGRAM_FORMAT_CHANGE=NO`, `LIVE_ORDER_CHANGE=NO`.


### INITIAL_DETECTION_PRICE_TIME_PROVENANCE_V1 — 2026-09-12

`DETEKSI AWAL` now uses an immutable price-time pair frozen in the exact first-discovery cycle: `first_discovered_at + first_discovered_price + first_discovered_change_24h_pct`. `checkpoint_price` remains a forward-audit checkpoint fact and is no longer presented as detection-time price. This fixes candle/provenance mismatch without changing discovery, strategy, Entry Planner, READY, risk, room, Telegram routing, or live-order behavior. See `docs/SPOT_V4_INITIAL_DETECTION_PRICE_TIME_PROVENANCE_V1.md`.


### SPOT_V4_FINAL_SIGNAL_TELEGRAM_DRYRUN_V1\n\nThe new renderer is strictly : no bot token/client/network send, no mutation of canonical Telegram messages, and never emits canonical . Preview messages are labeled , state , and render unavailable future canonical fields as .

## 2026-09-12 — MTF Early-W3 Telegram V1

- Promoted the research MTF Early-W3 profile into Telegram **observability only** while forward evidence continues to accumulate.
- The existing canonical `DETEKSI AWAL` notifier runs first; the MTF scanner is launched afterward as a detached, flock-protected child, so canonical detection/READY latency is not increased.
- 15M is primary, 30M is derived locally as secondary context; first eligible states include W1 reclaim, W2 Fib 0.383-0.5, 15M refinement and W3 candidate.
- Pattern alerts reuse the `🔎 DETEKSI AWAL` topic but are explicitly labelled `POLA MTF` and `Belum signal entry`.
- Alert price and timestamp come from the same last closed 15M candle.
- Forward state records progression, MFE/MAE, +4/+8/+12/+20 timing, invalidation and 24h maturity.
- `ENTRY_AUTHORITY=NO`, `READY_MUTATION=NO`, `STRATEGY_MUTATION=NO`, `RISK/ROOM_CHANGE=NO`, `LIVE_ORDER_CHANGE=NO`.

## 2026-09-12 — MTF Early-W3 Fast Cadence V1

- Reduced MTF pattern-observer revisit latency without adding work to canonical `DETEKSI AWAL` or READY.
- The existing five-minute paper-owner launch now starts a detached cadence runner that performs up to five target-60-second MTF cycles while holding the same non-blocking observer flock.
- Each cycle prefetches the exact V1-selected universe with a bounded thread pool (`6` workers default, hard cap `8`) and then executes the unchanged V1 state/dedupe/Telegram logic from the in-memory frame cache.
- Scan batch defaults to `100` symbols (current V1 hard cap). With the observed ~153 undiscovered symbols, a complete universe is covered within approximately two target one-minute cycles rather than 10–15 minutes under the old 60-symbol/five-minute schedule.
- Binance Spot klines cost 2 request weight each. A 100-symbol pass uses about 200 request weight, bounded well below the current 6000/minute Spot request-weight limit before other application traffic.
- One-time no-backfill bootstrap, setup identity, six-hour symbol cooldown, synchronized candle price/time, and forward evidence collection are unchanged.
- `CANONICAL_DETEKSI_AWAL_DELAY_DEPENDENCY=NO`, `READY_DELAY_DEPENDENCY=NO`, `ENTRY_AUTHORITY=NO`, `READY_MUTATION=NO`, `LIVE_ORDER_CHANGE=NO`.

## MTF Lifecycle Telegram V2 — existing topics only

Spot V4 MTF observability now follows `DETEKSI AWAL -> PEMANTAUAN -> canonical SIAP ENTRY` without creating Telegram topics. DETECTION uses the existing DETEKSI AWAL route; MONITORING and research ENTRY_CANDIDATE use the existing PEMANTAUAN AWAL route; the existing SIAP ENTRY topic remains canonical READY-only. V2 evidence is isolated with `lifecycle_version=MTF_LIFECYCLE_V2` in separate V2 state/journal files. Same-setup destructive regression after W1/W2 is terminal V2 invalidation rather than silently reverting to an earlier stage. No READY, strategy, risk, room, or live-order policy is changed. See `docs/SPOT_V4_MTF_LIFECYCLE_TELEGRAM_V2.md`.


## MTF Lifecycle V2 state metadata persistence fix

V2 explicit model/schema metadata is now preserved by the shared atomic JSON writer; V1 defaults remain unchanged when metadata is absent. No Telegram routing, READY authority, risk, room, strategy, or live-order behavior changes.

## MTF Lifecycle V2 bootstrap no-backfill correction

Bootstrap-baseline setups no longer emit the same or lower lifecycle stage after bootstrap completes. They become Telegram-eligible only after a genuinely higher post-cutover stage appears. This fixes baseline leakage observed during root bootstrap validation. Routing remains on existing topics only; SIAP ENTRY remains canonical READY only. No strategy, READY, risk, room, or live-order mutation.


### MTF_ENTRY_REQUALIFICATION_BRIDGE_V1

Spot V4 accepts active MTF_LIFECYCLE_V2 ENTRY_CANDIDATE evidence as bounded discovery and causal trigger requalification for the existing V4 shadow planner. It does not promote W3 directly to READY. Persistent acceptance, room >= 4%, support maturity, risk geometry, stop safety, SMC, data freshness, and anti-chase remain authoritative. Existing Telegram topics are unchanged: research stays in PEMANTAUAN and only the existing READY/paper path may emit SIAP ENTRY. No live-order capability is added.

### MTF_ENTRY_REQUALIFICATION_BRIDGE_V1_DEPLOYED

Controlled deployment of `SPOT_V4_MTF_ENTRY_REQUALIFICATION_BRIDGE_V1` is verified at feature merge `73bbcb308595f21751a300a3b2c96a80fd172784`. Exact runtime Git-object parity passed for bridge blob `15329b6cc5010a3ae0d06da20be9ed4c0a642257` and live-rearm blob `b99de69f53299c7f10a765cd95d5d7cc75778ed3`. Autonomous owner evidence at `2026-09-12T22:45:09.708687+00:00` recorded 3 active MTF ENTRY_CANDIDATE inputs, 3 bounded-universe additions, zero runtime/frame errors, and `LIVE_ORDER_CHANGE=NO`. Trigger requalification and READY qualification were both zero in that cycle; this is an observed cohort result, not a deployment failure. The bridge remains `TRIGGER_REQUALIFICATION_ONLY`: no direct W3-to-READY, no room/risk/support/SMC/anti-chase/persistent-acceptance relaxation. Full receipt and interpretation are in `docs/SPOT_V4_MTF_ENTRY_REQUALIFICATION_BRIDGE_V1_DEPLOYMENT.md`.

### TARGET_AWARE_ROOM_SHADOW_V1

Target-aware room research V1 compares the active fixed 4% CONTINUATION_V4 room gate with a structural-risk-normalized rule that requires finite resistance room to support the existing minimum 2R. It is shadow-only: MIN_ROOM_PCT=4.0 and PUMP_TP1_MIN_PCT=4.0 remain production invariants; READY/risk/SMC/anti-chase/Telegram/live orders are unchanged. See docs/SPOT_V4_TARGET_AWARE_ROOM_SHADOW_V1.md.

### TARGET_AWARE_ROOM_SHADOW_V1_DEPLOYED

Research-only target-aware room shadow V1 deployed from merge 128fd5966a24b39c9d8d9e47a17ce09d5bfad66e with Git/runtime blob parity 01d1cac179b08d3840a3fd939811ba1283cfe4ea. Initial pre-READY comparison: 1831 evaluated, 1503 valid geometry, PASS_BOTH=214, BLOCK_BOTH=1247, WOULD_RESCUE_FIXED4=31, WOULD_REJECT_FIXED4=11. Production MIN_ROOM_PCT=4.0 and PUMP_TP1_MIN_PCT=4.0 remain unchanged. See docs/SPOT_V4_TARGET_AWARE_ROOM_SHADOW_V1_DEPLOYMENT.md.

## Crypto-only eligibility precondition V2

SPOT_V4_CRYPTO_ONLY_UNIVERSE_GATE_V2_TELEGRAM must pass before Telegram
lifecycle presentation.

The guard excludes 75 exact Binance bStocks plus PAXG, XAUT and existing
non-crypto exclusions.

This does not change Telegram presentation format, READY authority,
TP formatting, entry geometry, invalidation, risk or target semantics.

Post-hotfix Telegram excluded-asset leaks: 0.

## Crypto-only READY transport precondition V3

Before `SIAP ENTRY`, TP update, or INVALID edit transport, the Multi-Strategy Telegram Lifecycle V2 owner must pass `is_excluded_spot_symbol()`. An excluded symbol returns `NOOP_EXCLUDED_ASSET` before any Telegram network call. The rule is duplicated at producer, wrapper, retry, and final-dispatch boundaries. This eligibility firewall does not change READY formatting, TP formatting, entry geometry, or lifecycle presentation semantics for crypto-native assets.


## 2026-09-17 crypto-only catalog maintenance

Binance added bStocks `GPROB` and `RDDTB` to Spot on 2026-09-16. The canonical exact-membership deny-set now contains 77 bStocks assets. Telegram presentation semantics are unchanged: excluded assets must be filtered before presentation/transport; this catalog refresh does not alter message templates, lifecycle states, delivery cadence, or READY ownership.


## 2026-09-20 — Telegram Presentation V2 / Lifecycle V3 deployment candidate

READY lifecycle presentation is promoted to a one-public-episode/one-message
contract without changing READY ownership or trade geometry.

~~~text
PUBLIC_EPISODE = FIRST_PUBLICATION_WINS
READY          = send/adopt entry_message_id once
TP1..TP10      = edit same entry_message_id
RUNNER         = edit same entry_message_id
CLOSED/INVALID = edit same entry_message_id
new update_message_id = forbidden
~~~

Pre-cutover episodes are not rewritten at activation. They can migrate only on
a material target/terminal event whose event timestamp is at-or-after cutover.

Public message headings normalize to:

~~~text
👀 DETEKSI
🟠 PEMANTAUAN
🔥 SIAP ENTRY
📊 LAPORAN
⚙️ SISTEM
~~~

MAJOR_MOVER_CANDIDATE remains internal research/classification evidence; its
standalone public route is retired by controlled deployment.

All SOP packet timestamps remain UTC. Telegram event timestamps render in WIB.


## 2026-09-21 — Telegram BF-style presentation V2.2

The V2.1 inline copy-button surface is superseded for future/public lifecycle
renders by the Bottrade Futures-style HTML presentation.

```text
🔥 SIAP ENTRY BS#...
━━━━━━━━━━━━━━━━━━
📘 PAPER TRADE ACTIVE
Symbol: $.../USDT
Side: LONG — SPOT
Strategy: ...
Lane: ...
Entry: <code>...</code>
Waktu: <code>... WIB</code>
SL: <code>...</code>
━━━━━━━━━━━━━━━━━━
TP1: <code>...</code> (...)
...
━━━━━━━━━━━━━━━━━━
Status: ...
Mode: PAPER TRADE
```

Operational consequences:

- no inline `reply_markup.copy_text` keyboard is attached by Lifecycle V3.2;
- Entry/SL/TP remain directly selectable/copyable through Telegram code-format
  text, matching the BF presentation pattern;
- `BS#...` remains the immutable public presentation ID;
- `MSP-...` remains the canonical internal identity;
- TP/RUNNER/CLOSED/INVALID continue editing the same public card;
- causal BTC/USDT.D/RS context remains in the Decision Packet and evidence but
  is intentionally omitted from the compact READY card;
- there is no strategy, READY, entry, target, risk, BE, or LIVE mutation.


### V2.2 migration transport hardening

For existing cards, Lifecycle V3.2 explicitly submits
`reply_markup={"inline_keyboard":[]}` on `editMessageText`. Omitting the
field is not accepted as sufficient migration behavior because an older
V2.1 inline keyboard must not remain attached after the text switches to the
BF-style HTML-code presentation. New cards continue to be sent with no
inline keyboard.


## 2026-09-21 — BF-style V2.2 / Lifecycle V3.2 runtime closeout

Final source SHA: `6b0399d4d662ba333334bfdad0e8a2af655b15bc`.

Runtime parity is PASS for the V2.2 formatter, lifecycle transport and Public
Episode V3 wrapper. Targeted regression is 45/45 PASS and full repository
regression is 1636/1636 PASS.

The active public READY card contract is:

```text
BS# public identity
HTML <code> for Entry / SL / TP1..TP10
no inline keyboard on new cards
clear {"inline_keyboard":[]} on legacy-card lifecycle edits
one public episode = one Telegram card
```

Live acceptance evidence: `BS#400429`, `MASKUSDT`, message `16916`,
origin `SPOT_V4_TELEGRAM_SIGNAL_LIFECYCLE_V3_2`.

The Multi-Strategy timer is active and natural post-cutover cycles report
`error_count=0`. Trading logic and BS→BE authority are unchanged.

Canonical closeout:
`docs/releases/TELEGRAM_BF_STYLE_V2_2_RUNTIME_CLOSEOUT.md`.


## 2026-09-21 — INVALID compact terminal card V2.3

For both canonical Signal Entry and downstream presentation consumers, INVALID
renders use the compact `SIGNAL ID` terminal form. TP rows are intentionally
omitted after invalidation, and the duplicate separator pattern is forbidden.
The card remains an edit of the existing entry message and uses Telegram HTML
formatting for operational values.


## 2026-09-21 — TP-hit / numeric presentation V2.4

Shared Signal Entry/Signal Dev rendering uses compact target-hit presentation:

```text
TPn: <rounded operational price> (<return_pct>)
✅ <hit time WIB>
```

SL and TP prices are capped to an entry-aware display precision. The formatter
never changes the canonical numeric values used by lifecycle or research.
Percent labels remain unchanged and are sourced from the target contract.


## 2026-09-22 — Indonesian presentation V2.5 / Lifecycle V3.3

Signal Entry user-facing cards use compact WIB date/time and Indonesian labels.

```text
Waktu: 22-09-26 | 04:06 WIB
Simbol: $BASE/USDT
Arah: LONG — SPOT
Strategi: ...
Jalur: ...
Entry: ...
Invalid / SL: ...
Status: ...
Mode: PAPER TRADE
```

TP hit timestamps remain minute-precision and same-day events omit the date.
Cross-day events use the same `DD-MM-YY | HH:MM WIB` date format.

Lifecycle V3.3 introduces an explicit `presentation_revision`. Active modern
`BS#...` cards refresh in place when the shared renderer revision changes.
Legacy public identities and terminal historical cards are not mass-rewritten.


### INVALID after reached targets

An INVALID terminal card preserves only targets that were already reached
before invalidation. Unreached targets are omitted. A signal with no reached
target keeps the compact INVALID form without a TP block.

This is presentation of existing lifecycle evidence only; it does not infer or
recompute target hits.


## 2026-09-22 — Causal market block V2.6

Signal Entry cards render the Decision Packet market context in Indonesian:

```text
Pasar
BTC    : NETRAL
USDT.D : NAIK
RS     : LEMAH
```

The source is the immutable causal market join embedded in the decision packet.
Telegram must not substitute live/current BTC or USDT.D state during later
lifecycle edits. Missing causal context is rendered explicitly as unavailable.


## 2026-09-23 — Phase 9E.0 legacy-topic retirement

The pre-canonical public topics `Deteksi Awal` and `Pemantauan Awal` are
retired from Spot V4 public delivery. Their historical journals remain research
evidence, but source routes now fail closed and must not emit new Telegram
messages.

Canonical public Signal Dev uses one explicit forum topic:

```text
Unified BS
→ Canonical READY
→ Canonical Signal Dev / PAPER
→ explicit Signal Dev topic
```

A clean-slate topic cutover may replace the Signal Dev thread ID, but the
consumer contract remains:

```text
explicit chat_id       = REQUIRED
explicit thread_id     = REQUIRED
General fallback       = FORBIDDEN
retroactive admission  = FORBIDDEN
decision recomputation = FORBIDDEN
```

Deleting legacy forum topics is a transport/history cleanup only. It does not
change BS decisions, READY authority, plan geometry, Signal Dev lifecycle
semantics, BE connectivity, or live-order behavior.
