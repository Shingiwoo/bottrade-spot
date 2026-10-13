#!/usr/bin/env python3
from __future__ import annotations

import argparse
import fcntl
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
    if state_root.is_symlink() or not state_root.is_dir():
        raise OSError("UNTRUSTED_STAGE_OWNER_STATE_ROOT")
    output = state_root / "stage_provenance_cycle_diagnostics.json"
    if output.is_symlink() or (output.exists() and not output.is_file()):
        raise OSError("UNTRUSTED_STAGE_DIAGNOSTICS_PATH")
    _atomic_json(output, payload)
    return payload


def _dispatch_stage_v2_after_owner_unlock(
    *, root: Path, release_sha: str, evaluated_at: str,
    handoffs: list[dict],
) -> dict:
    """Existing-owner-only WATCH handoff, AFTER the V1 flock is released.

    No network calls. Both V2 APIs re-open the original lock and attest
    current protected source packets. Root-owned operator approval is checked
    again by each writer; no caller can issue or infer its marker.
    """
    from screener_v33.spot_v4.stage_episode_transition_writer_v2 import (
        _operator_approved, persist_native_stage_transition_v2,
    )
    from screener_v33.spot_v4.stage_episode_owner_ledger_v2 import (
        seed_from_verified_v1_owner,
    )
    summary = {"model": "SPOT_V4_STAGE_V2_OWNER_HANDOFF_V1",
               "status": "WAIT_V2_NOT_APPROVED", "attempted": 0,
               "seed_appended": 0, "transition_appended": 0,
               "reasons": {}, "decision_authority": "NONE",
               "execution_effect": "NONE", "ready_mutation": False,
               "paper_mutation": False, "telegram_mutation": False,
               "be_mutation": False, "live_order_change": False}
    if not _operator_approved(root, release_sha, evaluated_at):
        return summary
    summary["status"] = "PASS_V2_WATCH_HANDOFF_ATTEMPTED"
    for h in handoffs:
        summary["attempted"] += 1
        # Each step uses the existing V1 owner lock in a NEW, bounded
        # critical section. Neither call executes inside V1's flock.
        seed_id = h.get("v1_receipt_id")
        if seed_id and h["opportunity"].get("first_seen_at"):
            seed = seed_from_verified_v1_owner(
                owner_state_root=root, source_receipt_id=seed_id,
                source_release_sha=release_sha,
                activation_watermark=h["v1_evaluated_at"],
                expected_first_seen_at=h["opportunity"]["first_seen_at"],
                expected_source_packets={
                    "opportunity": h["opportunity"],
                    "market_context": h["market_context"],
                    "phase3": h["phase3"],
                    "generation": h["generation"],
                    "native_htf": h["native_htf"],
                },
            )
            summary["seed_appended"] += seed["appended"]
            if seed.get("reason"):
                key = str(seed["reason"])[:96]
                summary["reasons"][key] = summary["reasons"].get(key, 0) + 1
        try:
            transition = persist_native_stage_transition_v2(
                owner_state_root=root,
                opportunity=h["opportunity"], market_context=h["market_context"],
                phase3=h["phase3"], generation=h["generation"],
                native_htf=h["native_htf"], source_release_sha=release_sha,
                current_closed_1h_at=h["native_close"],
                evaluated_at=evaluated_at,
            )
        except (OSError, ValueError, TypeError, KeyError) as exc:
            # An absent or corrupt V2 history cannot roll back durable V1.
            key = "V2_TRANSITION_WAIT_" + type(exc).__name__
            summary["reasons"][key] = summary["reasons"].get(key, 0) + 1
            continue
        summary["transition_appended"] += transition["appended"]
        if transition.get("reason"):
            key = str(transition["reason"])[:96]
            summary["reasons"][key] = summary["reasons"].get(key, 0) + 1
    return summary


