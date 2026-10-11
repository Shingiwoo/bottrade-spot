# S8 G3 — Controlled protected Micro → isolated FAST natural rehearsal (2026-10-11)

## Exact checkpoint

- Root-owned G1/G2 immutable release: `db63782bb5658ef19440df016475489493fd12c3` (unchanged).
- Previous operator root UID980 read-only probe **PASS**: can read protected state and import trusted code, cannot write trusted source/venv. No duplicate Micro producer visible at instant of probe.
- Protected state `/opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1` is **stale**, not a failed credential gate. At the operator probe, `latest.json` timestamp was `2026-10-11T00:37:41Z`, age 10264.56s (2h 51m 4.56s), 282 rows, SHA256 `1c73726f016cda0d5d10eff94c9483eee4e9d31b7d6bdc396da4deb857768034`; state SHA256 `cf1d89441dd4cf4e8433f637e97cb2a4dd0c8f7f6b3c01fed903d1b4349a5d30`.
- **Decision:** `PASS_G3_UID980_CREDENTIAL_READ; WAIT_G3_PROTECTED_MICRO_FRESHNESS`. The stale snapshot is a consequence of dormant S8 protected writer, not proof of a UID980 permission problem. Do not reset or re-seed protected state from stale legacy data.
- Legacy minute Signal Dev paper owner currently invokes Micro at `*-*-* *:*:45` using a root `oneshot` service with `--telegram-mode live` (Telegram presentation, not proof of LIVE orders). Legacy Unified BS is separately scheduled every five minutes. Dedicated standalone Micro service/timer are `not-found`. Neither active service ExecStart points to the new release.
- Strict frozen S7 at exact db637 release already **18/18 PASS** (fixture unchanged); no need to rerun or alter historical baseline.

## Why a protected natural test needs a controlled owner window

The previous real timestamps `03:20:04→03:20:15` and `03:25:02→03:25:03` prove **legacy** Micro-to-FAST freshness, not the protected candidate's producer-to-consumer provenance. Running a new UID980 writer while the legacy minute owner continues would duplicate natural public-market Micro fetches and could race on strategy ingestion. Therefore a **sequential, bounded rehearsal** is required; not permanent activation.

## Git-first G3 guarded rehearsal artifact

`scripts/ops/spot_v4_s8_g3_guarded_natural_micro_fast_rehearsal_db637_20261011.sh`

Staged QA copy (UID994-writable; **never execute this path directly as root**):

`/mnt/spot/ext/tmp/spot-s8-g3-next-release-20261011/g3_guarded_natural_rehearsal_root_operator.sh`

Verified QA script SHA256: `b114798245b29d33b98450932c745aa08e918415b1dcc894499ed319b0aa248f`.

Root operator action is **PENDING** (not run by SentinelX). The command must copy to a private root-owned temporary file, compare SHA256 and explicitly set `S8_G3_REHEARSAL=YES`. Preflight fails closed on any unexpected root source, UID980 identity, ACL, existing Micro timer, active timer, or legacy service configuration.

During the root-controlled rehearsal the script:
1. Takes a single exclusive rehearsal lock and backs up `state.json` and `latest.json` into a private root temporary directory.
2. Stops **only** the legacy Signal Dev timer temporarily, then waits for the existing root service to exit naturally; it does **not** stop/kill a running paper job. If an old job does not drain in 110 seconds, fails without starting a candidate writer.
3. Invokes the exact new release Micro script as UID980/GID974 with zero supplementary groups, scrubbed public-data-only child environment, and `--state-root` equal to the protected Micro directory. No keys, Telegram credentials, BE, LIVE or mutable code are inherited.
4. Executes release-local FAST observational reader with explicit protected `--micro-latest`, existing read-only Sonar/fresh-rotation inputs, and `--state-root` under a **root-private QA directory**. FAST cannot mutate production READY/PAPER states.
5. Repeats after a 45-second interval; requires two distinct fresh Micro timestamps, actual Binance public rolling 1-minute fetch telemetry, distinct protected packet hashes, exact FAST source timestamp equality, age at most 180 seconds, and no future timestamp.
6. Resumes the original legacy timer through an EXIT trap. On failure with no candidate producer alive, it attempts protected-state backup restore before resuming. If a candidate Micro process survives unexpectedly, the script **does not restart** the legacy timer because doing so could create duplicate producers; manual root incident resolution is then required.
7. Root-only completion receipt is written at `/root/spot_s8_g3_db637_single_owner_rehearsal_receipt.json` **only after** timer restoration succeeds. Script is idempotent: it refuses to repeat an already completed rehearsal.

**No unit files are changed.** Timer pause is a real, temporary production scheduling interruption; do not describe this as a no-touch read-only operation. It can skip one or more Signal Dev minutes and potentially delay Telegram/paper notifications. Rollback is the original timer restoration, not promotion to a new active scheduler.

## QA executed in this session

- Two Python subprograms extracted from script: syntax compilation PASS.
- `bash -n` PASS.
- Nonroot probe returns code 40 / `BLOCK_ROOT_REQUIRED`: PASS.
- Git branch source bytes and staged QA script identical; pinned SHA256 above.
- No root script run, no timer stop, no protected state change, no LIVE order.
- Binance public Spot docs: `GET /api/v3/ticker` supports `windowSize=1m`, up to 100 symbols per `symbols` request, IP weight capped at 200 once symbol count exceeds 50. Existing batch behavior is reused; no API endpoint change.

## Acceptance boundary and next gate

Two successful controlled natural samples would prove **UID980 natural public-market protected writer → isolated FAST consumer** with provenance/freshness, not sustained periodic candidate runtime. That is only a precursor to actual single-owner scheduled S8 operation; it is **not** `PASS_S8_CONTROLLED_PAPER_CUTOVER_AND_NATURAL_ACCEPTANCE`.

Still mandatory before paper opt-in:
- Root-operator natural rehearsal receipt with two positive samples and timer restored.
- Effective PAPER-only and LIVE-order hard block attestation, with rollback and stable service unit/env/capability provenance.
- Candidate regular cadence under a reviewed single active producer, preserving existing WAIT/READY/risk rules.
- Causal, **new** Sonar actionable → Generation Request → Generation → Qualification → READY → PAPER observed without forcing an event. CHIPUSDT historical records are forensic fixtures only and must not be used as an active generation request.
- No BE/LIVE mutation or strategy change.

**Session verdict: `G3_UID980_READ_PASS_PROTECTED_STALE; SINGLE_OWNER_NATURAL_REHEARSAL_PREPARED_NOT_RUN; S7_PASS; S8_NO_GO`.**
