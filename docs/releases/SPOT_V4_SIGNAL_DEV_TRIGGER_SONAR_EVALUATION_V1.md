# Spot V4 Signal Dev Trigger Sonar + Evaluation V1

Status: **DEPLOYED**
Date: 2026-09-24

## Purpose

A later Canonical READY for a symbol with an economically active PAPER position
remains trigger-only and opens no additional position. This release makes the
repeat-confirmation count visible as Trigger x2, Trigger x3, Trigger x4, and so
on, and creates a forward-only evaluation plane.

## Trigger multiplier

The initial admitted READY is confirmation x1.

initial owner READY       -> x1
first trigger-only READY  -> x2
second trigger-only READY -> x3
third trigger-only READY  -> x4

The multiplier is presentation/evaluation evidence. It does not add capital,
average the entry, alter the immutable owner plan, or create a new PAPER
position.

## Telegram behavior

When a trigger-only READY arrives, Signal Dev edits the existing owner message.
The owner card gains a Trigger: xN line.

No second Signal Dev entry card is sent. Trigger Telegram edit failure is
fail-open to the already-persisted PAPER/trigger evidence and is recorded in the
trigger event.

## Forward evaluation

Each cycle joins append-only trigger events to the current owner position by
exact owner_signal_id.

For each xN bucket it records sample count, decisive count, TP1 count, INVALID
count, unresolved WAIT count, TP1 rate among decisive rows, and
trigger-to-position-close minutes when available.

The evaluation is written to:

research/spot_v4_signal_dev_paper_v1/trigger_evaluation/latest.json

This is forward observational evidence only. It has no automatic promotion and
no decision/execution authority.

The evaluator creates an activation watermark on first use and freezes every
trigger already present at that moment as baseline-only. Baseline triggers are
excluded from the xN outcome cohort. No pre-activation trigger is retrospectively
assigned a multiplier or outcome.

## Safety boundaries

additional capital       = 0
new PAPER position       = NO
owner entry/SL/TP        = IMMUTABLE
Canonical READY mutation = NO
BE mutation              = NO
LIVE order change        = NO
automatic promotion      = false

The Binance Spot exchange contract remains unchanged; this feature introduces
no exchange order type, filter, quantity, price, or account-operation change.


## Runtime closeout

Final deployed code SHA:

cfe1becba450a071d3394372acd3f1e1565681be

Validation and runtime acceptance:

- targeted Signal Dev tests: 10/10 PASS;
- exact-SHA predeploy: PASS;
- runtime source parity: PASS;
- natural post-deploy cycle: PASS;
- lifecycle_error_count: 0;
- service/timer restart: NO;
- Canonical READY mutation: NO;
- BE mutation: NO;
- LIVE order change: NO.

Natural evaluation activation:

- activated_at: 2026-09-24T07:04:46.865736Z;
- one trigger-only artifact already existed before evaluation activation;
- baseline_trigger_count: 1;
- retroactive_evaluation: false;
- forward evaluation sample_count at activation: 0.

The pre-activation trigger is retained as operational evidence but excluded from
xN outcome statistics. New post-activation trigger-only events will enter x2,
x3, x4, and later buckets automatically.

Deployment receipt:

/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deploy_trigger_sonar_eval_v1_20260924T070353Z/deploy.receipt.txt

## Natural cohort V1.1 hardening — 2026-09-24

The post-activation xN evaluator now exposes explicit x2, x3 and x4 buckets even
when a bucket has zero samples. This prevents an absent bucket from being
mistaken for missing telemetry.

Future trigger-only events freeze additional trigger-time context without
changing any trading decision:

- owner/trigger lane, strategy and profile when present;
- owner admitted/fill timestamps;
- minutes from owner admission/fill to the trigger;
- trigger vs owner entry distance;
- owner current move, MFE, MAE and highest TP at trigger time;
- Telegram delivery action.

Bucket status is descriptive only:

- EMPTY: no natural sample;
- WAIT_OUTCOME: natural samples exist but no decisive TP1/INVALID outcome yet;
- OBSERVATIONAL: at least one decisive outcome exists.

The evaluator also maintains an append-only outcome transition ledger at
trigger_evaluation/events.jsonl and an outcome registry. Repeated cycles with
the same outcome do not create duplicate events; a WAIT -> TP1/INVALID change
does.

No minimum sample threshold, ranking, promotion, sizing, entry, exit or execution
rule is introduced by this change.


## Natural cohort V1.1 runtime closeout — 2026-09-24

Deployed exact Git SHA:

332400b249427f2d06b2cb5d198c51c8ea388244

Runtime acceptance:

