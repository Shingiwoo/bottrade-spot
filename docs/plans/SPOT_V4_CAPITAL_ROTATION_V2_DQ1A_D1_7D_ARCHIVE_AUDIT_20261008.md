# Capital Rotation V2 — DQ1A Archive D1/7D Producer/Freshness Audit

Date: 2026-10-08 (WIB). One bounded PR; READ_ONLY forensic; no source runtime changes.
Base main: fbc7ad568c065b2fa869fa0f43c063835661fcd3 (E5B PR #990 merged).
Status: BLOCKED_WAIT_OPERATOR_READ_ACCESS — consumer semantics verified, producer root cause NOT established.

## 1. Reconciled source and consumer

- Consumer: screener_v33/spot_v4/capital_rotation_daily_return_cache_v1.py (schema 1.0.0).
- Runner: scripts/spot_v4_capital_rotation_shadow_v1.py reads shared normalized archive by read_closed_daily_returns_7d(data_root, active symbols plus BTCUSDT, evaluated_at); writes daily_return_cache.json to research root in the newer source.
- Archive path contract: /mnt/bottrade-data/market/binance/spot/capital_rotation_v1/normalized/1d/{SYMBOL}/{SYMBOL}-1d-YYYY-MM.csv.gz.
- Reader uses UTC close_time_ms <= evaluation time, positive finite close, latest cutoff, eight consecutive UTC daily closes (latest through latest minus 7 days), and source age <= 36 h.
- Valid evidence => AVAILABLE and return_7d_pct; stale => STALE_REJECTED with null; missing => MISSING/null; noncontiguous => INSUFFICIENT_CONTIGUOUS_HISTORY/null. Do not substitute 24H or zero.
- Existing history backfill entrypoint: scripts/spot_v4_capital_rotation_backfill_v1.py. It defaults --archive-end to the prior UTC day WHEN INVOKED, supports idempotent per-symbol manifests, intervals and REST tail. A default argument is NOT proof that any daily scheduler runs.
- Separate H2.3 source scripts exist for shared normalized archives; producer ownership for this Capital Rotation D1 directory cannot be confirmed without control manifests, scheduler provenance, or current archive contents.

## 2. Source-quality baseline and observed runtime

Frozen E4 snapshot at 2026-10-08T00:57:00Z (from previous audited handoff): 390 taxonomy-eligible, 7D valid 0/390; 405/405 archive rows reported stale in E2 prior evaluation; archived last D1 close reported 2026-10-05T23:59:59Z in examples. This is PREVIOUS FROZEN EVIDENCE, not independently measured live now.
SentinelX read-only audit around 2026-10-08T03:38Z on vmi3305168: current remote main fbc7ad568c065b2fa869fa0f43c063835661fcd3; running UI sector_map still lacks E4 alt-universe and E5B small-N fields, i.e. E4/E5B runtime NOT CUTOVER. Existing deploy receipt dated 2026-10-06 reports SHA 66dcdae53a985991277a5a367ebf66f4fad1022b.
Latest runtime research root /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_capital_rotation_v1/ contains no daily_return_cache.json. The older production runner may not materialize this file; its absence does NOT prove archive producer failure or zero D1 data.
SentinelX systemctl list-timers --all read-only filter did not expose an obvious capital-rotation D1 archive refresh timer. This cannot rule out root crontab, custom orchestration, external producer or a timer with unrelated naming.
SentinelX fileOps list on /mnt/bottrade-data/market/binance/spot/capital_rotation_v1/normalized/1d returned path_not_allowed. No archive candle file, producer log, manifest or retention trace was opened. Do not bypass allowlist or infer file freshness from directory metadata.

## 3. Hypotheses — NOT verified root cause

Potential A: historical backfill was completed only through October 5 and has no active daily tail/scheduler. Potential B: archive producer runs but output not refreshed, because upstream data is late or job fails/resource-guards; potential C: different archive location or data-cohort mismatch; potential D: producer has fresh data but consumer/runtime cannot see it. These alternatives require authorized read evidence.
Do NOT loosen <=36h freshness, do NOT fabricate eight contiguous closes, do NOT declare 7D now AVAILABLE, and do NOT start a new collector.

## 4. Required operator read-only evidence (before DQ1B)

With explicit operator approval, allow a least-privilege READ-ONLY inspection of archive *metadata and sample closing timestamps*, or have the VPS operator capture it using a one-time local root read-only diagnostic. Required: real latest D1 close cutoff for BTCUSDT/ETHUSDT and representative eligible alt symbols; distribution of latest_cutoff across eligible symbols; per-symbol 8-close continuity; last producer/scheduler run, job exit, manifest, archive_end and retention policy. Compare archive newest cutoffs vs the current UTC time and <=36h rule.
Operator may run this minimal metadata-only command on VPS (does not mutate files, does not expose prices/credentials):

```bash
sudo python3 - <<'PY'
from datetime import datetime, timezone
from pathlib import Path
from collections import Counter
import csv, gzip
root=Path('/mnt/bottrade-data/market/binance/spot/capital_rotation_v1/normalized/1d')
now=datetime.now(timezone.utc)
print('UTC',now.isoformat())
for sym in ('BTCUSDT','ETHUSDT','ONEUSDT','LSKUSDT'):
    paths=sorted((root/sym).glob(f'{sym}-1d-*.csv.gz'))
    if not paths: print(sym,'NO_FILES'); continue
    dates=set()
    for f in paths[-2:]:
        try:
            with gzip.open(f,'rt',newline='') as stream:
                for row in csv.DictReader(stream):
                    dates.add(int(row['close_time_ms']))
        except Exception as exc: print(sym,'READ_ERROR',type(exc).__name__)
    if not dates: print(sym,'NO_VALID_CUTOFF'); continue
    latest=max(dates)
    age=(now.timestamp()*1000-latest)/1000
    print(sym,'latest_closed_bar_utc=',datetime.fromtimestamp(latest/1000,timezone.utc).isoformat(),
          'age_seconds=',round(age,1),
          'has_8_consecutive_daily_closes=',all(latest-i*86400000 in dates for i in range(8)))
PY
```

The operator should separately inspect `systemctl list-timers --all`, appropriate existing systemd service unit or root crontab and latest producer logs without copying API keys or secrets. No new sentinelx allowlist or elevated agent permissions are authorized by this PR.

## 5. Tests, governance, stop condition

- Read-only source test exact Git main SHA fbc7ad568c065b2fa869fa0f43c063835661fcd3.
- Isolated temporary Git clone, temporary pytest and copied daily-return-cache module; three tests: completed closed-bar acceptance, stale rejection, and missing/non-contiguous null => 3 PASS / 0 FAIL.
- Full regression: NOT_RUN. No direct archive replay, no fresh 7D coverage acceptance, no deployment or root command.
- SAME_INPUT_PARITY: NOT_APPLICABLE_DOCS_ONLY; scoring/sector_state/downstream source unmodified.
- DECISION_AUTHORITY=NONE; EXECUTION_EFFECT=NONE.
- READY/PAPER/TELEGRAM/BE/LIVE_ORDER_MUTATION=NO; PRODUCTION_RUNTIME_MUTATION=NO; NEW_COLLECTOR=NO.
- No lookahead constraint preserved; no source edits; rollback Git revert this docs-only merge SHA.
- DQ1A verdict: PARTIAL_AUDIT_BLOCKED_ARCHIVE_ACCESS; do not call root cause confirmed.
- Next action: obtain authorized metadata-only archive + scheduling evidence. Only THEN DQ1B one bounded existing-producer repair PR, not before.


## Follow-up DQ1A-OPS — operator evidence acquisition (2026-10-08)

A separate read-only operator probe now exists at
`scripts/spot_v4_capital_rotation_dq1a_operator_audit_v1.py`, with
synthetic acceptance in
`tests/test_spot_v4_capital_rotation_dq1a_operator_audit_v1.py`.
Run only from the operator's authorized SSH terminal; it prints metadata
and scheduler hints but does not alter data or permissions.
Pinned-SHA usage and interpretation are documented at
`docs/plans/SPOT_V4_CAPITAL_ROTATION_V2_DQ1A_OPERATOR_READONLY_DIAGNOSTIC_20261008.md`.
This does not resolve the DQ1A archive-access/root-cause blocker until
operator output is obtained and reconciled. DQ1B remains prohibited.
