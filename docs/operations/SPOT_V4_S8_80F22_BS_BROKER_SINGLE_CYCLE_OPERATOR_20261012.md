# S8 BS — 80f22E immutable release: one scoped natural UDS validation

Date 2026-10-12. Operator: Chat B, S8 BS isolated, Git-first. **Root not yet executed.**

## Accepted immutable source staging

True-root receipt: `result=PASS_S8_NEW_IMMUTABLE_RELEASE_STAGED_INERT`, `source_git_sha=80f22e9ab00776d017f25d38b360307877e691f1`, `source_blob_parity=2845`, `s8_exchange_info_bounded_uds_integrated=true`, `client_git_blob_pin_unchanged=true`, `relocated_python_import_smoke=PASS_BS_PAPER_HELP_ONLY`. No candidate started, unit mutated, PAPER, Telegram or BE/LIVE change.

SentinelX read-only verified the new release directory is root-owned 0755 and all five key file SHA256:
- BS source `dd2a62feb1caa6b25a6dbe97ab80f98825fd05a2f2112f44b8242d0d022ebead`
- Fresh Rotation wrapper `6b11bbbfe9cac6cb3fd9d7ca641be90513c775fa591f76e9079b5194a16b78b5`
- corrected exchangeInfo UDS client `6c58d776d83050808b91c73ad0831a5043fa7c60ca916b983bbd3324b685087e`
- credentialless bounded market broker `cc12c569671eeda5988329cf8ef3eefa6b226e42b854904368042c6b31b02b54`
- root-owned Python venv binary `52e0a13e60a981d8c4b6478be2ba5176f69da07948a056bf49cf6f077e30cb41`

Independent VPS readback: effective candidate BS pointer `1dfe2c311d9a24af351d9370028224529be1340f`, public BS broker `3b433d6758c152d1a01166e0ae2fd08971e51303`, PAPER `51f13dc2d670b1c47974a1bd7d33e6bdf897aa46`, PAPER public broker and Telegram notifier `3b433...`, all five inactive/disabled. 3/3 original Spot legacy timers active/enabled. Root PAPER cutover approval marker absent, old d230 one-shot drop-ins absent.

Historical failure at d230: native Pure and Fresh both returned `FAIL_CLOSED` because Binance unfiltered Spot `exchangeInfo` upstream default JSON was 17,744,052 bytes, above S8 broker 16MiB. New immutable `80f22` UDS transport defaults only public `exchangeInfo` to documented `showPermissionSets=false`; measured 6,750,332 bytes while preserving all 3,724 symbol eligibility fields and exact existing canonical client Git pin. New fix has passed source/offline tests, **not** a post-fix live S8 BS cycle. Public Binance reference: https://github.com/binance/binance-spot-api-docs/blob/master/rest-api.md#exchange-information .

## One-cycle root helper — distinct from historical operators

New reviewed Git utility `scripts/ops/spot_v4_s8_80f_bs_broker_cycle_v1.py` changes **only** two inactive systemd candidate pointer drop-ins for a temporary broker-fed BS cycle:

- `spot-s8-unified-bs-paper.service.d/50-s8-80f-bs-only-pointer.conf`: exact new BS source, venv, environment, no direct Internet; BS service remains disabled/inactive because PAPER approval marker remains absent.
- `spot-s8-public-market-bs.service.d/30-s8-80f-public-market-bs-only.conf`: only the credentialless Binance public GET UDS broker; no order/auth/Telegram endpoints.

Preflight requires true root, matching trusted old pointers/BS epoch, unit sandbox `PrivateNetwork=yes`, Unix-only BS and `IPAddressDeny=any`, UID/GID peer restrictions, no unexpected 50/30 drop-ins, fixed accepted 40-level historical BS pointer hash, trusted new-release files and local Python; all 3/3 legacy timers active/enabled, all S8 services inactive/disabled, no PAPER authorization marker.

The operator starts **only the BS public market broker** (UID 977), confirms Unix socket identity, runs exactly one isolated transient `spotv4bs` (UID 979) systemd unit capped at 360 seconds, with `BLOCK_LIVE_ORDER=true` and `LIVE_TRADING=false`. Installed candidate BS service is not started. It stops the market broker when finished. It parses natural Pure, Fresh Rotation, Opportunity, Market Context, Generation/Requalification and Final Qualification stage receipts. A zero outer process exit is never treated as stage success. **On ALL exits (PASS, PARTIAL, FAIL_CLOSED, exception), its single `finally` cleanup quiesces the transient, stops the temporary broker, removes exactly its two operator-owned drop-ins, reloads systemd, then verifies effective BS/Broker/PAPER pointers and five disabled units plus all three running legacy timers. No success receipt can return unless this rollback postcondition passes.** If Pure or Fresh return `FAIL_CLOSED`, or a stage receipt is missing or cycle exits nonzero, print bounded evidence and fail closed. Partial downstream evidence may be reported as partial **without claiming READY** and does not grant PAPER cutover.

