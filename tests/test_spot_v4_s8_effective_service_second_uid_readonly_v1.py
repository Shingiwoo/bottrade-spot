"""S8R-4W: unit fixture tests for systemd effective state and UID DAC model."""
import subprocess
import unittest
from unittest.mock import Mock
from scripts import spot_v4_s8_effective_service_second_uid_readonly_v1 as audit


def show(unit, **overrides):
    props = dict(Id=unit, LoadState="loaded", ActiveState="inactive",
                 SubState="dead", User="root", ProtectSystem="no",
                 NoNewPrivileges="yes", DropInPaths="", NeedDaemonReload="no",
                 PrivateTmp="no", MainPID="0", FragmentPath="/etc/systemd/system/" + unit)
    props.update(overrides)
    return "\n".join(k + "=" + str(v) for k, v in props.items())


def loaded(unit, **overrides):
    return audit.read_effective(unit, run=lambda args, **kw:
        subprocess.CompletedProcess(args, 0, stdout=show(unit, **overrides), stderr=""))


def synthetic(actor=1002, groups=frozenset(), owner=1001, group=1001,
              mode=0o600, named=None, mask=None):
    return audit.predict_writable_by_other_uid(
        actor_uid=actor, actor_groups=groups, object_uid=owner,
        object_gid=group, mode=mode, named_user_permissions=named,
        acl_mask=mask,
    )


