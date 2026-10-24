"""HTML navigation must not outlive its content-hashed JS references."""
from pathlib import Path
import hashlib
ROOT=Path(__file__).resolve().parents[1]/"spot_v4_web"

def test_page_no_store_on_outer_navigation_route():
    s=(ROOT/"app.py").read_text()
    assert 'response = web_noindex_headers(response, path)' in s
    assert 'if path in ("/", "/macro") and request.method in {"GET", "HEAD"}:' in s
    assert 'response.headers["Cache-Control"] = "private, no-store, max-age=0"' in s
    assert 'response.headers["Pragma"] = "no-cache"' in s

def test_entry_points_load_sha_versioned_macro_js():
    for page,js in [('macro.html','macro.js'),('index.html','macro-summary-modal.js')]:
        raw=(ROOT/"static"/js).read_bytes()
        fp=hashlib.sha256(raw).hexdigest()[:16]
        html=(ROOT/"static"/page).read_text()
        assert f'/static/{js}?v=sha256-{fp}' in html
