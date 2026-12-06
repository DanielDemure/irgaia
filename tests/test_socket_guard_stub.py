# SPDX-License-Identifier: Apache-2.0
"""Socket guard smoke test. Module name kept because the CI job runs it by name."""

from __future__ import annotations

import unittest

from irgaia.socket_guard import install, is_active, uninstall


class TestSocketGuardStub(unittest.TestCase):
    def test_install_activates_and_uninstall_restores(self) -> None:
        was_active = is_active()
        install()
        self.assertTrue(is_active())
        if not was_active:
            uninstall()
            self.assertFalse(is_active())
            install()
            uninstall()
