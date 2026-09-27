# Spot V4 H4 Historical Causal Replay V1

Status: **H4 COMPLETE / FULL PHASE-A PASS / H5 READY TO START**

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


## 2024 quarterly replay closeout — 2026-09-26

The first complete historical year is now frozen from four sequential,
checkpoint-continuous quarterly shards.

```text
2024Q1 -> checkpoint -> 2024Q2 -> checkpoint
       -> 2024Q3 -> checkpoint -> 2024Q4
       -> deterministic merge
```

Quarter evidence:

| Shard | Source snapshots | Processed | Decision rows | New anchors | Preexisting anchors | Future-cutoff violations |
|---|---:|---:|---:|---:|---:|---:|
| 2024Q1 | 2,184 | 529 | 860 | 5 | 0 | 0 |
| 2024Q2 | 2,184 | 1,908 | 5,858 | 35 | 5 | 0 |
| 2024Q3 | 2,208 | 1,986 | 6,657 | 34 | 40 | 0 |
| 2024Q4 | 2,208 | 1,516 | 3,884 | 26 | 74 | 0 |

Merged 2024 result:

```text
STATUS                              = PASS
SHARD_COUNT                         = 4
SOURCE_SNAPSHOT_COUNT               = 8,784
PROCESSED_SNAPSHOT_COUNT            = 5,939
DECISION_ROWS                       = 17,259
HISTORICAL_CAUSAL_ANCHOR_COUNT      = 100
UNIQUE_EXACT_GENERATION_ANCHORS     = 100
EXACT_DUPLICATE_DECISION_ROWS       = 0
FUTURE_CUTOFF_VIOLATIONS            = 0
CHECKPOINT_CHAIN_VERIFIED           = true
CURRENT_PAIRLIST_USED               = false
FUTURE_SOURCE_READ                  = false
OUTCOME_SOURCE_READ                 = false
```

Merged artifacts:

```text
anchors_sha256 =
0d243379c5fb75f9e1bd0b24c8d4a62e85691df0794728796514128d378b548a

decision_ledger_sha256 =
9eb1c9f6960a6dcb6ffb5c9d872fc3e40c93c276307c1c11a4fe5866c4a0eaf4
```

Checkpoint hashes:

```text
2024Q1 dd37115c89f43b6bb7490bcb9273135cccb9d4f12a5ece3ed1bd3c4c38ec5c0a
2024Q2 417254dc9c51c00098d0ceaaf91e4e304a8a8a5ce40b27311734c0d278a0764a
2024Q3 6ced1c9b1e4849c43e64f47cf76617f92464c50b880a07a8f4d9c83c32170846
2024Q4 32fc0c59cc3d372d1b9a1b5b6e2720b7fec61b708b6c21d581b2bb79aab928cb
```

Representative Q1 anchors were independently rehashed from their canonical
payload; all hashes matched. The Q1 examples included DOGEUSDT, SOLUSDT,
XRPUSDT and ETHUSDT under the current research evidence contract.

Operational closeout:

```text
H4_PROCESS_RUNNING = NO
REPLAY_LOCK_PRESENT = NO
```

The latest Binance documentation was rechecked before this replay session.
The official Spot API documentation remains current on millisecond/microsecond
time-unit handling, and the Binance public-data contract still states that Spot
archive timestamps from 2025-01-01 onward use microseconds. H2.3 remains the
normalized millisecond source consumed by H4.

H4 is **not complete yet**. Remaining Phase-A periods are 2025 and
2026-01-01 through 2026-09-24. H5 Lookahead Audit remains blocked until those
periods are replayed, merged with 2024, and the full Phase-A manifest passes.


## 2025 quarterly replay closeout — 2026-09-26

Replay continued causally from the frozen 2024Q4 checkpoint; the lifecycle was
not reset at the calendar boundary.

```text
2024Q4 checkpoint
→ 2025Q1 → checkpoint
→ 2025Q2 → checkpoint
→ 2025Q3 → checkpoint
→ 2025Q4 → deterministic 2025 merge
```

Quarter evidence:

