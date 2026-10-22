from pathlib import Path
import shutil
import subprocess
import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_public_sonar_does_not_depend_on_private_research_api():
    js = (ROOT/'spot_v4_web/static/sonar.js').read_text()
    html = (ROOT/'spot_v4_web/static/sonar.html').read_text()
    assert 'fetch("/api/v2/research/evidence"' not in js
    assert 'payload.fast_evidence?.status === "AVAILABLE"' in js
    assert 'if (!evidenceResponse.ok) throw' not in js
    assert 'SNAPSHOT LAMA' in js
    assert 'FAST evidence internal belum tersedia.' in js
    assert 'sonar-backend-fast-20261023' in html
    assert 'canonical_ready' not in js


def test_browserless_js_sonar_and_private_evidence_failure_isolation():
    node = shutil.which('node')
    if not node:
        pytest.skip('node runtime not installed')
    result = subprocess.run(
        [node,str(ROOT/'tests/browser/sonar_public_private_evidence_isolation_20261022.js')],
        capture_output=True,text=True,timeout=18,
    )
    assert result.returncode == 0, result.stdout+result.stderr
    assert 'SONAR_PUBLIC_PRIVATE_EVIDENCE_ISOLATION=6 PASS' in result.stdout
