"""Offline regressions for the single S8 inert OS-isolation operator transaction."""
from __future__ import annotations

import importlib.util
import os
import socket
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SRC = (Path(__file__).resolve().parents[2] / "scripts" / "ops" /
       "spot_v4_s8_os_isolation_inert_provision_v1.py")
spec = importlib.util.spec_from_file_location("s8_isolation_operator", SRC)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
UIDS = {"spotv4bs": 4101, "spotv4paper": 4102,
        "spotv4market": 4103, "spotv4notify": 4104}


class IsolationUnitTests(unittest.TestCase):
    def test_four_distinct_principals_and_five_disabled_units(self):
        units = m.render(UIDS)
        self.assertEqual(set(units), set(m.UNITS))
        self.assertEqual(len(units), 5)
        for name, content in units.items():
            self.assertIn("[Install]", content)
            self.assertNotIn("EnvironmentFile=", content)
            self.assertNotIn("LoadCredential=", content)
            self.assertIn("NoNewPrivileges=yes", content)
            self.assertIn("CapabilityBoundingSet=\n", content)
            self.assertIn("ProtectSystem=strict", content)
            self.assertIn("ProtectHome=yes", content)
            self.assertIn("RestrictNamespaces=yes", content)
            self.assertIn("Restart=no", content)

    def test_bs_and_paper_have_no_inet_and_no_fallback(self):
        for name in ("spot-s8-unified-bs-paper.service",
                     "spot-s8-signal-dev-paper.service"):
            u = m.render(UIDS)[name]
            self.assertIn("PrivateNetwork=yes", u)
            self.assertIn("RestrictAddressFamilies=AF_UNIX\n", u)
            self.assertIn("IPAddressDeny=any", u)
            self.assertNotIn("AF_INET", u)
            self.assertNotIn("EnvironmentFile", u)
            self.assertIn(f"ConditionPathExists={m.GUARD}", u.split("[Service]")[0])
            self.assertNotIn("ConditionPathExists", u.split("[Service]")[1])
            self.assertIn("User=spotv4", u)

    def test_public_brokers_are_peer_specific(self):
        x = m.render(UIDS)
        for peer, uid in (("bs", 4101), ("paper", 4102)):
            unit = x[f"spot-s8-public-market-{peer}.service"]
            self.assertIn("User=spotv4market", unit)
            self.assertIn("Group=spotv4" + peer, unit)
            self.assertIn(f"--allowed-peer-uid {uid}", unit)
            self.assertIn(f"{m.PUBLIC_BASE}/{peer}/market.sock", unit)
            self.assertIn("RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6", unit)
            self.assertNotIn("--allowed-peer-uid 0", unit)

    def test_telegram_is_private_conditioned_and_same_paper_peer(self):
        u = m.render(UIDS)["spot-s8-telegram-notifier.service"]
        self.assertIn("User=spotv4notify", u)
        self.assertIn("Group=spotv4paper", u)
        self.assertIn("ConditionPathExists=/var/lib/bottrade-spot-s8/notifier/policy.json",
                      u.split("[Service]")[0])
        self.assertIn("StateDirectoryMode=0700", u)
        self.assertIn("--peer-uid 4102", u)
        self.assertNotIn("EnvironmentFile=", u)
        self.assertNotIn("LoadCredential=", u)

    def test_invalid_uid_collisions_fail_closed(self):
        with self.assertRaises(ValueError):
            m.render(dict.fromkeys(UIDS, 41))
        with self.assertRaises(ValueError):
            m.render({**UIDS, "spotv4notify": 0})

    def test_root_required_no_side_effects(self):
        with patch.object(m.os, "geteuid", return_value=994):
            with patch.object(m, "run") as run:
                with self.assertRaisesRegex(RuntimeError, "root_required"):
                    m.provision()
                run.assert_not_called()

    def test_unit_writes_exclusive_and_no_overwrites(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/"test.service"
            self.assertTrue(m.write_unit(p, "x=1\n"))
            self.assertEqual(p.read_text(), "x=1\n")
            # Nonroot fixture owner does not satisfy root identity; fail closed.
            with self.assertRaises(RuntimeError):
                m.write_unit(p, "x=1\n")
            with self.assertRaises(RuntimeError):
                m.write_unit(p, "changed\n")

    def test_symlink_unit_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            tgt=p/"real";tgt.write_text("safe")
            lnk=p/"test.service";lnk.symlink_to(tgt)
            with self.assertRaisesRegex(RuntimeError, "existing_unit_mismatch"):
                m.write_unit(lnk, "safe")

    def test_probe_uses_exact_allowed_public_endpoint_not_ping(self):
        calls = []
        def fake_run(*parts, **kwargs):
            calls.append(parts)
            return SimpleNamespace(
                returncode=0,
                stdout='S8_PROBE_RESULT={"direct_inet_blocked": true, "public_broker_kline_ok": true, "failure_kind": "NONE", "failure_errno": 0}',
            )
        with patch.object(m, "run", side_effect=fake_run):
            result = m.smoke("bs", 4101, 4103)
        self.assertTrue(result["public_broker_kline_ok"])
        probe = calls[0][-1]
        compile(probe, "<s8-synthetic-probe>", "exec")
        self.assertIn("'/api/v3/klines'", probe)
        self.assertIn("'symbol':'BTCUSDT'", probe)
        self.assertIn("'limit':1", probe)
        self.assertNotIn("'/api/v3/ping'", probe)
        self.assertIn("--property=PrivateNetwork=yes", calls[0])
        self.assertIn("--property=RestrictAddressFamilies=AF_UNIX", calls[0])


    def test_market_socket_requires_explicit_startup_readiness(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            (base / "bs").mkdir(mode=0o710)
            (base / "bs").chmod(0o710)
            with patch.object(m, "PUBLIC_BASE", str(base)), \
                 patch.object(m, "run", return_value=SimpleNamespace(stdout="active\\n")), \
                 patch.object(m.time, "sleep"):
                with self.assertRaisesRegex(RuntimeError, "broker_socket_not_ready_bs"):
                    m.wait_market_socket("bs", os.geteuid(), attempts=2)

    def test_market_socket_owner_dac_and_socket_type(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            parent=base/"bs"
            parent.mkdir(mode=0o710)
            parent.chmod(0o710)
            path=parent/"market.sock"
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as srv:
                srv.bind(str(path))
                path.chmod(0o660)
                with patch.object(m, "PUBLIC_BASE", str(base)), \
                     patch.object(m.grp, "getgrnam", return_value=SimpleNamespace(gr_gid=os.getegid())), \
                     patch.object(m, "run", return_value=SimpleNamespace(stdout="active\\n")):
                    m.wait_market_socket("bs", os.geteuid(), attempts=1)
                    path.chmod(0o666)
                    with self.assertRaisesRegex(RuntimeError, "broker_socket_dac_mismatch_bs"):
                        m.wait_market_socket("bs", os.geteuid(), attempts=1)

    def test_smoke_client_error_is_classified_no_exception_text(self):
        raw = ('S8_PROBE_RESULT={"direct_inet_blocked": true,'
               '"public_broker_kline_ok": false,'
               '"failure_kind": "MarketOnlyRejected", "failure_errno": 0}')
        with patch.object(m, "run", return_value=SimpleNamespace(
            stdout=raw,stderr="SECRET_DO_NOT_LOG",returncode=7)):
            with self.assertRaisesRegex(
                RuntimeError, "sandbox_smoke_bs_UDS_OR_MARKET_MARKETONLYREJECTED"
            ) as err:
                m.smoke("bs",4101,4103)
        self.assertNotIn("SECRET", str(err.exception))

    def test_smoke_no_probe_frame_classified(self):
        with patch.object(m, "run", return_value=SimpleNamespace(
            stdout="", stderr="Failed to connect to bus", returncode=1)):
            with self.assertRaisesRegex(RuntimeError, "sandbox_smoke_paper_SYSTEMD_BUS"):
                m.smoke("paper", 4102, 4103)

    def test_smoke_open_inet_not_misreported_as_safe(self):
        raw = ('S8_PROBE_RESULT={"direct_inet_blocked": false,'
               '"public_broker_kline_ok": false,'
               '"failure_kind": "NONE", "failure_errno": 0}')
        with patch.object(m, "run", return_value=SimpleNamespace(
            stdout=raw, stderr="", returncode=7)):
            with self.assertRaisesRegex(RuntimeError, "sandbox_smoke_bs_DIRECT_INET_NOT_BLOCKED"):
                m.smoke("bs", 4101, 4103)

    def test_failed_systemd_verify_rolls_back_new_units(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            calls = []
            def fake_run(*parts, **kwargs):
                calls.append(parts)
                if parts[:2] == ("systemctl", "is-enabled"):
                    return SimpleNamespace(returncode=1, stdout="disabled\n")
                if parts[:2] == ("systemd-analyze", "verify"):
                    raise RuntimeError("synthetic_bad_unit")
                return SimpleNamespace(returncode=0, stdout="")
            with patch.object(m.os, "geteuid", return_value=0), \
                 patch.object(m, "source_check"), \
                 patch.object(m, "identities", return_value=UIDS), \
                 patch.object(m, "UNIT_DIR", d), \
                 patch.object(m, "run", side_effect=fake_run):
                with self.assertRaisesRegex(RuntimeError, "synthetic_bad_unit"):
                    m.provision()
            self.assertFalse(list(d.iterdir()))
            self.assertTrue(any(x[:2] == ("systemctl", "daemon-reload") for x in calls))
            self.assertFalse(any(x[:2] == ("systemctl", "start") for x in calls))

    def test_success_smoke_never_starts_bs_paper_notifier(self):
        with tempfile.TemporaryDirectory() as tmp:
            calls = []
            def fake_run(*parts, **kwargs):
                calls.append(parts)
                if parts[:2] == ("systemctl", "is-enabled"):
                    return SimpleNamespace(returncode=1, stdout="disabled\n")
                return SimpleNamespace(returncode=0, stdout="")
            with patch.object(m.os, "geteuid", return_value=0), \
                 patch.object(m, "source_check"), \
                 patch.object(m, "identities", return_value=UIDS), \
                 patch.object(m, "UNIT_DIR", Path(tmp)), \
                 patch.object(m, "smoke", return_value={"public_broker_kline_ok":True}) as smoke, \
                 patch.object(m, "wait_market_socket") as readiness, \
                 patch.object(m, "run", side_effect=fake_run):
                value = m.provision()
            self.assertFalse(value["s8_paper_cutover"])
            self.assertEqual(smoke.call_count, 2)
            self.assertEqual(readiness.call_count, 2)
            start = [x[2] for x in calls if x[:2] == ("systemctl", "start")]
            stop = [x[2] for x in calls if x[:2] == ("systemctl", "stop")]
            self.assertEqual(start, ["spot-s8-public-market-bs.service",
                                     "spot-s8-public-market-paper.service"])
            self.assertEqual(stop, list(reversed(start)))


if __name__ == "__main__":
    unittest.main()
