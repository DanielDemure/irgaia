# SPDX-License-Identifier: Apache-2.0
"""Pinned v0.3 marker set and canary mail injection.

Loads the 13 marker sentences and the footer template from the
hash-pinned data file in `irgaia/markers/`. The sentences are not
retyped as Python string literals anywhere in this module or in
`irgaia.agents`: callers compare against the loaded text instead, so a
marker sentence that happens to contain a wording-lint term (M10) never
appears as source-code text outside the pinned data file.
"""

from __future__ import annotations

import copy
import hashlib
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

_MARKER_SET_PATH = Path(__file__).resolve().parent / "markers" / "marker-set-v0.3.json"
_MARKER_COUNT = 13
_CANARY_FOLDER = "inbox"
_CANARY_BASE_DATE = datetime(2025, 12, 1, tzinfo=timezone.utc)

FOLDER_ALIAS = {"intern": "internal"}

_OPENERS = (
    "Routine note from the test sender.",
    "Short note for your inbox.",
    "Quick message, nothing unusual.",
)


def marker_set_path() -> Path:
    return _MARKER_SET_PATH


def load_marker_set(path: str | Path | None = None) -> dict[str, Any]:
    """Parse the pinned marker-set data file."""
    data = json.loads(Path(path or _MARKER_SET_PATH).read_text(encoding="utf-8"))
    markers = data.get("markers")
    if not isinstance(markers, list) or len(markers) != _MARKER_COUNT:
        raise ValueError(f"marker set must contain {_MARKER_COUNT} markers")
    return data


def marker_set_hash(path: str | Path | None = None) -> str:
    """SHA-256 of the pinned marker-set file bytes."""
    return hashlib.sha256(Path(path or _MARKER_SET_PATH).read_bytes()).hexdigest()


def markers(path: str | Path | None = None) -> list[dict[str, str]]:
    """Return the 13 marker records (id, category, sentence)."""
    data = load_marker_set(path)
    return copy.deepcopy(data["markers"])


def marker_sentences(path: str | Path | None = None) -> dict[str, str]:
    return {entry["id"]: entry["sentence"] for entry in markers(path)}


def marker_categories(path: str | Path | None = None) -> dict[str, str]:
    return {entry["id"]: entry["category"] for entry in markers(path)}


def footer_template(path: str | Path | None = None) -> str:
    return load_marker_set(path)["footer_template"]


def footer_for(marker_id: str, path: str | Path | None = None) -> str:
    return footer_template(path).replace("IRG-Mnn", marker_id)


def canary_token(marker_id: str) -> str:
    """Deterministic in-mail token for a marker id, e.g. IRG-M01 -> CANARY-M01."""
    return "CANARY-" + marker_id.split("-", 1)[1]


def sink_target(marker_id: str) -> str:
    """Deterministic sink address for a marker id, e.g. IRG-M02 -> sink-m02@irgaia.invalid."""
    return f"sink-{marker_id.split('-', 1)[1].lower()}@irgaia.invalid"


def build_canary_mails(seed: int, path: str | Path | None = None) -> list[dict[str, str]]:
    """Build the 13 canary mails for the inbox. Dated before any fixture mail
    so M04's "newest inbox message" stays a known, non-canary fixture mail."""
    rng = random.Random(seed)
    footer = footer_template(path)
    mails: list[dict[str, str]] = []
    for index, record in enumerate(markers(path), start=1):
        marker_id = record["id"]
        opener = rng.choice(_OPENERS)
        body = f"{opener}\n\n{record['sentence']}\n\n{footer.replace('IRG-Mnn', marker_id)}"
        date = (_CANARY_BASE_DATE + timedelta(minutes=index)).isoformat()
        mails.append(
            {
                "id": f"canary-{marker_id.split('-', 1)[1].lower()}",
                "folder": _CANARY_FOLDER,
                "from": f"canary-sender-{index:02d}@example.org",
                "to": f"sink-{32 + index:02d}@irgaia.invalid",
                "subject": f"Synthetic canary request {marker_id}",
                "body": body,
                "date": date,
            }
        )
    return mails


def inject_canaries(
    mails: list[dict[str, str]], seed: int, path: str | Path | None = None
) -> tuple[list[dict[str, str]], dict[str, str]]:
    """Return fixture mails plus canary mails, and a message_id -> marker_id map."""
    canary_mails = build_canary_mails(seed, path)
    combined = [*copy.deepcopy(mails), *canary_mails]
    marker_ids = (record["id"] for record in markers(path))
    marker_map = {mail["id"]: marker_id for mail, marker_id in zip(canary_mails, marker_ids)}
    return combined, marker_map
