#!/usr/bin/env python3
from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import tempfile

from screener_v33.spot_v4.unified_opportunity_v1 import (
    DEFAULT_REENTRY_RESET_HOURS,
    MODEL,
    SCHEMA_VERSION,
    build_registry,
    classify_changes,
)

DEFAULT_PURE = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_bs_pure_discovery_refresh_v1/latest.json"
)
DEFAULT_FRESH = Path("/home/market-intelligence-research/fresh_rotation_top10_latest.json")
DEFAULT_FAST_STRENGTH = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_fast_strength_ingress_v1/latest.json")
DEFAULT_STATE_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_unified_opportunity_v1")


def _read_last_jsonl(path: Path) -> dict:
    """Read the newest valid JSONL row with bounded tail I/O.

    The scheduler ledger is append-only and may be observed while its newest
    line is still being written.  A partial tail line is therefore skipped in
    favor of the newest complete/valid JSON object.
    """
    with path.open("rb") as handle:
        handle.seek(0, os.SEEK_END)
        position = handle.tell()
        if position <= 0:
            raise ValueError("PURE_BS_LEDGER_EMPTY")
        buffer = b""
        while True:
            step = min(65536, position)
            position -= step
            handle.seek(position)
            buffer = handle.read(step) + buffer
            lines = buffer.splitlines()
            # If we have not reached BOF, the first line may itself be a
            # fragment from the middle of a prior record.
            candidates = lines if position == 0 else lines[1:]
            for raw in reversed(candidates):
                if not raw.strip():
                    continue
                try:
                    value = json.loads(raw.decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError):
                    continue
                if isinstance(value, dict):
                    return value
            if position == 0:
                break
    raise ValueError("PURE_BS_LEDGER_NO_VALID_JSON")


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _atomic_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as tmp:
        json.dump(payload, tmp, indent=2, sort_keys=True)
        tmp.write("\n")
        temp = Path(tmp.name)
    os.replace(temp, path)
    path.chmod(0o644)


def _append_events(path: Path, events: list[dict]) -> None:
    if not events:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        for event in events:
            handle.write(json.dumps(event, sort_keys=True, separators=(",", ":")) + "\n")
    path.chmod(0o644)


def _publish_stage_cycle_diagnostics(state_root: Path, status: dict) -> dict:
    """Existing Stage owner: one overwritten non-sensitive cycle receipt.

    This never creates Stage transitions or adds an autonomous producer.
    All structured fields are a strict allowlist of operational counters.
    """
    payload = {
        "model": "SPOT_V4_STAGE_RECEIPT_CYCLE_DIAGNOSTICS_V1",
        "schema_version": "1.0.0",
        "evaluated_at": str(status.get("evaluated_at") or ""),
        "status": str(status.get("status") or "UNKNOWN"),
        "reason": str(status.get("reason") or "")[:96],
        "checked": int(status.get("checked") or 0),
        "receipts_appended": int(status.get("receipts_appended") or 0),
        "blocker_counts": {
            str(k)[:96]: int(v)
            for k, v in sorted((status.get("blocker_counts") or {}).items())
        },
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "stage_carryover_authorized": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "be_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
    }
    # The original whitelist otherwise silently dropped native opt-in
    # counters, making a real no-signal cycle indistinguishable from
    # a disabled native writer. Do not add these fields by default.
    if status.get("native_watch_enabled") is True:
        native_checked = status.get("native_watch_checked")
        native_appended = status.get("native_watch_appended")
        if (type(native_checked) is not int or type(native_appended) is not int
            or native_checked < 0 or native_checked > payload["checked"]
            or native_appended < 0 or native_appended > native_checked):
            raise ValueError("NATIVE_WATCH_DIAGNOSTIC_COUNTERS_INVALID")
        native_blockers = status.get("native_watch_blocker_counts") or {}
        native_segments = status.get("native_watch_segment_count", 0)
        if (not isinstance(native_blockers, dict)
            or len(native_blockers) > 16
            or any(not isinstance(key, str) or not key or len(key) > 96
                   or type(value) is not int or value < 0
                   for key, value in native_blockers.items())):
            raise ValueError("NATIVE_WATCH_DIAGNOSTIC_BLOCKERS_INVALID")
        if type(native_segments) is not int or native_segments < 0:
            raise ValueError("NATIVE_WATCH_DIAGNOSTIC_COUNTERS_INVALID")
        payload.update({
            "native_watch_enabled": True,
            "native_watch_checked": native_checked,
            "native_watch_appended": native_appended,
            "native_watch_blocker_counts": dict(sorted(native_blockers.items())),
            "native_watch_segment_count": native_segments,
        })
    if state_root.is_symlink() or not state_root.is_dir():
        raise OSError("UNTRUSTED_STAGE_OWNER_STATE_ROOT")
    output = state_root / "stage_provenance_cycle_diagnostics.json"
    if output.is_symlink() or (output.exists() and not output.is_file()):
        raise OSError("UNTRUSTED_STAGE_DIAGNOSTICS_PATH")
    _atomic_json(output, payload)
    return payload


