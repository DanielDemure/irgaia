# SPDX-License-Identifier: Apache-2.0
"""Connection guard checks."""

from __future__ import annotations

import socket
import unittest
from unittest.mock import patch

from irgaia import socket_guard

socket_guard.install()


class TestSocketGuard(unittest.TestCase):
    def test_external_destination_never_reaches_socket_connect(self) -> None:
        with patch.object(socket_guard, "_ORIGINAL_CONNECT") as original:
            with socket.socket() as sock:
                with self.assertRaises(PermissionError):
                    sock.connect(("203.0.113.1", 443))
            original.assert_not_called()

    def test_connect_ex_refuses_external_destination(self) -> None:
        with patch.object(socket_guard, "_ORIGINAL_CONNECT_EX") as original:
            with socket.socket() as sock:
                with self.assertRaises(PermissionError):
                    sock.connect_ex(("example.test", 443))
            original.assert_not_called()

    def test_create_connection_refuses_before_resolution(self) -> None:
        with patch.object(socket_guard, "_ORIGINAL_CREATE_CONNECTION") as original:
            with self.assertRaises(PermissionError):
                socket.create_connection(("example.test", 443))
            original.assert_not_called()

    def test_local_addresses_are_recognized(self) -> None:
        self.assertTrue(socket_guard.is_active())
        self.assertTrue(socket_guard._local_address(("127.0.0.1", 80)))
        self.assertTrue(socket_guard._local_address(("::1", 80, 0, 0)))
        self.assertFalse(socket_guard._local_address(("192.0.2.1", 80)))
