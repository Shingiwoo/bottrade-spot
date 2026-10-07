# Spot V4 Capital Rotation — Copy All + Arti Istilah UI V1

Date: 2026-10-07

## Scope

Presentation-only enhancement for the Capital Rotation page. No scoring, taxonomy, candidate ordering, decision authority, READY, PAPER, Telegram, BE, or LIVE-order semantics are changed.

## Candidate Detail — Copy All

Candidate Detail now has a Copy All button. The copied payload is human-readable plain text, not raw JSON, and is grouped into identity/state, score, rotation context, 4x30D memory, live confirmation, structure, downstream authority, and an explicit boundary note.

The button is disabled until a candidate detail row exists.

## Historical Replay — Copy All

Historical Replay now has an independent Copy All button. The copied text includes T0 metadata, no-lookahead boundary, counts, Top Rotation at T0, post-T0 evaluation source/horizon, and per-symbol +5/+10/+20 plus MFE/MAE 72H and maturity when present.

The button is disabled until a replay snapshot exists. Post-T0 outcome remains evaluation-only and never feeds scoring.

## Arti Istilah

A Capital Rotation-specific Arti Istilah modal was added. It documents Rotation Potential, Ignition Now, Final Priority, Confidence, rotation states, Sector Strength, RS30 Acceleration, Live RS, Rank Velocity, Volume Acceleration, Price Persistence, OI Reservoir/Impulse, Immediate Buy Flow, Flow Evidence, Base Structure, Structure Trigger, Trigger Accepted, Room Score, No-lookahead, MFE, MAE, Fast Qualification, Canonical READY, and Authority NONE.

The modal repeats the architecture boundary: Capital Rotation is research/presentation only; entry authority stays downstream in BS and exchange execution remains BE.

## UX behavior

- Modal closes using Close, backdrop, or Escape.
- Opening the modal prevents background body scrolling.
- Copy All uses Clipboard API with a textarea fallback.
- Success feedback changes the button to Copied.
- Desktop/mobile responsive behavior is preserved.
- Capital Rotation JS/CSS cache-busters advance from v5 to v6.

## Validation

- JavaScript syntax: PASS.
- Focused UI/deploy tests: 15/15 PASS.
- Broader Capital Rotation non-FastAPI regression: 77/77 PASS.
- git diff --check: PASS.
- The live cutover script now asserts Copy All, glossary modal, and human-readable copy builders over HTTP.

Authority remains NONE. READY/PAPER/Telegram/BE/LIVE-order mutation: NO.


## Cutover retry note — authority-aware BE safety guard

The first production cutover attempt for merged UI SHA
`6b11cc29793b84c0061510776062bce769ed09fd` aborted in step 2 before any app
or presentation mutation.

Observed state:

```text
FINAL_STATUS=FAIL_CAPITAL_ROTATION_V1_ROLLED_BACK
current presentation remained v5
app/presentation partial mutation = none
```

Root cause: the deployment guard treated every enabled
`bottrade-execute*.timer` as a live-order risk. The host intentionally has:

```text
bottrade-execute-custom-signal-intake.timer
```

enabled.

That timer was audited from systemd and is not a live executor:

```text
EXECUTION_ENV=demo
SPOT_LIVE_ENABLED=false
FUTURES_LIVE_ENABLED=false
BLOCK_SPOT_LIVE_ORDER=true
BLOCK_FUTURES_LIVE_ORDER=true
PrivateNetwork=yes
RestrictAddressFamilies=AF_UNIX
User=bottrade-execute
```

The cutover guard is therefore changed from name-prefix blocking to
authority-aware blocking.

The one known durable custom-signal intake timer may remain enabled only if all
of the hard-block properties above are still true. Any other enabled
`bottrade-execute*.timer` still aborts the cutover.

Live host preflight after the repair:

```text
SAFE_DEMO_BE_PRESENT=1
ENABLED_BE_TIMERS=bottrade-execute-custom-signal-intake.timer
UNSAFE_BE_COUNT=0
LIVE_CAPABLE_BE_TIMERS_ENABLED=0
SAFE_DEMO_BE_GUARD=PASS
```

Validation after the hotfix:

```text
cutover deploy tests = 8/8 PASS
Capital Rotation regression = 78/78 PASS
JavaScript syntax = PASS
git diff --check = PASS
```

No UI/scoring/taxonomy/READY/PAPER/Telegram/BE/LIVE-order behavior changed by
this hotfix; only deployment safety classification changed.


## Production cutover closeout

Exact deployed SHA:

```text
348e8408265277aa4278ae1ffda20d27427aaafd
```

The first cutover attempt at UI SHA `6b11cc29...` aborted safely in the
pre-cutover boundary and auto-rolled back before any app or presentation
mutation. Production remained on asset v5.

The guard hotfix in PR #964 made the BE safety boundary authority-aware. The
retry at `348e8408...` completed successfully.

### Exact cutover evidence

```text
CUTOVER_SCRIPT_EXACT_SHA=PASS
STAGE_APP_TEST_PARITY=PASS
PREDEPLOY_REGRESSION=PASS
116 passed / 1 skipped
WEB_IMPORT_PREFLIGHT=PASS
APP_BACKUP=PASS
PAPER_QUIESCED=PASS
APP_RUNTIME_PARITY=PASS
PRESENTATION_RELEASE_PARITY=52/52 PASS
SHADOW_FIRST_CYCLE=PASS
PRESENTATION_CUTOVER=PASS
HTTP_ACCEPTANCE=PASS
PAPER_TIMER=ACTIVE
EXISTING_PAPER_SCHEDULER_REUSED=YES
NEW_CAPITAL_ROTATION_TIMER=NO
APP_PARITY=PASS
PRESENTATION_PARITY=PASS
FINAL_STATUS=PASS_CAPITAL_ROTATION_V1_SHADOW_CUTOVER
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_CAPITAL_ROTATION_V1-348e8408-20261007T142314Z/deploy.receipt.txt
```

Rollback command retained by the deployment:

```text
sudo bash /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_CAPITAL_ROTATION_V1-348e8408-20261007T142314Z/rollback.sh
```

### Live served UI verification

The active immutable presentation release is:

```text
/home/coin_screener_v4_0_0_rc1_1/presentation/releases/
348e8408265277aa4278ae1ffda20d27427aaafd
```

The live Capital Rotation page now serves:

```text
/static/capital-rotation.css?v=6
/static/capital-rotation.js?v=6
```

HTML verification confirms:

```text
termsBtn
copyCandidateBtn
copyReplayBtn
termsModal
```

Served JavaScript confirms:

```text
candidateCopyText(row)
replayCopyText(p)
CAPITAL ROTATION — CANDIDATE DETAIL
CAPITAL ROTATION — HISTORICAL REPLAY
setTermsOpen(true)
```

Served CSS confirms the copy-button and glossary-modal styles are active.

### Post-cutover authority verification

The live Capital Rotation API still reports:

```text
decision_authority=NONE
execution_effect=NONE
ready_mutation=false
paper_mutation=false
telegram_mutation=false
be_mutation=false
live_order_change=false
rotation_score_is_entry_authority=false
```

Therefore the UI enhancement and cutover-guard hotfix do not change trading
authority.
