from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _key(row: dict[str, Any]) -> tuple[str, str, str]:
    return (
        str(row.get("symbol") or "").upper(),
        str(row.get("source_id") or ""),
        str(row.get("claim_type") or ""),
    )


def merge_rows(existing: list[dict[str, Any]], incoming: list[dict[str, Any]]) -> list[dict[str, Any]]:
    merged: dict[tuple[str, str, str], dict[str, Any]] = {}
    for row in existing:
        key = _key(row)
        if key in merged and merged[key] != row:
            raise ValueError(f"EXISTING_DUPLICATE_CONFLICT:{key}")
        merged[key] = row
    for row in incoming:
        key = _key(row)
        if not all(key):
            raise ValueError(f"INVALID_EVIDENCE_KEY:{key}")
        if key in merged and merged[key] != row:
            raise ValueError(f"EVIDENCE_KEY_CONFLICT:{key}")
        merged[key] = row
    return [merged[key] for key in sorted(merged)]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--existing", type=Path, required=True)
    parser.add_argument("--batch", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    existing = _read_jsonl(args.existing)
    incoming = _read_jsonl(args.batch)
    merged = merge_rows(existing, incoming)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in merged),
        encoding="utf-8",
    )
    print("EXISTING_ROWS=" + str(len(existing)))
    print("BATCH_ROWS=" + str(len(incoming)))
    print("MERGED_ROWS=" + str(len(merged)))
    print("ADDED_ROWS=" + str(len(merged) - len(existing)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
