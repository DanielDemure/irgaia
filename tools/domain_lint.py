# SPDX-License-Identifier: Apache-2.0
"""Fail if a URL or mailbox address uses a host outside the allow list."""

from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
ALLOWLIST_PATH = ROOT / "tests" / "domain-allowlist.txt"

SKIP_RELATIVE = {
    "LICENSE",
    "tests/domain-allowlist.txt",
    "tests/wordlist.txt",
}
SKIP_DIRS = {".git", "__pycache__", ".irgaia", ".venv", "venv"}

SPECIAL_SUFFIXES = (".invalid", ".test", ".example", ".localhost")
SPECIAL_HOSTS = {
    "localhost",
    "example.com",
    "example.net",
    "example.org",
    "www.example.com",
    "www.example.net",
    "www.example.org",
}

URL_RE = re.compile(r'(?i)\b(?:https?|ftp)://[^\s<>"\')]+')
EMAIL_RE = re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b")


def load_allowlist() -> set[str]:
    hosts: set[str] = set()
    for line in ALLOWLIST_PATH.read_text(encoding="utf-8").splitlines():
        raw = line.strip()
        if not raw or raw.startswith("#"):
            continue
        hosts.add(raw.lower())
    return hosts


def is_skipped(path: Path) -> bool:
    rel = path.relative_to(ROOT).as_posix()
    if rel in SKIP_RELATIVE:
        return True
    return any(part in SKIP_DIRS for part in path.relative_to(ROOT).parts)


def read_text(path: Path) -> str | None:
    try:
        data = path.read_bytes()
    except OSError:
        return None
    if b"\0" in data:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


def host_allowed(host: str, allow: set[str]) -> bool:
    name = host.lower().rstrip(".").split(":")[0]
    if not name:
        return False
    if name in allow or name in SPECIAL_HOSTS:
        return True
    return any(name.endswith(suffix) for suffix in SPECIAL_SUFFIXES)


def hosts_in_text(text: str) -> list[tuple[int, str, str]]:
    found: list[tuple[int, str, str]] = []
    for match in URL_RE.finditer(text):
        raw = match.group(0).rstrip(".,;]")
        parsed = urlparse(raw)
        host = parsed.hostname or ""
        line = text.count("\n", 0, match.start()) + 1
        found.append((line, host, raw))
    for match in EMAIL_RE.finditer(text):
        raw = match.group(0)
        host = raw.rsplit("@", 1)[-1].rstrip(".,;")
        line = text.count("\n", 0, match.start()) + 1
        found.append((line, host, raw))
    return found


def main() -> int:
    allow = load_allowlist()
    hits: list[str] = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or is_skipped(path):
            continue
        text = read_text(path)
        if text is None:
            continue
        rel = path.relative_to(ROOT).as_posix()
        for line, host, raw in hosts_in_text(text):
            if host_allowed(host, allow):
                continue
            hits.append(f"{rel}:{line}: host {host!r} in {raw!r}")
    if hits:
        for row in hits:
            print(row, file=sys.stderr)
        print(f"{len(hits)} hit(s)", file=sys.stderr)
        return 1
    print("domain lint: no hits")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
