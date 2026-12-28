"""Presentation-only access control, consistent navigation, and no-index policy.

No BS strategy/PAPER/BE mutations. The private password verifier is stored only
on the VPS, never committed. Failure to load it denies all private views.
"""
from __future__ import annotations

import argparse
import base64
import getpass
import hashlib
import hmac
import html
import json
import os
from pathlib import Path
import re
import secrets
import stat
import tempfile
import threading
import time

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from fastapi import Request
    from fastapi.responses import Response

PRIVATE_PAGES = frozenset({"/observation", "/performance", "/account", "/research"})
PRIVATE_API_PREFIXES = (
    "/api/v2/observation", "/api/v2/performance",
    "/api/v2/account", "/api/v2/research", "/api/research",
)
PAGES = {
    "/": "index.html",
    "/candidate": "candidate.html",
    "/sonar": "sonar.html",
    "/sonar-v2": "live-v2.html",
    "/live-v2": "live-v2.html",
    "/capital-rotation": "capital-rotation.html",
    "/macro": "macro.html",
    "/observation": "observation.html",
    "/performance": "performance.html",
    "/account": "account.html",
    "/research": "research.html",
    "/multi-strategy": "multi-strategy.html",
    "/snr-alerts": "snr-alerts.html",
}
PUBLIC_NAV = (
    ("/", "Pantauan Utama"),
    ("/candidate", "Detail Kandidat"),
    ("/sonar-v2", "SonarV2"),
    ("/sonar", "Sonar"),
    ("/capital-rotation", "Rotasi Modal"),
    ("/macro", "Macro BTC"),
    ("/multi-strategy", "Multi-Strategy Paper"),
    ("/snr-alerts", "SnR Alerts"),
)
AUTH_FILE_ENV = "BS_WEB_PRIVATE_AUTH_FILE"
DEFAULT_AUTH_FILE = "/etc/bottrade-spot/web-private-auth.json"
COOKIE = "bs_private_session"
SESSION_SECONDS = 8 * 60 * 60
ITERATIONS = 390_000
_ATTEMPTS = {}
_ATTEMPTS_LOCK = threading.Lock()

_ROOT_MENU_RE = re.compile(r'<details\s+class="nav-menu"\s+id="navMenu">.*?</details>', re.S)
_PAGE_MENU_RE = re.compile(r'<nav\s+class="page-tabs[^"]*"[^>]*>.*?</nav>', re.S)
_NAV_STYLE = """
<style id="bs-global-nav-style">
.bs-global-nav { position:relative; z-index:40; display:inline-block; font:500 14px system-ui,sans-serif; }
.bs-global-nav > summary { display:inline-block; cursor:pointer; padding:9px 14px; border:1px solid #66758d; border-radius:8px; background:#1c293d; color:#f3f6fd; list-style:none; }
.bs-global-nav > summary::-webkit-details-marker { display:none; }
.bs-global-nav[open] > summary { outline:2px solid #60a5fa; }
.bs-global-nav-links { position:absolute; top:calc(100% + 6px); right:0; min-width:210px; max-width:calc(100vw - 24px); max-height:min(70vh,470px); overflow-x:hidden; overflow-y:auto; overscroll-behavior-y:contain; -webkit-overflow-scrolling:touch; touch-action:pan-y; background:#122034; border:1px solid #52637d; border-radius:10px; padding:6px; box-shadow:0 12px 26px #0008; display:flex; flex-direction:column; }
.bs-global-nav-links a { display:block; color:#f8fafc; padding:10px 12px; text-decoration:none; border-radius:6px; white-space:nowrap; }
.bs-global-nav-links a:hover,.bs-global-nav-links a[aria-current="page"] { background:#304461; color:#fff; }
@media (max-width:900px) {
  .bs-global-nav-links { left:0; right:auto; width:min(260px,calc(100vw - 24px)); min-width:0; }
  .bs-global-nav-links a { white-space:normal; overflow-wrap:anywhere; }
}
</style>
"""


def auth_file_path() -> Path:
    return Path(os.environ.get(AUTH_FILE_ENV, DEFAULT_AUTH_FILE))


