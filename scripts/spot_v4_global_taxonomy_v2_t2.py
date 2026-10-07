from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from screener_v33.spot_v4.global_taxonomy_v2_t2 import build_t2_proposals, read_jsonl, write_t2_outputs


def _sha256_file(path: Path) -> str | None:
    if not path.exists():
        return None
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Global Taxonomy V2 T2 proposal layer")
    parser.add_argument("--t1", type=Path, required=True)
    parser.add_argument("--sector-framework", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    t1 = json.loads(args.t1.read_text(encoding="utf-8"))
    framework = json.loads(args.sector_framework.read_text(encoding="utf-8"))
    evidence_rows = read_jsonl(args.evidence)

    payload = build_t2_proposals(
        t1=t1,
        sector_framework=framework,
        evidence_rows=evidence_rows,
    )
    payload["input_provenance"] = {
        "t1_path": str(args.t1),
        "t1_sha256": _sha256_file(args.t1),
        "sector_framework_path": str(args.sector_framework),
        "sector_framework_sha256": _sha256_file(args.sector_framework),
        "evidence_path": str(args.evidence),
        "evidence_sha256": _sha256_file(args.evidence),
    }
    payload["source_gap"] = None if evidence_rows else "NO_EVIDENCE_BUNDLE_ROWS"

    write_t2_outputs(payload, args.output_dir)

    print("MODEL=" + payload["model"])
    print("ACTIVE_UNIVERSE=" + str(payload["counts"]["active_universe"]))
    print("EVIDENCE_ACCEPTED=" + str(payload["counts"]["evidence_rows_accepted"]))
    print("EVIDENCE_REJECTED=" + str(payload["counts"]["evidence_rows_rejected"]))
    print("SYMBOLS_WITH_EVIDENCE=" + str(payload["counts"]["symbols_with_evidence"]))
    print("PROPOSALS=" + str(payload["counts"]["proposals"]))
    print("AMBIGUOUS_PROPOSALS=" + str(payload["counts"]["ambiguous_proposals"]))
    print("PROPOSAL_EVIDENCE_COVERAGE_PCT=" + str(payload["coverage"]["proposal_evidence_coverage_pct"]))
    print("CANONICAL_RESOLUTION_COVERAGE_PCT=" + str(payload["coverage"]["canonical_universe_resolution_coverage_pct"]))
    print("CANONICAL_CLASSIFICATION_COVERAGE=" + str(payload["coverage"]["canonical_taxonomy_classification_coverage_pct"]))
    print("SOURCE_GAP=" + str(payload["source_gap"]))
    print("DECISION_AUTHORITY=" + payload["decision_authority"])
    print("OUTPUT=" + str(args.output_dir / "latest.json"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
