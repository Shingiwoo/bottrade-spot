# Attention Sonar — safe S8 continuity admission and truthful API freshness

Date: 2026-10-23 WIB. Source changes only until separately attested production release.

## Observation and purpose

- The Web /api/v2/sonar read model was hardcoding ui.status=FRESH despite serving its legacy evaluated_at of 2026-10-22 05:51 WIB. This patch computes age from the original source evaluated_at, marks STALE after 30 minutes and marks invalid/timezone-less/far-future timestamps SOURCE_TIME_INVALID. The threshold affects *read-model disclosure only*, not score, trading gates, or an inferred successful producer run.
- The S8 Unified Attention Sonar sidecar normally writes state and forward ledgers to /var/lib/bottrade-spot-s8/bs/research/spot_v4_unified_attention_sonar_v1/. That root does not yet contain original historical cohort state. Merely fixing Micro input access and allowing the child to start could silently initialize a new empty forward ledger and lose registration continuity.
- The S8-only sidecar now checks for existing nonempty regular non-symlink state.json, latest.json, forward_state.json and forward_v2_state.json *before invoking* the Sonar child. Missing state gives SKIP_S8_SONAR_STATE_NOT_RESTORED with history_reset=false. Legacy pipeline remains unchanged. This is a **presence gate, not a substitute for provenance, ownership, hashes, and cohort validation**.

## Separate blockers — do not bypass

- Micro Sonar S8 PAPER parent is UID978; its reviewed code currently requires a root parent to drop to UID980, so Micro producer returns SKIP_S8_MICRO_PARENT_NOT_ROOT. Do not run entire PAPER service as root.
- Protected Micro state root is ACL-scoped UID980. UID979 BS is not allowed to traverse/read it, so Sonar returns SKIP_S8_MICRO_PROTECTED_STATE_UNTRUSTED. Do not chmod/chown broadly or bypass path validation.
- UID980 currently cannot connect to the PAPER market broker socket, restricted to spotv4paper, so the Micro producer requires a reviewed public-only transport handoff (no direct Internet, no signed endpoints). Binance rolling 1m ticker is within the source allowlist; transport identity and shared-IP quota still need QA.
- Legacy Sonar directory contains approximately 3.1 GB including large historical state files and orphan temporary files. **Do not delete orphan temps or blindly copy**. A single-writer freeze, streaming hash-verified backup/restore, exact state/forward watermark and registration identity attestation are prerequisites for state migration. The state-presence gate alone is not sufficient to authorize new writes.
- This code patch does not start producers, enable timers, alter permissions or move historical state. It also does not revive Micro or pretend FAST Evidence (5/5 STALE) is fresh.

## Acceptance

- S8 simulated tests: empty/partial/symlink state all SKIP before child; existing nonempty files allow prior child contract; legacy path unchanged.
- Web snapshot tests: fresh/stale/invalid/future/TTL and API status.
- No changes to authentication, G1B egress, USDT.D, BTC, READY/PAPER/BE/LIVE, Telegram, quota, or strategy decisions.

Release status: **STATE_GUARD_QA_REQUIRED; PRODUCER_RECOVERY_HOLD**. Any production change requires source SHA parity, tests, immutable release, rollback and approval of continuity state handoff.

## Read-only active-archive inventory verified on VPS

The original nine canonical files were hashed by streaming SHA-256 reads, without writing or touching them. Total canonical payload was **954,546,364 bytes** (not the full 3.1 GB directory, which includes abandoned temporary files). The active files and sizes were:

| File | Bytes | SHA256 |
| --- | ---: | --- |
| latest.json | 273,989 | 709c7893e432ed162a0266e45f7936f014b433300f48a3d49d54c23294572112 |
| state.json | 38,292,713 | c84adf56b6318c6f8d5bcf3bd71796dedd77b1fb8f2782f1dbbb1d85fdff5af7 |
| forward_state.json | 222,893,826 | de25293fc3da6e2f3afce715fe5a42952d7c23b5367115250a7fc16fda36f174 |
| forward_latest.json | 220,995,008 | 09809e689ad26cf34fced14222200ae139a43600f75fc40b801f3c4ef9f550c2 |
| forward_v2_state.json | 138,723,744 | 048902d75131952d303e0e04272d91bcd2bb453cff58bf1544774164419c9ed3 |
| forward_v2_latest.json | 137,683,326 | d6f55e9d3e760cfdb54e1adb0d1a961313bd30f9ac160de9c4df1bb61f3e3c06 |
| pulse_events.jsonl | 44,930,422 | 757002d932ecaa696e90cf11580a9f419b4549344ec33d00dc54c3d5a25ff28c |
| events.jsonl | 150,749,159 | 0201394742ee408740211dc8d1f57d654f33a780352ed461437e7024f212eda3 |
| audit.json | 4,177 | 3b70e96873251b96c1915b29c982ca32f938047540584c1c98f71386e8f00d62 |

Source models and JSON parsing passed. The legacy latest retained 100 rows and its activation/pulse watermark; the legacy forward count is **74,081** registrations and forward v2 **40,561** registrations / 9,960 unique opportunities. This is a **read-only inventory**, not a signed synchronized checkpoint with two-source writer freeze or restore rehearsal. Files were not migrated. Migration should also check any independently persisted decision-forward dataset and Web projection lineage.

## Focused QA receipt

After the source changes, 117/117 relevant tests passed across S8 G3 Micro handoff, S8 path validation, Sonar state atomicity/performance, sidecar timeout, Web freshness, evidence and login boundaries. No production writable directory or timer was changed by this QA.
