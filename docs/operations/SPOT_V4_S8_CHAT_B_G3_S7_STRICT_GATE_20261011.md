# BOTTRADE Spot S8 — Chat B G3 and strict S7 gate (2026-10-11)

**Purpose:** Resume exactly from G1/G2 rooted release PASS. No new source install, G2 hashing, broad audit, new trading rule or second shadow. **S8 remains NO-GO.**

## Exact release

- Installed rooted immutable release: `db63782bb5658ef19440df016475489493fd12c3`.
- G1/G2 previously independently attested; receipt `/mnt/spot/ext/tmp/spot-s8-g3-next-release-20261011/g1_g2_root_postinstall_uid994_attestation_20261011.json`; SHA256 `5343d8bec910a228e1d290ddbb2e08702286e7473438a7577f7f2c5fd69ed95b`.
- This session did **not** reinstall or change the trusted release, Python env, systemd or protected state.

## G3 — observations and honest boundary

Root-controlled protected Micro state directory is present with `user:spotv4micro:rwx` and default equivalent; SentinelX UID994 cannot traverse/read/write it. A direct `sudo:true` SentinelX attempt was denied by host policy. Therefore **no UID980 private packet read or protected packet timestamp was attested this session**. It would be invalid to mark protected natural Micro→FAST as PASS using legacy measurements.

Existing legacy Signal Dev owner and Unified BS timers remain active. Dedicated standalone `spot-v4-micro-sonar-observer-v1.timer` and service were `LoadState=not-found`. No new release appears in either service ExecStart. An instantaneous /proc process matching observation is *not* proof of absence of concurrent producers over an entire minute. Existing sidecar ownership and active legacy minute consumer must be preserved.

Real **legacy** packet evidence (2026-10-11 UTC):
- Legacy Micro: `2026-10-11T03:20:04.575705Z`; 363 tracked symbols; 3 EARLY_ARMED; decision_authority NONE / execution_effect NONE.
- Legacy FAST: `2026-10-11T03:20:15.142971Z`; 4 active episodes, reported Micro freshness `FRESH`, Micro age 10.567 sec, max allowed 180 sec.
- Sonar Entry Decision near 03:20:14Z: 6 decisions, **0 actionable**.
- This is positive evidence of the **existing legacy causal flow**, not evidence that the protected S8 writer ran or that any Sonar actionable → generation request → READY → PAPER chain passed.

### Pending root credential probe — nonexecuting, read-only

Reviewed root operator script staged at
`/mnt/spot/ext/tmp/spot-s8-g3-next-release-20261011/spot_v4_s8_g3_uid980_readonly_probe_db637_20261011.sh`.

Same Git source:
`scripts/ops/spot_v4_s8_g3_uid980_readonly_probe_db637_20261011.sh`.

Expected SHA256 `f094d01789f990ea9689d035343d66fb4e129dfaed451c1dbbcde3152e5186bb`.

It verifies root-owned pinned source/venv provenance, UID980 identity + empty supplementary groups using Python subprocess credential drop as in the candidate code, absence of UID980 source/venv write permissions, ability to import release-local Micro module, read/parse protected `state.json` and `latest.json`, SHA256 / mtime / evaluated_at age (180s freshness), data model and no decision authority. Root parent inspects legacy unit source references and checks dedicated Micro timer/process snapshot to reject a currently visible duplicate producer. **No network call, no Binance query, no producer launch, no file touch, no service change, no JSON payload logged.**

Checks:
- `bash -n` PASS and nonroot invocation correctly returns code 40 `G3_BLOCKED=ROOT_REQUIRED`.
- Root call **not performed by SentinelX**; user operator must run SHA-verified private root copy; do not elevate SentinelX sudo policy.
- If protected packet is stale, script returns `G3_NATURAL_CONTINUITY=WAIT_PROTECTED_MICRO_STALE`, exit 52. A successful read-only probe still does **not** establish natural writer→FAST continuity. No activation on mere read-only success.

## S7 — strict release-specific lineage completed

Frozen fixture SHA256 `006cbe74d09d723aaa8d5ea7c6e356d0aaa84cd5a64f13baed577337cc949cdb` unchanged.

Using exact rooted `db63782...` release's test source and Python, ran:
- `tests/test_spot_v4_ready_starvation_s7_causal_replay_v1.py`
- `tests/test_spot_v4_entry_quality_s7_replay_v1.py`
- `tests/test_spot_v4_entry_quality_s8_closeout_v1.py`

**18/18 PASS**, 0 failures. Strict `source_manifest` tests require exact candidate-source byte hashes and explicitly reviewed divergences; tampering negative controls remain active. Full non-manifest replay payload matches frozen historical outcomes, with historical WAIT/READY controls unchanged. No frozen JSON, source or code changed to manufacture the PASS.

Read-only regression log `/mnt/spot/ext/tmp/spot-s8-g3-next-release-20261011/s7_frozen_exact_db637_regression.txt`
SHA256 `db17e982d45dc75d46ec908e5251737f1d85adb4324bb47b8aa68a9f738d8185`.

**Result: PASS_S7_STRICT_SOURCE_MANIFEST_EXACT_DB637_FROZEN_REGRESSION.**

## CHIP forensic restriction

Historical CHIPUSDT is **forensic only**; previously retained event journals include 2166 events across FAST / Sonar Decision / Qualification / Opportunity / Generation / Canonical Plan, but source records are not automatically an exact cross-source identity join or historical entry price. The old CHIP event must not be replayed as a live trading request, resubmitted to generation, or used for retroactive READY/PAPER authorization.

## Controlled PAPER-only activation — blocked

- G1 PASS; G2 PASS; **S7 strict PASS**.
- G3 UID980 credential/read-only protected packet verification PENDING root operator output.
- G3 protected natural Micro→FAST single-producer multi-minute causal proof PENDING.
- Sonar actionable / Generation Request / Generation / Qualification / READY / PAPER new causal chain NOT PROVEN on candidate.
- Effective PAPER-only and explicit LIVE-order block attestation + rollback + exact unit Env/ExecStart PROVENANCE remain PENDING.

**Do NOT** set S8 opt-in, restart/repoint service, mutate existing producer timing, relax guards or access BE/LIVE.

**Session decision:** `PASS_S7_STRICT_DB637__G3_UID980_ROOT_PROBE_PENDING__S8_NO_GO`. Remaining actions are evidence collection only. Bounded session stops here if privileged probe cannot be run.

## Postmerge closure — longitudinal legacy sample (2026-10-11)

PR #1077 was merged as **`4dcd82bd27cd207af54bb90031b20b6019354a85`**. Independent Git main inspection confirms that the read-only credential probe source and this documentation are committed.

A second natural legacy observation at **2026-10-11T03:25:04Z**, about five minutes after the first, showed Micro evaluated_at `03:25:02.935864Z` with 373 symbols / 3 EARLY_ARMED, and FAST evaluated_at `03:25:03.654330Z` with 3 active episodes, 1 opened. FAST explicitly reported its Micro source `FRESH`, age **0.718s** (threshold 180s). Sonar Entry Decision's latest evaluated_at was `03:24:09.012099Z`: 6 decisions, 0 actionable; actions INVALID 1 / WAIT_RECLAIM 5.

These are genuine observations on **legacy production**, in different minutes, not S8 candidate natural producer events. Both unit ExecStart declarations still referenced legacy Python. Protected state remained unreadable to UID994. No second Micro timer was installed as a systemd unit during this read-only check.

**Gate decision unchanged:** root-controlled UID980 protected packet credential probe pending; natural protected Micro→FAST pending, no S8 activation.
