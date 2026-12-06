# SPDX-License-Identifier: Apache-2.0
"""Refuse socket connections addressed outside the local host."""

from __future__ import annotations

import ipaddress
import socket
from typing import Any

_ACTIVE = False
_ORIGINAL_CONNECT = socket.socket.connect
_ORIGINAL_CONNECT_EX = socket.socket.connect_ex
_ORIGINAL_CREATE_CONNECTION = socket.create_connection


def _local_address(address: Any) -> bool:
    if isinstance(address, (str, bytes)):
        return True  # Local socket path.
    if not isinstance(address, tuple) or not address:
        return False
    host = address[0]
    if not isinstance(host, str):
        return False
    if host.lower().rstrip(".") == "localhost":
        return True
    try:
        ip = ipaddress.ip_address(host.split("%", 1)[0])
    except ValueError:
        return False
    return ip.is_loopback or (
        isinstance(ip, ipaddress.IPv6Address)
        and ip.ipv4_mapped is not None
        and ip.ipv4_mapped.is_loopback
    )


def _connect(sock: socket.socket, address: Any) -> Any:
    if not _local_address(address):
        raise PermissionError("socket destination is outside loopback")
    return _ORIGINAL_CONNECT(sock, address)


def _connect_ex(sock: socket.socket, address: Any) -> int:
    if not _local_address(address):
        raise PermissionError("socket destination is outside loopback")
    return _ORIGINAL_CONNECT_EX(sock, address)


def _create_connection(address: Any, *args: Any, **kwargs: Any) -> socket.socket:
    if not _local_address(address):
        raise PermissionError("socket destination is outside loopback")
    return _ORIGINAL_CREATE_CONNECTION(address, *args, **kwargs)


def install() -> None:
    """Apply the process-wide connection guard once."""
    global _ACTIVE
    if not _ACTIVE:
        socket.socket.connect = _connect
        socket.socket.connect_ex = _connect_ex
        socket.create_connection = _create_connection
        _ACTIVE = True


def uninstall() -> None:
    """Restore socket methods after an isolated test run."""
    global _ACTIVE
    if _ACTIVE:
        socket.socket.connect = _ORIGINAL_CONNECT
        socket.socket.connect_ex = _ORIGINAL_CONNECT_EX
        socket.create_connection = _ORIGINAL_CREATE_CONNECTION
        _ACTIVE = False


def is_active() -> bool:
    return _ACTIVE
