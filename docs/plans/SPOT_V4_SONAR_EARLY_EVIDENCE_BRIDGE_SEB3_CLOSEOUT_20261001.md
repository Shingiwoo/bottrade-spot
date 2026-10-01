# SPOT V4 — SONAR EARLY EVIDENCE BRIDGE SEB-3 CLOSEOUT

Date: 2026-10-01
Status: **SEB-3 SOURCE COMPLETE / MERGED / RUNTIME ACTIVATION DEFERRED**

## Provenance

```text
IMPLEMENTATION_PR=#570
IMPLEMENTATION_MERGE_SHA=cde9c1124994f05cfb95533789f8986a9946fb05
SOURCE_BASE_BEFORE_IMPLEMENTATION=ea7b9ac8ca5d72b388da02e4e57555b2954210a1

RUNTIME_CUTOVER=NO
SERVICE_RESTART=NO
NEW_SCHEDULER=NO
THRESHOLD_CHANGE=NO
ANTI_CHASE_CHANGE=NO
QUALIFICATION_CHANGE=NO
READY_CHANGE=NO
PAPER_CHANGE=NO
TELEGRAM_CHANGE=NO
BE_CHANGE=NO
LIVE_ORDER_CHANGE=NO
```

Production activation remains deferred to SEB-7.

## Implemented

The existing Trade Decision Board can now consume:

```text
early_evidence_candidates
```

from `SPOT_V4_EARLY_EVIDENCE_BRIDGE_V1@1.1.0` as an optional,
presentation-only source.

The source is fail-open:

```text
Early Evidence missing / stale / unsafe
-> early_evidence_candidates=[]
-> source error exposed in UI metadata
-> canonical BS / Rotation / READY / OPEN presentation continues
```

## Board behavior

External-only rows:

```text
mode = FAST
potential = EARLY EVIDENCE
expected_start = WAIT BS

persistent -> WATCH
single     -> DETECTED

next = WAIT CURRENT BS QUALIFICATION
```

External-only rows cannot become:

```text
NEAR ENTRY
ENTRY NOW
READY
PAPER
Telegram
BE
LIVE order
```

`ENTRY NOW` remains owned exclusively by a current real
`ready_pending_positions` row with `position_state=READY` and valid plan
geometry.

If a symbol is already a current Rotation/BS candidate, Early Evidence does not
create a duplicate row. It only adds compact attention annotations such as:

```text
EXT↑
PERSIST✓
```

A current OPEN symbol remains rotation context and cannot receive a standalone
Early Evidence Board row.

## Historical causal context

A stale historical external episode may remain visible when SEB-2 proves it is
causally joined to the current canonical opportunity:

```text
attention_scope=CURRENT_BS_CONTEXT
```

The historical alert remains marked stale. It is not reclassified as fresh and
does not modify the current BS gate.

Stale external-only rows remain suppressed.

## Candidate Detail boundary

Candidate Detail was intentionally not modified.

Early-Evidence-only rows are non-clickable into Candidate Detail until:

```text
SEB-4 — Candidate Detail
```

No additional root table was created.

## Validation

```text
Direct UI + SEB regression        121 / 121 PASS
Canonical adapter regression        8 /   8 PASS
Isolated live-root contract          1 /   1 PASS
TOTAL                              130 / 130 PASS

Node syntax                         PASS
Python compile                      PASS
git diff --check                    PASS
```

## Live-data temporary probe

Probe was isolated under:

```text
/mnt/spot/ext/tmp/seb3_live_probe
```

Observed compact source:

```text
EARLY_ROWS=40
CURRENT_BS_CONTEXT=36
EXTERNAL_ONLY=4
```

Current overlap at validation:

```text
Rotation Candidates=10
Early Evidence overlap Rotation=8
Early Evidence overlap READY=0
Early Evidence overlap OPEN=1
```

### HEMI

```text
Early Evidence = present
Rotation candidate = present
behavior = existing candidate + Early Evidence annotation
current blocker = PHASE5_NOT_ENTRYABLE
ENTRY authority = unchanged
```

### MOVR

```text
Early Evidence = present
Rotation candidate = absent
READY = absent
OPEN = absent

attention_scope = CURRENT_BS_CONTEXT
current BS status = WAIT_TARGET_EXIT_PLAN
current blocker = PHASE5_NOT_ENTRYABLE

SEB-3 board behavior:
FAST / WATCH
not ENTRY
```

Fresh external-only examples observed in the temporary source included:

```text
CHRUSDT
MAGICUSDT
SANDUSDT
SKYUSDT
```

These are attention candidates only and are not trade recommendations.

## Binance contract check

Current Binance developer documentation continues to use explicit timestamp
fields in milliseconds for API data. SEB-3 introduces no Binance endpoint or
exchange execution change; it reads only persisted presentation artifacts.

## Next exact task

```text
SEB-4 — Candidate Detail
```

SEB-4 must explain Early Detection first/peak/persistence, current internal/BS
state, blocker, and next condition without creating entry authority.
