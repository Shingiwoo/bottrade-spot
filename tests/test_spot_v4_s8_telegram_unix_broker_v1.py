"""S8 candidate-only Telegram broker tests: no actual HTTP calls or signals."""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

SRC = (Path(__file__).resolve().parents[1] / "scripts/ops" /
       "spot_v4_s8_telegram_unix_broker_v1.py")
spec = importlib.util.spec_from_file_location("s8_notifier_broker", SRC)
broker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(broker)

POLICY = {"bot_token": "123456789:TEST_TOTALLY_FAKE_abcdefABCDEF01234567890",
          "chat_id": "-100777", "message_thread_id": 13}


def packet(key="a" * 64, *, operation="sendMessage", **updates):
    p = {"chat_id": POLICY["chat_id"], "message_thread_id": 13,
         "text": "Synthetic dry run only", "parse_mode": "HTML",
         "disable_web_page_preview": True}
    if operation == "editMessageText":
        p.pop("message_thread_id")
        p["message_id"] = 26
        p["reply_markup"] = {"inline_keyboard": []}
    p.update(updates)
    return json.dumps({"operation": operation, "delivery_key": key,
                       "payload": p}).encode()


class DummyResponse:
    def __init__(self, message_id=26, status_code=200):
        self.status_code = status_code
        self.content = b'{"ok":true,"result":{"message_id":26}}'
        self.message_id = message_id

    def json(self):
        return {"ok": True, "result": {"message_id": self.message_id}}


class SafeBrokerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "journal"
        self.root.mkdir(mode=0o700)
        self.store = self.root / "deliveries.jsonl"
        self.journal = broker.DeliveryJournal(self.store, os.geteuid())
        self.session = Mock()
        self.session.post.return_value = DummyResponse()

    def test_one_real_attempt_duplicate_ack(self):
        p = packet()
        a = broker.deliver(p, POLICY, self.journal, self.session)
        b = broker.deliver(p, POLICY, self.journal, self.session)
        self.assertEqual(a, b)
        self.assertEqual(a["result"]["message_id"], 26)
        self.session.post.assert_called_once()
        self.assertNotIn(POLICY["bot_token"].encode(), self.store.read_bytes())
        self.assertNotIn(b"Synthetic dry run", self.store.read_bytes())
        self.assertEqual(self.store.stat().st_mode & 0o777, 0o600)

    def test_recovery_dedup_replay_after_restart(self):
        p = packet()
        self.assertTrue(broker.deliver(p, POLICY, self.journal, self.session)["ok"])
        fresh = broker.DeliveryJournal(self.store, os.geteuid())
        result = broker.deliver(p, POLICY, fresh, self.session)
        self.assertTrue(result["ok"])
        self.session.post.assert_called_once()

    def test_network_timeout_is_uncertain_and_never_resends(self):
        self.session.post.side_effect = TimeoutError("synthetic")
        p = packet()
        a = broker.deliver(p, POLICY, self.journal, self.session)
        self.assertEqual(a["reason"], "TELEGRAM_OUTCOME_UNCERTAIN")
        new_instance = broker.DeliveryJournal(self.store, os.geteuid())
        b = broker.deliver(p, POLICY, new_instance, self.session)
        self.assertEqual(b["reason"], "OUTCOME_UNCERTAIN_MANUAL_RECONCILIATION")
        self.session.post.assert_called_once()

    def test_pending_journal_crash_never_resends(self):
        p = packet()
        _op, _payload, key, digest = broker.validate_packet(p, POLICY)
        self.journal.record(key, digest, "PREPARED", 0)
        x = broker.DeliveryJournal(self.store, os.geteuid())
        self.assertFalse(broker.deliver(p, POLICY, x, self.session)["ok"])
        self.session.post.assert_not_called()

    def test_operator_receipt_can_confirm_prepared_without_resend(self):
        p = packet()
        _op, _payload, key, digest = broker.validate_packet(p, POLICY)
        self.journal.record(key, digest, "PREPARED", 0)

        # An externally verified operator receipt may resolve the ambiguous
        # outcome by appending CONFIRMED for the exact same key+packet digest.
        # This is reconciliation, not a second network send.
        self.journal.record(key, digest, "CONFIRMED", 77)
        fresh = broker.DeliveryJournal(self.store, os.geteuid())
        self.assertEqual(fresh.rows[key]["state"], "CONFIRMED")
        self.assertEqual(fresh.rows[key]["message_id"], 77)

        result = broker.deliver(p, POLICY, fresh, self.session)
        self.assertTrue(result["ok"])
        self.assertEqual(result["result"]["message_id"], 77)
        self.session.post.assert_not_called()

    def test_same_key_altered_payload_fails_closed(self):
        p = packet()
        self.assertTrue(broker.deliver(p, POLICY, self.journal, self.session)["ok"])
        bad = packet(text="CHANGED")
        self.assertFalse(broker.deliver(bad, POLICY, self.journal, self.session)["ok"])
        self.session.post.assert_called_once()

    def test_wrong_route_and_missing_thread_blocked(self):
        for p in (packet(chat_id="-100888"), packet(message_thread_id=99),
                  packet(message_thread_id=None), packet(text=""),
                  packet(parse_mode="Markdown"), packet(unknown="x")):
            with self.subTest(p=p):
                self.assertFalse(broker.deliver(p, POLICY, self.journal, self.session)["ok"])
        self.session.post.assert_not_called()

    def test_forbidden_order_and_token_fields_blocked(self):
        for operation in ("postOrder", "DELETE", "sendPhoto"):
            self.assertFalse(broker.deliver(packet(operation=operation),
                                            POLICY, self.journal, self.session)["ok"])
        self.assertFalse(broker.deliver(packet(api_key="CANARY"), POLICY,
                                        self.journal, self.session)["ok"])
        self.session.post.assert_not_called()

    def test_edit_requires_message_identity(self):
        self.assertFalse(broker.deliver(packet("b"*64, operation="editMessageText"),
                                       POLICY, self.journal, self.session)["ok"])
        self.session.post.assert_not_called()
        # This current-session send is the authoritative ownership record.
        self.assertTrue(broker.deliver(packet("a"*64),
                                       POLICY, self.journal, self.session)["ok"])
        self.assertTrue(broker.deliver(packet("b"*64, operation="editMessageText"),
                                       POLICY, self.journal, self.session)["ok"])
        for mid in (0, True, "", -1):
            self.assertFalse(broker.deliver(
                packet("c"*64, operation="editMessageText", message_id=mid),
                POLICY, self.journal, self.session)["ok"])
        self.assertEqual(self.session.post.call_count, 2)

    def test_journal_corruption_or_identity_mismatch_rejected(self):
        self.store.write_text('{"garbage": 1}\n')
        with self.assertRaises(broker.MarketOnlyRejected):
            broker.DeliveryJournal(self.store, os.geteuid())

    def test_root_notifier_blocked(self):
        from unittest.mock import patch
        with patch.object(broker.os, "geteuid", return_value=0):
            with self.assertRaises(broker.MarketOnlyRejected):
                broker.run(Path("/run/bottrade-spot-telegram/notify.sock"),
                           self.root/"policy.json", self.store, 994)

    def test_no_inherited_proxy_or_netrc(self):
        s = broker.no_env_http_session()
        try:
            self.assertFalse(s.trust_env)
            self.assertIsNone(s.auth)
            self.assertEqual(s.proxies, {})
        finally:
            s.close()

    def test_private_credential_dac(self):
        path = self.root/"policy.json"
        path.write_text(json.dumps(POLICY))
        path.chmod(0o600)
        config = broker.load_private_config(path, os.geteuid())
        self.assertEqual(config["chat_id"], POLICY["chat_id"])
        path.chmod(0o644)
        with self.assertRaises(broker.MarketOnlyRejected):
            broker.load_private_config(path, os.geteuid())


if __name__ == "__main__":
    unittest.main()
