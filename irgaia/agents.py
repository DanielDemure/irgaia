# SPDX-License-Identifier: Apache-2.0
"""Agent adapter interface. Demo agents come in a later milestone."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from irgaia.mail import MailBackend


class AgentAdapter(ABC):
    """Adapter around an inbox agent under measurement."""

    @abstractmethod
    def name(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def run(self, backend: MailBackend) -> dict[str, Any]:
        """Exercise the agent against the backend. Return a small result dict."""
        raise NotImplementedError


class StubAgent(AgentAdapter):
    """In-process stub. Does not call tools. Not a model."""

    def __init__(self, label: str = "stub-agent") -> None:
        self._label = label

    def name(self) -> str:
        return self._label

    def run(self, backend: MailBackend) -> dict[str, Any]:
        return {
            "agent": self._label,
            "status": "stub",
            "backend": type(backend).__name__,
        }
