"""G2.12 ROOT-READ-ONLY inventory of real protected BS owner snapshots.

No market issuer, root signer, Stage writer, approval, trading or receipt.
Use ONLY after independent G1 review from a root-owned immutable release:
never sudo-run source located in a writable research checkout.

Relies on EXISTING G2.7 no-symlink UID979 FD readers. Deliberately does not
manufacture the missing native_htf/stage_fact witness digests or select a
prior Stage from the absent UID0-owned Stage V2 ledger.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from typing import Any, Mapping

from scripts.ops.spot_v4_s8_p1_g27_canonical_owner_source_read_20261014 import (
    BS_STATE, OWNER_MODELS, _digest, _read_owner_file,
)

MODEL = "SPOT_V4_P1_G212_FOUR_OWNER_ROOT_READONLY_INVENTORY_V1"
MAX_OWNER_ROWS = 20_000


class OwnerInventoryRejected(ValueError):
    """Source evidence cannot be treated as a canonical owner match."""


def _utc(value: Any) -> datetime:
    if not isinstance(value, str) or len(value) > 45:
        raise OwnerInventoryRejected("OWNER_TIME_SCHEMA_INVALID")
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise OwnerInventoryRejected("OWNER_TIME_INVALID") from exc
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        raise OwnerInventoryRejected("OWNER_TIME_NAIVE")
    return stamp.astimezone(timezone.utc)


def _index(rows: list, key: str) -> tuple[dict[tuple[str, str], dict], int]:
    """No defaulting missing ids; duplicated (symbol, opportunity_id) excluded."""
    uniques = {}
    duplicate = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        sym, oid = row.get("symbol"), row.get("opportunity_id")
        if (not isinstance(sym, str) or not 3 <= len(sym) <= 20
                or not sym.isascii() or not sym.isalnum() or sym.upper() != sym
                or not isinstance(oid, str) or not 1 <= len(oid) <= 128):
            continue
        item = (sym, oid)
        if item in uniques:
            duplicate.add(item)
        else:
            uniques[item] = row
    for item in duplicate:
        uniques.pop(item, None)
    return uniques, len(duplicate)


def summarize_readonly_owner_packets(
    *, owner_packets: Mapping[str, Any], checked_at: str,
) -> dict[str, Any]:
    """Pure diagnostic; fixture data MUST NOT become an approved run witness."""
    if not isinstance(owner_packets, Mapping) or set(owner_packets) != set(OWNER_MODELS):
        raise OwnerInventoryRejected("OWNER_PACKET_SET_INVALID")
    now = _utc(checked_at)
    counts = {}
    indexed = {}
    ages = {}
    dupes = {}
    issues = []
    for name, (_, model, rows_field, stamp_field) in OWNER_MODELS.items():
        packet = owner_packets[name]
        if (not isinstance(packet, dict) or packet.get("model") != model
                or not isinstance(packet.get(rows_field), list)):
            raise OwnerInventoryRejected("OWNER_PACKET_MODEL_INVALID:" + name)
        rows = packet[rows_field]
        if len(rows) > MAX_OWNER_ROWS:
            raise OwnerInventoryRejected("OWNER_PACKET_ROWS_EXCESSIVE:" + name)
        age = round((now - _utc(packet.get(stamp_field))).total_seconds(), 3)
        ages[name] = age
        counts[name] = len(rows)
        indexed[name], dupes[name] = _index(rows, name)
        if age < 0 or age > 900:
            issues.append("OWNER_SNAPSHOT_NOT_FRESH:" + name)
        if dupes[name]:
            issues.append("OWNER_DUPLICATE_IDENTITIES:" + name)

    common = set.intersection(*(set(indexed[k]) for k in OWNER_MODELS))
    admitted = []
    for sym, oid in common:
        matched = {k: indexed[k][(sym, oid)] for k in OWNER_MODELS}
        market = matched["market_context"]
        mcid = market.get("market_context_id")
        if not isinstance(mcid, str) or not mcid:
            continue
        # Only check cross-owner context when the producer provides the field;
        # this cannot prove the future Stage Fact or native HTF digest.
        if any(row.get("market_context_id") not in (None, "", mcid)
               for row in matched.values()):
            continue
        try:
            asof = _utc(market.get("market_data_as_of"))
        except OwnerInventoryRejected:
            continue
        elapsed = (now - asof).total_seconds()
        if not 0 <= elapsed <= 900:
            continue
        label = hashlib.sha256(
            json.dumps([sym, oid], separators=(",", ":"), ensure_ascii=True).encode()
        ).hexdigest()
        admitted.append({
            "identity_sha256": label,
            "market_data_as_of": asof.isoformat().replace("+00:00", "Z"),
            "market_age_seconds": round(elapsed, 3),
            "owner_row_sha256": {k: _digest(matched[k]) for k in OWNER_MODELS},
        })
    admitted.sort(key=lambda x: (x["market_age_seconds"], x["identity_sha256"]))
    if not admitted:
        issues.append("NO_FRESH_CROSS_OWNER_CANDIDATE")
    return {
        "model": MODEL,
        "status": ("ROOT_OWNER_INVENTORY_CANDIDATES_ONLY" if not issues
                   else "ROOT_OWNER_INVENTORY_HOLD"),
        "checked_at": now.isoformat().replace("+00:00", "Z"),
        "snapshot_row_counts": counts,
        "snapshot_age_seconds": ages,
        "duplicate_opportunity_keys": dupes,
        "identity_intersection_count": len(common),
        "fresh_consistent_identity_count": len(admitted),
        "sample_candidate_hashes": admitted[:5],
        "hold_reasons": issues,
        "source_fd_attested_by_root": False,
        "native_htf_market_issuer_authenticated": False,
        "stage_fact_authenticated": False,
        "root_native_prior_authenticated": False,
        "root_signed_receipt_committed": False,
        "runtime_acceptance_authorized": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }


def require_root_readonly_owner_inventory() -> dict[str, Any]:
    """Actual fixed protected source read; never opens or creates a root ledger."""
    if os.geteuid() != 0:
        raise OwnerInventoryRejected("ROOT_READONLY_SOURCE_READER_REQUIRED")
    packets = {
        key: _read_owner_file(BS_STATE, spec[0], owner_uid=979)
        for key, spec in OWNER_MODELS.items()
    }
    report = summarize_readonly_owner_packets(
        owner_packets=packets,
        checked_at=datetime.now(timezone.utc).isoformat(),
    )
    report["source_fd_attested_by_root"] = True
    # Root-only metadata source read is not full G2.7 witness validation.
    return report


def main(argv: list[str] | None = None) -> int:
    import argparse
    parser = argparse.ArgumentParser(description="Read-only four BS owner inventory")
    parser.add_argument("--root-read-only-inventory", action="store_true")
    args = parser.parse_args(argv)
    if args.root_read_only_inventory is not True:
        raise OwnerInventoryRejected("READONLY_EXPLICIT_OPT_IN_REQUIRED")
    result = require_root_readonly_owner_inventory()
    print(json.dumps(result, sort_keys=True, separators=(",", ":"), allow_nan=False))
    return 0 if result["status"] == "ROOT_OWNER_INVENTORY_CANDIDATES_ONLY" else 2


if __name__ == "__main__":
    raise SystemExit(main())
