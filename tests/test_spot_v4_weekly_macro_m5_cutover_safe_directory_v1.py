from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "deploy/weekly_macro_m5/cutover.sh"


def test_m5_cutover_resolves_repo_without_git_before_safe_directory():
    src = SCRIPT.read_text(encoding="utf-8")
    repo_line = 'REPO="$(cd "$(dirname "$0")/../.." && pwd -P)"'
    safe_line = 'export GIT_CONFIG_KEY_0=safe.directory'
    first_git = 'git -C "$REPO" rev-parse --show-toplevel'
    assert repo_line in src
    assert safe_line in src
    assert 'export GIT_CONFIG_VALUE_0="$REPO"' in src
    assert src.index(repo_line) < src.index(safe_line) < src.index(first_git)
    assert 'git config --global' not in src


def test_m5_cutover_preserves_exact_sha_and_dirty_source_guards():
    src = SCRIPT.read_text(encoding="utf-8")
    assert '[[ "$(git -C "$REPO" rev-parse HEAD)" == "$SHA" ]]' in src
    assert 'git -C "$REPO" diff --quiet' in src
    assert 'git -C "$REPO" diff --cached --quiet' in src
    assert 'ROOT_REQUIRED' in src
    assert 'EXACT_GIT_SHA_REQUIRED' in src