def _record_stage_receipts(args, *, _test_evaluated_at=None) -> int:
    """Existing Opportunity owner research ledger, called AFTER Phase4.

    A positive Stage is appended only after exact causal packet checks.
    Crash retry is idempotent: the ledger itself is the authoritative
    previous state and every append is synchronized/fsynced.
    """
    from datetime import datetime, timezone
    from contextlib import contextmanager
    from screener_v33.client import BinancePublicClient
    from screener_v33.spot_v4.native_htf_structure_v1 import build_native_htf_structure
    from screener_v33.spot_v4.unified_opportunity_v1 import build_stage_provenance_receipt_v1

    root = args.state_root
    research = root.parent
    names = {
        "opportunity": root / "latest.json",
        "market_context": research / "spot_v4_unified_market_context_v1" / "latest.json",
        "phase3": research / "spot_v4_unified_invalidation_research_v1" / "latest.json",
        "generation": research / "spot_v4_unified_generation_requalification_v1" / "latest.json",
    }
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
    handoffs = []  # only native packets already fetched by the V1 owner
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
            checked=0
            blockers={}
            # Bounded per cycle; no separate scanner, no new scheduler.
            eligible=[
                (oid,row) for oid,row in sorted(
                    opp.items(),key=lambda a:str(a[1].get("symbol") or "")
                ) if oid in mc and oid in p3 and oid in gen
                and mc[oid].get("symbol")==row.get("symbol")
                and p3[oid].get("symbol")==row.get("symbol")
                and gen[oid].get("symbol")==row.get("symbol")
            ]
            if eligible:
                offset=(int(now.timestamp())//300)%len(eligible)
                eligible=eligible[offset:]+eligible[:offset]
            for oid,row in eligible[:5]:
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
                    old=previous.get(row["symbol"])
                    # Original context/episode rotation is a NEW stage root,
                    # never reused prior L3 Stage across context snapshots.
                    if old is not None and (
                        old.get("opportunity_id")!=oid
                        or old.get("episode_index")!=row.get("episode_index")
                        or old.get("market_context_id")!=current.get("market_context_id")
                    ):
                        old=None
                    rec=build_stage_provenance_receipt_v1(
                        row,current,p3[oid],gen[oid],native,
                        evaluated_at=now,previous_receipt=old,
                    )
                    # Stage V2 can progress across a changed context even
                    # when V1 correctly refuses context carryover. Record
                    # the same closed-1H packet without another network call.
                    from screener_v33.spot_v4.stage_episode_continuity_v2 import _stamp
                    one = (native.get("timeframes") or {}).get("1h") or {}
                    nclose = _stamp(one.get("closed_bar_cutoff"))
                    if nclose is None or _stamp(
                            (native.get("closed_bar_cutoffs") or {}).get("1h")
                            ) != nclose:
                        nclose = None
                    handoffs.append({
                        "opportunity": row, "market_context": current,
                        "phase3": p3[oid], "generation": gen[oid],
                        "native_htf": native,
                        "native_close": nclose.isoformat() if nclose else "",
                        "v1_receipt_id": None, "v1_evaluated_at": None,
                    })
                    if rec["status"] == "PASS_CAUSAL_STAGE_RECEIPT_WATCH_ONLY":
                        handoffs[-1]["v1_receipt_id"] = rec["receipt_id"]
                        handoffs[-1]["v1_evaluated_at"] = rec["evaluated_at"]
                    elif (old is not None and nclose is not None
                          and old.get("source_close_time") == nclose.isoformat()):
                        # Crash after a V1 fsync: original owner rejects
                        # duplicate bar but its existing exact same-bar
                        # receipt is still eligible for a fresh V2 retry.
                        # V2 re-checks its original timestamp, hash, root
                        # marker and all protected source packets under lock.
                        handoffs[-1]["v1_receipt_id"] = old["receipt_id"]
                        handoffs[-1]["v1_evaluated_at"] = old["evaluated_at"]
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
            cycle_status={
                "evaluated_at":now.isoformat(),
                "status":"PASS_RESEARCH_STAGE_RECEIPT_CYCLE",
                "checked":checked,"receipts_appended":appended,
                "blocker_counts":blockers,
                "stage_carryover_authorized":False,
                "decision_authority":"NONE","execution_effect":"NONE",
                "ready_mutation":False,"paper_mutation":False,
                "be_mutation":False,"live_order_change":False,
            }
            # Publish only the existing owner's operational counters. A zero
            # appended count means NO NATURAL STAGE, never an artificial READY.
            _publish_stage_cycle_diagnostics(root, cycle_status)
        except (OSError,ValueError,TypeError,KeyError):
            print(json.dumps(wait("EXISTING_STAGE_LEDGER_CORRUPT_OR_WRITE_FAILED")))
            return 2
        finally:
            fcntl.flock(lock_fd.fileno(),fcntl.LOCK_UN)

    # The V1 lock is closed before entering any V2 seed or transition.
    # A missing exact-SHA root marker remains a V1-only no-op. No marker
    # is created here, and an adapter failure cannot revoke V1 history.
    release_sha = getattr(args, "stage_v2_source_release_sha", "") or ""
    if isinstance(release_sha, str) and len(release_sha) == 40:
        try:
            v2 = _dispatch_stage_v2_after_owner_unlock(
                root=root, release_sha=release_sha,
                evaluated_at=now.isoformat(), handoffs=handoffs,
            )
            if v2["status"] != "WAIT_V2_NOT_APPROVED":
                cycle_status["stage_v2_watch"] = v2
        except Exception as exc:
            # Only the optional WATCH writer is isolated: V1 receipt already
            # fsynced and cannot be rolled back by an untrusted adapter error.
            cycle_status["stage_v2_watch"] = {
                "status": "WAIT_V2_HANDOFF_FAIL_CLOSED",
                "reason": type(exc).__name__, "decision_authority": "NONE",
                "ready_mutation": False, "paper_mutation": False,
                "telegram_mutation": False, "be_mutation": False,
                "live_order_change": False,
            }
    print(json.dumps(cycle_status, sort_keys=True))
    return 0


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
    parser.add_argument("--stage-v2-source-release-sha", default="",
                        help="Exact root-approved immutable source SHA; inert without operator marker")
    args = parser.parse_args()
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
