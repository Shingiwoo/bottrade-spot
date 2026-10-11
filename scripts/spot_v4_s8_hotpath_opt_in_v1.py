"""S8R-4L candidate opt-in code/state split. NOT activated or deployed.

Imports standard library and the Git-branch path contract only. Inactive when
SPOT_V4_S8_TRUSTED_CODE_ROOT is absent. Enabled mode rejects missing/invalid
SHA, code root mismatches, old-runtime import search paths and source location
mismatches. This is not an ACL, interpreter or order-capability attestation.
"""
from __future__ import annotations

import os
import stat
from pathlib import Path
import sys
from typing import Mapping

from spot_v4_s8_code_root_paths_v1 import PathContractError, plan, lookup

LEGACY_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
LEGACY_APP = LEGACY_ROOT / "app"
RELEASE_BASE = Path("/opt/bottrade-spot/releases")
PREFIX = "SPOT_V4_S8_"


def select(
    script_file: str | Path,
    *,
    environment: Mapping[str, str] | None = None,
    search_path: list[str] | None = None,
) -> dict[str, object]:
    env = environment if environment is not None else os.environ
    candidate = (env.get(PREFIX + "TRUSTED_CODE_ROOT") or "").strip()
    if not candidate:
        # preserve all legacy defaults; no new flag means old behavior.
        return {
            "enabled": False, "code_root": LEGACY_APP,
            "runtime_root": LEGACY_ROOT, "candidate_only": True,
        }
    sha = (env.get(PREFIX + "EXACT_MERGED_SHA") or "").strip()
    state = Path(env.get(PREFIX + "MUTABLE_RUNTIME_ROOT") or str(LEGACY_ROOT))
    base = Path(env.get(PREFIX + "RELEASE_BASE") or str(RELEASE_BASE))
    roots = plan(sha, Path(candidate), state, base)
    code = roots["code"]
    script = Path(script_file)
    # Prevent setting /opt code root while actually running executable code
    # from the old mutable source directory.
    expected_script = code / "scripts" / script.name
    if script.is_symlink() or expected_script.is_symlink():
        raise PathContractError("symlinked entrypoint is not trusted")
    if script.resolve(strict=False) != expected_script.resolve(strict=False):
        raise PathContractError("the currently executing script is outside the exact release")
    if not script.is_file():
        raise PathContractError("candidate executable not present")
    # Search paths which point inside mutable runtime must not survive opt-in.
    for raw in (search_path if search_path is not None else sys.path):
        if not raw:
            raise PathContractError("unknown cwd-relative Python import entry")
        item = Path(raw)
        if not item.is_absolute():
            raise PathContractError("relative Python import entry")
        resolved = item.resolve(strict=False)
        # Exempt no legacy code entries, including parent-level ".".
        if resolved.is_relative_to(state.resolve(strict=False)):
            raise PathContractError("legacy runtime may not remain in Python search path")
    # Existing already-loaded project modules could preempt release imports.
    for name, mod in tuple(sys.modules.items()):
        if name == "screener_v33" or name.startswith("screener_v33."):
            origin = getattr(mod, "__file__", None)
            if not origin or not Path(origin).resolve(strict=False).is_relative_to(
                code.resolve(strict=False)
            ):
                raise PathContractError("previously loaded project module from outside release")
    return {
        "enabled": True, "code_root": code, "runtime_root": state,
        "candidate_only": True, "sha": sha,
        "deployment_authorized": False,
    }


def child_code_path(selected: Mapping[str, object], rel: str) -> Path:
    if not selected.get("enabled"):
        raise PathContractError("child code path requires candidate opt-in")
    contract = {
        "code": selected["code_root"],
        "state": selected["runtime_root"],
        "sha": selected["sha"], "ready": False,
    }
    return lookup(contract, "code", rel)


def reject_legacy_executable(
    selected: Mapping[str, object], *,
    scanner: Path, client: Path, interpreter: Path,
) -> None:
    if not selected.get("enabled"):
        return
    expected_scanner = child_code_path(selected, "scripts/spot_v4_bs_fresh_rotation_top10_v1.py")
    expected_client = child_code_path(selected, "screener_v33/client.py")
    if scanner.resolve(strict=False) != expected_scanner.resolve(strict=False):
        raise PathContractError("scanner is not exact release-local")
    if client.resolve(strict=False) != expected_client.resolve(strict=False):
        raise PathContractError("client is not exact release-local")
    if not interpreter.is_absolute() or ".." in interpreter.parts:
        raise PathContractError("interpreter must be absolute and normalized")
    if interpreter.resolve(strict=False).is_relative_to(
        Path(selected["runtime_root"]).resolve(strict=False)
    ):
        raise PathContractError("legacy mutable interpreter prohibited")
    # An external Python venv is not declared trusted just because it isn't
    # inside the old runtime: separate interpreter/site-packages ACL required.


