from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

MODEL = "SPOT_V4_GLOBAL_TAXONOMY_V2_T1"
SCHEMA_VERSION = "2.0.0"
TAXONOMY_VERSION = "GLOBAL_TAXONOMY_V2_T1_20261006"


def _sha256_json(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _membership_index(taxonomy: Mapping[str, Any]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for sector_id, spec in (taxonomy.get("sectors") or {}).items():
        if not isinstance(spec, Mapping):
            continue
        for raw in spec.get("symbols") or []:
            symbol = str(raw).upper()
            if not symbol.endswith("USDT"):
                symbol += "USDT"
            out.setdefault(symbol, []).append(str(sector_id))
    return out


def build_t1_registry(
    *,
    memory: Mapping[str, Any],
    legacy_taxonomy: Mapping[str, Any],
    generated_at: str | None = None,
) -> dict[str, Any]:
    generated_at = generated_at or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    membership = _membership_index(legacy_taxonomy)
    duplicates = {symbol: sectors for symbol, sectors in membership.items() if len(sectors) > 1}
    if duplicates:
        raise ValueError(f"LEGACY_PRIMARY_AMBIGUITY:{sorted(duplicates)}")

    rows = [
        row for row in (memory.get("rows") or [])
        if isinstance(row, Mapping) and bool(row.get("active_at_snapshot"))
    ]
    rows.sort(key=lambda row: str(row.get("symbol") or ""))

    registry: list[dict[str, Any]] = []
    classified = 0
    excluded = 0
    pending = 0
    for row in rows:
        symbol = str(row.get("symbol") or "").upper()
        sectors = membership.get(symbol) or []
        if sectors:
            classified += 1
            registry.append({
                "symbol": symbol,
                "active_at_snapshot": True,
                "resolution_status": "CLASSIFIED",
                "eligible_for_rotation": True,
                "primary_sector": sectors[0],
                "secondary_sectors": [],
                "taxonomy_confidence": None,
                "taxonomy_source": str(legacy_taxonomy.get("taxonomy_version") or "LEGACY_V1"),
                "taxonomy_version": TAXONOMY_VERSION,
                "valid_from": memory.get("snapshot_at"),
                "exclusion_reason": None,
                "review_status": "LEGACY_CARRIED_FORWARD",
                "provenance": {
                    "source_type": "LEGACY_TAXONOMY_V1",
                    "source_document": legacy_taxonomy.get("source_document"),
                    "source_policy": legacy_taxonomy.get("source_policy"),
                },
            })
        else:
            pending += 1
            registry.append({
                "symbol": symbol,
                "active_at_snapshot": True,
                "resolution_status": "PENDING_CLASSIFICATION",
                "eligible_for_rotation": None,
                "primary_sector": None,
                "secondary_sectors": [],
                "taxonomy_confidence": None,
                "taxonomy_source": None,
                "taxonomy_version": TAXONOMY_VERSION,
                "valid_from": memory.get("snapshot_at"),
                "exclusion_reason": None,
                "review_status": "REVIEW_REQUIRED",
                "provenance": {
                    "source_type": "ACTIVE_UNIVERSE_SNAPSHOT",
                    "source_snapshot_at": memory.get("snapshot_at"),
                },
            })

    active = len(registry)
    resolved = classified + excluded
    resolution_pct = (resolved / active * 100.0) if active else 0.0

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "taxonomy_version": TAXONOMY_VERSION,
        "generated_at": generated_at,
        "snapshot_at": memory.get("snapshot_at"),
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "exhaustive": False,
        "anti_other_bucket_rule": True,
        "counts": {
            "active_universe": active,
            "classified": classified,
            "explicitly_excluded": excluded,
            "pending_classification": pending,
            "resolved": resolved,
        },
        "coverage": {
            "universe_resolution_coverage_pct": resolution_pct,
            "taxonomy_classification_coverage_pct": None,
            "taxonomy_classification_coverage_status": "PENDING_ELIGIBILITY_RESOLUTION",
            "classification_against_active_universe_pct": (classified / active * 100.0) if active else 0.0,
            "confidence_distribution": {
                "HIGH": 0,
                "MEDIUM": 0,
                "LOW": 0,
                "UNREVIEWED": classified,
            },
        },
        "source": {
            "memory_model": memory.get("model"),
            "memory_snapshot_at": memory.get("snapshot_at"),
            "legacy_taxonomy_model": legacy_taxonomy.get("model"),
            "legacy_taxonomy_version": legacy_taxonomy.get("taxonomy_version"),
        },
        "registry_sha256": _sha256_json(registry),
        "registry": registry,
    }


def write_t1_outputs(payload: Mapping[str, Any], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "latest.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    with (output_dir / "registry.jsonl").open("w", encoding="utf-8") as fh:
        for row in payload.get("registry") or []:
            fh.write(json.dumps(row, sort_keys=True) + "\n")
