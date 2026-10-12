from pathlib import Path


def test_candidate_opportunity_path_flags():
    source = (Path(__file__).resolve().parents[2] / 'scripts/spot_v4_strategy_matrix_shadow_v1.py').read_text()
    for flag in ('--pure-bs-ledger', '--fresh-rotation-snapshot', '--fast-strength-snapshot'):
        assert flag in source