| Shard | Source snapshots | Processed | Decision rows | New anchors | Preexisting anchors | Future-cutoff violations |
|---|---:|---:|---:|---:|---:|---:|
| 2025Q1 | 2,160 | 1,957 | 6,324 | 52 | 100 | 0 |
| 2025Q2 | 2,184 | 1,926 | 6,116 | 36 | 152 | 0 |
| 2025Q3 | 2,208 | 1,882 | 5,428 | 43 | 188 | 0 |
| 2025Q4 | 2,208 | 1,995 | 7,446 | 26 | 231 | 0 |

Merged 2025 result:

```text
STATUS                              = PASS
SHARD_COUNT                         = 4
SOURCE_SNAPSHOT_COUNT               = 8,760
PROCESSED_SNAPSHOT_COUNT            = 7,760
SKIPPED_INACTIVE_SNAPSHOT_COUNT     = 1,000
DECISION_ROWS                       = 25,314
HISTORICAL_CAUSAL_ANCHOR_COUNT      = 157
UNIQUE_EXACT_GENERATION_ANCHORS     = 157
EXACT_DUPLICATE_DECISION_ROWS       = 0
FUTURE_CUTOFF_VIOLATIONS            = 0
CHECKPOINT_CHAIN_VERIFIED           = true
CURRENT_PAIRLIST_USED               = false
FUTURE_SOURCE_READ                  = false
OUTCOME_SOURCE_READ                 = false
```

Merged artifacts:

```text
anchors_sha256 =
16d7b3cd80ad6eba517e48949f85729fb1bbff47d9151d0f1b680e6c5c0631c9

decision_ledger_sha256 =
e13d8fc9fa59c7e3b4adb028fb317124da7f62037fe4fd62b9a6de48c9c77c39
```

Checkpoint hashes:

```text
2025Q1 7aee87c7975444571253eb43e7adef95ec7c9fd7490c0d506f3dbcae31c87c37
2025Q2 01a3a83750951de1a05f47a7003f23c2445640331613f648500a5e86cc2abd60
2025Q3 28064a331312283afea291e65e8dee6909ac59f574a0c1f62ce56af19f28e433
2025Q4 296347c2c19c7978fb6f1135ee9348f4386ea9b8eae0cca05d14f706f3a92278
```

The official Binance Spot documentation and public-data contract were rechecked
before this session. Spot REST timestamps remain milliseconds by default with
microsecond support, while Spot public archive data from 2025-01-01 onward is
documented in microseconds. H4 continues to consume H2.3 normalized millisecond
timestamps.

Operational closeout:

```text
H4_PROCESS_RUNNING = NO
REPLAY_LOCK_PRESENT = NO
```

H4 is still not complete: the remaining Phase-A period is
2026-01-01 through 2026-09-24. H5 remains blocked until 2026 is replayed and a
single 2024-2026 Phase-A merge passes.


## Full Phase-A closeout — 2026-09-26

H4 is now complete for the entire frozen Phase-A period.

```text
2024-01-01T00:59:59.999Z
through
2026-09-24T23:59:59.999Z

shards                         = 11
source snapshots               = 23,952
processed snapshots            = 19,621
decision rows                  = 63,430
historical causal anchors      = 323
unique exact-generation keys   = 323
exact duplicate decisions      = 0
future cutoff violations       = 0
anchor hash audit failures     = 0
forbidden outcome key hits     = 0
H3 source count parity         = PASS
checkpoint chain               = PASS
```

Full artifact hashes:

```text
anchors =
24f213c5d7d13bea98abe714fd25753ae7e371602734c122a58740c9659bbb44

decision ledger =
79ab9c6c1ccf146a5c2c4a102091c8edd8df2cabefc82a98c81e0dba9fd742bc
```

Detailed evidence and provenance are frozen in
`docs/releases/SPOT_V4_H4_FULL_PHASE_A_CLOSEOUT_2026-09-26.md`.

H4 is closed. H5 Lookahead Audit is now the next permitted phase. H6 remains
blocked until H5 passes.


---