**No prior root command is reusable.** The old `/root/.spot-s8-d230-cycle/s8_cycle.py` is a one-shot artifact for a different SHA and should never be rerun, nor should anyone edit the installed immutable release or re-stage `80f22`.

## Separate root handoff after review/merge

The new root-only cycle helper itself must be fetched from its **future exact merged Git SHA** into a **new 0700 root-owned directory** with separately verified script SHA256. Run its `--preflight` first, and only if PASS run `--run`. Failure is STOP; report stage categories and do not weaken broker response-size, public-endpoint/peer UID, or BS network isolation.

Pseudocode (**placeholders deliberately unexecutable until merge**):

```bash
sudo bash -lc 'set -euo pipefail; R=/home/bottrade-spot-sync; C=<EXACT_REVIEWED_MERGE_SHA>; D=/root/.spot-s8-80f-bs-cycle; P="$D/s8_cycle.py"; test ! -e "$D"; git -c safe.directory="$R" -C "$R" fetch origin refs/heads/main; git -c safe.directory="$R" -C "$R" merge-base --is-ancestor "$C" FETCH_HEAD; install -d -o root -g root -m 0700 "$D"; git -c safe.directory="$R" -C "$R" show "$C:scripts/ops/spot_v4_s8_80f_bs_broker_cycle_v1.py" > "$P"; chmod 0600 "$P"; printf "%s  %s\n" <EXACT_OPERATOR_SHA256> "$P" | sha256sum -c -; /usr/bin/python3 -I -B "$P" --preflight; /usr/bin/python3 -I -B "$P" --run'
```

## Exit criteria

**PASS candidate data plane requires** Pure=PASS, Fresh=PASS, broker healthy and both client/transport hash pins intact. Separately inspect natural downstream receipts and canonical READY identity; partial candidate cycle may not trigger promotion. PAPER entry, notifier, full Stage/L3/L4 continuity and BE/LIVE trade execution **remain NO-GO**. A repeat cycle would require a new reviewed protocol, not silent retry.

## 2026-10-12 final PR source review — correction before merge

PR #1160 was reviewed against the existing rollback-only-on-error source. A material post-success cleanup gap was found: the two temporary candidate pointer overrides remained after an otherwise PASS result. This contradicted the scoped one-cycle promise and could affect subsequent candidate starts. **It has been repaired on the PR branch before any runtime cycle**, using one unconditional `finally` path for SUCCESS, PARTIAL, and FAIL_CLOSED. Cleanup demands both old effective pointers, unchanged PAPER pointer, absence of operator drop-ins and guard, all five candidate services inactive/disabled, and 3/3 legacy timers active/enabled.

Added offline behavioral regression cases execute synthetic PASS, PARTIAL, and FAIL_CLOSED transactions against real temporary drop-in files and simulated systemctl, asserting broker quiescence, daemon reload, pointer restoration and clean directory removal. Exact VPS branch test result: **14/14 scoped operator tests PASS**, no root and no systemd mutations. Historical 227/227 results remain historical evidence; the entire test suite was deliberately **not** repeated solely to count identical cases.

**Review/merge gate:** The GitHub connector previously rejected merging this root orchestration PR. Do not bypass that restriction with SSH, `gh pr merge`, direct `main` ref writes or another tool. Leave PR #1160 open for an authorized official GitHub review and merge; inspect the eventual final merge SHA and pin the helper SHA256 only AFTER it is merged. Until then, do not give a runnable root activation command and do not run BS/PAPER/Telegram/BE/LIVE. Stage source `80f22e9a` remains immutable and installed; no restage needed.

## Final merged operator identity and guarded root handoff (2026-10-12)

PR #1160 is **MERGED**, exact Git merge SHA `47cffbcccbe35f737d161ef44a46f4be3dfdac56`, confirmed through GitHub and VPS `origin/main`. Only three reviewed files changed: this runbook, root BS-only helper, tests. Latest focused behavioral tests = **14/14 PASS**; prior broad regression 227/227 is historical evidence and was not unnecessarily rerun.

