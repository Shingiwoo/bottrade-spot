from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_layout_cutover_is_root_only_exact_sha_and_git_first():
    s=(ROOT/"deploy/comparison_noscroll_equal_movers_v1/cutover.sh").read_text()
    assert "ROOT_REQUIRED" in s
    assert "EXACT_GIT_SHA_REQUIRED" in s
    assert 'SCRIPT_REL=deploy/comparison_noscroll_equal_movers_v1/cutover.sh' in s
    assert 'gitc archive "$SHA" spot_v4_web' in s
    assert 'EXPECTED="$(gitc rev-parse "$SHA:$SCRIPT_REL")"' in s
    assert 'ACTUAL="$(gitc hash-object "$0")"' in s


def test_layout_cutover_preflight_uses_fixed_string_literals():
    s=(ROOT/"deploy/comparison_noscroll_equal_movers_v1/cutover.sh").read_text()
    preflight=s.split('echo "=== 4. SOURCE PREFLIGHT ==="',1)[1].split('echo "=== 5. IMMUTABLE RELEASE ==="',1)[0]
    grep_lines=[line.strip() for line in preflight.splitlines() if line.strip().startswith("grep ")]
    assert grep_lines
    assert all("grep -Fq -- " in line for line in grep_lines)
    assert "overflow-x:hidden;" in preflight
    assert "overflow-y:visible;" in preflight
    assert ".mover-table tbody tr { height:27px; }" in preflight


def test_layout_cutover_preserves_safety_and_rollback():
    s=(ROOT/"deploy/comparison_noscroll_equal_movers_v1/cutover.sh").read_text()
    for token in (
        "spot-v4-unified-bs-v1.timer",
        "spot-v4-canonical-signal-dev-paper-v1.timer",
        "BE_TIMERS_ENABLED=0",
        "FAIL_COMPARISON_NOSCROLL_EQUAL_MOVERS_ROLLED_BACK",
        'mv -Tf "$CURRENT.new" "$CURRENT"',
        'mv -Tf "$CURRENT.rollback" "$CURRENT"',
        "FINAL_STATUS=PASS_COMPARISON_NOSCROLL_EQUAL_MOVERS_V1_EXACT_SHA_CUTOVER",
    ):
        assert token in s