## Phase-B 40 adaptation — 2026-09-27

H4 V1 now accepts both the legacy Phase-A Top-10 H3 artifact and the frozen
Phase-B 40 H3 artifact. Phase-A remains backward-compatible.

Phase-B input contract:

```text
H3 status = PASS_PHASE_B_H3_COMPLETE
phase = PHASE_B_TOTAL40
symbols = 40
snapshots = 23,952
rows = 958,080
cohort digest = 46ae23c0484a7ae136746a3e78e9d2c9c0ac300939991ba372d230f7a13dd684
current_pairlist_used = false
current_exchangeinfo_used = false
full_market_parity = false
```

Phase-B H4 uses:

```text
fresh_rotation_rank_phase_b
H3_PHASE_B_40_FRESH_ROTATION_RECONSTRUCTION
checkpoint phase = PHASE_B_TOTAL40
anchor phase = PHASE_B_TOTAL40
```

The shard merger now derives phase/provenance from the first shard and rejects
mixed Phase-A/Phase-B shard sets or mismatched H3 cohort digests.

### Runtime validation

24h causal pilot from 2024-01-01:

```text
source snapshots = 24
processed = 0
skipped inactive = 24
decision rows = 0
anchors = 0
future cutoff violations = 0
```

This verified the inactive fast path but did not exercise the active pipeline.

An active pilot was therefore run across the first Phase-B Fresh Rotation
window, 2024-02-24 23:59:59.999Z through 2024-02-26 23:59:59.999Z:

```text
source snapshots = 49
processed snapshots = 49
decision rows = 504
historical causal anchors = 5
future cutoff violations = 0
current_pairlist_used = false
future_source_read = false
outcome_source_read = false
```

Entry-policy distribution:

```text
ENTRYABLE_RESEARCH_CANDIDATE = 48
WAIT_GEOMETRY = 65
WAIT_REQUALIFICATION = 37
WAIT_RETEST = 302
WAIT_THESIS_RESET = 52
```

Evidence distribution:

```text
IDENTITY_EVIDENCE_VERIFIED = 10
WAIT_STRATEGY_PROFILE = 38
NOT_AVAILABLE = 456
```

The active pilot produced five immutable Phase-B H4 anchors and all anchor
discovery provenance was
`H3_PHASE_B_40_FRESH_ROTATION_RECONSTRUCTION`.

### Full-run policy

Phase-B H4 uses monthly checkpoint-continuous shards rather than quarterly
shards because the 40-symbol active replay is materially heavier.

```text
monthly shards = 33
2024-01 through 2026-09-partial
total source snapshots = 23,952
hard timeout per shard = 1,200 seconds
checkpoint continuity required
one global H4 replay lock
final canonical shard merge only after every shard PASS
```

Guarded daemon:

```text
research/spot_v4_phase_b_h4_guarded_daemon_v1.py
```

Resource and safety gates remain:

```text
load1 <= 1.5 before each shard
MemAvailable >= 3 GiB
filesystem free >= 120 GiB
critical-service guard
nice = 10
ionice = class2 priority7
decision/execution authority = NONE
no H5 auto-start
```

Combined H4 / merger / guarded-daemon regression suite: **17 / 17 PASS**.


---

## Phase-B guarded H4 deployment + zero-validation hotfix

Initial deployment source:

```text
PR #425
merge SHA = d2940e07adfdf95c582bebb415fe03e834ab8550
```

The first monthly shard, 2024-01, completed successfully:

```text
source snapshots = 744
processed snapshots = 0
skipped inactive = 744
decision rows = 0
anchors = 0
future cutoff violations = 0
status = PASS
checkpoint sha256 = dbeca0710b4be6926b694cc2e1fd12083d6d1b6a866ebe2fc7857ffd2da9a19f
manifest sha256 = 18c8a7d75e4d1a43d2803b099af82cc8f25ca48e86d2164327556c5f386ed179
```

The daemon then falsely reported `HALT_SHARD_VALIDATION_ERROR`. Root cause was
a validator expression that treated explicit numeric zero as missing:

