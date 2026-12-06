# SPDX-License-Identifier: Apache-2.0
"""Operator confirmation for a local run."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

CONSENT_DIRNAME = ".irgaia"
CONSENT_FILENAME = "consent.json"


def work_root(base: Path | None = None) -> Path:
    """Directory that holds the local confirmation file."""
    if base is not None:
        return base
    env = os.environ.get("IRGAIA_HOME")
    if env:
        return Path(env)
    return Path.cwd()


def consent_path(base: Path | None = None) -> Path:
    return work_root(base) / CONSENT_DIRNAME / CONSENT_FILENAME


def consent_exists(base: Path | None = None) -> bool:
    return consent_path(base).is_file()


def record_consent(base: Path | None = None) -> Path:
    path = consent_path(base)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "confirmed": True,
        "recorded_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "note": "Local operator confirmation for IRGAIA. This is not a legal waiver.",
    }
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path
