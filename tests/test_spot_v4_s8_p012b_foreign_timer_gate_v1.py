"""P0.12B: permit only fingerprint-attested disjoint Spot timer owners."""
from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

P = (Path(__file__).resolve().parents[1] / "scripts/ops"
     / "spot_v4_s8_p012b_scoped_paper_checkpoint_restore_root_v1.py")
spec = importlib.util.spec_from_file_location("s8_p012b_unscoped_timer_under_test", P)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

CORE = m.TIMERS
UNSCOPED = (
    "spot-v4-custom-signal-v1.timer",
    "spot-v4-custom-signal-healthcheck.timer",
    "spot-v4-etf-institutional-flow-v1.timer",
    "spot-v4-fred-daily-v1.timer",
)


def exercise(others=UNSCOPED, overrides=None, listing=None):
    items = tuple(CORE) + (m.HOUSEKEEPING_TIMER,) + tuple(others)
    listing = listing if listing is not None else "\n".join(
        "n/a n/a n/a n/a " + name + " " + name.removesuffix(".timer") + ".service"
        for name in items
    )
    state = {x: "active" for x in CORE}
    state[m.HOUSEKEEPING_TIMER] = "inactive"
    state.update({x: "active" for x in others})
    state.update(overrides or {})
    calls = []

    def fake(*args, check=True):
        calls.append(args)
        if args == ("systemctl", "list-timers", "--all", "--no-legend",
                    "--plain", "--no-pager"):
            return SimpleNamespace(stdout=listing, returncode=0)
        if args[:2] == ("systemctl", "is-active"):
            return SimpleNamespace(stdout=state[args[2]] + "\n", returncode=0)
        raise AssertionError("UNEXPECTED_OR_MUTATING_COMMAND:" + repr(args))

    def attest(timer):
        calls.append(("attest", timer))
        if timer not in m.DISJOINT_SPOT_TIMER_FILE_PINS:
            raise RuntimeError("OUTSIDE_SCOPE_ACTIVE_SPOT_TIMER:" + timer)

    with patch.object(m, "command", side_effect=fake), patch.object(
        m, "attest_disjoint_spot_timer", side_effect=attest
    ):
        try:
            result = m.assert_no_uncontrolled_spot_timers()
            error = None
        except RuntimeError as exc:
            result = None
            error = str(exc)
    return result, error, calls