```text
int(future_cutoff_violations or -1)
```

Therefore valid `0` became `-1`.

Hotfix:

```text
PR #426
merge / redeploy SHA = 3e05b7538d00795360fb5ec2cc3d6c5347297eda
combined H4 tests = 18 / 18 PASS
real 2024-01 shard validation = PASS
```

No H4 artifact was modified by the hotfix. The valid January shard and its
checkpoint were reused unchanged.

Immutable deployment:

```text
deploy root = /mnt/spot/ext/tmp/phaseb-h4-daemon-3e05b753
output root = /mnt/spot/ext/research/spot_v4_h4_phase_b_40_v1
launcher = /mnt/spot/ext/tmp/phaseb-h4-daemon-3e05b753/launch_h4_daemon.sh
launcher sha256 = 83300a19ac0723771eea4bc900c9133add104f0c6587a1c328e8580d41a27558
pid at redeploy = 2071394
root required = NO
```

Runtime after hotfix redeploy:

```text
completed shards = 1 / 33
current shard = 2024-02
remaining shards = 32
checkpoint input = 2024-01/checkpoint.json
resource guard = PASS
auto H5 = false
```

Reboot resilience:

```text
@reboot sleep 60 && /mnt/spot/ext/tmp/phaseb-h4-daemon-3e05b753/launch_h4_daemon.sh
```

Do not run parallel manual H4 shards while the daemon is active.


---

## Phase-B H4 terminal closeout — 2026-09-27

All monthly replay shards and the final canonical merge are complete.

```text
status = COMPLETE
terminal note = TERMINAL_PHASE_B_H4_COMPLETE_NO_AUTO_H5
completed shards = 33 / 33
remaining shards = 0

source snapshots = 23,952
processed snapshots = 22,048
skipped inactive snapshots = 1,904

decision rows = 261,367
historical causal anchors = 2,140
unique anchor exact-generation keys = 2,140
exact duplicate decision rows = 0

future cutoff violations = 0
checkpoint chain verified = true
current_pairlist_used = false
future_source_read = false
outcome_source_read = false
full_market_parity = false
h5_ready = true
```

Entry-policy distribution:

```text
ENTRYABLE_RESEARCH_CANDIDATE = 21,171
WAIT_GEOMETRY = 39,407
WAIT_REBASE = 16
WAIT_REQUALIFICATION = 23,985
WAIT_RETEST = 142,736
WAIT_THESIS_RESET = 34,052
```

Strategy/profile evidence distribution:

```text
IDENTITY_EVIDENCE_VERIFIED = 4,596
WAIT_STRATEGY_PROFILE = 16,575
NOT_AVAILABLE = 240,196
```

Final artifacts:

```text
manifest =
/mnt/spot/ext/research/spot_v4_h4_phase_b_40_v1/final/manifest.json
sha256 = 3447e4c4994a6b24acdf845c575a0c15a57b488d398937fc129e5f7708503795

anchors =
/mnt/spot/ext/research/spot_v4_h4_phase_b_40_v1/final/historical_causal_anchors.jsonl
sha256 = d97f7c612f4633c74ce1546709a48e6dc7aac3e64654ac7c23a5be6f08345e4c

decision ledger =
/mnt/spot/ext/research/spot_v4_h4_phase_b_40_v1/final/decision_ledger.jsonl
sha256 = 5cb18a269fd991a3d1daca838ade590b3e73cfe4b96fcb983f8bf5af8e83c2d3
```

A second zero-value validator defect was found only in the terminal final-manifest
gate. The final artifact itself was already PASS. The fix is recorded in PR
#428:

```text
merge SHA = defd592b5c4f5fc6502998c0150dd2482b0de8a0
H4 regression suite = 19 / 19 PASS
real final manifest contract = PASS
```

The terminal daemon was then executed once from that exact merged Git SHA. It
reused the already frozen 33 shards and final merge without replaying or
rewriting evidence, and transitioned the daemon state to COMPLETE.

The H4 reboot cron was retired after terminal validation. Existing SGT-3 cron
was preserved. H5 did not auto-start.
