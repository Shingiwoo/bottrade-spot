from __future__ import annotations

import importlib.util
import stat
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "spot_v4_major_mover_telegram_v1.py"

SPEC = importlib.util.spec_from_file_location(
    "spot_v4_major_mover_acl_mask_test_module",
    SCRIPT,
)
assert SPEC is not None
assert SPEC.loader is not None
M = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = M
SPEC.loader.exec_module(M)


def test_atomic_json_preserves_group_class_for_named_acl_mask(tmp_path: Path) -> None:
    target = tmp_path / "state" / "latest_summary.json"

    M.atomic_json(
        target,
        {
            "model": "ACL_MASK_TEST",
            "ok": True,
        },
    )

    mode = stat.S_IMODE(target.stat().st_mode)

    # POSIX named-user ACL entries are bounded by the ACL mask, which is
    # represented by the file group-class bits.  mkstemp() starts at 0600;
    # the publisher must widen the group class before os.replace() or an
    # inherited sentinelx ACL becomes effective:---.
    assert mode & 0o060 == 0o060
    assert target.read_text(encoding="utf-8").endswith("\n")
