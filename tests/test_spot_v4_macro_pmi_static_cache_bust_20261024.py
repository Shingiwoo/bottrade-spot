"""Regression: immutable JS with reused etf-dual version masks reported PMI."""
from pathlib import Path
import hashlib,re
ROOT=Path(__file__).resolve().parents[1]/"spot_v4_web"

def test_macro_pmi_script_version_matches_exact_js_content():
    html=(ROOT/"static/macro.html").read_text()
    js=(ROOT/"static/macro.js").read_bytes()
    key=hashlib.sha256(js).hexdigest()[:16]
    assert f'/static/macro.js?v=sha256-{key}' in html
    assert 'etf-dual-20261023-r1' not in re.search(r'/static/macro.js\?v=[^"]+',html).group(0)
    assert b"TERLAPOR" in js
    assert b"M2 BELUM VERIFIED" in js

def test_live_monitor_script_version_matches_exact_js_content():
    html=(ROOT/"static/index.html").read_text()
    js=(ROOT/"static/macro-summary-modal.js").read_bytes()
    key=hashlib.sha256(js).hexdigest()[:16]
    assert f'/static/macro-summary-modal.js?v=sha256-{key}' in html
    assert b"Rilis terlapor:" in js

def test_mutable_macro_scripts_cannot_be_immutable_cached_again():
    app=(ROOT/"app.py").read_text()
    assert 'if path in ("/static/macro.js", "/static/macro-summary-modal.js"):' in app
    assert 'response.headers["Cache-Control"] = "no-cache, must-revalidate"' in app
    assert 'response.headers["Cache-Control"] = "public, max-age=31536000, immutable"' in app
    # No changes to API no-store or page no-cache semantics.
    assert 'response.headers["Cache-Control"] = "no-store"' in app
    assert 'response.headers["Cache-Control"] = "no-cache"' in app

def test_pmi_reported_values_not_written_to_official_event_states():
    code=(ROOT/"macro_roadmap.py").read_text()
    assert 'response["macro_weekend_update"]' in code
    assert '_event["reported_actual"]' in code
    assert '"actual_verified":False' in code
    assert '_event["correction"]=' not in code
