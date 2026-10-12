# S8 BS — exact-Git immutable release staging after exchangeInfo optimization

Date: 2026-10-12. Owner: Chat B. Scope: **inert root release staging only**.

The original native d230 cycle concluded `BLOCKED_DISCOVERY_FAIL_CLOSED` and its protected BS/public-broker systemd overrides were cleanly rolled back, confirmed by UID994 read-only VPS inspection. Existing protected canonical PAPER remains at `51f13`, S8 BS unit at `1dfe`, BS broker unit at `3b433`, all disabled/inactive; three original Spot timers active/enabled.

The root cause is that the complete public Binance `exchangeInfo` JSON was **17,744,052 bytes**, which exceeds S8's 16 MiB max public-market body; the Binance-documented `showPermissionSets=false` reduces it to **6,750,332** bytes without filtering any symbols or excluding fields used for canonical Spot tradability. This source fix is isolated to `screener_v33/spot_v4/s8_public_market_uds_client_v1.py`. `screener_v33/client.py`, Fresh Rotation S8 pin and the prior accepted bounded/concurrent broker are unchanged. See `SPOT_V4_S8_EXCHANGE_INFO_BOUNDED_UDS_20261012.md` for direct VPS evidence and security tests.

## Source-only helper

`scripts/ops/spot_v4_s8_exchange_info_immutable_stage_v1.py` is a root-only **inert** stage routine derived from the previously accepted d230 immutable staging pattern, but with:
- `OLD_SHA=d23038e1...` and `BASE_MAIN=56ce7939...`, narrow allowed changed paths and mandatory changes to UDS client/test + stage helper;
- 2,839 exact old Git blobs plus new tracked Git blobs verified by SHA1, file mode and root ownership;
- extra binary Git blob equality gate forbidding any modification of `screener_v33/client.py`, S8 Fresh Rotation pin or the public BS broker relative to d230;
- tested root-owned venv clone, original immutable releases untouched, fresh stage directory and atomic publish into `/opt/bottrade-spot/releases/<new-exact-merged-SHA>`;
- `--help` smoke only for BS/PAPER entrypoints with explicitly disabled live mode and trusted S8 environment. **No candidate unit pointer, enable/start, PAPER guard, BE/LIVE or Telegram mutation**.

The stage source expects a **new exact Git SHA** passed as one argument and requires that commit to be descended from fixed `56ce7939...`, with all changed paths in its reviewed five-file allowlist. It rejects an existing destination, inactive legacy timer, active candidate service, unexpected current BS/PAPER/broker pointer, missing PAPER guard, unsafe existing root-owned venv or Git mode/ownership mismatch. Failure deletes only newly created stage/published tree and leaves existing releases and services unchanged. The source is part of the new immutable release tree and must be fetched from the **exact merged Git SHA**, not from a mutable working directory or from a floating branch name.

## Root operator action (pending merge)

After reviewing/merging the PR, independently pin the exact resulting Git merge commit and operator script SHA256, then stage only from a *new*, root-owned private directory (0700) with `/usr/bin/python3 -I -B`. Operator should report the JSON `PASS_S8_NEW_IMMUTABLE_RELEASE_STAGED_INERT`, exact tracked blob parity and root-owned source attestation; any `BLOCKED_*` output is STOP, do not bypass. **Never rerun the old d230 one-shot BS cycle operator**, which was already executed and rolled back correctly.

```bash
sudo bash -lc 'set -euo pipefail; R=/home/bottrade-spot-sync; C=<REVIEWED_MERGED_SHA>; HASH=<PINNED_OPERATOR_SHA256>; D=/root/.spot-s8-exchangeinfo-stage; P="$D/stage_s8.py"; test ! -e "$D"; git -c safe.directory="$R" -C "$R" fetch origin refs/heads/main; git -c safe.directory="$R" -C "$R" merge-base --is-ancestor "$C" FETCH_HEAD; install -d -o root -g root -m 0700 "$D"; git -c safe.directory="$R" -C "$R" show "$C:scripts/ops/spot_v4_s8_exchange_info_immutable_stage_v1.py" > "$P"; chmod 0600 "$P"; printf "%s  %s\n" "$HASH" "$P" | sha256sum -c -; /usr/bin/python3 -I -B "$P" "$C"'
```

**The placeholders are mandatory**, and cannot be used until after Git merge and SHA verification. This stages only the new immutable source+venv. A separate reviewable BS and broker pointer/cycle operator (built against that exact immutable new SHA) is required later. PAPER and Chat C shared cutover remain NO-GO until L3/L4 reconciliation, notifier durable journal and independently verified natural Generation→READY→PAPER evidence.

