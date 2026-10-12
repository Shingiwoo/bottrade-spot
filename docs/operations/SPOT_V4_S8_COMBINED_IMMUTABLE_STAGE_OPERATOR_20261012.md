# S8 combined source — immutable BS + public broker stage operator packet
Date: 2026-10-12. Chat B, narrow reviewable source integration.

## Scope and prior accepted evidence

Combined changes from draft PR #1154 (Fresh Rotation **S8-only** exact UDS client Git blob pin, 12/12 PASS) and draft PR #1155 (credentialless, bounded parallel AF_UNIX market broker, 109/109 PASS). Full combined temporary Git checkout on VPS using already installed S8 venv: **176/176 PASS**. No tests contacted Binance or altered legacy, PAPER, BE, Telegram, or active timers. Original root S8 BS smoke exited 0 but its Pure native scanner failed at UDS client `TimeoutError` and Fresh Rotation failed at legacy client blob mismatch; no natural READY proven. The observed timeout may also involve Binance upstream latency, not only serialization.

Official Binance Spot public GET endpoint: https://data-api.binance.vision — documented at https://github.com/binance/binance-spot-api-docs/blob/master/faqs/market_data_only.md. No API keys or trading endpoints are permitted by the S8 broker.

Immutable releases already installed, DO NOT replace/modify:
- S8 BS release `1dfe2c311d9a24af351d9370028224529be1340f`, candidate BS `spot-s8-unified-bs-paper.service` inactive/disabled but pointing at this release via root-owned 40-level override.
- S8 public BS broker from `3b433d6758c152d1a01166e0ae2fd08971e51303`, inactive/disabled.
- S8 PAPER release `51f13dc2d670b1c47974a1bd7d33e6bdf897aa46`, inactive/disabled, not eligible for shared cutover.
- Three legacy Spot timers must remain active/enabled; PAPER root guard remains absent.

## Source-only verified stage design

`scripts/ops/spot_v4_s8_bs_combined_immutable_stage_v1.py` is root-only and only **stages a new inert immutable release** at `/opt/bottrade-spot/releases/<exact-reviewed-merged-SHA>`. It requires one explicit lower-hex 40-char commit, verifies its ancestry from `95c9784`, and checks every path changed since that base against a narrow allowlist of the two fixes, QA, and documentation. Rejects changed extra files, root guard, active candidate services, inactive legacy timers, unexpected candidate pointers, existing destination or untrusted existing release/venv.

It retrieves Git archive from the exact SHA, normalizes **new staging** file modes to 100644/100755 (no symlinks/hardlinks), validates all ~2.8k source Git blob SHA1 values against Git, copies verified root-owned venv from already accepted `1dfe`, and validates rehomed Python + BS/PAPER import/argparse `--help` under candidate isolated env. On stage or smoke error, removes only its freshly allocated stage/release tree (no service pointer, existing release or mutable PAPER/BS state affected). It does NOT install broker/BS pointer overrides, enable units, start processes, send Telegram, create cutover guard, or touch Binance orders.

**Root action is a separate post-merge operator transaction.** Do not execute branch-floating or nonroot staged files as root. Confirm exact reviewed Git merged SHA and SHA256 of this operator script before copying into root 0700 directory; do not execute directly from `/mnt/spot/ext/tmp`. Suggested pattern after reviewing and merging the combined PR:

```bash
sudo bash -lc 'set -euo pipefail; R=/home/bottrade-spot-sync; C=<EXACT_MERGED_SHA>; EXPECTED=<PINNED_OPERATOR_SHA256>; D=/root/.spot-s8-bs-combined-stage; P=$D/stage_s8.py; test ! -e "$D"; git -c safe.directory="$R" -C "$R" fetch origin "$C"; install -d -o root -g root -m 0700 "$D"; git -c safe.directory="$R" -C "$R" show "$C:scripts/ops/spot_v4_s8_bs_combined_immutable_stage_v1.py" > "$P"; chmod 0600 "$P"; printf "%s  %s\n" "$EXPECTED" "$P" | sha256sum -c -; /usr/bin/python3 -I -B "$P" "$C"'
```

`<EXACT_MERGED_SHA>` and `<PINNED_OPERATOR_SHA256>` are **mandatory substitutions** after Git merge. Never use these placeholders literally. Stage output `PASS_S8_NEW_IMMUTABLE_RELEASE_STAGED_INERT` must be returned before any BS service pointer change.

## Gates after inert release staging

1. Operator independently verifies exact files in newly staged release, reviews broker source deployment (S8 broker 3b433 → new reviewed SHA) and S8 BS runtime pointer (1dfe → new reviewed SHA). They must remain two **separate** service-unit scoped drop-ins, no PAPER pointer mutation and no toggle of any legacy timer.
2. Run one BS-only transient sandbox: UID979, `PrivateNetwork=yes`, `RestrictAddressFamilies=AF_UNIX`, `IPAddressDeny=any`, authenticated public-only broker UID977, no capabilities, `BLOCK_LIVE_ORDER=true`. Never run guarded installed BS unit; no PAPER approval.
3. Capture exact nested Pure/Fresh statuses, Native scanner returncode, broker timeout/error evidence; treat exit-0 with failed sidecars as `BLOCKED_DISCOVERY_FAIL_CLOSED`. No artificial READY generation; independently verify natural READY identity.
4. Keep PAPER cutover strictly NO-GO until Chat C L3/L4 source/release reconciliation, notifier journal and authorization. BE/LIVE unchanged.

## Operator receipt states

```text
COMBINED_SOURCE_REGRESSION=176/176_PASS
NEW_IMMUTABLE_STAGE=PENDING_TRUE_ROOT_AFTER_GIT_MERGE
S8_BS_POINTER=1dfe_PRESERVED
S8_BROKER_POINTER=3b433_PRESERVED
S8_PAPER_POINTER=51f13_PRESERVED
S8_NATURAL_CYCLE=NOT_RERUN
S8_READY_IDENTITY=NOT_VERIFIED
PAPER_CUTOVER=NO
BE_LIVE_CHANGE=NO
```