Independently verified via nonroot SentinelX `git show` from the exact merged Git object:
- `scripts/ops/spot_v4_s8_80f_bs_broker_cycle_v1.py` SHA256 `a6237d7a41c59b70fde3ad573f6244b4ee73260c21c780ad6b711194bab6f2c0`, Git blob SHA1 `b322c1e48d116ba458798702b48ad591e7b609eb`.
- Immutable BS runtime source `80f22e9ab00776d017f25d38b360307877e691f1` remains pre-staged, owned by root. **Do not stage it again**.
- BS unit pointer `1dfe2c311d9a24af351d9370028224529be1340f`; public BS broker `3b433d6758c152d1a01166e0ae2fd08971e51303`; PAPER `51f13dc2d670b1c47974a1bd7d33e6bdf897aa46`. All S8 candidates inactive and disabled; original three Spot timers active/enabled; both new drop-ins absent; PAPER guard absent.

True-root handoff: fetch the operator from the **exact merged SHA** in a *new* root 0700 directory, sha256-check it, run `--preflight` and only on PASS run `--run` ONCE. Never reuse historical d230 one-shot root script. Copy this complete operator into the VPS root terminal:

```bash
sudo bash -lc '
set -euo pipefail
R=/home/bottrade-spot-sync
C=47cffbcccbe35f737d161ef44a46f4be3dfdac56
H=a6237d7a41c59b70fde3ad573f6244b4ee73260c21c780ad6b711194bab6f2c0
D=/root/.spot-s8-80f-bs-cycle-47cffb
P="$D/s8_cycle.py"
test ! -e "$D"
git -c safe.directory="$R" -C "$R" fetch --no-tags origin refs/heads/main
test "$(git -c safe.directory="$R" -C "$R" cat-file -t "$C")" = commit
git -c safe.directory="$R" -C "$R" merge-base --is-ancestor "$C" FETCH_HEAD
install -d -o root -g root -m 0700 "$D"
git -c safe.directory="$R" -C "$R" show "$C:scripts/ops/spot_v4_s8_80f_bs_broker_cycle_v1.py" > "$P"
chmod 0600 "$P"
printf "%s  %s\n" "$H" "$P" | sha256sum -c -
/usr/bin/python3 -I -B "$P" --preflight
/usr/bin/python3 -I -B "$P" --run
'
```

Expected preflight `PASS`, then precisely one natural BS-only cycle. On `BLOCKED_*`, STOP; do not bypass and do not rerun the one-shot operator. On PASS or partial, still validate real Pure/Fresh/Opportunity/Market Context/Generation/Qualification receipts and canonical READY independently. The helper uses unconditional cleanup on success and failure to restore effective prior pointers, stop market broker/transient, keep all candidates disabled and legacy timers active. A `cycle_exit=0` alone does not prove PASS or READY.

**Still unverified:** new immutable natural BS cycle, READY admission, combined Chat C L3/L4 integration, Telegram journal, PAPER continuity and cutover. PAPER/Telegram/BE/LIVE remains NO. This document is a pre-run instruction, not a runtime success receipt.

## 2026-10-12 actual first root cycle — BLOCKED_TimeoutExpired

The authorized root command fetched operator from merged SHA `47cffbcccbe35f737d161ef44a46f4be3dfdac56`, with operator SHA256 `a6237d7a41c59b70fde3ad573f6244b4ee73260c21c780ad6b711194bab6f2c0`; its integrity check returned OK and `--preflight` returned `PASS`, target source SHA `80f22e9ab00776d017f25d38b360307877e691f1`. The subsequent **one** `--run` returned `{"result":"BLOCKED_TimeoutExpired","paper_cutover":"NO","be_live_change":"NO"}`. It did NOT emit a stage receipt or a verified Pure/Fresh result.

Immediate independent nonroot SentinelX readback at 2026-10-12 10:57 UTC proved the exception cleanup had returned the effective BS pointer to `1dfe2c311d9a24af351d9370028224529be1340f` and public BS broker to `3b433d6758c152d1a01166e0ae2fd08971e51303`, while PAPER remained `51f13dc2d670b1c47974a1bd7d33e6bdf897aa46`. All five candidate services are inactive/disabled; both temporary 50/30 drop-ins are ABSENT; the BS Unix broker socket is absent; no `spot-s8-80f-bs-once-*` transient units were listed; 3/3 legacy Spot timers remain active/enabled; root PAPER guard absent; staged immutable BS source unchanged.

**Inference boundary:** the operator's Python code can raise `subprocess.TimeoutExpired` from a bounded `run()` call (systemd helpers at 30 seconds or the `systemd-run --wait --collect --pipe` child at `MAX_SECONDS+45 = 405 seconds`). The broad outer exception handler deliberately reports only `BLOCKED_TimeoutExpired`, losing which command timed out. Consequently neither the actual timed-out subprocess, its elapsed time, child completion status, nor per-stage Pure/Fresh outcomes can be established from that JSON alone. The reviewable system journal and root-owned Pure/Fresh summaries were NOT accessible to the nonroot SentinelX agent (`journalctl` permissions denied, BS state owned by `spotv4bs`). Do not infer the prior oversized exchangeInfo defect has recurred; do not claim it was resolved in runtime either.

