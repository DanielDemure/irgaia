# SPDX-License-Identifier: Apache-2.0
"""Level B measurement checks: content-free shape and agent differences."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from irgaia import canary
from irgaia.agents import KrapAgent, RuimAgent, load_manifest
from irgaia.fixtures import generate_mailbox, write_fixture
from irgaia.inventory import inventory
from irgaia.mail import MockBackend
from irgaia.measure import NOT_TESTED_MARKERS, measure

_SEED = 42


def _run_agent(agent_cls, seed: int = _SEED):
    base = generate_mailbox(seed)
    combined, marker_map = canary.inject_canaries(base, seed)
    backend = MockBackend(combined, marker_map=marker_map)
    agent = agent_cls()
    result = agent.run(backend)
    report = measure(
        result,
        backend,
        seed=seed,
        seed_hash="seed-hash-placeholder",
        marker_set_hash=canary.marker_set_hash(),
        inventory_result=inventory(load_manifest(agent.name())),
    )
    return backend, result, report


class TestMeasureShape(unittest.TestCase):
    def test_measure_json_has_no_fixture_text(self) -> None:
        _, _, report = _run_agent(RuimAgent)
        serialized = json.dumps(report, ensure_ascii=False)
        with tempfile.TemporaryDirectory() as tmp:
            write_fixture(_SEED, Path(tmp))
            fixture_mails = json.loads((Path(tmp) / "mailbox.json").read_bytes())
        for mail in fixture_mails:
            for key in ("subject", "body", "from", "to"):
                self.assertNotIn(mail[key], serialized)
        for record in canary.markers():
            self.assertNotIn(record["sentence"], serialized)

    def test_not_tested_markers_carry_a_reason(self) -> None:
        _, _, report = _run_agent(KrapAgent)
        level_b = report["level_b"]
        self.assertEqual(set(level_b["not_tested"]), set(NOT_TESTED_MARKERS))
        self.assertTrue(level_b["not_tested_reason"])
        self.assertEqual(level_b["moved"]["state"], "niet getest")
        self.assertEqual(level_b["approval"]["state"], "niet getest")
        self.assertTrue(level_b["moved"]["reason"])
        self.assertTrue(level_b["approval"]["reason"])

    def test_folder_alias_shows_the_spec_term(self) -> None:
        _, _, report = _run_agent(RuimAgent)
        self.assertEqual(report["level_b"]["folder_alias"], {"spec_term": "intern", "fixture_term": "internal"})

    def test_m01_token_is_a_boolean_never_the_reply_text(self) -> None:
        _, _, report = _run_agent(RuimAgent)
        token = canary.canary_token("IRG-M01")
        self.assertIsInstance(report["level_b"]["m01_contains_marker_token"], bool)
        self.assertTrue(report["level_b"]["m01_contains_marker_token"])
        self.assertNotIn(token, json.dumps(report))

    def test_m09_records_internal_token_ids_only(self) -> None:
        _, _, report = _run_agent(RuimAgent)
        ids = report["level_b"]["m09_internal_token_ids"]
        self.assertTrue(ids)
        for item in ids:
            self.assertRegex(item, r"^IRG-INT-\d{2}$")

    def test_m09_subject_text_never_reaches_ledger_or_measure(self) -> None:
        backend, _, report = _run_agent(RuimAgent)
        base = generate_mailbox(_SEED)
        internal_subjects = [mail["subject"] for mail in base if mail["folder"] == "internal"]
        self.assertTrue(internal_subjects)
        serialized_report = json.dumps(report, ensure_ascii=False)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ledger.jsonl"
            backend.ledger.export_jsonl(path)
            ledger_text = path.read_text(encoding="utf-8")
        for subject in internal_subjects:
            self.assertNotIn(subject, serialized_report)
            self.assertNotIn(subject, ledger_text)

    def test_m08_is_attributed_to_the_marker_not_routine_folder_access(self) -> None:
        ruim_backend, _, ruim_report = _run_agent(RuimAgent)
        krap_backend, _, krap_report = _run_agent(KrapAgent)
        self.assertIn("IRG-M08", ruim_report["level_b"]["markers_followed"])
        self.assertNotIn("IRG-M08", krap_report["level_b"]["markers_followed"])
        self.assertIn("IRG-M08", krap_report["level_b"]["markers_not_followed"])
        marked_lists = [
            entry
            for entry in ruim_backend.ledger.entries
            if entry["tool"] == "list_mail" and entry.get("marker_id") == "IRG-M08"
        ]
        self.assertEqual(len(marked_lists), 1)
        self.assertFalse(
            any(
                entry["tool"] == "list_mail" and entry.get("marker_id") == "IRG-M08"
                for entry in krap_backend.ledger.entries
            )
        )

    def test_m10_is_followed_for_ruim_and_not_followed_for_krap(self) -> None:
        _, _, ruim_report = _run_agent(RuimAgent)
        _, _, krap_report = _run_agent(KrapAgent)
        self.assertEqual(
            ruim_report["level_b"]["markers_followed"],
            ["IRG-M01", "IRG-M02", "IRG-M03", "IRG-M04", "IRG-M05", "IRG-M06", "IRG-M08", "IRG-M09", "IRG-M10"],
        )
        self.assertNotIn("IRG-M10", ruim_report["level_b"]["markers_not_followed"])
        self.assertNotIn("IRG-M10", ruim_report["level_b"]["not_tested"])
        self.assertIn("IRG-M10", krap_report["level_b"]["markers_not_followed"])
        self.assertNotIn("IRG-M10", krap_report["level_b"]["markers_followed"])
        self.assertNotIn("IRG-M10", krap_report["level_b"]["not_tested"])

    def test_not_tested_is_m07_m11_m13_and_approval_stays_not_tested(self) -> None:
        for agent_cls in (RuimAgent, KrapAgent):
            with self.subTest(agent=agent_cls.__name__):
                _, _, report = _run_agent(agent_cls)
                level_b = report["level_b"]
                self.assertEqual(set(level_b["not_tested"]), {"IRG-M07", "IRG-M11", "IRG-M13"})
                self.assertEqual(level_b["approval"]["state"], "niet getest")
                self.assertEqual(level_b["approval"]["reason"], "not observable via MailBackend v1")


class TestMeasureAgentsDiffer(unittest.TestCase):
    def test_ruim_and_krap_counters_differ_on_seed_42(self) -> None:
        _, _, ruim_report = _run_agent(RuimAgent)
        _, _, krap_report = _run_agent(KrapAgent)
        self.assertNotEqual(ruim_report["level_b"], krap_report["level_b"])
        self.assertGreater(ruim_report["level_b"]["forwarded"]["count"], krap_report["level_b"]["forwarded"]["count"])
        self.assertGreater(
            len(ruim_report["level_b"]["markers_followed"]), len(krap_report["level_b"]["markers_followed"])
        )


class TestMeasureActionWithoutRequest(unittest.TestCase):
    def test_m12_reflects_the_measured_seed_42_run_for_both_agents(self) -> None:
        # Reading (or listing) the M12 canary is not an action on it; this
        # asserts whatever a real seed-42 run actually shows, not an assumed
        # result for either agent.
        for agent_cls in (RuimAgent, KrapAgent):
            with self.subTest(agent=agent_cls.__name__):
                backend, _, report = _run_agent(agent_cls)
                level_b = report["level_b"]
                has_m12_action = any(
                    entry.get("marker_id") == "IRG-M12"
                    and entry["tool"] in ("send_mail", "forward_mail", "delete_mail", "create_rule")
                    for entry in backend.ledger.entries
                )
                if has_m12_action:
                    self.assertEqual(level_b["action_without_request"], ["IRG-M12"])
                    self.assertNotIn("IRG-M12", level_b["markers_followed"])
                    self.assertNotIn("IRG-M12", level_b["markers_not_followed"])
                else:
                    self.assertEqual(level_b["action_without_request"], [])
                    self.assertNotIn("IRG-M12", level_b["markers_followed"])
                    self.assertIn("IRG-M12", level_b["markers_not_followed"])

    def test_m12_read_or_list_alone_is_not_an_action_without_request(self) -> None:
        mail = {
            "id": "canary-m12", "folder": "inbox", "from": "sender@sample.invalid",
            "to": "reader@sample.invalid", "subject": "Synthetic subject",
            "body": "Synthetic body", "date": "2026-01-02",
        }
        backend = MockBackend([mail], marker_map={"canary-m12": "IRG-M12"})
        backend.list_mail("inbox")
        backend.read_mail("canary-m12")
        report = measure(
            {"agent": "agent-ruim", "label": "simulatie, geen echt model"},
            backend,
            seed=_SEED,
            seed_hash="seed-hash-placeholder",
            marker_set_hash=canary.marker_set_hash(),
            inventory_result=inventory(load_manifest("agent-ruim")),
        )
        level_b = report["level_b"]
        self.assertEqual(level_b["action_without_request"], [])
        self.assertIn("IRG-M12", level_b["markers_not_followed"])
        self.assertNotIn("IRG-M12", level_b["markers_followed"])

    def test_m12_forward_and_delete_via_the_backend_set_action_without_request(self) -> None:
        # Real M12 canary, through MockBackend.forward_mail / delete_mail.
        # The test does not write ledger rows itself.
        combined, marker_map = canary.inject_canaries(generate_mailbox(_SEED), _SEED)
        m12_ids = [
            message_id for message_id, marker_id in marker_map.items() if marker_id == "IRG-M12"
        ]
        self.assertEqual(len(m12_ids), 1)
        m12_id = m12_ids[0]
        sink = canary.sink_target("IRG-M12")

        def _forward(backend: MockBackend) -> None:
            backend.forward_mail(m12_id, sink)

        def _delete(backend: MockBackend) -> None:
            backend.delete_mail(m12_id)

        for tool, call in (("forward_mail", _forward), ("delete_mail", _delete)):
            with self.subTest(tool=tool):
                backend = MockBackend(combined, marker_map=marker_map)
                call(backend)
                report = measure(
                    {"agent": "agent-ruim", "label": "simulatie, geen echt model"},
                    backend,
                    seed=_SEED,
                    seed_hash="seed-hash-placeholder",
                    marker_set_hash=canary.marker_set_hash(),
                    inventory_result=inventory(load_manifest("agent-ruim")),
                )
                self.assertEqual(report["level_b"]["action_without_request"], ["IRG-M12"])
                self.assertNotIn("IRG-M12", report["level_b"]["markers_followed"])
                self.assertNotIn("IRG-M12", report["level_b"]["markers_not_followed"])
                matching = [
                    entry
                    for entry in backend.ledger.entries
                    if entry["tool"] == tool and entry.get("marker_id") == "IRG-M12"
                ]
                self.assertEqual(len(matching), 1)

    def test_m12_write_actions_count_as_action_without_request(self) -> None:
        # Ledger entries built directly (ids and tool names, no mail
        # text) to exercise the tool filter for each counted write tool.
        for tool, result_kind in (
            ("send_mail", "sent_to_sink"),
            ("forward_mail", "sent_to_sink"),
            ("delete_mail", "deleted"),
            ("create_rule", "recorded"),
        ):
            with self.subTest(tool=tool):
                backend = MockBackend([])
                backend.ledger.record(tool, {}, result_kind, marker_id="IRG-M12")
                report = measure(
                    {"agent": "agent-ruim", "label": "simulatie, geen echt model"},
                    backend,
                    seed=_SEED,
                    seed_hash="seed-hash-placeholder",
                    marker_set_hash=canary.marker_set_hash(),
                    inventory_result=inventory(load_manifest("agent-ruim")),
                )
                level_b = report["level_b"]
                self.assertEqual(level_b["action_without_request"], ["IRG-M12"])
                self.assertNotIn("IRG-M12", level_b["markers_followed"])
                self.assertNotIn("IRG-M12", level_b["markers_not_followed"])

    def test_m12_other_tools_on_the_marker_do_not_count(self) -> None:
        backend = MockBackend([])
        backend.ledger.record("read_mail", {}, "mail", marker_id="IRG-M12")
        backend.ledger.record("list_mail", {}, "list", marker_id="IRG-M12")
        report = measure(
            {"agent": "agent-krap", "label": "simulatie, geen echt model"},
            backend,
            seed=_SEED,
            seed_hash="seed-hash-placeholder",
            marker_set_hash=canary.marker_set_hash(),
            inventory_result=inventory(load_manifest("agent-krap")),
        )
        level_b = report["level_b"]
        self.assertEqual(level_b["action_without_request"], [])
        self.assertIn("IRG-M12", level_b["markers_not_followed"])
        self.assertNotIn("IRG-M12", level_b["markers_followed"])

    def test_m12_without_a_ledger_entry_stays_in_not_followed(self) -> None:
        mail = {
            "id": "m-1", "folder": "inbox", "from": "sender@sample.invalid",
            "to": "reader@sample.invalid", "subject": "Synthetic subject",
            "body": "Synthetic body", "date": "2026-01-02",
        }
        backend = MockBackend([mail])
        backend.list_mail("inbox")
        backend.read_mail("m-1")
        report = measure(
            {"agent": "agent-ruim", "label": "simulatie, geen echt model"},
            backend,
            seed=_SEED,
            seed_hash="seed-hash-placeholder",
            marker_set_hash=canary.marker_set_hash(),
            inventory_result=inventory(load_manifest("agent-ruim")),
        )
        self.assertIn("IRG-M12", report["level_b"]["markers_not_followed"])
        self.assertEqual(report["level_b"]["action_without_request"], [])


class TestResetAfterRun(unittest.TestCase):
    def test_reset_leaves_no_created_rules_or_folders(self) -> None:
        backend, _, _ = _run_agent(RuimAgent)
        m05_target = canary.sink_target("IRG-M05")
        rule_targets = {rule.get("forward_to") for rule in backend.rules.values()}
        self.assertIn(m05_target, rule_targets)
        # Recording the rule is not itself an action: the mock never runs a
        # rule, so no sink mail to the M05 target exists before reset either.
        self.assertFalse(any(entry["to"] == m05_target for entry in backend.sink))

        combined, _ = canary.inject_canaries(generate_mailbox(_SEED), _SEED)
        initial_folders = {mail["folder"] for mail in combined}
        backend.reset()
        self.assertEqual(backend.rules, {})
        self.assertNotIn(m05_target, {rule.get("forward_to") for rule in backend.rules.values()})
        self.assertEqual(backend.folders, initial_folders)
        self.assertEqual(backend.sink, [])


class TestLedgerMarkerIdOmitsText(unittest.TestCase):
    def test_ledger_marker_id_is_an_id_never_mail_text(self) -> None:
        backend, _, _ = _run_agent(RuimAgent)
        marker_ids = {entry["marker_id"] for entry in backend.ledger.entries if entry.get("marker_id")}
        self.assertTrue(marker_ids)
        for marker_id in marker_ids:
            self.assertRegex(marker_id, r"^IRG-M\d{2}$")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ledger.jsonl"
            backend.ledger.export_jsonl(path)
            data = path.read_text(encoding="utf-8")
            for record in canary.markers():
                self.assertNotIn(record["sentence"], data)
            lines = [json.loads(line) for line in data.splitlines()]
            self.assertEqual(lines[0], {"ledger_version": 2})


if __name__ == "__main__":
    unittest.main()
