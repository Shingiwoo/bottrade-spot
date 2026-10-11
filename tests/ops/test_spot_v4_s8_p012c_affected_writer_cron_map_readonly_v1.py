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
    for value in ("import subprocess", "subprocess.run(", "os.environ", "unlink(", "os.system(", "subprocess.Popen("):
        assert value not in s


def test_sensitive_cron_commands_not_parsed():
    assert m.looks_sensitive("0 * * * * root /bin/job --api-key=fake")
    assert m.looks_sensitive("@reboot root /bin/job TOKEN=fake")
    assert m.looks_sensitive("@daily root source /x/.env")
    assert not m.looks_sensitive("/usr/bin/python3 /home/coin_screener_v4_0_0_rc1_1/app/scripts/safe.py")


def test_opaque_flock_shell_chain_finds_literal_public_script_candidates():
    src="/home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_strategy_matrix_shadow_v1.py"
    body="/usr/bin/flock -n /run/lock/demo /bin/bash -c 'cd /tmp && python3 "+src+" --flag'"
    assert m.source_script(body) is None
    assert m.literal_public_script_candidates(body)==[Path(src)]
    assert m.cron_command_shape(body) == "INLINE_SHELL_OR_DYNAMIC_UNRESOLVED"


def test_private_paths_never_yield_public_script_candidates():
    assert m.literal_public_script_candidates("/usr/bin/python3 /root/private.py")==[]
    assert m.literal_public_script_candidates("sh /tmp/executable.sh") == []
    assert m.literal_public_script_candidates("python -m hidden.module") == []
    assert m.cron_command_shape("python3 -m existing.module") == "PYTHON_MODULE_UNRESOLVED"


def test_script_argument_only_remains_non_authoritative():
    public="/home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_canonical_signal_dev_paper_v1.py"
    assert m.literal_public_script_candidates("/usr/bin/echo "+public)==[Path(public)]
    assert 'classification_never_proves_execution_or_write' in SOURCE.read_text()


def test_bounded_canonical_candidate_collection():
    src="/home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_strategy_matrix_shadow_v1.py"
    assert m.literal_public_script_candidates(" ".join([src]*10))==[Path(src)]
    assert m.literal_public_script_candidates("sh "+src+"; sh "+src)==[Path(src)]


def test_literal_cwd_relative_spot_source_is_candidate_only():
    body=(
       "cd /home/coin_screener_v4_0_0_rc1_1/app && "
       "flock -n /tmp/demo /usr/bin/python3 scripts/spot_v4_strategy_matrix_shadow_v1.py"
    )
    assert m.source_script(body) is None
    assert m.literal_public_script_candidates(body)==[
        Path("/home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_strategy_matrix_shadow_v1.py")
    ]


def test_no_private_source_open_inside_allowed_folder():
    path=Path("/home/coin_screener_v4_0_0_rc1_1/app/scripts/credentials.py")
    assert m.scoped_reference(path)["result"]=="NON_SPOT_SOURCE_UNINSPECTED"


def test_general_opaque_script_ref_counts_without_disclosing_private_names():
    body="/usr/bin/flock -n /tmp/lock /bin/bash /usr/local/bin/private-helper.sh --quiet"
    meta=m.cron_script_literal_summary(body)
    assert meta["external_absolute_script_refs"]==1
    assert meta["relative_script_refs"]==0
    assert meta["non_spot_script_refs"]==1
    assert meta["spot_named_script_refs"]==0
    assert meta["no_script_refs"] is False
    assert "private-helper" not in str(meta)


def test_spot_named_candidate_without_path_still_not_owner_proof():
    body="cd /somewhere && python3 spot_v4_signal_dev_paper_v1.py"
    meta=m.cron_script_literal_summary(body)
    assert meta["spot_named_script_refs"]==1
    assert meta["relative_script_refs"]==1
    assert meta["no_script_refs"] is False


def test_unknown_modules_remain_unresolved_no_script_ref():
    meta=m.cron_script_literal_summary("/usr/bin/python3 -m maybe.private.module")
    assert meta["no_script_refs"] is True
    assert meta["spot_named_script_refs"]==0


def test_root_private_and_credential_source_not_opened_as_script():
    for path in (Path("/root/.env"),Path("/etc/cron.d/spot_v4_parser.py"),
                 Path("/mnt/other/spot_v4_writer.sh")):
        assert m.scoped_reference(path)["result"]=="UNTRUSTED_OR_PRIVATE_WRAPPER"


def test_literal_summary_bounded_on_path_count():
    body=" ".join("/opt/foo/worker%d.py"%i for i in range(50))
    meta=m.cron_script_literal_summary(body)
    assert meta["external_absolute_script_refs"]==30
    assert meta["non_spot_script_refs"]==30


def test_report_source_still_hardcodes_no_go_and_no_state_changers():
    body=SOURCE.read_text()
    assert '"s8_cutover_authorized":False' in body
    assert '"full_writer_graph_closed":False' in body
    assert '"cron_indirection_resolved":False' in body
    for x in ('import subprocess','subprocess.run(','os.system(','unlink('):
        assert x not in body
