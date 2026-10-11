"""Metadata-only bounded root owner attribution: no hidden reader/runtime."""
from importlib.util import spec_from_file_location,module_from_spec
from pathlib import Path
from types import SimpleNamespace

BASE=Path(__file__).resolve().parents[2]
SRC=BASE/"scripts/ops/spot_v4_s8_p012c_cron_owner_attribution_readonly_v1.py"
spec=spec_from_file_location("attribution",SRC)
m=module_from_spec(spec)
spec.loader.exec_module(m)

def test_no_credential_names_or_paths_printed():
    assert m.safe_label("/root/private_api_key.py")=="REDACTED"
    assert m.safe_label("/x/token_checker.sh")=="REDACTED"
    assert m.safe_label("/usr/local/sbin/task_runner.py")=="task_runner.py"

def test_location_classification_metadata_only():
    assert m.path_class("/root/private.py")=="ROOT_PRIVATE_UNINSPECTED"
    assert m.path_class("/home/coin_screener_v4_0_0_rc1_1/app/scripts/helper.py")=="APP_PUBLIC"
    assert m.path_class("/other/path/worker.sh")=="OTHER_UNINSPECTED"
    assert m.path_class("scripts/worker.py")=="RELATIVE_UNRESOLVED"

def test_relative_never_stats_filesystem():
    assert m.stat_label("secret/anything.sh")=="UNRESOLVED_RELATIVE"

def test_source_summary_is_shallow_and_skips_sensitive_cron():
    import re
    reader=SimpleNamespace(
        looks_sensitive=lambda s: "TOKEN=" in s,
        _GENERIC_SCRIPT_REF=re.compile(
            r"(?P<path>(?:/[A-Za-z0-9._/-]+|[A-Za-z0-9._/-]+)\.(?:sh|py))"
        ))
    q=m.source_summary("TOKEN=foo /root/secret.sh",reader)
    assert q["sensitive_uninspected"] is True
    assert not q["candidates"]
    q=m.source_summary("/usr/local/bin/cleaner.sh /opt/external.py",reader)
    assert len(q["candidates"])==2
    assert q["candidates"][0]["basename"]=="cleaner.sh"

def test_no_release_or_mutation_path_exists():
    source=SRC.read_text()
    assert '"s8_cutover_authorized":False' in source
    assert '"full_writer_graph_closed":False' in source
    for token in ("subprocess.run(", "os.system(", "os.environ[", "requests.get(", "unlink(", "write_text("):
        assert token not in source
