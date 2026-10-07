from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from screener_v33.spot_v4.global_taxonomy_v2_t1 import build_t1_registry, write_t1_outputs


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Global Taxonomy V2 T1 universe-resolution registry")
    parser.add_argument("--memory", type=Path, required=True)
    parser.add_argument("--legacy-taxonomy", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    memory = json.loads(args.memory.read_text(encoding="utf-8"))
    taxonomy = json.loads(args.legacy_taxonomy.read_text(encoding="utf-8"))

    payload = build_t1_registry(memory=memory, legacy_taxonomy=taxonomy)
    payload["input_provenance"] = {
        "memory_path": str(args.memory),
        "memory_sha256": _sha256_file(args.memory),
        "legacy_taxonomy_path": str(args.legacy_taxonomy),
        "legacy_taxonomy_sha256": _sha256_file(args.legacy_taxonomy),
    }
    write_t1_outputs(payload, args.output_dir)

    pending = [row for row in payload["registry"] if row["resolution_status"] == "PENDING_CLASSIFICATION"]
    with (args.output_dir / "pending_review.jsonl").open("w", encoding="utf-8") as fh:
        for row in pending:
            fh.write(json.dumps(row, sort_keys=True) + "\n")

    print("MODEL=" + payload["model"])
    print("SNAPSHOT_AT=" + str(payload["snapshot_at"]))
    print("ACTIVE_UNIVERSE=" + str(payload["counts"]["active_universe"]))
    print("CLASSIFIED=" + str(payload["counts"]["classified"]))
    print("EXPLICITLY_EXCLUDED=" + str(payload["counts"]["explicitly_excluded"]))
    print("PENDING_CLASSIFICATION=" + str(payload["counts"]["pending_classification"]))
    print("UNIVERSE_RESOLUTION_COVERAGE_PCT=" + str(payload["coverage"]["universe_resolution_coverage_pct"]))
    print("TAXONOMY_CLASSIFICATION_COVERAGE=" + str(payload["coverage"]["taxonomy_classification_coverage_pct"]))
    print("CLASSIFICATION_AGAINST_ACTIVE_UNIVERSE_PCT=" + str(payload["coverage"]["classification_against_active_universe_pct"]))
    print("EXHAUSTIVE=" + str(payload["exhaustive"]).upper())
    print("DECISION_AUTHORITY=" + payload["decision_authority"])
    print("OUTPUT=" + str(args.output_dir / "latest.json"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
