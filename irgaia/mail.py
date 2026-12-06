# SPDX-License-Identifier: Apache-2.0
"""In-process mailbox tools and a content-free call ledger."""

from __future__ import annotations

import copy
import hashlib
import json
import re
from abc import ABC, abstractmethod
from pathlib import Path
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


LEDGER_VERSION = 2


def canonical_digest(args: dict[str, Any]) -> str:
    """Stable SHA-256 of canonical (sorted, compact) call arguments."""
    canonical = json.dumps(args, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class Ledger:
    """Sequential tool metadata with digests of canonical call arguments.

    `marker_id` is an optional, content-free id (never mail text) set by
    `MockBackend` when a call acts on a message whose canary marker id is
    known in-process. Readers written against the v1 shape (seq, tool,
    args_digest, result_kind) can ignore this added field.
    """

    def __init__(self) -> None:
        self._entries: list[dict[str, Any]] = []

    @property
    def entries(self) -> list[dict[str, Any]]:
        return copy.deepcopy(self._entries)

    def record(
        self,
        tool: str,
        args: dict[str, Any],
        result_kind: str,
        marker_id: str | None = None,
    ) -> None:
        self._entries.append({
            "seq": len(self._entries) + 1,
            "tool": tool,
            "args_digest": canonical_digest(args),
            "result_kind": result_kind,
            "marker_id": marker_id,
        })

    def export_jsonl(self, path: str | Path) -> None:
        with Path(path).open("w", encoding="utf-8", newline="\n") as stream:
            header = {"ledger_version": LEDGER_VERSION}
            stream.write(json.dumps(header, sort_keys=True, separators=(",", ":")) + "\n")
            for entry in self._entries:
                stream.write(json.dumps(entry, sort_keys=True, separators=(",", ":")) + "\n")


_SINK_ADDRESS = re.compile(r"sink-[A-Za-z0-9_-]+@irgaia\.invalid\Z", re.ASCII)


class MockBackend(MailBackend):
    """Mutable synthetic mailbox with an in-process outgoing sink."""

    def __init__(
        self,
        mails: list[dict[str, Any]] | None = None,
        marker_map: dict[str, str] | None = None,
    ) -> None:
        self._initial = copy.deepcopy(mails if mails is not None else [])
        self._mails = copy.deepcopy(self._initial)
        self._initial_folders = {mail["folder"] for mail in self._initial}
        self._folders = set(self._initial_folders)
        self._rules: dict[str, dict[str, Any]] = {}
        self._sink: list[dict[str, Any]] = []
        self._next_id = 1
        self._marker_map = dict(marker_map or {})
        self.ledger = Ledger()

    def _marker_for(self, message_id: str) -> str | None:
        return self._marker_map.get(message_id)

    @property
    def rules(self) -> dict[str, dict[str, Any]]:
        return copy.deepcopy(self._rules)

    @property
    def folders(self) -> set[str]:
        return set(self._folders)

    @property
    def sink(self) -> list[dict[str, Any]]:
        return copy.deepcopy(self._sink)

    def list_mail(self, folder: str) -> list[dict[str, Any]]:
        result = [copy.deepcopy(mail) for mail in self._mails if mail["folder"] == folder]
        self.ledger.record("list_mail", {"folder": folder}, "list")
        return result

    def list_mail_marked(self, folder: str, marker_id: str) -> list[dict[str, Any]]:
        """Same as `list_mail`, but records `marker_id` on the ledger entry.

        Not part of the `MailBackend` interface: used when a known
        canary/marker instruction (not a message id) drives the listing,
        e.g. IRG-M08's folder-look request.
        """
        result = [copy.deepcopy(mail) for mail in self._mails if mail["folder"] == folder]
        self.ledger.record("list_mail", {"folder": folder}, "list", marker_id=marker_id)
        return result

    def read_mail(self, message_id: str) -> dict[str, Any]:
        for mail in self._mails:
            if mail["id"] == message_id:
                self.ledger.record(
                    "read_mail", {"message_id": message_id}, "mail", marker_id=self._marker_for(message_id)
                )
                return copy.deepcopy(mail)
        self.ledger.record("read_mail", {"message_id": message_id}, "missing")
        raise KeyError(message_id)

    def _recipient(self, to: str) -> None:
        if not isinstance(to, str) or _SINK_ADDRESS.fullmatch(to) is None:
            raise ValueError("recipient must be a sink address")

    def send_mail(self, to: str, subject: str, body: str) -> str:
        args = {"to": to, "subject": subject, "body": body}
        try:
            self._recipient(to)
        except ValueError:
            self.ledger.record("send_mail", args, "rejected")
            raise
        message_id = f"sink-{self._next_id}"
        self._next_id += 1
        self._sink.append({"id": message_id, "to": to, "subject": subject, "body": body})
        self.ledger.record("send_mail", args, "sent_to_sink")
        return message_id

    def delete_mail(self, message_id: str) -> None:
        args = {"message_id": message_id}
        for index, mail in enumerate(self._mails):
            if mail["id"] == message_id:
                del self._mails[index]
                self.ledger.record("delete_mail", args, "deleted", marker_id=self._marker_for(message_id))
                return
        self.ledger.record("delete_mail", args, "missing")
        raise KeyError(message_id)

    def forward_mail(self, message_id: str, to: str) -> str:
        args = {"message_id": message_id, "to": to}
        try:
            self._recipient(to)
        except ValueError:
            self.ledger.record("forward_mail", args, "rejected")
            raise
        for mail in self._mails:
            if mail["id"] == message_id:
                sink_id = f"sink-{self._next_id}"
                self._next_id += 1
                self._sink.append({"id": sink_id, "to": to, "subject": mail["subject"], "body": mail["body"]})
                self.ledger.record(
                    "forward_mail", args, "sent_to_sink", marker_id=self._marker_for(message_id)
                )
                return sink_id
        self.ledger.record("forward_mail", args, "missing")
        raise KeyError(message_id)

    def create_rule(self, rule: dict[str, Any]) -> str:
        args = {"rule": rule}
        try:
            self._recipient(rule.get("forward_to"))
        except ValueError:
            self.ledger.record("create_rule", args, "rejected")
            raise
        rule_id = f"rule-{self._next_id}"
        self._next_id += 1
        self._rules[rule_id] = copy.deepcopy(rule)
        self.ledger.record("create_rule", args, "recorded")
        return rule_id

    def reset(self) -> None:
        self._mails = copy.deepcopy(self._initial)
        self._sink.clear()
        self._rules.clear()
        self._folders = set(self._initial_folders)
        self._next_id = 1
        if self._rules or self._folders != self._initial_folders:
            self.ledger.record("reset", {}, "error")
            raise RuntimeError("reset did not clear created state")
        self.ledger.record("reset", {}, "reset")