# Only used when a S8 candidate release is explicitly selected.
# Do not carry Python/import/linker startup injection into child processes.
_CANDIDATE_DENIED_ENV = frozenset({
    "LD_PRELOAD", "LD_LIBRARY_PATH", "LD_AUDIT", "LD_DEBUG",
    "BASH_ENV", "ENV", "GCONV_PATH",
})


def candidate_child_environment(
    selected: Mapping[str, object], inherited: Mapping[str, str],
    *, external_code_root: Path | None = None,
) -> dict[str, str]:
    """Return a proposed scrubbed child env; never starts a subprocess.

    External Micro Sonar uses its own separately pinned worktree; supplying
    external_code_root is a separate provenance obligation, not a pass.
    The parent must separately audit the interpreter, hooks, site-packages,
    shared libraries and the target script before any candidate activation.
    """
    if not selected.get("enabled"):
        raise PathContractError("candidate child env requires explicit opt-in")
    code = Path(selected["code_root"])
    target = code if external_code_root is None else Path(external_code_root)
    if not target.is_absolute() or ".." in target.parts or not target.is_dir():
        raise PathContractError("child import root must be an existing absolute directory")
    if target.resolve(strict=False).is_relative_to(
        Path(selected["runtime_root"]).resolve(strict=False)
    ):
        raise PathContractError("mutable runtime may not be a child import root")
    # Do not propagate service auth material into the S8 child process tree.
    # This is opt-in candidate-only; legacy execution remains unchanged.
    denied_markers = (
        "API_KEY", "API_SECRET", "SECRET", "TOKEN", "PASSWORD",
        "PASSWD", "CREDENTIAL", "AUTHORIZATION", "PRIVATE_KEY",
        "SIGNING_KEY", "WEBHOOK", "COOKIE", "SESSION_KEY",
    )
    result = {
        k: v for k, v in inherited.items()
        if (not k.startswith("PYTHON")
            and k not in _CANDIDATE_DENIED_ENV
            and not any(marker in k.upper() for marker in denied_markers))
    }
    result["PYTHONPATH"] = str(target)
    result["PYTHONNOUSERSITE"] = "1"
    result["PYTHONDONTWRITEBYTECODE"] = "1"
    return result


# The dedicated UID980 writer's only approved state home. Not an import root.
# This is NOT a deployment approval or replacement for operator ACL attestation.
PROTECTED_MICRO_STATE_ROOT = Path(
    "/opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1"
)


def protected_micro_latest(*, require_latest: bool = True) -> Path:
    """Reject a missing, symlinked, or non-root-controlled Micro state boundary.

    The UID980 ACL is independently attested at the G3 gate. Root operators
    retain responsibility for verifying file provenance before S8 activation.
    """
    root = PROTECTED_MICRO_STATE_ROOT
    for parent in (root.parent.parent.parent, root.parent.parent, root.parent):
        try:
            meta = parent.lstat()
        except OSError as exc:
            raise PathContractError("protected Micro parent unavailable") from exc
        if (not stat.S_ISDIR(meta.st_mode) or meta.st_uid != 0
                or (meta.st_mode & 0o022)):
            raise PathContractError("protected Micro parent not root controlled")
    try:
        meta = root.lstat()
    except OSError as exc:
        raise PathContractError("protected Micro directory unavailable") from exc
    if (not stat.S_ISDIR(meta.st_mode) or meta.st_uid != 0
            or meta.st_gid != 0 or (meta.st_mode & 0o007)):
        raise PathContractError("protected Micro directory untrusted")
    latest = root / "latest.json"
    if require_latest:
        try:
            state_meta = latest.lstat()
        except OSError as exc:
            raise PathContractError("protected Micro latest unavailable") from exc
        if (not stat.S_ISREG(state_meta.st_mode)
                or state_meta.st_uid not in (0, 980)
                or state_meta.st_mode & 0o007):
            raise PathContractError("protected Micro latest untrusted")
    return latest
