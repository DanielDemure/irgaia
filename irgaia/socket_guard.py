# SPDX-License-Identifier: Apache-2.0
"""Stub for the later refusal of non-loopback sockets."""

_ACTIVE = False


def install() -> None:
    """Placeholder. A later milestone will refuse non-loopback sockets here."""
    return None


def is_active() -> bool:
    """Whether the guard is enforcing refusals. False in this milestone."""
    return _ACTIVE