class TimerGateTests(unittest.TestCase):
    def test_all_four_reviewed_disjoint_timers_are_attested(self):
        result, error, calls = exercise()
        self.assertIsNone(error)
        self.assertEqual(set(result),set(CORE)|{m.HOUSEKEEPING_TIMER}|set(UNSCOPED))
        self.assertEqual({c[1] for c in calls if c[0]=="attest"},set(UNSCOPED))
        self.assertTrue(all(c[1] in ("list-timers", "is-active") for c in calls if c[0]=="systemctl"))

    def test_newly_scoped_macro_daily_is_not_a_foreign_timer(self):
        self.assertIn("spot-v4-macro-daily-0700-v1.timer", CORE)

    def test_each_reviewed_timer_active_requires_attestation(self):
        for name in UNSCOPED:
            with self.subTest(timer=name):
                result, error, calls = exercise((name,))
                self.assertIsNone(error)
                self.assertIn(name,result)
                self.assertIn(("attest",name),calls)

    def test_unknown_active_timer_still_blocks(self):
        name="spot-v4-unreviewed-writer-v1.timer"
        _,error,calls=exercise((name,))
        self.assertEqual(error,"OUTSIDE_SCOPE_ACTIVE_SPOT_TIMER:"+name)
        self.assertIn(("attest",name),calls)

    def test_only_two_primary_timers_plus_disabled_housekeeping_pass(self):
        result, error, _ = exercise(others=())
        self.assertIsNone(error)
        self.assertEqual(set(result), set(CORE) | {m.HOUSEKEEPING_TIMER})

    def test_inactive_external_timers_pass_but_are_recorded(self):
        result, error, _ = exercise(overrides={x: "inactive" for x in UNSCOPED})
        self.assertIsNone(error)
        self.assertEqual(set(result), set(CORE) | {m.HOUSEKEEPING_TIMER} | set(UNSCOPED))

    def test_failed_external_unit_does_not_count_as_active_timer(self):
        _, error, _ = exercise((UNSCOPED[0],), overrides={UNSCOPED[0]: "failed"})
        self.assertIsNone(error)

    def test_transitional_disjoint_timer_states_require_attestation(self):
        for state in ("activating", "deactivating", "reloading"):
            with self.subTest(state=state):
                result, error, calls = exercise((UNSCOPED[0],), overrides={UNSCOPED[0]: state})
                self.assertIsNone(error)
                self.assertIn(UNSCOPED[0],result)
                self.assertIn(("attest",UNSCOPED[0]),calls)

    def test_unknown_transitional_timer_still_blocks(self):
        name="spot-v4-unreviewed-writer-v1.timer"
        for state in ("activating","deactivating","reloading"):
            with self.subTest(state=state):
                _,error,_=exercise((name,),overrides={name:state})
                self.assertEqual(error,"OUTSIDE_SCOPE_ACTIVE_SPOT_TIMER:"+name)

    def test_unknown_external_timer_state_blocks(self):
        _, error, _ = exercise((UNSCOPED[0],), overrides={UNSCOPED[0]: "unknown"})
        self.assertIn("SPOT_TIMER_STATE_UNKNOWN", error)

    def test_missing_primary_in_timer_listing_blocks(self):
        listing = "n/a n/a n/a n/a " + CORE[0] + " " + CORE[0].replace(".timer",".service")
        _, error, calls = exercise(listing=listing)
        self.assertEqual(error, "SPOT_TIMER_ENUMERATION_INCOMPLETE")
        self.assertEqual(len(calls), 1)

    def test_timer_prefix_has_exact_scope(self):
        listing = "\n".join([
            "n/a n/a n/a n/a " + x + " " + x.replace(".timer",".service")
            for x in (*CORE, UNSCOPED[0] + "-fake")
        ])
        result, error, _ = exercise(others=(), listing=listing)
        self.assertIsNone(error)
        self.assertNotIn(UNSCOPED[0], result)

    def _with_resume(self, state, *, others=(), timer="spot-s8-p012b-resume-20261021145004.timer"):
        items = (*CORE, m.HOUSEKEEPING_TIMER, *others, timer)
        listing = "\n".join(
            "n/a n/a n/a n/a " + name + " " + name.removesuffix(".timer") + ".service"
            for name in items
        )
        return exercise(others=others, overrides={timer: state}, listing=listing)

    def test_live_previous_resume_timer_blocks_even_with_other_spot_timers_inactive(self):
        _, error, calls = self._with_resume("active")
        self.assertIn("P012B_PENDING_PRIOR_AUTO_RESUME", error)
        self.assertIn("20261021145004.timer", error)
        self.assertFalse(any(c[1] in ("stop", "start") for c in calls))

    def test_live_previous_resume_precedes_foreign_timer_checks(self):
        _, error, calls = self._with_resume("active", others=UNSCOPED)
        self.assertIn("P012B_PENDING_PRIOR_AUTO_RESUME", error)
        self.assertNotIn("OUTSIDE_SCOPE_ACTIVE_SPOT_TIMER", error)
        self.assertEqual(calls[-1][2], "spot-s8-p012b-resume-20261021145004.timer")

    def test_previous_resume_state_transitions_block(self):
        for state in ("activating", "deactivating", "reloading"):
            with self.subTest(state=state):
                _, error, _ = self._with_resume(state)
                self.assertIn("P012B_PENDING_PRIOR_AUTO_RESUME", error)

    def test_previous_resume_inactive_or_failed_can_pass_this_guard(self):
        for state in ("inactive", "failed"):
            with self.subTest(state=state):
                result, error, calls = self._with_resume(state)
                self.assertIsNone(error)
                self.assertEqual(set(result), set(CORE) | {m.HOUSEKEEPING_TIMER})
                self.assertTrue(all(c[1] in ("list-timers", "is-active") for c in calls))

    def test_previous_resume_unknown_state_is_not_clearance(self):
        _, error, _ = self._with_resume("unknown")
        self.assertIn("P012B_AUTO_RESUME_STATE_UNKNOWN", error)

    def test_previous_resume_suffix_requires_full_timer_token(self):
        bogus = "spot-s8-p012b-resume-20261021145004.timer.invalid"
        listing = "\n".join(
            "n/a n/a n/a n/a " + name + " example.service"
            for name in (*CORE, m.HOUSEKEEPING_TIMER, bogus)
        )
        result, error, _ = exercise(others=(), listing=listing)
        self.assertIsNone(error)
        self.assertEqual(set(result), set(CORE) | {m.HOUSEKEEPING_TIMER})

    def test_gate_runs_prior_to_checkpoint_or_timer_stop(self):
        body = P.read_text()
        main = body[body.index("def main() -> int:"):]
        self.assertLess(main.index("assert_no_uncontrolled_spot_timers()"),
                        main.index("arm_failsafe()"))
        self.assertLess(main.index("assert_no_uncontrolled_spot_timers()"),
                        main.index('command("systemctl", "stop", timer)'))
        self.assertIn("s8_paper_cutover_authorized", body)
        self.assertNotIn("systemctl stop", body[:body.index("def main() -> int:")])


if __name__ == "__main__":
    unittest.main()
