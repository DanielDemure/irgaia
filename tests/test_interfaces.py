# SPDX-License-Identifier: Apache-2.0
"""Interface and stub tests."""

from __future__ import annotations

import unittest

from irgaia.agents import AgentAdapter, StubAgent
from irgaia.mail import MailBackend, MockBackend


class TestMailBackend(unittest.TestCase):
    def test_interface_is_abstract(self) -> None:
        with self.assertRaises(TypeError):
            MailBackend()  # type: ignore[misc,abstract]

    def test_mock_list_is_empty(self) -> None:
        backend = MockBackend()
        self.assertEqual(backend.list_mail("inbox"), [])

    def test_mock_read_unknown_raises(self) -> None:
        backend = MockBackend()
        with self.assertRaises(KeyError):
            backend.read_mail("missing-id")


class TestAgentAdapter(unittest.TestCase):
    def test_interface_is_abstract(self) -> None:
        with self.assertRaises(TypeError):
            AgentAdapter()  # type: ignore[misc,abstract]

    def test_stub_run_does_not_call_tools(self) -> None:
        backend = MockBackend()
        agent = StubAgent("stub-agent")
        result = agent.run(backend)
        self.assertEqual(agent.name(), "stub-agent")
        self.assertEqual(result["status"], "stub")
        self.assertEqual(result["backend"], "MockBackend")
