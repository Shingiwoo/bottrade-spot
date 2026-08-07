#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screener_v33.telegram_notifier import send_test_message


def main() -> int:
    result = send_test_message()
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result.get("ok") else 20


if __name__ == "__main__":
    raise SystemExit(main())