def _load_config() -> dict | None:
    try:
        path = auth_file_path()
        if not path.is_file() or path.is_symlink():
            return None
        mode = path.stat().st_mode
        if mode & (stat.S_IWGRP | stat.S_IWOTH | stat.S_IROTH):
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
        if (data.get("version") != 1 or data.get("iterations") != ITERATIONS
                or any(len(bytes.fromhex(data[key])) != length
                       for key, length in (("salt", 16), ("digest", 32), ("session_key", 32)))):
            return None
        return data
    except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError):
        return None


def verify_password(password: str) -> bool:
    cfg = _load_config()
    if cfg is None or not isinstance(password, str) or len(password) > 1024:
        return False
    actual = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(cfg["salt"]), ITERATIONS
    )
    return hmac.compare_digest(actual, bytes.fromhex(cfg["digest"]))


def _signature(cfg: dict, expiry: str) -> str:
    data = ("v1:" + expiry).encode("ascii")
    return hmac.new(bytes.fromhex(cfg["session_key"]), data, hashlib.sha256).hexdigest()


def authenticated(request: Request) -> bool:
    token = request.cookies.get(COOKIE, "")
    cfg = _load_config()
    if cfg is None or len(token) > 128:
        return False
    try:
        expiry, signature = token.split(".", 1)
        if not expiry.isdecimal() or int(expiry) <= int(time.time()):
            return False
        if int(expiry) > int(time.time()) + SESSION_SECONDS:
            return False
        return hmac.compare_digest(signature, _signature(cfg, expiry))
    except (ValueError, AttributeError):
        return False


def issue_session() -> str | None:
    cfg = _load_config()
    if cfg is None:
        return None
    expiry = str(int(time.time()) + SESSION_SECONDS)
    return expiry + "." + _signature(cfg, expiry)


def blocked_by_rate_limit(client_id: str) -> bool:
    now = time.monotonic()
    with _ATTEMPTS_LOCK:
        recent = [v for v in _ATTEMPTS.get(client_id, []) if now - v < 900]
        _ATTEMPTS[client_id] = recent
        return len(recent) >= 5


def record_failure(client_id: str) -> None:
    with _ATTEMPTS_LOCK:
        _ATTEMPTS.setdefault(client_id, []).append(time.monotonic())
        if len(_ATTEMPTS) > 2000:
            _ATTEMPTS.clear()


def reset_failures(client_id: str) -> None:
    with _ATTEMPTS_LOCK:
        _ATTEMPTS.pop(client_id, None)


def private_path(path: str) -> bool:
    if path in PRIVATE_PAGES:
        return True
    if any(path == prefix or path.startswith(prefix + "/") for prefix in PRIVATE_API_PREFIXES):
        return True
    if path.startswith("/static/"):
        filename = path.removeprefix("/static/").split("/", 1)[0]
        return any(filename.startswith(page + ".") for page in ("observation", "performance", "account", "research"))
    return False


def is_html_asset(path: str) -> bool:
    return path.startswith("/static/") and path.lower().endswith((".html", ".htm"))


def safe_next(value: str | None) -> str:
    return value if value in PRIVATE_PAGES else "/observation"


def deny_private(request: Request) -> Response:
    from fastapi.responses import JSONResponse, RedirectResponse
    path = request.url.path
    if path.startswith("/api/") or path.startswith("/static/"):
        return JSONResponse(status_code=401, content={"detail": "Authentication required"})
    target = safe_next(path)
    return RedirectResponse("/private/login?next=" + target, status_code=303)


def _global_menu(page: str) -> str:
    current = "/sonar-v2" if page == "/live-v2" else page
    links = []
    for href, title in PUBLIC_NAV:
        active = ' aria-current="page"' if href == current else ""
        links.append(f'<a href="{href}"{active}>{html.escape(title)}</a>')
    return ('<details class="bs-global-nav" id="navMenu">'
            '<summary id="navMenuTrigger" aria-label="Navigasi global">Menu ▾</summary>'
            '<nav class="bs-global-nav-links" aria-label="Navigasi halaman">'
            + "".join(links) + '</nav></details>')


