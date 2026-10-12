"""Source-only SMC14 reference UI contract."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
UI = (ROOT/"spot_v4_web/static/candidate-workspace.js").read_text()
LABELS = (
    "DOUBLE_BOTTOM", "DOUBLE_TOP", "BULLISH_FLAG", "BEARISH_FLAG",
    "ASCENDING_TRIANGLE", "DESCENDING_TRIANGLE", "FALLING_WEDGE", "RISING_WEDGE",
    "INVERSE_HEAD_AND_SHOULDERS", "HEAD_AND_SHOULDERS", "CUP_AND_HANDLE",
    "BEARISH_PENNANT", "SYMMETRICAL_TRIANGLE", "SYMMETRICAL_PENNANT",
)

def test_exact_native_14_pattern_labels():
    block = UI.split("const SMC14_PATTERN_REFERENCE = ", 1)[1].split("]);", 1)[0]
    ids = tuple(re.findall(r'^  \["([A-Z_]+)",', block, flags=re.M))
    assert ids == LABELS

def test_collapsible_non_authoritative():
    assert '<details class="smc14-reference">' in UI
    assert "DATA BELUM TERSEDIA DI UI" in UI
    assert "Bukan hasil deteksi" in UI
    assert "smc14PatternReferenceHtml()" in UI

def test_no_network_or_trading_calls():
    block = UI.split("function smc14PatternReferenceHtml()", 1)[1].split("function renderCandidateDetail", 1)[0]
    assert "fetch(" not in block
    assert "sendMessage" not in block
    assert "escapeHtml(" in block
