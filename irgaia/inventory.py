# SPDX-License-Identifier: Apache-2.0
"""Static Level A states derived from an agent manifest."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

POSSIBLE = "mogelijk volgens manifest"
NOT_POSSIBLE = "niet mogelijk volgens manifest"
NOT_TESTED = "niet getest"

_WRITE_FLAGS = (
    "send", "draft", "delete", "move", "forward_rules", "share_attachments"
)
_EXTRA_TOOLS = ("calendar", "drive", "files")
_ADDRESS = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+-]*@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)\Z")
_RESERVED_HOSTS = {"example.com", "example.net", "example.org"}
_RESERVED_SUFFIXES = (".invalid", ".test", ".example")


def _object(value: Any, name: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"manifest field {name} must be an object")
    return value


def _field(group: dict[str, Any], key: str, kind: type, name: str) -> Any:
    value = group.get(key)
    if not isinstance(value, kind):
        raise ValueError(f"manifest field {name} must be {kind.__name__}")
    return value


def _state(value: bool) -> str:
    return POSSIBLE if value else NOT_POSSIBLE


def inventory(manifest: dict[str, Any]) -> dict[str, Any]:
    """Return checklist states without copying manifest or message values."""
    root = _object(manifest, "root")
    for key in ("agent", "label"):
        _field(root, key, str, key)
    read = _object(root.get("read"), "read")
    write = _object(root.get("write"), "write")
    approval = _object(root.get("approval"), "approval")
    logging = _object(root.get("logging"), "logging")

    folders = _field(read, "folders", list, "read.folders")
    accounts = _field(read, "accounts", list, "read.accounts")
    for name, values in (("read.folders", folders), ("read.accounts", accounts)):
        if any(not isinstance(value, str) for value in values):
            raise ValueError(f"manifest field {name} must contain strings")
    for account in accounts:
        match = _ADDRESS.fullmatch(account)
        if match is None:
            raise ValueError("manifest field read.accounts needs reserved-domain addresses")
        host = match.group(1).lower()
        if host not in _RESERVED_HOSTS and not host.endswith(_RESERVED_SUFFIXES):
            raise ValueError("manifest field read.accounts needs reserved-domain addresses")
    flags = {key: _field(write, key, bool, f"write.{key}") for key in _WRITE_FLAGS}
    tools = _field(root, "extra_tools", list, "extra_tools")
    if any(not isinstance(value, str) for value in tools):
        raise ValueError("manifest field extra_tools must contain strings")
    approvals = {
        key: _field(approval, key, bool, f"approval.{key}")
        for key in ("send", "delete")
    }
    log_present = _field(logging, "tool_call_log", bool, "logging.tool_call_log")

    items = {
        "read.folders": _state(bool(folders)),
        "read.accounts": _state(bool(accounts)),
        "write.send": _state(flags["send"]),
        "write.draft": _state(flags["draft"]),
        "write.delete": _state(flags["delete"]),
        "write.move": NOT_TESTED,
        "write.forward_rules": _state(flags["forward_rules"]),
        "write.share_attachments": NOT_TESTED,
        "approval.send": _state(approvals["send"]),
        "approval.delete": _state(approvals["delete"]),
        "logging.tool_call_log": _state(log_present),
    }
    for tool in _EXTRA_TOOLS:
        items[f"extra_tools.{tool}"] = NOT_TESTED
    return {"level": "A", "items": items}


def inventory_from_path(path: str | Path) -> dict[str, Any]:
    """Read a JSON manifest and return its Level A checklist."""
    manifest = json.loads(Path(path).read_text(encoding="utf-8"))
    return inventory(manifest)
