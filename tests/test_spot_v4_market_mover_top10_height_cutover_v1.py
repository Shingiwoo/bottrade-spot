from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_market_mover_top10_cutover_is_exact_sha_and_root_only():
    s=(ROOT/"deploy/market_mover_top10_height_v1/cutover.sh").read_text()
    assert "ROOT_REQUIRED" in s
    assert "EXACT_GIT_SHA_REQUIRED" in s
    assert 'SCRIPT_REL=deploy/market_mover_top10_height_v1/cutover.sh' in s
    assert 'gitc archive "$SHA" spot_v4_web' in s
    assert 'EXPECTED="$(gitc rev-parse "$SHA:$SCRIPT_REL")"' in s
    assert 'ACTUAL="$(gitc hash-object "$0")"' in s


def test_market_mover_top10_cutover_preserves_view_and_safety_contract():
    s=(ROOT/"deploy/market_mover_top10_height_v1/cutover.sh").read_text()
    for token in (
        # This historical exact-SHA cutover requires its OWN original bundle
        # version. Do not mutate the archived root-only deployment contract.
        "/static/app.css?v=10a34",
        "max-height:none;",
        "overflow-y:visible;",
        "max-height:320px;",
        "slice(0, 10)",
        'href="/sonar-v2"',
        "spot-v4-unified-bs-v1.timer",
        "spot-v4-canonical-signal-dev-paper-v1.timer",
        "BE_TIMERS_ENABLED=0",
        "FINAL_STATUS=PASS_MARKET_MOVER_TOP10_HEIGHT_V1_EXACT_SHA_CUTOVER",
    ):
        assert token in s


def test_market_mover_top10_cutover_has_atomic_rollback():
    s=(ROOT/"deploy/market_mover_top10_height_v1/cutover.sh").read_text()
    assert 'mv -Tf "$CURRENT.new" "$CURRENT"' in s
    assert 'mv -Tf "$CURRENT.rollback" "$CURRENT"' in s
    assert "FAIL_MARKET_MOVER_TOP10_HEIGHT_ROLLED_BACK" in s


def test_market_mover_top10_preflight_uses_fixed_string_grep_for_js_literals():
    s=(ROOT/"deploy/market_mover_top10_height_v1/cutover.sh").read_text()
    assert "grep -Fq -- 'const visible = (rows || []).slice(0, 10);'" in s
    assert "grep -q 'const visible = (rows || []).slice(0, 10);'" not in s
    source_lines=[
        line.strip()
        for line in s.splitlines()
        if line.strip().startswith("grep ") and "SOURCE PREFLIGHT" not in line
    ]
    assert source_lines
    assert all("grep -Fq -- " in line for line in source_lines[:6])