## Status

```text
SOURCE_FIX=EXCHANGEINFO_DEFAULT_PERMISSIONSETS_OPT_OUT
LEGACY_CLIENT_BLOB=acb3eddacfddd979abfa72b2be1c02caa05044d0_UNCHANGED
S8_FRESH_CLIENT_PIN=UNCHANGED
S8_RESPONSE_CAP=16_MIB_UNCHANGED
ROOT_STAGE=PENDING_OPERATOR_AFTER_MERGE
S8_NATURAL_CYCLE=NOT_RERUN
PAPER_CUTOVER=NO
TELEGRAM_SENT=NO
BE_LIVE_CHANGE=NO
```

## Final Git-merged stage operator identity and VPS readback

PR #1158 merged as exact SHA **35482f0e27368db836f1047cec9fe6b50ee728b4**. Independent SentinelX nonroot VPS `git show` of that commit computed exact stage-helper SHA256 **94d72eb16e5f0ec5ea571c8a2581f54f5a83973856ccd73d661079af19841164**, observed **2,844** source Git blobs, unchanged canonical `client.py` Git blob `acb3eddacfddd979abfa72b2be1c02caa05044d0`, and S8 UDS source blob `d2b7b7ec7e77aad4dc4e0cbc49af0a00123a18d2`. Branch source test suite **207/207 PASS**. The merged release path is **ABSENT**. BS, broker, PAPER, notifier are inactive/disabled; BS pointer `1dfe`, broker pointer `3b433`, PAPER pointer `51f13`; 3/3 original Spot timers active/enabled; PAPER approval guard absent.

The true-root operator can stage **only** this exact immutable source+venv release with the following command. **Do not rerun the old 1dfe/d230 one-shot cycle operator or re-run this one-time stage after success.**

```bash
sudo bash -lc '
set -euo pipefail
R=/home/bottrade-spot-sync
C=35482f0e27368db836f1047cec9fe6b50ee728b4
D=/root/.spot-s8-exchangeinfo-stage
P="$D/stage_s8.py"
test ! -e "$D"
git -c safe.directory="$R" -C "$R" fetch origin refs/heads/main
git -c safe.directory="$R" -C "$R" merge-base --is-ancestor "$C" FETCH_HEAD
install -d -o root -g root -m 0700 "$D"
git -c safe.directory="$R" -C "$R" show "$C:scripts/ops/spot_v4_s8_exchange_info_immutable_stage_v1.py" > "$P"
chmod 0600 "$P"
printf "%s  %s\n" 94d72eb16e5f0ec5ea571c8a2581f54f5a83973856ccd73d661079af19841164 "$P" | sha256sum -c -
/usr/bin/python3 -I -B "$P" "$C"
'
```

Expected receipt: `PASS_S8_NEW_IMMUTABLE_RELEASE_STAGED_INERT` with 2,844 blobs, candidate units unchanged and not started, and `paper_cutover=false`. Any `BLOCKED_*` means STOP. This command does not run a BS cycle or validate READY; later scoped BS-only cycle requires a separate exact-source root transaction and is **not approved by this stage receipt alone**.

## 2026-10-12 stage retry gate — correct BS pointer after the earlier rollback

The operator ran the hash-pinned pre-existing immutable stage script from PR #1158. It exited `BLOCKED_candidate_unit_release_drift` before archive extraction; the receipt also recorded no candidate start, no PAPER cutover and no BE/LIVE change. UID994 read-only inspection confirms exact current state:

- `spot-s8-unified-bs-paper.service`: inactive/disabled; executable and workdir **1dfe2c311d9a24af351d9370028224529be1340f** (correct previous rollback).
- `spot-s8-public-market-bs.service`: inactive/disabled; executable and workdir **3b433d6758c152d1a01166e0ae2fd08971e51303**.
- `spot-s8-signal-dev-paper.service`: inactive/disabled; executable and workdir **51f13dc2d670b1c47974a1bd7d33e6bdf897aa46**.
- `spot-s8-public-market-paper.service`, `spot-s8-telegram-notifier.service`: inactive/disabled; executable and workdir **3b433d6758c152d1a01166e0ae2fd08971e51303**.
- Existing immutable source release **d23038e1d2cccbdf4d9c22b31df67560f1ce5e73** remains root-owned, present, and valid; new release **35482f0e27368db836f1047cec9fe6b50ee728b4** was **not** created. The 3/3 legacy Spot timers remain active/enabled, PAPER authorization marker absent.

