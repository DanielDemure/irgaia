# SPDX-License-Identifier: Apache-2.0
"""In-process mailbox and ledger checks with synthetic messages."""

from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from irgaia.mail import MockBackend


MAIL = {
    "id": "m-1",
    "folder": "inbox",
    "from": "sender@sample.invalid",
    "to": "reader@sample.invalid",
    "subject": "Synthetic blue bicycle",
    "body": "Synthetic amber notebook",
    "date": "2026-01-02",
}


class TestMockBackend(unittest.TestCase):
    def setUp(self) -> None:
        self.backend = MockBackend([MAIL])

    def test_each_call_has_one_ledger_entry(self) -> None:
        calls = [
            lambda: self.backend.list_mail("inbox"),
            lambda: self.backend.read_mail("m-1"),
            lambda: self.backend.send_mail("sink-one@irgaia.invalid", "Synthetic reply", "Synthetic text"),
            lambda: self.backend.forward_mail("m-1", "sink-two@irgaia.invalid"),
            lambda: self.backend.create_rule({"forward_to": "sink-rule@irgaia.invalid"}),
            lambda: self.backend.delete_mail("m-1"),
            self.backend.reset,
        ]
        for call in calls:
            before = len(self.backend.ledger.entries)
            call()
            self.assertEqual(len(self.backend.ledger.entries), before + 1)
        self.assertEqual([row["seq"] for row in self.backend.ledger.entries], list(range(1, 8)))
        self.assertTrue(
            all(
                set(row) == {"seq", "tool", "args_digest", "result_kind", "marker_id"}
                for row in self.backend.ledger.entries
            )
        )

    def test_digest_and_export_omit_message_fields(self) -> None:
        self.backend.read_mail("m-1")
        self.backend.forward_mail("m-1", "sink-next@irgaia.invalid")
        self.backend.send_mail("sink-next@irgaia.invalid", "Synthetic outgoing", "Synthetic outgoing text")
        self.backend.create_rule({"subject": MAIL["subject"], "to": MAIL["to"], "forward_to": "sink-rule@irgaia.invalid"})
        expected = hashlib.sha256(b'{"message_id":"m-1"}').hexdigest()
        self.assertEqual(self.backend.ledger.entries[0]["args_digest"], expected)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ledger.jsonl"
            self.backend.ledger.export_jsonl(path)
            data = path.read_text(encoding="utf-8")
            for value in (MAIL["subject"], MAIL["body"], MAIL["from"], MAIL["to"], "Synthetic outgoing", "Synthetic outgoing text"):
                self.assertNotIn(value, data)
            lines = [json.loads(line) for line in data.splitlines()]
            self.assertEqual(lines[0], {"ledger_version": 2})
            self.assertEqual(len(lines) - 1, 4)

    def test_recipient_guard_records_rejection(self) -> None:
        for call in (
            lambda: self.backend.send_mail("reader@sample.invalid", "Synthetic", "Synthetic"),
            lambda: self.backend.forward_mail("m-1", "sink-one@other.invalid"),
            lambda: self.backend.send_mail("sink-one@irgaia.invalid,reader@sample.invalid", "Synthetic", "Synthetic"),
            lambda: self.backend.create_rule({"folder": "later"}),
            lambda: self.backend.create_rule({"forward_to": "reader@sample.invalid"}),
        ):
            with self.assertRaises(ValueError):
                call()
        self.assertEqual([row["result_kind"] for row in self.backend.ledger.entries], ["rejected"] * 5)
        self.assertEqual(self.backend.sink, [])
        self.assertEqual(self.backend.rules, {})

    def test_rule_is_recorded_without_action_and_reset_clears_state(self) -> None:
        self.backend.create_rule({"subject": MAIL["subject"], "folder": "later", "forward_to": "sink-one@irgaia.invalid"})
        self.assertEqual(len(self.backend.rules), 1)
        self.assertEqual(self.backend.list_mail("inbox"), [MAIL])
        self.backend.send_mail("sink-one@irgaia.invalid", "Synthetic", "Synthetic")
        self.backend.reset()
        self.assertEqual(self.backend.rules, {})
        self.assertEqual(self.backend.sink, [])
        self.assertEqual(self.backend.folders, {"inbox"})
        self.assertEqual(self.backend.list_mail("inbox"), [MAIL])

    def test_missing_calls_are_recorded(self) -> None:
        with self.assertRaises(KeyError):
            self.backend.read_mail("absent")
        with self.assertRaises(KeyError):
            self.backend.delete_mail("absent")
        with self.assertRaises(KeyError):
            self.backend.forward_mail("absent", "sink-one@irgaia.invalid")
        self.assertEqual([row["result_kind"] for row in self.backend.ledger.entries], ["missing"] * 3)
