"""S8R-4M passive Python startup provenance inventory; never execute Python.

Reads metadata and .pth text only. This cannot prove origin of already loaded
modules, interpreter compiled binary dependencies, dynamic import hooks,
nested subprocesses or effective root ACL. Verdict ALWAYS blocks deployment.
"""
from __future__ import annotations
from pathlib import Path
import os
import re
import stat
from typing import Any

_IMPORT_STMT = re.compile(r"^\s*import[ \t]")
HOOK_NAMES = ("sitecustomize.py", "usercustomize.py")
SENSITIVE_PY_VARS = ("PYTHONPATH", "PYTHONHOME", "PYTHONUSERBASE",
                     "PYTHONSTARTUP", "PYTHONINSPECT", "PYTHONWARNINGS")
SENSITIVE_LINKER_VARS = ("LD_PRELOAD", "LD_LIBRARY_PATH", "LD_AUDIT")


def inspect(interpreter: Path, *, mutable_runtime_root: Path,
            environment: dict[str, str] | None = None) -> dict[str, Any]:
    executable = Path(interpreter)
    state = Path(mutable_runtime_root).resolve(strict=False)
    env = dict(environment or {})
    blockers: list[str] = []
    if not executable.is_absolute() or ".." in executable.parts:
        blockers.append("INTERPRETER_NOT_NORMALIZED_ABSOLUTE")
    resolved = executable.resolve(strict=False)
    if resolved.is_relative_to(state) or executable.is_relative_to(state):
        blockers.append("INTERPRETER_UNDER_MUTABLE_RUNTIME")
    if not executable.is_file():
        blockers.append("INTERPRETER_MISSING")
    info: dict[str, Any] = {
        "path": str(executable), "resolved": str(resolved),
        "symlink": executable.is_symlink(),
    }
    try:
        st = executable.stat()
        info.update(owner_uid=st.st_uid, mode=oct(stat.S_IMODE(st.st_mode)),
                    group_or_other_writable=bool(st.st_mode & 0o022),
                    observer_can_write=os.access(executable, os.W_OK))
    except OSError:
        blockers.append("INTERPRETER_METADATA_UNAVAILABLE")
    # The venv interpreter symlink alone is not enough: .pth files are
    # automatically processed by site.py and can execute import statements.
    env_root = executable.parent.parent
    cfg = env_root / "pyvenv.cfg"
    if not cfg.is_file():
        blockers.append("VENV_CONFIG_MISSING_OR_UNVERIFIED")
    pth: list[dict[str, Any]] = []
    paths = sorted((env_root / "lib").glob("python*/site-packages"))
    if not paths:
        blockers.append("SITE_PACKAGES_LOCATION_UNVERIFIED")
    for directory in paths:
        if directory.resolve(strict=False).is_relative_to(state):
            blockers.append("SITE_PACKAGES_UNDER_MUTABLE_RUNTIME")
        if os.access(directory, os.W_OK):
            blockers.append("SITE_PACKAGES_WRITABLE_BY_AUDITOR")
        for file in sorted(directory.glob("*.pth")):
            try:
                lines = file.read_text(encoding="utf-8").splitlines()
                script_lines = sum(bool(_IMPORT_STMT.match(line)) for line in lines)
                path_lines = sum(
                    bool(line.strip() and not line.lstrip().startswith("#")
                         and not _IMPORT_STMT.match(line)) for line in lines
                )
                item = {"name": file.name, "import_lines": script_lines,
                        "path_lines": path_lines, "auditor_write": os.access(file, os.W_OK)}
                pth.append(item)
                if script_lines:
                    blockers.append("PTH_EXECUTABLE_IMPORT_HOOK")
                if path_lines:
                    blockers.append("PTH_IMPORT_PATH_INJECTION_NOT_ATTESTED")
                if os.access(file, os.W_OK):
                    blockers.append("PTH_WRITABLE_BY_AUDITOR")
            except (OSError, UnicodeError):
                blockers.append("PTH_CONTENT_UNREADABLE")
        for hook in HOOK_NAMES:
            if (directory / hook).exists():
                blockers.append("SITE_CUSTOMIZATION_HOOK_REQUIRES_REVIEW")
    for key in (*SENSITIVE_PY_VARS, *SENSITIVE_LINKER_VARS):
        if env.get(key):
            blockers.append("INHERITED_STARTUP_ENV:" + key)
    return {
        "model": "SPOT_V4_S8_PYTHON_STARTUP_PROVENANCE_READONLY_V1",
        "interpreter": info,
        "site_packages_count": len(paths),
        "pth": pth,
        "blockers": sorted(set(blockers)),
        "interpreter_binary_and_dependency_attested": False,
        "root_acl_attested": False,
        "transitive_import_hooks_attested": False,
        "exchange_order_capability_attested": False,
        "deployment_authorized": False,
        "verdict": "PYTHON_STARTUP_PROVENANCE_NOT_ATTESTED_NO_DEPLOY",
        "executes_interpreter": False,
        "mutates_state": False,
    }
