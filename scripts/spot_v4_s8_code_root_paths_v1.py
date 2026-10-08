"""S8R-4J candidate release path planning only; not integrated in runtime."""
from pathlib import Path
import re

class PathContractError(ValueError):
    pass

def plan(sha, code_root, state_root, release_base):
    if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise PathContractError("exact SHA required")
    code, state, base = (Path(x) for x in (code_root, state_root, release_base))
    if any(not x.is_absolute() or ".." in x.parts for x in (code, state, base)):
        raise PathContractError("absolute normalized paths required")
    if code != base / sha / "app":
        raise PathContractError("code path mismatches SHA")
    if code.is_relative_to(state) or state.is_relative_to(base) or base.is_relative_to(state):
        raise PathContractError("code and state must be disjoint")
    real_code = code.resolve(strict=False)
    real_state = state.resolve(strict=False)
    if real_code.is_relative_to(real_state) or real_state.is_relative_to(real_code):
        raise PathContractError("resolved code and state roots overlap")
    if any(x.is_symlink() for x in (code, *code.parents)):
        raise PathContractError("symbolic link in code path")
    return {"code": code, "state": state, "sha": sha, "ready": False}

def lookup(contract, kind, rel):
    if not isinstance(rel, str) or not rel or rel.startswith("/") or "\\" in rel:
        raise PathContractError("invalid relative path")
    raw = rel.split("/")
    if any(x in ("", ".", "..") for x in raw):
        raise PathContractError("traversal prohibited")
    allowed = {"code": ("scripts", "screener_v33"), "state": ("research", "state", "logs")}
    if kind not in allowed or len(raw) < 2 or raw[0] not in allowed[kind]:
        raise PathContractError("incorrect namespace")
    if kind == "code" and Path(rel).suffix not in (".py", ".sh", ".so"):
        raise PathContractError("invalid code suffix")
    result = contract[kind] / rel
    if kind == "code" and any(x.is_symlink() for x in (result, *result.parents)):
        raise PathContractError("code symlink prohibited")
    if not result.resolve(strict=False).is_relative_to(contract[kind].resolve(strict=False)):
        raise PathContractError("lookup escapes namespace")
    return result
