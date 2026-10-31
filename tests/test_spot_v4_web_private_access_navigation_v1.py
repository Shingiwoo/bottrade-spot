"""Security and global-navigation checks for presentation-only web access."""
import json
from pathlib import Path

from spot_v4_web import web_access as access


def test_hidden_pages_and_dedicated_apis_fail_closed():
    for path in ("/observation", "/performance", "/account", "/research",
                 "/api/v2/observation", "/api/v2/observation/false-negative",
                 "/api/v2/performance/evidence", "/api/v2/performance/daily", "/api/v2/account/performance",
                 "/api/research/latest", "/api/v2/research/evidence",
                 "/static/research.js", "/static/account.css"):
        assert access.private_path(path), path
    for path in ("/", "/macro", "/candidate", "/sonar", "/sonar-v2",
                 "/capital-rotation", "/api/latest", "/api/v2/candidate-detail/BTCUSDT"):
        assert not access.private_path(path), path
    assert access.is_html_asset("/static/performance.html")
    assert access.is_html_asset("/static/index.html")


def test_unified_nav_and_noindex_for_every_page():
    root = '<html><head></head><body><details class="nav-menu" id="navMenu"><summary>Menu</summary><nav class="page-tabs nav-menu-links"><a href="/research">Research</a></nav></details></body></html>'
    standard = '<html><head></head><body><nav class="page-tabs"><a href="/account">Account</a></nav></body></html>'
    macro = '<html><head></head><body><header class="top"><h1>Macro</h1></header></body></html>'
    for page in access.PAGES:
        markup = macro if page == "/macro" else root if page == "/" else standard
        output = access.render_page(markup, page)
        assert output.count('id="navMenu"') == 1
        assert 'name="robots"' in output
        assert 'href="/sonar-v2"' in output
        assert 'href="/capital-rotation"' in output
        for private in access.PRIVATE_PAGES:
            assert f'href="{private}"' not in output
        assert output.count("bs-global-nav-links") >= 1


def test_verifier_rotation_invalidates_existing_session(tmp_path, monkeypatch):
    target = tmp_path / "web-private-auth.json"
    monkeypatch.setenv(access.AUTH_FILE_ENV, str(target))
    monkeypatch.setattr("getpass.getpass", lambda _prompt: "a-strong-password-2026")
    access.set_password(target)
    assert target.stat().st_mode & 0o777 == 0o600
    assert access.verify_password("a-strong-password-2026")
    assert not access.verify_password("not-the-password")
    old_session = access.issue_session()
    assert old_session
    saved = json.loads(target.read_text())
    assert "a-strong-password-2026" not in target.read_text()
    request = type("Req", (), {"cookies": {access.COOKIE: old_session}})()
    assert access.authenticated(request)
    access.set_password(target)
    assert not access.authenticated(request)
    assert json.loads(target.read_text())["session_key"] != saved["session_key"]


def test_missing_auth_file_is_deny_by_default(tmp_path, monkeypatch):
    monkeypatch.setenv(access.AUTH_FILE_ENV, str(tmp_path / "missing.json"))
    assert not access.verify_password("anything")
    assert access.issue_session() is None
    request = type("Req", (), {"cookies": {access.COOKIE: "anything"}})()
    assert not access.authenticated(request)


def test_safe_redirect_is_not_open_redirect():
    assert access.safe_next("/account") == "/account"
    assert access.safe_next("https://evil.test") == "/observation"
    assert access.safe_next("//evil.test") == "/observation"


def test_public_nav_is_clear_indonesian_and_preserves_access_boundaries():
    """The injected menu owns the visible labels on both desktop and mobile."""
    root = '<html><head></head><body><details class="nav-menu" id="navMenu"><summary>Menu</summary><nav class="page-tabs"><a href="/">Home</a></nav></details></body></html>'
    html = access.render_page(root, "/")
    for url, name in (
        ("/", "Pantauan Utama"),
        ("/candidate", "Detail Kandidat"),
        ("/capital-rotation", "Rotasi Modal"),
        ("/macro", "Macro BTC"),
    ):
        assert f'href="{url}"' in html
        assert name in html
    assert 'href="/observation"' not in html
    assert 'href="/research"' not in html
    assert html.count('id="navMenu"') == 1
    assert 'aria-current="page"' in html


def test_mobile_global_nav_stays_in_viewport_and_supports_touch_scrolling():
    """The injected menu, not the static root CSS, owns responsive navigation."""
    root = '<html><head></head><body><details class="nav-menu" id="navMenu"><summary>Menu</summary><nav class="page-tabs"><a href="/">Home</a></nav></details></body></html>'
    output = access.render_page(root, "/")
    assert output.count('class="bs-global-nav-links"') == 1
    assert "max-width:calc(100vw - 24px)" in output
    assert "@media (max-width:900px)" in output
    assert ".bs-global-nav-links { left:0; right:auto;" in output
    assert "width:min(260px,calc(100vw - 24px)); min-width:0;" in output
    assert "max-height:min(70vh,470px)" in output
    assert "overflow-y:auto" in output
    assert "-webkit-overflow-scrolling:touch" in output
    assert "touch-action:pan-y" in output
    assert "white-space:normal; overflow-wrap:anywhere" in output
