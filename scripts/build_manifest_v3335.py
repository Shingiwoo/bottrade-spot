#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED_PARTS = {".git", ".pytest_cache", "__pycache__", ".screener_state", ".venv"}
EXCLUDED_NAMES = {"MANIFEST.json", ".env"}


def included(path: Path) -> bool:
    relative = path.relative_to(ROOT)
    if any(part in EXCLUDED_PARTS for part in relative.parts):
        return False
    if path.name in EXCLUDED_NAMES or path.suffix in {".pyc", ".pyo"}:
        return False
    return path.is_file()


def main() -> int:
    manifest = {}
    for path in sorted(ROOT.rglob("*")):
        if not included(path):
            continue
        payload = path.read_bytes()
        manifest[path.relative_to(ROOT).as_posix()] = {
            "sha256": hashlib.sha256(payload).hexdigest(),
            "size_bytes": len(payload),
        }
    output = ROOT / "MANIFEST.json"
    output.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"MANIFEST_FILE_COUNT={len(manifest)}")
    print(f"MANIFEST={output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
