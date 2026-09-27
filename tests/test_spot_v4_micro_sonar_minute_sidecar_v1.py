from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "scripts/spot_v4_canonical_signal_dev_paper_v1.py"
INACTIVE_MULTI = (
    ROOT / "scripts/spot_v4_multi_strategy_paper_telegram_public_episode_v3.py"
)


def test_micro_sonar_minute_sidecar_is_owned_by_active_minute_consumer():
    text = SOURCE.read_text(encoding="utf-8")
    assert "MICRO_SONAR_EXPECTED_SHA" in text
    assert "994abf0419d26959135771616f858107d65877b7" in text
    assert "def _run_micro_sonar_sidecar()" in text
    assert '"status": "FAIL_OPEN_SHA_MISMATCH"' in text
    assert '"decision_authority": "NONE"' in text
    assert '"execution_effect": "NONE"' in text
    assert "if primary_rc == 0 and not args.activate_only:" in text
    assert "return primary_rc" in text


def test_inactive_multi_strategy_wrapper_is_not_a_second_scheduler_owner():
    text = INACTIVE_MULTI.read_text(encoding="utf-8")
    assert "MICRO_SONAR_MINUTE_SIDECAR" not in text
    assert "MICRO_SONAR_EXPECTED_SHA" not in text


def test_sidecar_runs_after_primary_cycle_result_and_preserves_primary_rc():
    text = SOURCE.read_text(encoding="utf-8")
    main = text.split("def main() -> int:", 1)[1]
    assert main.index("result = run_cycle(") < main.index("primary_rc = (")
    assert main.index("primary_rc = (") < main.index("_run_micro_sonar_sidecar()")
    assert "SKIP_PRIMARY_NOT_RUNNABLE" in main
    assert "return primary_rc" in main



def test_detached_worktree_sha_guard_does_not_invoke_git_command():
    text = SOURCE.read_text(encoding="utf-8")
    helper = text.split("def _detached_worktree_head", 1)[1].split(
        "def _run_micro_sonar_sidecar", 1
    )[0]
    assert '".git"' in helper
    assert '"HEAD"' in helper
    assert "subprocess.run" not in helper
    sidecar = text.split("def _run_micro_sonar_sidecar", 1)[1].split(
        "def main()", 1
    )[0]
    assert "_detached_worktree_head(MICRO_SONAR_RUNTIME)" in sidecar
    assert '["git"' not in sidecar



def test_fast_qualification_runs_after_micro_and_preserves_primary_rc():
    text = SOURCE.read_text(encoding="utf-8")
    assert "def _run_sonar_fast_qualification_sidecar()" in text
    main = text.split("def main() -> int:", 1)[1]
    assert main.index("_run_micro_sonar_sidecar()") < main.index(
        "_run_sonar_fast_qualification_sidecar()"
    )
    assert 'if sidecar.get("status") == "PASS":' in main
    assert "SONAR_FAST_QUALIFICATION_SIDECAR=" in main
    assert "return primary_rc" in main


def test_major_mover_precursor_runs_between_micro_and_fast_without_becoming_gate():
    text = SOURCE.read_text(encoding="utf-8")
    assert "def _run_major_mover_precursor_sidecar()" in text
    main = text.split("def main() -> int:", 1)[1]
    micro_pos = main.index("_run_micro_sonar_sidecar()")
    precursor_pos = main.index("_run_major_mover_precursor_sidecar()")
    fast_pos = main.index("_run_sonar_fast_qualification_sidecar()")
    assert micro_pos < precursor_pos < fast_pos
    assert "MAJOR_MOVER_PRECURSOR_SIDECAR=" in main
    assert "Major-Mover is additive observability only" in main
    fast_gate = main[precursor_pos:fast_pos + 200]
    assert 'if sidecar.get("status") == "PASS":' in fast_gate
    assert 'if major_mover_precursor.get("status") == "PASS":' not in fast_gate


def test_major_mover_context_precedes_precursor_and_is_not_fast_gate():
    text = SOURCE.read_text(encoding="utf-8")
    assert "def _run_major_mover_context_sidecar()" in text
    main = text.split("def main() -> int:", 1)[1]
    micro_pos = main.index("_run_micro_sonar_sidecar()")
    context_pos = main.index("_run_major_mover_context_sidecar()")
    precursor_pos = main.index("_run_major_mover_precursor_sidecar()")
    fast_pos = main.index("_run_sonar_fast_qualification_sidecar()")
    assert micro_pos < context_pos < precursor_pos < fast_pos
    assert "MAJOR_MOVER_CONTEXT_SIDECAR=" in main
    assert "Context collection is optional enrichment" in main
    between = main[context_pos:fast_pos + 200]
    assert 'if major_mover_context.get("status") == "PASS":' not in between
