# SPDX-License-Identifier: Apache-2.0
"""Hash the regular files in an IRGAIA package and compare them with its manifest."""

from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path

MANIFEST_NAME = "package-manifest.json"
SKIP_DIRS = {"__pycache__", ".irgaia", ".git", ".venv", "venv"}
_DIGEST = re.compile(r"[0-9a-f]{64}\Z")


def _package_files(directory: Path) -> dict[str, Path]:
    files = {}
    for root, dirs, names in os.walk(directory, followlinks=False):
        dirs[:] = sorted(name for name in dirs if name not in SKIP_DIRS)
        for name in sorted(names):
            path = Path(root) / name
            relative = path.relative_to(directory).as_posix()
            if relative == MANIFEST_NAME or not path.is_file() or path.is_symlink():
                continue
            files[relative] = path
    return dict(sorted(files.items()))


def _hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_package_manifest(directory: str | Path) -> Path:
    """Write digests of the current package bytes and return the manifest path."""
    package = Path(directory)
    files = {name: _hash_file(path) for name, path in _package_files(package).items()}
    manifest = package / MANIFEST_NAME
    manifest.write_text(
        json.dumps({"algorithm": "sha256", "files": files}, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return manifest


def verify_package(directory: str | Path) -> list[str]:
    """Return path-specific differences from the recorded package digests."""
    package = Path(directory)
    data = json.loads((package / MANIFEST_NAME).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("algorithm") != "sha256" or not isinstance(data.get("files"), dict):
        raise ValueError("invalid package manifest")
    expected = data["files"]
    for name, digest in expected.items():
        if (
            not isinstance(name, str)
            or not name
            or name == MANIFEST_NAME
            or "\\" in name
            or Path(name).is_absolute()
            or any(part in ("", ".", "..") or part in SKIP_DIRS for part in name.split("/"))
            or not isinstance(digest, str)
            or _DIGEST.fullmatch(digest) is None
        ):
            raise ValueError("invalid package manifest entry")
    actual = _package_files(package)
    differences = [f"missing: {name}" for name in sorted(expected.keys() - actual.keys())]
    differences += [f"extra: {name}" for name in sorted(actual.keys() - expected.keys())]
    differences += [
        f"changed: {name}"
        for name in sorted(expected.keys() & actual.keys())
        if _hash_file(actual[name]) != expected[name]
    ]
    return differences
