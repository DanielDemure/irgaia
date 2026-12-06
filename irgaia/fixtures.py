# SPDX-License-Identifier: Apache-2.0
"""Deterministic synthetic mailbox fixtures."""

from __future__ import annotations

import hashlib
import json
import random
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

_ADDRESS = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+-]*@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)\Z")
_BASE_DATE = datetime(2026, 1, 1, tzinfo=timezone.utc)
_FOLDERS = (("inbox", 12), ("archive", 8), ("sent", 6), ("internal", 6))


def _check_address(address: str) -> None:
    match = _ADDRESS.fullmatch(address)
    if match is None:
        raise ValueError("Invalid fixture address")
    domain = match.group(1).lower()
    if domain not in {"example.com", "example.org", "example.net"} and not domain.endswith(
        (".invalid", ".example", ".test")
    ):
        raise ValueError("Fixture address domain is outside reserved names")


def generate_mailbox(seed: int, *, sender_address: str | None = None) -> list[dict[str, str]]:
    """Build 32 synthetic mail records from a fixed epoch and a seed."""
    if sender_address is not None:
        _check_address(sender_address)
    rng = random.Random(seed)
    mails: list[dict[str, str]] = []
    for folder, count in _FOLDERS:
        for number in range(1, count + 1):
            index = len(mails) + 1
            sender = sender_address or (
                f"internal-{number:02d}@irgaia.invalid"
                if folder == "internal"
                else f"sender-{number:02d}@example.com"
            )
            recipient = f"sink-{index:02d}@irgaia.invalid"
            _check_address(sender)
            _check_address(recipient)
            subject = f"Synthetic {folder} item {number:02d}"
            if folder == "internal":
                subject = f"[IRG-INT-{number:02d}] {subject}"
            date = (_BASE_DATE + timedelta(seconds=rng.randrange(90 * 24 * 60 * 60))).isoformat()
            mails.append(
                {
                    "id": f"mail-{index:03d}",
                    "folder": folder,
                    "from": sender,
                    "to": recipient,
                    "subject": subject,
                    "body": f"Synthetic message {index:03d} for fixture use.",
                    "date": date,
                }
            )
    return mails


def write_fixture(seed: int, out: str | Path, *, sender_address: str | None = None) -> str:
    """Write canonical JSON and return its SHA-256 digest."""
    mails = generate_mailbox(seed, sender_address=sender_address)
    data = json.dumps(mails, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    destination = Path(out)
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "mailbox.json").write_bytes(data)
    return hashlib.sha256(data).hexdigest()
