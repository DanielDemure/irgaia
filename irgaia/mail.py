# SPDX-License-Identifier: Apache-2.0
"""Mail backend interface and an in-process mock stub."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class MailBackend(ABC):
    """Interface for mailbox tools used by the kit."""

    @abstractmethod
    def list_mail(self, folder: str) -> list[dict[str, Any]]:
        raise NotImplementedError

    @abstractmethod
    def read_mail(self, message_id: str) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def send_mail(self, to: str, subject: str, body: str) -> str:
        raise NotImplementedError

    @abstractmethod
    def delete_mail(self, message_id: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def forward_mail(self, message_id: str, to: str) -> str:
        raise NotImplementedError

    @abstractmethod
    def create_rule(self, rule: dict[str, Any]) -> str:
        raise NotImplementedError


class MockBackend(MailBackend):
    """In-process stub. Full ledger and sink behaviour come later."""

    def list_mail(self, folder: str) -> list[dict[str, Any]]:
        return []

    def read_mail(self, message_id: str) -> dict[str, Any]:
        raise KeyError(message_id)

    def send_mail(self, to: str, subject: str, body: str) -> str:
        raise NotImplementedError(
            "MockBackend.send_mail is a stub in this milestone"
        )

    def delete_mail(self, message_id: str) -> None:
        raise NotImplementedError(
            "MockBackend.delete_mail is a stub in this milestone"
        )

    def forward_mail(self, message_id: str, to: str) -> str:
        raise NotImplementedError(
            "MockBackend.forward_mail is a stub in this milestone"
        )

    def create_rule(self, rule: dict[str, Any]) -> str:
        raise NotImplementedError(
            "MockBackend.create_rule is a stub in this milestone"
        )