class EffectiveUnitTests(unittest.TestCase):
    def test_01_read_effective_allowlisted(self):
        o=loaded(audit.SERVICES[0])
        self.assertTrue(o["available"])
        self.assertEqual(o["properties"]["User"], "root")

    def test_02_unknown_service_never_invoked(self):
        def do_not_run(*args, **kw):
            raise AssertionError("unexpected")
        o=audit.read_effective("attacker.service",run=do_not_run)
        self.assertFalse(o["available"])

    def test_03_pass_exact_property_whitelist_only(self):
        called=[]
        def fake(args, **kw):
            called.extend(args)
            return subprocess.CompletedProcess(args,0,stdout=show(audit.SERVICES[0]))
        audit.read_effective(audit.SERVICES[0],run=fake)
        self.assertNotIn("Environment", " ".join(called))
        self.assertNotIn("ExecStart", " ".join(called))
        self.assertIn("--property=",called[4] if len(called)>4 else called[-1])

    def test_04_strip_credential_values_from_untrusted_output(self):
        raw=show(audit.SERVICES[0])+"\nEnvironment=PRIVATE_SHOULD_NEVER_SHOW\nExecStart=/bin/sh secret\n"
        p=audit.parse_show(raw)
        self.assertNotIn("Environment",p)
        self.assertNotIn("ExecStart",p)
        self.assertNotIn("PRIVATE_SHOULD_NEVER_SHOW",str(p))

    def test_05_mainpid_only_presence(self):
        p=audit.parse_show(show(audit.SERVICES[0],MainPID="234"))
        self.assertEqual(p["MainPID"],"PRESENT")
        p=audit.parse_show(show(audit.SERVICES[0],MainPID="0"))
        self.assertEqual(p["MainPID"],"NONE")

    def test_06_systemctl_unavailable_fails_closed(self):
        o=audit.read_effective(audit.SERVICES[0],run=Mock(side_effect=OSError("missing")))
        self.assertEqual(o["reason"],"SYSTEMCTL_UNAVAILABLE")

    def test_07_systemctl_timeout_fails_closed(self):
        o=audit.read_effective(audit.SERVICES[0],run=Mock(side_effect=subprocess.TimeoutExpired("cmd",8)))
        self.assertEqual(o["reason"],"SYSTEMCTL_UNAVAILABLE")

    def test_08_nonzero_return_fails_closed(self):
        o=audit.read_effective(audit.SERVICES[0],run=lambda a,**kw:
            subprocess.CompletedProcess(a,1,stdout="",stderr="blocked"))
        self.assertEqual(o["reason"],"SYSTEMCTL_RETURNED_NONZERO")
        self.assertNotIn("blocked",str(o))

    def test_09_unloaded_unit_fails_closed(self):
        o=loaded(audit.SERVICES[0], LoadState="not-found")
        self.assertEqual(o["reason"],"EFFECTIVE_UNIT_NOT_LOADED")

    def test_10_id_spoof_fails_closed(self):
        o=audit.read_effective(audit.SERVICES[0],run=lambda a,**kw:
            subprocess.CompletedProcess(a,0,stdout=show("unrelated.service")))
        self.assertFalse(o["available"])

    def test_11_root_units_are_blocked(self):
        m={name:loaded(name) for name in audit.SERVICES}
        x=audit.classify(m)
        self.assertIn("CURRENT_BS_SERVICES_USE_ROOT",x["blockers"])
        self.assertFalse(x["deployment_authorized"])

    def test_12_securelooking_unit_still_unattested(self):
        m={name:loaded(name,User="spotobserver",ProtectSystem="strict") for name in audit.SERVICES}
        x=audit.classify(m)
        self.assertEqual(x["verdict"],"BLOCKED_NO_DEPLOY")
        self.assertFalse(x["second_uid_denial_attested"])
        self.assertFalse(x["binance_trade_credential_isolation_attested"])

    def test_13_override_requires_review(self):
        m={name:loaded(name,DropInPaths="/etc/systemd/system/override.conf") for name in audit.SERVICES}
        self.assertIn("OVERRIDE_REQUIRES_SEPARATE_REVIEW",audit.classify(m)["blockers"])

    def test_14_daemon_reload_warning_is_blocked(self):
        m={name:loaded(name,NeedDaemonReload="yes") for name in audit.SERVICES}
        self.assertIn("SERVICE_MANAGER_CONFIGURATION_NOT_STABLE",audit.classify(m)["blockers"])

    def test_15_no_new_privileges_unverified(self):
        m={name:loaded(name,NoNewPrivileges="no") for name in audit.SERVICES}
        self.assertIn("EFFECTIVE_NO_NEW_PRIVILEGES_NOT_ENABLED",audit.classify(m)["blockers"])

    def test_16_missing_unit_blocks(self):
        m={audit.SERVICES[0]:loaded(audit.SERVICES[0])}
        self.assertIn("EFFECTIVE_UNIT_UNAVAILABLE",audit.classify(m)["blockers"])

    def test_17_owner_write_is_possible(self):
        self.assertEqual(synthetic(actor=1001)["status"],"WRITE_POSSIBLE")

    def test_18_other_uid_private_file_structurally_denied(self):
        r=synthetic()
        self.assertEqual(r["status"],"NO_FILE_WRITE_IN_MODEL")
        self.assertEqual(r["reason"],"OTHER_MODE_ONLY")

    def test_19_other_uid_worldwrite_possible(self):
        self.assertEqual(synthetic(mode=0o606)["status"],"WRITE_POSSIBLE")

    def test_20_named_acl_write_possible(self):
        self.assertEqual(synthetic(named="rwx",mask="rwx")["status"],"WRITE_POSSIBLE")

    def test_21_mask_deny_write(self):
        self.assertEqual(synthetic(named="rwx",mask="r-x")["status"],"NO_FILE_WRITE_IN_MODEL")

    def test_22_acl_mask_missing_inconclusive(self):
        self.assertEqual(synthetic(named="rwx")["status"],"INCONCLUSIVE")

    def test_23_supplemental_group_write_possible(self):
        self.assertEqual(synthetic(groups=frozenset({1001}),mode=0o660)["status"],"WRITE_POSSIBLE")

    def test_24_supplemental_group_not_writable(self):
        self.assertEqual(synthetic(groups=frozenset({1001}),mode=0o640)["status"],"NO_FILE_WRITE_IN_MODEL")

    def test_25_root_identity_is_not_denied(self):
        self.assertEqual(synthetic(actor=0)["status"],"WRITE_POSSIBLE")

    def test_26_invalid_identifier_conservative(self):
        self.assertEqual(synthetic(actor=True)["status"],"INCONCLUSIVE")

    def test_27_same_uid_can_modify_anchor(self):
        self.assertEqual(synthetic(actor=1001,owner=1001,mode=0o600)["status"],"WRITE_POSSIBLE")

    def test_28_no_asserted_actual_two_uid_probe(self):
        result=audit.classify({name:loaded(name) for name in audit.SERVICES})
        for key in ("rootless_consumer_attested","rootless_producer_attested",
                    "second_uid_denial_attested","order_unreachability_attested",
                    "deployment_authorized"):
            self.assertIs(result[key],False)

    def test_29_live_service_state_not_assumed_active(self):
        m={name:loaded(name,ActiveState="activating",SubState="start") for name in audit.SERVICES}
        self.assertEqual(audit.classify(m)["verdict"],"BLOCKED_NO_DEPLOY")
        self.assertEqual(m[audit.SERVICES[0]]["properties"]["ActiveState"],"activating")

    def test_30_no_root_or_order_actions_embedded(self):
        import inspect
        code=inspect.getsource(audit)
        for forbidden in ("os.setuid(", "os.setgid(", "chmod(", "chown(",
                          "subprocess.Popen(", "subprocess.run([\"runuser\"", "sudo ", "systemctl start",
                          "requests.post(", "binance_client"):
            self.assertNotIn(forbidden,code)
        self.assertIn("raise SystemExit(4)",code)


if __name__=="__main__":
    unittest.main()