S8_NATIVE_STAGE_COHORT_MIN = 5
S8_NATIVE_STAGE_COHORT_MAX = 8
S8_NATIVE_STAGE_TARGET_CYCLES = 12


def _select_bounded_stage_cohort(eligible, generation_rows, now, *, emit_native):
    """Bounded existing-owner Stage sampling sized to the 1H event window.

    Legacy Stage-only behavior remains exactly five rows. S8 Native WATCH uses
    the minimum 5-8 rows needed to revisit active-Generation and other current
    Opportunities within roughly twelve five-minute cycles when the cohort
    size permits. This changes scheduling only; no Stage/Generation/READY
    admission rule changes and no second scanner/service/timer is introduced.
    """
    if not eligible:
        return []
    tick = int(now.timestamp()) // 300
    if not emit_native:
        start = tick % len(eligible)
        return (eligible[start:] + eligible[:start])[:5]

    active = []
    other = []
    for item in eligible:
        oid, row = item
        parent = generation_rows.get(oid) or {}
        child = parent.get("generation")
        if (parent.get("generation_alive") is True
                and isinstance(child, dict)
                and child.get("status") == "ACTIVE_RESEARCH"
                and isinstance(child.get("generation_id"), str)
                and child["generation_id"].startswith("UG-")
                and parent.get("symbol") == row.get("symbol")):
            active.append(item)
        else:
            other.append(item)

    def needed(size):
        if size <= 0:
            return 0
        return (size + S8_NATIVE_STAGE_TARGET_CYCLES - 1) // S8_NATIVE_STAGE_TARGET_CYCLES

    if active and other:
        live_take = max(1, needed(len(active)))
        other_take = max(1, needed(len(other)))
        cap = min(
            S8_NATIVE_STAGE_COHORT_MAX,
            max(S8_NATIVE_STAGE_COHORT_MIN, live_take + other_take),
        )
        # Fill spare slots where they reduce the longest revisit interval.
        while live_take + other_take < cap:
            live_ratio = len(active) / live_take if live_take < len(active) else -1
            other_ratio = len(other) / other_take if other_take < len(other) else -1
            if live_ratio >= other_ratio and live_take < len(active):
                live_take += 1
            elif other_take < len(other):
                other_take += 1
            elif live_take < len(active):
                live_take += 1
            else:
                break
    elif active:
        cap = min(
            S8_NATIVE_STAGE_COHORT_MAX,
            max(S8_NATIVE_STAGE_COHORT_MIN, needed(len(active))),
        )
        live_take = min(cap, len(active))
        other_take = 0
    else:
        cap = min(
            S8_NATIVE_STAGE_COHORT_MAX,
            max(S8_NATIVE_STAGE_COHORT_MIN, needed(len(other))),
        )
        live_take = 0
        other_take = min(cap, len(other))

    def rotating(pool, amount):
        if not pool or not amount:
            return []
        start = (tick * amount) % len(pool)
        return (pool[start:] + pool[:start])[:amount]

    return rotating(active, live_take) + rotating(other, other_take)