- exact-SHA targeted tests: 10/10 PASS;
- runtime source parity: PASS;
- natural cycle: PASS;
- lifecycle_error_count: 0;
- x2 natural post-activation sample: 1, status WAIT_OUTCOME;
- x3 natural post-activation sample: 0, status EMPTY;
- x4 natural post-activation sample: 0, status EMPTY;
- x2 mean trigger-vs-owner-entry distance: +1.980198%;
- outcome transition ledger initialized with one WAIT event for the natural x2;
- next unchanged natural cycle appended no duplicate event;
- Canonical READY mutation: NO;
- BE mutation: NO;
- LIVE order change: NO.

Current x2 owner remains OPEN, so there is no decisive TP1/INVALID result yet.
No conclusion about x2/x3/x4 quality is authorized from this sample.

Deployment receipt:

/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deploy_trigger_sonar_natural_cohort_v11_20260924T080842Z/deploy.receipt.txt

## Web Active Signal trigger presentation — 2026-09-24

The canonical web presentation now exposes repeat-trigger telemetry on the
Signal Dev Active table.

The Trigger column renders x1 for the initial Signal Dev owner with no repeat
READY and x2/x3/x4/... after trigger-only repeat READY events. The last trigger
timestamp is shown when available.

The API projection remains read-only and derives trigger_multiplier as
1 + trigger_count from the persisted Signal Dev owner. It validates that
trigger_count matches the persisted trigger identity list and fails closed on
a mismatch.

This is presentation-only. The web UI does not create triggers, open positions,
change sizing, change the canonical plan, or connect BE/LIVE execution.

## Web Active Signal Trigger xN runtime closeout — 2026-09-24

The Trigger xN presentation was published to the production presentation
runtime from exact Git SHA:

`3ac53379fb4506a2d7ab5ab35b848ae4bbc4d6b6`

The presentation feature itself was introduced by PR #286 / commit
`fba68b9f8961a416f242b2a3f66f5ca92f9bbed6`; the deployed SHA also includes
the subsequent PAPER closeout already present on `main`.

Deployment acceptance:

- HTTP acceptance: PASS;
- runtime source parity: PASS;
- Trigger column present in the production HTML;
- static cache version `10a4` present;
- Unified BS timer remained active;
- Signal Dev timer remained active;
- BS decision change: NO;
- Canonical READY change: NO;
- Signal Dev lifecycle change from this UI release: NO;
- BE mutation: NO;
- LIVE order change: NO.

At deployment acceptance the active table contained 31 rows and one natural
repeat-trigger owner, `SAGAUSDT` / `BS#900000294`, rendered as `x2`.

A later verification found that this SAGA owner had become terminal
`INVALID` / `CLOSED_INVALID` at `2026-09-24T11:17:00Z`. Therefore it correctly
left the unpinned Active Signal table; the persisted history projection still
retains `trigger_count=1`, `trigger_multiplier=2`, `trigger_label=x2`, and
`last_trigger_at=2026-09-24T08:59:47.422744Z`. This confirms the UI does not
fabricate xN state from current activity; it projects persisted Signal Dev
trigger evidence.

Deployment receipt:

`/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_WEB_ACTIVE_TRIGGER_UI-20260924T111839Z/deploy.receipt.txt`

Rollback:

`sudo bash /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_WEB_ACTIVE_TRIGGER_UI-20260924T111839Z/rollback.sh`


## Trigger Evaluation V1.2 economic outcome integrity — 2026-10-03

PR-C found that V1.1 treated `CLOSED_PRE_TP1_FAILURE` as `WAIT` even though
the PAPER exposure was already economically terminal. That inflated the
TP1/INVALID-only headline rate for repeated triggers.

V1.2 keeps the legacy fields for compatibility and adds economic evidence:

```text
pre_tp1_failure_count
excluded_duplicate_owner_count
economic_decisive_count
economic_failure_count
economic_tp1_rate_pct
mean_trigger_to_close_minutes_economic_decisive
legacy_decisive_semantics = TP1_OR_INVALID_ONLY_COMPATIBILITY
```

Current isolated full-cohort projection using the patched evaluator:

```text
sample_count       = 87
legacy_decisive    = 56
economic_decisive  = 87
pre_tp1_failure    = 31
wait               = 0
economic_tp1_rate  = 51.724138%

x2 economic TP1    = 51.851852%
x3 economic TP1    = 50.000000%
x4 economic TP1    = 63.636364%
```

The old TP1/INVALID-only rates remain visible as compatibility telemetry but
must not be used as economic performance rates.

The PR-C owner-level exact multiplicity review also confirms that x2/x3/x4
event buckets are nested rather than independent trade cohorts. Full analysis:

`docs/releases/SPOT_V4_PR_C_TRIGGER_MULTIPLICITY_EVALUATION_20261003.md`

No automatic BUY, sizing, strategy promotion, READY/PAPER mutation, BE change,
or LIVE-order authority is introduced.