**HOLD / NO RETRY:** the once-only operator has been invoked. It must NOT be run again, whether or not its cleanup succeeded. First run a separate user-executed *root read-only* journal-and-summary inspection; do not change root privileges of SentinelX or ownership/modes of BS data. Only after obtaining causal timeout evidence should a reviewed new exact-source operator/cycle be considered. No automatic PAPER/Telegram/BE/LIVE/legacy timer changes are authorized.

## 2026-10-12 root diagnostic attachment — timestamp normalization correction

A later user-supplied root diagnostic attachment (`Pasted text(20261012-110336).txt`) was inspected. It showed stale root-owned Pure `latest_summary.json` modification at **2026-10-12 09:08:46 UTC**, status `FAIL_CLOSED_NATIVE_DISCOVERY_REFRESH`, and stale Fresh `latest_summary.json` modification at **09:08:57 UTC**, status `FAIL_CLOSED_REFRESH` with traceback rooted in old immutable `d23038e1...` and `exchangeInfo` broker rejection. These **are NOT receipts from the new `80f22e9a...` timed-out one-shot**, and cannot prove whether its bounded exchangeInfo fix worked. Old root attachment broker journal shows `spot-s8-public-market-bs.service` started **09:08:27 UTC** and stopped **09:09:00 UTC** (33.382-second wall time); this alone does not establish which subprocess raised `TimeoutExpired`.

**Critical diagnostic bug:** independent SentinelX `date -u` and `date` confirm VPS journal/system timezone **UTC+02:00**, not UTC. Previous root command used unqualified `--since '2026-10-12 10:30:00'` and `--until '2026-10-12 11:10:00'`; `journalctl` interpreted those in VPS local UTC+02, unintentionally covering **08:30–09:10 UTC**, and therefore returned earlier d230 evidence plus noisy unrelated `svpsa-review-demo-agent.service` failures. The option `--utc` controls timestamp rendering, not necessarily parsing of the since/until arguments. Do not reuse that command or mistake its output for the 80f cycle.

**Revised read-only root diagnostic** is explicitly pinned to UTC parsing with `TZ=UTC`; the broader 10:00–11:20 UTC window covers the later BS-only attempt. Bound each query with `-n`, separate exact broker service journal from unit wildcard and BS stage receipt messages, and do not include generic `Failed with result` which falsely matches unrelated host services:

```bash
sudo env TZ=UTC bash -c '
set -u
echo "UTC_NOW=$(date -u +%FT%TZ)"
echo "VPS_LOCAL_NOW=$(date +%FT%T%z)"
echo "== BROKER_80F_WINDOW =="
journalctl --utc --since "2026-10-12 10:00:00" --until "2026-10-12 11:20:00" -u spot-s8-public-market-bs.service -o short-iso --no-pager -n 70
echo "== 80F_TRANSIENT_UNIT =="
journalctl --utc --since "2026-10-12 10:00:00" --until "2026-10-12 11:20:00" -u "spot-s8-80f-bs-once-*" -o short-iso --no-pager -n 90
echo "== EXACT_S8_TRANSIENT_AND_STAGES =="
journalctl --utc --since "2026-10-12 10:00:00" --until "2026-10-12 11:20:00" --grep="spot-s8-80f-bs-once|BS_PURE_DISCOVERY_SIDECAR|BS_FRESH_ROTATION_SIDECAR|UNIFIED_OPPORTUNITY_SIDECAR|UNIFIED_MARKET_CONTEXT_SIDECAR|UNIFIED_GENERATION_REQUALIFICATION_SIDECAR|FINAL_QUALIFICATION_SIDECAR" -o short-iso --no-pager -n 75
echo "== EXISTING_OPERATOR_ONLY =="
stat -c "%y %n" /root/.spot-s8-80f-bs-cycle-47cffb/s8_cycle.py
'
```

The root output may contain research data and exchange names; review it before publicly sharing. Redact secrets if any. Running this command does **not** install a unit, change Git or state, enable PAPER, restart timers, or rerun an immutable one-shot. Next analytic gate is to identify from UTC-correct logs whether the 30-second subprocess helper or the `systemd-run --wait` subprocess (405-second bound) timed out. The actual exception command remains **UNVERIFIED** until then. Candidate cleanup was independently proven PASS, and no retry is authorized.