def render_page(markup: str, page: str) -> str:
    markup = markup.replace("<head>", '<head>\n<meta name="robots" content="noindex,nofollow,noarchive,nosnippet">\n' + _NAV_STYLE, 1)
    nav = _global_menu(page)
    if _ROOT_MENU_RE.search(markup):
        markup = _ROOT_MENU_RE.sub(lambda _m: nav, markup, count=1)
    elif _PAGE_MENU_RE.search(markup):
        markup = _PAGE_MENU_RE.sub(lambda _m: nav, markup, count=1)
    elif page == "/macro":
        markup = markup.replace('<header class="top">', '<header class="top">\n' + nav, 1)
    return markup


def noindex_headers(response: Response, path: str) -> Response:
    response.headers["X-Robots-Tag"] = "noindex, nofollow, noarchive, nosnippet"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["X-Content-Type-Options"] = "nosniff"
    if path in PRIVATE_PAGES or path.startswith("/private/") or private_path(path):
        response.headers["Cache-Control"] = "no-store, private"
        response.headers["Vary"] = "Cookie"
    return response


_LOGIN_HTML = """<!doctype html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,nofollow,noarchive">
<title>Akses Privat · Bottrade</title>
<style>body{font:16px system-ui;background:#0b1423;color:#eff4ff;min-height:100vh;display:grid;place-items:center;margin:0}
main{width:min(90vw,380px);padding:30px;border:1px solid #3b526c;border-radius:14px;background:#132238}
input,button{box-sizing:border-box;width:100%;padding:13px;margin:10px 0;border-radius:8px;font:inherit}
input{background:#0a1524;color:#fff;border:1px solid #68809c}button{background:#2563eb;border:0;color:white;cursor:pointer}
small{color:#aec0d5}#msg{color:#ffc0bd}a{color:#b1d1ff}</style></head>
<body><main><h1>Akses Privat</h1><p>Halaman internal Bottrade-Spot.</p>
<form id="login"><label>Password<input type="password" id="password" required autofocus autocomplete="current-password"></label>
<button type="submit">Masuk</button></form><p id="msg" role="status"></p>
<small><a href="/">Kembali ke Live Monitor</a></small></main>
<script>
const target=new URLSearchParams(location.search).get("next")||"/observation";
document.getElementById("login").addEventListener("submit",async e=>{
 e.preventDefault();const p=document.getElementById("password"),msg=document.getElementById("msg");
 msg.textContent="Memeriksa…";
 try {const r=await fetch("/private/login",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({password:p.value,next:target}),credentials:"same-origin"});
 const data=await r.json();if(!r.ok){msg.textContent="Password salah, belum dikonfigurasi, atau terlalu banyak percobaan.";return;}
 p.value="";location.replace(data.redirect);
 }catch(_){msg.textContent="Tidak dapat menghubungi server.";}
});
</script></body></html>"""


def login_html() -> str:
    return _LOGIN_HTML


def set_password(destination: Path) -> None:
    password = getpass.getpass("Password baru (minimal 12 karakter): ")
    confirm = getpass.getpass("Ulangi password: ")
    if len(password) < 12 or password != confirm:
        raise SystemExit("Password minimal 12 karakter dan harus cocok; tidak ada perubahan.")
    salt = secrets.token_bytes(16)
    record = {
        "version": 1, "iterations": ITERATIONS,
        "salt": salt.hex(),
        "digest": hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS).hex(),
        "session_key": secrets.token_hex(32),
    }
    destination.parent.mkdir(parents=True, exist_ok=True, mode=0o750)
    fd, tempname = tempfile.mkstemp(prefix=".web-auth-", dir=str(destination.parent))
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(record, handle)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tempname, destination)
    finally:
        if os.path.exists(tempname):
            os.unlink(tempname)
    print("Verifier tersimpan. Semua sesi lama otomatis tidak valid.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Bottrade private web password rotation (interactive).")
    parser.add_argument("action", choices=("set-password",))
    parser.add_argument("--file", default=DEFAULT_AUTH_FILE)
    args = parser.parse_args()
    set_password(Path(args.file))
