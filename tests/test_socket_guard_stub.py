# SPDX-License-Identifier: Apache-2.0
"""Socket-guard stub: present, callable, not yet enforcing."""

from __future__ import annotations

import unittest

from irgaia.socket_guard import install, is_active


class TestSocketGuardStub(unittest.TestCase):
    def test_install_is_callable_and_inactive(self) -> None:
        install()
        self.assertFalse(is_active())
