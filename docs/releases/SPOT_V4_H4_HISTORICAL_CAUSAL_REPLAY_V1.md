# Spot V4 H4 Historical Causal Replay V1

Status: **IMPLEMENTED / PILOT PASS / FULL PHASE-A REPLAY PENDING**

Date: 2026-09-26

## Purpose

H4 consumes the completed H3 Phase-A historical universe and replays the
current Unified BS causal research spine at historical timestamps:

```text
H3 historical discovery
→ Unified Opportunity V1
→ Unified Market Context V1
→ Unified Invalidation Research V1
→ Unified Generation/Requalification V1
→ Final Entry Policy Research V1
→ Final Qualification Evidence V1
→ FREEZE
→ HISTORICAL_CAUSAL_ANCHOR
```

The implementation deliberately **reuses current Git modules** instead of
rewriting Lane/Structure/Entry logic in a separate historical engine.

## Historical market adapter

`HistoricalKlineClient` reads H2.3 local derived Parquet and exposes the same
bounded `get_klines(symbol, interval, limit, as_of)` interface consumed by the
current BS modules.

Every returned candle satisfies:

```text
close_time <= as_of
```

H4 does not query the live exchange during historical selection.

## Discovery / universe boundary

Discovery comes only from H3:

```text
PHASE_A_TOP10
Fresh Rotation closed-bar reconstruction
full_market_parity = false
```

The current Spot pair list is never used to decide historical universe
membership.

## USDT.D

Historical trusted USDT.D is unavailable:

```text
NOT_AVAILABLE
non-blocking
```

This is inherited from the H3 contract.

## Anchor freeze

An anchor is created only when the exact generation reaches:

```text
ENTRYABLE_RESEARCH_CANDIDATE
+
causal_identity_verified = true
+
lane in FAST|MEDIUM|SWING
```

The first complete exact-generation snapshot is immutable. The anchor freezes:

- H3 discovery evidence;
- opportunity identity/episode;
- causal market context;
- 5M generation and 15M thesis structure;
- Lane / Strategy / Profile research evidence;
- Phase-5 entry plan;
- source cutoffs and no-future/no-outcome flags.

Outcome keys such as MFE/MAE/TP/SL settlement are explicitly forbidden inside
the anchor payload.

Historical exchange executability metadata is **not** used in H4 anchor
selection. That avoids injecting current exchange status/filter knowledge into
historical decisions. H4 therefore stops at immutable BS entry-plan evidence;
H6 outcomes remain forbidden until H5 passes.

## Pilot validation

### 24h pilot

```text
source snapshots            = 24
decision rows                = 3
WAIT_GEOMETRY                = 1
WAIT_RETEST                  = 2
future cutoff violations     = 0
anchors                      = 0
```

### 7d pilot

Original and optimized replay produced identical decision-ledger SHA256:

```text
0ff0ccee0174886e4176ec2dab05ebb45c0862671c2a80f4d71c9c947c001109
```

Result:

```text
source snapshots             = 168
processed snapshots          = 62
skipped inactive snapshots   = 106
decision rows                = 62

ENTRYABLE_RESEARCH_CANDIDATE = 2
WAIT_GEOMETRY                = 10
WAIT_REQUALIFICATION         = 1
WAIT_RETEST                  = 33
WAIT_THESIS_RESET            = 16

WAIT_STRATEGY_PROFILE        = 2
future cutoff violations     = 0
anchors                      = 0
```

Zero anchors in this pilot is valid: the two entryable generations did not
obtain a reviewable exact Strategy/Profile owner under the current evidence
contract.

## Performance optimization

Snapshots are skipped only when:

```text
no H3 discovery candidate now
AND
no active opportunity existed in the preceding processed state
```

The first empty snapshot after an active episode is still processed so
Opportunity lineage and 24h re-entry identity semantics remain correct.

The 7d optimized result matched the unoptimized decision ledger exactly.

## Full Phase-A run incident

A full replay was started after pilot validation. The connector blocking call
timed out and subsequently two identical replay processes were observed writing
toward the same full output directory.

To avoid ambiguous artifact provenance and unnecessary VPS load, both processes
were terminated intentionally.

Final process state:

```text
H4_PROCESS_RUNNING=NO
```

No full manifest was accepted or frozen.

Therefore H4 is **not complete** in this session.

## Next session

Resume from this exact point:

1. prevent concurrent duplicate full-run ownership with an explicit lock;
2. add checkpoint/year-shard execution so no single tool call must own the
   complete 2024–2026 run;
3. run Phase-A shards sequentially;
4. merge deterministic anchors/decision ledgers;
5. verify zero future-cutoff violations and exact-generation uniqueness;
6. freeze full H4 manifest;
7. only then mark H4 COMPLETE and proceed to H5 Lookahead Audit.

## Safety

```text
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
CURRENT_PAIRLIST_USED=false
FUTURE_SOURCE_READ=false
OUTCOME_SOURCE_READ=false

READY_MUTATION=false
PAPER_MUTATION=false
TELEGRAM_MUTATION=false
BE_MUTATION=false
LIVE_ORDER_CHANGE=false
SCHEDULER_INSTALLED=false
```


## Sharded full-run hardening — session closeout

The previous advisory-lock approach was not sufficient under connector timeout
replay because the wrapper cleanup could remove/recreate the lock path. H4 now
uses an atomic exclusive-create lock (`O_CREAT|O_EXCL`) outside the shard output
directory.

Validation:

```text
ATOMIC_LOCK_NEGATIVE_TEST=PASS
duplicate retry -> H4_REPLAY_LOCK_BUSY
single holder PID preserved
```

Checkpoint continuity was added for:

```text
prior Opportunity state
prior Generation state
prior Entry state
prior Strategy/Profile evidence state
already-frozen exact-generation anchor keys
global replay activation watermark
```

Two adjacent daily shards plus deterministic merge passed:

```text
checkpoint chain verified = true
source snapshots          = 48
decision rows             = 18
exact duplicate decisions = 0
future cutoff violations  = 0
```

A full 2024 shard was then attempted under the atomic lock. Only one process
owned the replay, confirming the duplicate-process repair. The single process
remained CPU-active for more than ten minutes and did not finish before the
user-mandated session limit, so it was terminated intentionally.

Final session state:

```text
H4_PROCESS_RUNNING=NO
SHARD_2024_MANIFEST=NO
SHARD_2024_CHECKPOINT=NO
```

No partial 2024 artifact is accepted as evidence.

Next session must resume from the merged lock/checkpoint/shard-merger code and
either optimize bounded replay performance with parity proof or use smaller
sequential checkpointed shards. H4 remains incomplete and H5 remains blocked.