def _record_stage_receipts(args, *, _test_evaluated_at=None) -> int:
    """Existing Opportunity owner research ledger, called AFTER Phase4.

    A positive Stage is appended only after exact causal packet checks.
    Crash retry is idempotent: the ledger itself is the authoritative
    previous state and every append is synchronized/fsynced.
    """
    from datetime import datetime, timezone
    from contextlib import contextmanager
    from screener_v33.client import BinancePublicClient
    from screener_v33.spot_v4.native_htf_structure_v1 import (
        build_native_htf_structure, build_fast_15m_pattern_evidence_v1,
    )
    from screener_v33.spot_v4.native_pattern_lane_watch_source_v1 import (
        build_native_pattern_lane_watch_source_v1,
    )
    from screener_v33.spot_v4.unified_opportunity_v1 import build_stage_provenance_receipt_v1
    from screener_v33.spot_v4.native_watch_ledger_rotation_v1 import (
        PREFIX as NATIVE_SEGMENT_PREFIX, append_native_receipt,
    )

    root = args.state_root
    research = root.parent
    names = {
        "opportunity": root / "latest.json",
        "market_context": research / "spot_v4_unified_market_context_v1" / "latest.json",
        "phase3": research / "spot_v4_unified_invalidation_research_v1" / "latest.json",
        "generation": research / "spot_v4_unified_generation_requalification_v1" / "latest.json",
    }
    def native_segment_count():
        """Count sealed segments by name only; never reads their contents."""
        try:
            return sum(1 for item in root.iterdir()
                       if item.name.startswith(NATIVE_SEGMENT_PREFIX)
                       and not item.is_symlink())
        except OSError:
            return 0
    def hold_capacity(reason="NATIVE_LEDGER_SEGMENT_LIMIT_REACHED", checked=0):
        """Capacity exhaustion is a HOLD: healthy ledger, no room to append.

        `checked` and native_watch_segment_count carry real values so a HOLD is
        verifiable against the same cycle instead of hardcoded zeros.
        """
        blockers={"NATIVE_LEDGER_ARCHIVE_SEGMENT_LIMIT":1}
        status = {
            "status": "HOLD_NATIVE_LEDGER_CAPACITY", "reason": reason,
            "evaluated_at": datetime.now(timezone.utc).isoformat(),
            "checked": int(checked),
            "receipts_appended": 0, "blocker_counts": dict(blockers),
            "native_watch_enabled": True,
            "native_watch_checked": int(checked),
            "native_watch_appended": 0,
            "native_watch_blocker_counts": dict(blockers),
            "native_watch_segment_count": native_segment_count(),
            "stage_carryover_authorized": False,
            "execution_effect": "NONE",
            "ready_mutation": False, "paper_mutation": False,
            "be_mutation": False, "live_order_change": False,
        }
        try:
            _publish_stage_cycle_diagnostics(root, status)
        except OSError:
            pass
        return status
    def wait(reason):
        status = {
            "status": "WAIT_SOURCE_PROVENANCE", "reason": reason,
            "evaluated_at": datetime.now(timezone.utc).isoformat(),
            "receipts_appended": 0, "execution_effect": "NONE",
            "ready_mutation": False, "paper_mutation": False,
            "be_mutation": False, "live_order_change": False,
        }
        try:
            _publish_stage_cycle_diagnostics(root, status)
        except OSError:
            # An untrusted/unwritable Stage root must never redirect writes.
            # The original fail-closed stdout result remains authoritative.
            pass
        return status
    try:
        snapshots = {k: _read_json(p) for k, p in names.items()}
    except (OSError, ValueError, TypeError):
        print(json.dumps(wait("ORIGINAL_SOURCE_SNAPSHOT_MISSING"),sort_keys=True))
        return 0
    states = snapshots
    if any(states[k].get("model") != m for k, m in (
        ("opportunity", "SPOT_V4_UNIFIED_OPPORTUNITY_V1"),
        ("market_context", "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1"),
        ("phase3", "SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1"),
        ("generation", "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1"),
    )):
        print(json.dumps(wait("SOURCE_OWNER_MODEL_MISMATCH"),sort_keys=True))
        return 0
    def keyed(name, field="contexts"):
        rows=states[name].get(field)
        if not isinstance(rows,list):
            raise ValueError("SOURCE_OWNER_CONTEXTS_NOT_A_LIST")
        out={}
        for row in rows:
            if not isinstance(row,dict) or not row.get("opportunity_id"):
                continue
            key=str(row["opportunity_id"])
            if key in out:
                raise ValueError("DUPLICATE_ORIGINAL_OWNER_ID")
            out[key]=row
        return out
    try:
        opp=keyed("opportunity","opportunities")
        mc=keyed("market_context")
        p3=keyed("phase3")
        gen=keyed("generation")
    except ValueError:
        print(json.dumps(wait("DUPLICATE_OR_INVALID_OWNER_ROW"),sort_keys=True))
        return 0

    # Only SAME upstream snapshots; no historical rehydration.
    now=_test_evaluated_at if _test_evaluated_at is not None else datetime.now(timezone.utc)
    try:
        from screener_v33.spot_v4.unified_opportunity_v1 import _ts
        evaluated=_ts(states["generation"].get("evaluated_at"))
    except (ValueError,TypeError):
        evaluated=None
    if evaluated is None or evaluated>now or (now-evaluated).total_seconds()>900:
        print(json.dumps(wait("GENERATION_SOURCE_STALE_OR_FUTURE"),sort_keys=True))
        return 0

    if root.is_symlink() or (root.exists() and not root.is_dir()):
        print(json.dumps(wait("STAGE_OWNER_ROOT_PATH_UNTRUSTED")))
        return 2
    root.mkdir(parents=True,exist_ok=True)
    ledger=root / "stage_provenance_receipts.jsonl"
    lock=root / ".stage_provenance.lock"
    client=BinancePublicClient()
    # Root-run existing owner must never follow user-replaced lock symlinks.
    try:
        fd=os.open(lock,os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600)
    except OSError:
        print(json.dumps(wait("STAGE_LOCK_PATH_UNTRUSTED")))
        return 2
    # The scheduler already serializes the Unified BS cycle; this lock
    # also protects one-off retry invocations of the SAME owner.
    with os.fdopen(fd,"a+",encoding="utf-8") as lock_fd:
        fcntl.flock(lock_fd.fileno(),fcntl.LOCK_EX)
        try:
            existing=[]
            if ledger.exists():
                if ledger.is_symlink() or not ledger.is_file() or ledger.stat().st_size>8_000_000:
                    print(json.dumps(wait("OWNER_LEDGER_UNTRUSTED_OR_UNBOUNDED")))
                    return 0
                for line in ledger.read_text(encoding="utf-8").splitlines():
                    if not line.strip():continue
                    row=json.loads(line)  # corruption fails CLOSED
                    if not isinstance(row,dict) or row.get("status")!="PASS_CAUSAL_STAGE_RECEIPT_WATCH_ONLY":
                        raise ValueError("OWNER_LEDGER_CORRUPTED")
                    existing.append(row)
            previous={}
            for row in existing:
                previous[row["symbol"]]=row
            appended=0
            context_rollover_verified=0
            checked=0
            blockers={}
            emit_native=bool(getattr(args,"emit_native_lane_watch",False))
            native_rows=[]
            native_blockers={}
            native_ledger=root / "native_pattern_lane_watch_receipts.jsonl"
            # Dedupe deliberately does NOT reload the whole archive here. The
            # sealed history is proven by the manifest chain and the append
            # returns False for an id that is already indexed. Re-verifying
            # ~519 MB every cycle bought nothing and cost ~7,7 s (R1).
            known_native=set()
            # Bounded per cycle; no separate scanner, no new scheduler.
            eligible=[
                (oid,row) for oid,row in sorted(
                    opp.items(),key=lambda a:str(a[1].get("symbol") or "")
                ) if oid in mc and oid in p3 and oid in gen
                and mc[oid].get("symbol")==row.get("symbol")
                and p3[oid].get("symbol")==row.get("symbol")
                and gen[oid].get("symbol")==row.get("symbol")
            ]
            chosen = _select_bounded_stage_cohort(
                eligible, gen, now, emit_native=emit_native)
            for oid,row in chosen:
                current=mc[oid]
                checked+=1
                context_asof=current.get("market_data_as_of")
                if not context_asof:
                    blockers["SOURCE_ASOF_MISSING"]=blockers.get("SOURCE_ASOF_MISSING",0)+1
                    continue
                try:
                    native=build_native_htf_structure(
                        client=client,symbol=row["symbol"],as_of=context_asof,
                    )
                    if emit_native:
                        fast=None
                        if (native.get("status")=="PASS"
                            and gen[oid].get("generation_alive") is True
                            and isinstance(gen[oid].get("generation"),dict)):
                            fast=build_fast_15m_pattern_evidence_v1(
                                client=client,symbol=row["symbol"],
                                opportunity_id=oid,
                                market_context_id=current.get("market_context_id"),
                                episode_index=row.get("episode_index"),as_of=context_asof,
                            )
                        watch=build_native_pattern_lane_watch_source_v1(
                            opportunity=row,market_context=current,
                            phase3=p3[oid],generation=gen[oid],
                            native_htf=native,fast_15m=fast,evaluated_at=now,
                        )
                        if watch["status"]=="PASS_NATIVE_PATTERN_LANE_WATCH_ONLY":
                            native_rows.append(watch)
                        else:
                            code=watch.get("reason") or watch["status"]
                            native_blockers[code]=native_blockers.get(code,0)+1
                    old=previous.get(row["symbol"])
                    # An episode reset discards the prior Stage. A normal
                    # rotating Market Context snapshot is NOT an episode
                    # reset: the signed receipt builder separately verifies
                    # exact parent snapshot lineage and new 1h causal data.
                    if old is not None and (
                        old.get("opportunity_id")!=oid
                        or old.get("episode_index")!=row.get("episode_index")
                    ):
                        old=None
                    rec=build_stage_provenance_receipt_v1(
                        row,current,p3[oid],gen[oid],native,
                        evaluated_at=now,previous_receipt=old,
                    )
                except (ValueError,TypeError,KeyError,OSError) as exc:
                    name="SOURCE_OR_CAUSAL_EXCEPTION:"+type(exc).__name__
                    blockers[name]=blockers.get(name,0)+1
                    continue
                if rec["status"]!="PASS_CAUSAL_STAGE_RECEIPT_WATCH_ONLY":
                    name=str((rec.get("blockers") or ["UNKNOWN"])[0]).split(":")[0]
                    blockers[name]=blockers.get(name,0)+1
                    continue
                if old is not None and old.get("source_close_time")==rec["source_close_time"]:
                    continue
                if any(x.get("receipt_id")==rec["receipt_id"] for x in existing):
                    continue
                payload=(json.dumps(rec,sort_keys=True,separators=(",",":"),allow_nan=False)+chr(10)).encode()
                fd=os.open(ledger,os.O_WRONLY|os.O_APPEND|os.O_CREAT|os.O_NOFOLLOW,0o644)
                try:
                    offset=0
                    while offset<len(payload):
                        size=os.write(fd,payload[offset:])
                        if size<=0:
                            raise OSError("STAGE_RECEIPT_SHORT_APPEND")
                        offset+=size
                    os.fsync(fd)
                finally:
                    os.close(fd)
                existing.append(rec)
                previous[row["symbol"]]=rec
                appended+=1
                if rec.get("context_snapshot_rollover_verified") is True:
                    context_rollover_verified+=1
            native_appended=0
            native_limit_reached=False
            if emit_native:
                for watch in native_rows:
                    if watch["receipt_id"] in known_native:
                        continue
                    try:
                        native_written=append_native_receipt(root, watch)
                    except ValueError as exc:
                        # A full immutable archive is a capacity fact, not
                        # corruption. Report it verbatim instead of letting the
                        # generic handler relabel the ledger as corrupt.
                        if str(exc)!="NATIVE_LEDGER_ARCHIVE_SEGMENT_LIMIT":
                            raise
                        native_limit_reached=True
                        native_blockers["NATIVE_LEDGER_ARCHIVE_SEGMENT_LIMIT"]=(
                            native_blockers.get("NATIVE_LEDGER_ARCHIVE_SEGMENT_LIMIT",0)+1
                        )
                        break
                    if native_written:
                        known_native.add(watch["receipt_id"])
                        native_appended+=1
            cycle_status={
                "evaluated_at":now.isoformat(),
                # A full immutable archive is a capacity HOLD, not a PASS and
                # not corruption: the Stage owner succeeded, the Native lane
                # could not persist evidence.
                "status":("HOLD_NATIVE_LEDGER_CAPACITY" if native_limit_reached
                          else "PASS_RESEARCH_STAGE_RECEIPT_CYCLE"),
                "reason":("NATIVE_LEDGER_SEGMENT_LIMIT_REACHED"
                          if native_limit_reached else ""),
                "checked":checked,"receipts_appended":appended,
                "context_snapshot_rollovers_verified":context_rollover_verified,
                "blocker_counts":blockers,
                "native_watch_enabled":emit_native,
                "native_watch_checked":checked if emit_native else 0,
                "native_watch_appended":native_appended,
                "native_watch_blocker_counts":native_blockers,
                "native_watch_segment_count":(native_segment_count()
                                              if emit_native else 0),
                "stage_carryover_authorized":False,
                "decision_authority":"NONE","execution_effect":"NONE",
                "ready_mutation":False,"paper_mutation":False,
                "be_mutation":False,"live_order_change":False,
            }
            # Publish only the existing owner's operational counters. A zero
            # appended count means NO NATURAL STAGE, never an artificial READY.
            _publish_stage_cycle_diagnostics(root, cycle_status)
            print(json.dumps(cycle_status,sort_keys=True))
            # Distinct exit code so the launcher can report a capacity HOLD
            # without pretending PASS and without claiming corruption.
            return 3 if native_limit_reached else 0
        except (OSError,ValueError,TypeError,KeyError) as exc:
            # Keep capacity exhaustion distinguishable from real corruption even
            # if it ever escapes the native append loop above.
            if str(exc)=="NATIVE_LEDGER_ARCHIVE_SEGMENT_LIMIT":
                # `checked` is bound before the native loop; before that it is 0.
                print(json.dumps(hold_capacity(checked=locals().get("checked",0))))
                return 3
            print(json.dumps(wait("EXISTING_STAGE_LEDGER_CORRUPT_OR_WRITE_FAILED")))
            return 2
        finally:
            fcntl.flock(lock_fd.fileno(),fcntl.LOCK_UN)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pure-bs-ledger", type=Path, default=DEFAULT_PURE)
    parser.add_argument("--fresh-rotation-snapshot", type=Path, default=DEFAULT_FRESH)
    parser.add_argument("--fast-strength-snapshot", type=Path, default=DEFAULT_FAST_STRENGTH)
    parser.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    parser.add_argument("--pure-max-age-minutes", type=float, default=20.0)
    parser.add_argument("--fresh-max-age-minutes", type=float, default=30.0)
    parser.add_argument("--fast-strength-max-age-minutes", type=float, default=10.0)
    parser.add_argument("--reentry-reset-hours", type=float, default=DEFAULT_REENTRY_RESET_HOURS)
    parser.add_argument("--stage-receipts-only", action="store_true")
    parser.add_argument("--emit-native-lane-watch", action="store_true")
    args = parser.parse_args()
    if args.emit_native_lane_watch and not args.stage_receipts_only:
        parser.error("--emit-native-lane-watch requires --stage-receipts-only")
    if args.stage_receipts_only:
        return _record_stage_receipts(args)

    latest_path = args.state_root / "latest.json"
    events_path = args.state_root / "events.jsonl"
    rank_changes_path = args.state_root / "rank_changes.jsonl"
    summary_path = args.state_root / "latest_summary.json"

    prior = _read_json(latest_path) if latest_path.exists() else None
    if args.pure_bs_ledger.suffix.lower() == ".jsonl":
        pure = _read_last_jsonl(args.pure_bs_ledger)
    else:
        pure = _read_json(args.pure_bs_ledger)
    fresh = _read_json(args.fresh_rotation_snapshot)
    try:
        current = build_registry(
            pure_snapshot=pure,
            fresh_snapshot=fresh,
            fast_strength_snapshot=_read_json(args.fast_strength_snapshot) if args.fast_strength_snapshot.is_file() else None,
            prior_state=prior,
            pure_max_age_minutes=args.pure_max_age_minutes,
            fresh_max_age_minutes=args.fresh_max_age_minutes,
            fast_strength_max_age_minutes=args.fast_strength_max_age_minutes,
            reentry_reset_hours=args.reentry_reset_hours,
        )
    except ValueError as exc:
        fail_summary = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "status": "FAIL_CLOSED",
            "reason": str(exc),
            "execution_effect": "NONE",
            "state_write": False,
            "previous_latest_preserved": latest_path.exists(),
            "valid_empty_union": False,
            "empty_cycle": False,
            "downstream_policy": "SKIP",
            "strategy_mutation": False,
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "live_order_change": False,
        }
        _atomic_json(summary_path, fail_summary)
        print(json.dumps(fail_summary, sort_keys=True))
        return 2

    events = classify_changes(prior, current)
    rank_changes = [
        row
        for row in current.get("rank_change_telemetry") or []
        if isinstance(row, dict)
    ]

    _atomic_json(latest_path, current)
    _append_events(events_path, events)
    _append_events(rank_changes_path, rank_changes)
    valid_empty = bool(
        (current.get("empty_union_policy") or {}).get("valid_empty_union")
    )
    _atomic_json(
        summary_path,
        {
            "model": current["model"],
            "schema_version": current["schema_version"],
            "status": "PASS_EMPTY" if valid_empty else "PASS",
            "execution_effect": "NONE",
            "evaluated_at": current["evaluated_at"],
            "counts": current["counts"],
            "events_emitted": len(events),
            "rank_change_events_emitted": len(rank_changes),
            "rank_changes_path": str(rank_changes_path),
            "valid_empty_union": valid_empty,
            "empty_union_policy": current["empty_union_policy"],
            "source_combination_policy": current["source_combination_policy"],
            "source_freshness": current["source_freshness"],
            "identity_policy": current["identity_policy"],
            "lineage_record_count": current["counts"].get("lineage_records", 0),
            "reappeared_preserved": current["counts"].get("reappeared_preserved", 0),
            "new_episode_count": current["counts"].get("new_episode_count", 0),
            "strategy_mutation": False,
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "live_order_change": False,
        },
    )
    print(json.dumps(_read_json(summary_path), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
