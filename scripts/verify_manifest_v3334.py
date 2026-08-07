#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    manifest_path = ROOT / "MANIFEST.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    errors = []
    for relative, expected in manifest.items():
        path = ROOT / relative
        if not path.is_file():
            errors.append(f"MISSING:{relative}")
            continue
        payload = path.read_bytes()
        digest = hashlib.sha256(payload).hexdigest()
        if digest != expected.get("sha256"):
            errors.append(f"HASH:{relative}")
        if len(payload) != int(expected.get("size_bytes", -1)):
            errors.append(f"SIZE:{relative}")
    print(f"MANIFEST_ENTRY_COUNT={len(manifest)}")
    print(f"MANIFEST_ERROR_COUNT={len(errors)}")
    for error in errors[:20]:
        print(error)
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
