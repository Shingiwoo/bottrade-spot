# S8 isolated BS — Fresh Rotation source pin and Pure Discovery rc2 triage (2026-10-12)

**Scope:** Chat B source-only, S8 BS candidate. No mutation of staged immutable release, root systemd, LIVE, BE, PAPER, Telegram, legacy writers, or timers. Not a PAPER cutover approval.

## Proven live root receipts

Root operator `/root/.spot-s8-bs-1dfe/s8_bs_cycle.py --run` preflight PASS, `cycle_exit=0`, exact candidate BS pointer release `1dfe2c311d9a24af351d9370028224529be1340f`; units remain disabled/inactive and market-only broker stops after transient. PAPER still pinned `51f13dc2d670b1c47974a1bd7d33e6bdf897aa46`, no root PAPER guard.

The BS sidecars **did not pass**:
- Pure Discovery: `FAIL_CLOSED_NATIVE_DISCOVERY_REFRESH`, wrapper `scanner_returncode=2`; all three Pure source Git blob parity checks true; `tracker_age_minutes_before=None`.
- Fresh Rotation: `FAIL_CLOSED_CLIENT_BLOB_MISMATCH`, not a missing source timestamp.
- All downstream Unified stages skipped due upstream failure. No causal READY ID evidence. An earlier operator helper mislabeled this as `WAIT_NATURAL_EVENT`; corrected in separate PR #1152 source only. `cycle_exit=0` is **not** full pipeline success.

## Fresh Rotation precise source mismatch and targeted correction

`scripts/spot_v4_bs_fresh_rotation_refresh_v1.py` originally pinned legacy `EXPECTED_CLIENT_BLOB=b854d9364525b095bf88fa4557958aec87af88ed`. The S8 immutable-release `screener_v33/client.py` has Git blob `acb3eddacfddd979abfa72b2be1c02caa05044d0` (same verified via independent Git commit `1dfe` and VPS `git hash-object`). This client contains the S8 opt-in UDS market-only public data routing and bans direct HTTP sessions for candidates. The legacy pin is **not** a valid provenance target for S8. Scanner hash `97a2c25e3127bb5ca6408568ba994b85a6cdf77e` already matches.

This PR adds `S8_EXPECTED_CLIENT_BLOB` and `DEFAULT_EXPECTED_CLIENT_BLOB` selected **only when** `SPOT_V4_S8_TRUSTED_CODE_ROOT` is present; retains `EXPECTED_CLIENT_BLOB` and its legacy default unchanged. Both scanner and client still fail closed when source blobs differ from the mode-specific exact pin; `run()` and CLI agree. No scanner/public API semantics, broker, service unit, network policy, READY promotion, or legacy production behavior is changed.

**Bounded VPS test:** latest frozen-source copies in temporary workspace; tests `tests/test_spot_v4_bs_fresh_rotation_refresh_v1.py` and `tests/ops/test_spot_v4_s8_fresh_rotation_state_paths_v1.py` under immutable release venv Python 3.14: **12/12 PASS**. Temporary files deleted; staged release and runtime not altered.

This source update must first enter a **new reviewed, separately staged immutable release** with all blob parity/build contracts; **never patch the root-owned `1dfe` release in place** and never point S8 unit at a mutable source checkout. The root original helper SHA does not encompass this change. No new S8 cycle was run against this branch.

## Pure Discovery: exact next information required

`scanner_returncode=2` here means the nested `run_spot_v4_discovery_rc1.sh` returned nonzero. The Pure wrapper redirects the scanner's detailed output to BS-owned `logs/discovery_stream.log` and/or `logs/discovery_*.log`. Source parity passing only rules out the three pin mismatches; it **does not** identify the cause of rc2. `tracker_age_minutes_before=None` may mean missing native completion timestamp, not a determination about API access. Do not loosen `PrivateNetwork`, AF_UNIX-only, public broker peer UID, root release hashes, or live order guard.

Read-only root diagnosis. Check the native scanner log referenced by `state/discovery_status.json` **and** the launcher stream. Both are inside the BS-owned root, and neither is readable by SentinelX UID994. No service changes or new scanner execution:

```bash
sudo /usr/bin/python3 -I -B - <<'PY'
import json, re
from collections import deque
from pathlib import Path

root = Path("/var/lib/bottrade-spot-s8/bs")
def safe(s):
    return re.sub(
        r"(?i)((?:api[_-]?key|secret|token|authorization|password)\s*[:=]\s*)[^,;\s]+",
        r"\1[REDACTED]", str(s)
    )[:240]

summ = root / "research/spot_v4_bs_pure_discovery_refresh_v1/latest_summary.json"
native = root / "state/discovery_status.json"
j = json.loads(summ.read_text()) if summ.is_file() else {}
n = json.loads(native.read_text()) if native.is_file() else {}
for tag, row in (("PURE", j), ("NATIVE", n)):
    print(tag, {k: safe(row[k]) for k in (
        "status", "scanner_returncode", "cycle_status",
        "exit_code", "tracker_age_minutes_before", "log_path"
    ) if k in row})
for key in ("scanner_stderr_tail", "scanner_stdout_tail"):
    val = str(j.get(key) or "")
    print(key, "PRESENT", bool(val))
    for line in val.splitlines()[-5:]:
        if re.search(r"ERROR|FAIL|FATAL|Exception|returncode", line, re.I):
            print("WRAPPER_ERROR", safe(line))
paths = [root / "logs/discovery_stream.log"]
if n.get("log_path"):
    paths.append(Path(n["log_path"]))
for p in dict.fromkeys(paths):
    if not p.resolve().is_relative_to(root.resolve()) or not p.is_file():
        print("LOG_UNAVAILABLE", p.name)
        continue
    with p.open(errors="replace") as stream:
        last_lines = deque(stream, maxlen=250)
    hits = [line for line in last_lines
            if re.search(r"ERROR|FAIL|FATAL|Traceback|Exception|Permission|ModuleNotFound|SOCKET|S8_|Broker", line, re.I)]
    print("LOG", p.name, "MATCHES", len(hits))
    for line in hits[-16:]:
        print("LOG_ERROR", safe(line))
PY
```

If redacted scanner log confirms a particular root cause, change only the necessary S8 source contract on a reviewed branch, test the isolated path, and update Git docs. Do not infer the cause from `rc=2` alone.

## External API boundary verification

Official Binance documentation continues to distinguish public GET Spot market endpoints `/api/v3/exchangeInfo`, `/api/v3/ticker/24hr`, and `/api/v3/klines` from order endpoints. The new source-pin guard does not change these calls: https://developers.binance.com/en/docs/products/spot/rest-api and https://github.com/binance/binance-spot-api-docs/blob/master/faqs/market_data_only.md.

## Pending gates

1. Obtain bounded root diagnostic of the Pure native scanner error.
2. Resolve Pure root cause separately with reviewed source and isolated regression.
3. Stage and validate a new immutable exact Git SHA including S8 Fresh Rotation pin correction and any reviewed Pure correction.
4. Run one new BS-only transient cycle after root preflight and provenance checks. Verify Discovery → Opportunity → Market Context → Generation → Qualification and independently validate any naturally emitted READY; absence of candidates is not a fabricated READY.
5. Defer shared PAPER cutover until L3/L4 SHA reconciliation, notifier journal readiness, and independent authority approval. BE/LIVE unchanged.