**Exact root cause of stage rejection:** source helper mistakenly set the expected effective BS service pointer to `OLD_SHA=d230...`, which denotes the base **source Git tree/venv**. However the prior failed d230 natural BS cycle deliberately rolled back the effective BS service to `1dfe...`. This is not a code hash mismatch and not proof that the exchangeInfo optimization failed.

The repaired helper preserves `OLD_SHA=d230...` **only** for immutable source/blob/venv attestation and pins `BS_POINTER_SHA=1dfe...` independently for the effective systemd `ExecStart`/WorkingDirectory. The four other protected candidate pointers have their own fixed provenance SHA and all five must match **both** actual executable and workdir. Unexpected BS/PAPER/broker pointer still fails closed. No guesswork or permissive accepted hash set.

A regression suite exercises the real post-rollback pointer (PASS) and denies drift of any of the five units (5 negative tests), wrong BS command/workdir/new release reference (3 negative tests). The candidate-only UDS fix and all prior bounds remain unchanged. Source changes and operator documentation are managed in a new follow-up Git PR, not by editing already-installed release files.

**New stage operator is not the earlier root copy.** Once the follow-up PR merges, obtain the newly reviewed exact Git SHA and independently sha256-pin `scripts/ops/spot_v4_s8_exchange_info_immutable_stage_v1.py` from that merged commit, then install that file into a **new** root-owned private directory (not the existing `/root/.spot-s8-exchangeinfo-stage`) and execute once. The new immutable target release will be named with that **new merge SHA**, not `35482f0e`. Do not rerun the previous root-owned operator. A new BS-only runtime cycle still requires separate reviewed authorization and is not performed by the stage script.

All original guards remain: exact Git ancestry, narrow changed-path allowlist, immutable source SHA1, root-owned venv, candidate units disabled, timers active/enabled, missing PAPER guard, no change to `client.py` source hash, Fresh Rotation pinned Git blob, public broker binary or network safety policy, no Telegram/BE/LIVE/PAPER action.

## Final post-merge corrected stage operator — PR #1159

**Exact merged commit:** `80f22e9ab00776d017f25d38b360307877e691f1`. The 6 reviewed changed paths contain 2,845 Git blobs; SHA256 of the stage script as obtained independently through VPS `git show` from that merge object: `15bb34bd3b84cb17b678dc3022475f0c35ccd9df159fbb8432cb561c1409e3d1`. Canonical `client.py` exact Git blob remains `acb3eddacfddd979abfa72b2be1c02caa05044d0`.

This correction passes **216/216 VPS regressions**, **all 5 live effective unit pointer checks read-only**, strict stage path allowlist, and source pin/blob parity. No new release has been installed as of the post-merge VPS readback; PAPER and candidate unit states remain inactive/disabled; legacy Spot timers 3/3 active/enabled; PAPER approval guard still absent.

The earlier root-owned script in `/root/.spot-s8-exchangeinfo-stage` is an immutable **failed historical operator** and must NOT be edited or rerun. Use this new root-owned 0700 directory and the exact merged new script:

```bash
sudo bash -lc '
set -euo pipefail
R=/home/bottrade-spot-sync
C=80f22e9ab00776d017f25d38b360307877e691f1
D=/root/.spot-s8-exchangeinfo-stage-v2-80f22e9a
P="$D/stage_s8.py"
test ! -e "$D"
git -c safe.directory="$R" -C "$R" fetch origin refs/heads/main
test "$(git -c safe.directory="$R" -C "$R" cat-file -t "$C")" = commit
git -c safe.directory="$R" -C "$R" merge-base --is-ancestor "$C" FETCH_HEAD
install -d -o root -g root -m 0700 "$D"
git -c safe.directory="$R" -C "$R" show "$C:scripts/ops/spot_v4_s8_exchange_info_immutable_stage_v1.py" > "$P"
chmod 0600 "$P"
printf "%s  %s\n" 15bb34bd3b84cb17b678dc3022475f0c35ccd9df159fbb8432cb561c1409e3d1 "$P" | sha256sum -c -
/usr/bin/python3 -I -B "$P" "$C"
'
```

Expected success includes `PASS_S8_NEW_IMMUTABLE_RELEASE_STAGED_INERT` with 2,845 Git blobs, retained old releases, no changed candidate units and `paper_cutover=false`. Any `BLOCKED_*` is STOP, not justification to widen security rules or retry the already-used one-shot BS root operator.

**Still pending:** independent BS-only scoped runtime cycle against the new immutable exact SHA, followed by separate natural READY/Generation evaluation. Do not infer a trade signal, PAPER promotion or profitability from inert stage success.
