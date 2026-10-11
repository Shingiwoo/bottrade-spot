"""P0.12C one-shot root-cron owner mapping: non-authoritative safety checks."""
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/"scripts/ops/spot_v4_s8_p012c_affected_writer_cron_map_readonly_v1.py"
P012B=ROOT/"scripts/ops/spot_v4_s8_p012b_scoped_paper_checkpoint_restore_root_v1.py"
spec=spec_from_file_location("p012c_scoped",SOURCE)
m=module_from_spec(spec)
spec.loader.exec_module(m)

def test_domains_exact_same_as_successful_checkpoint():
    t=P012B.read_text()
    i=t.index("DOMAINS = (")
    known=set(re.findall(r'"(spot_v4_[a-z0-9_]+)"',t[i:t.index("\n)",i)]))
    assert len(known)==18
    assert set(m.DOMAINS)==known

def test_prefix_only_safe_python_script_extraction():
    s="/home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_strategy_matrix_shadow_v1.py"
    assert m.source_script("/usr/bin/python3 "+s+" --dry-run").name==Path(s).name
    assert m.source_script("/bin/bash -c 'echo sensitive'") is None
    assert m.source_script("cd /tmp && "+s) is None
    assert m.source_script("eval /usr/bin/python3 "+s) is None

def test_unknown_paths_never_opened():
    for p in (Path("/root/.env"),Path("/root/token.py"),Path("/usr/local/sbin/root-helper.sh"),
              Path("/tmp/other.py")):
        assert m.scoped_reference(p)["result"]=="UNTRUSTED_OR_PRIVATE_WRAPPER"

def test_no_state_mutation_or_release_authority():
    s=SOURCE.read_text()
    assert '"s8_cutover_authorized":False' in s
    assert '"full_writer_graph_closed":False' in s
    assert '"cron_indirection_resolved":False' in s
    for value in ("systemctl","requests","os.environ","subprocess.run","unlink("):
        assert value not in s


def test_sensitive_cron_commands_not_parsed():
    assert m.looks_sensitive("0 * * * * root /bin/job --api-key=fake")
    assert m.looks_sensitive("@reboot root /bin/job TOKEN=fake")
    assert m.looks_sensitive("@daily root source /x/.env")
    assert not m.looks_sensitive("/usr/bin/python3 /home/coin_screener_v4_0_0_rc1_1/app/scripts/safe.py")
