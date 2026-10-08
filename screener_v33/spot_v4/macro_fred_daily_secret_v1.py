from __future__ import annotations

"""Read-only root-owned FRED secret loader; never prints key or path contents."""
from pathlib import Path
import stat


def read_root_secret(path:Path) -> str|None:
    if path.is_symlink() or not path.is_file():
        return None
    try:
        info=path.stat()
        if info.st_uid!=0 or stat.S_IMODE(info.st_mode)!=0o600 or info.st_size>128:
            return None
        return path.read_text(encoding="ascii").strip()
    except (OSError,UnicodeError):
        return None