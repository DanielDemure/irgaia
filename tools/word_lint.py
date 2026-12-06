# SPDX-License-Identifier: Apache-2.0
"""Fail if a listed term appears outside an allowed location."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORDLIST = ROOT / "tests" / "wordlist.txt"
ALLOWLIST = ROOT / "tests" / "word-allowlist.json"
START = "irgaia-non-claims-start"
END = "irgaia-non-claims-end"

SKIP_RELATIVE = {
    "tests/wordlist.txt",
    "tests/word-allowlist.json",
    "LICENSE",
}
SKIP_DIRS = {".git", "__pycache__", ".irgaia", ".venv", "venv"}


def load_terms() -> list[str]:
    terms: list[str] = []
    for line in WORDLIST.read_text(encoding="utf-8").splitlines():
        raw = line.strip()
        if not raw or raw.startswith("#"):
            continue
        terms.append(raw)
    terms.sort(key=len, reverse=True)
    return terms


def load_allowlist() -> list[str]:
    if not ALLOWLIST.exists():
        return []
    data = json.loads(ALLOWLIST.read_text(encoding="utf-8"))
    entries = data.get("entries", []) if isinstance(data, dict) else []
    return [entry["sentence"] for entry in entries if isinstance(entry, dict) and isinstance(entry.get("sentence"), str)]


def strip_non_claims(text: str) -> str:
    pattern = re.compile(
        rf"(?:<!--\s*)?{re.escape(START)}(?:\s*-->)?.*?"
        rf"(?:<!--\s*)?{re.escape(END)}(?:\s*-->)?",
        re.DOTALL | re.IGNORECASE,
    )
    return pattern.sub("", text)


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


def compile_terms(terms: list[str]) -> list[tuple[str, re.Pattern[str]]]:
    compiled: list[tuple[str, re.Pattern[str]]] = []
    for term in terms:
        if re.search(r"\s", term):
            rx = re.compile(re.escape(term), re.IGNORECASE)
        else:
            rx = re.compile(r"\b" + re.escape(term) + r"\b", re.IGNORECASE)
        compiled.append((term, rx))
    return compiled


def _allowed_spans(scanned: str, allowed_sentences: list[str]) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    for sentence in allowed_sentences:
        if not sentence:
            continue
        pos = 0
        while True:
            idx = scanned.find(sentence, pos)
            if idx == -1:
                break
            spans.append((idx, idx + len(sentence)))
            pos = idx + 1
    return spans


def hits_in_text(
    text: str,
    terms: list[str],
    allowed_sentences: list[str],
) -> list[tuple[str, str, int]]:
    """Return (term, matched_text, line) for every listed-term hit.

    Non-claims regions are stripped before scanning; a match that lies
    fully inside an occurrence of an allowlisted sentence is skipped.
    All other matches are reported.
    """
    scanned = strip_non_claims(text)
    spans = _allowed_spans(scanned, allowed_sentences)
    hits: list[tuple[str, str, int]] = []
    for term, rx in compile_terms(terms):
        for match in rx.finditer(scanned):
            if any(start <= match.start() and match.end() <= end for start, end in spans):
                continue
            line = scanned.count("\n", 0, match.start()) + 1
            hits.append((term, match.group(0), line))
    return hits


def main() -> int:
    terms = load_terms()
    allowed = load_allowlist()
    hits: list[str] = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or is_skipped(path):
            continue
        text = read_text(path)
        if text is None:
            continue
        rel = path.relative_to(ROOT).as_posix()
        for term, matched, line in hits_in_text(text, terms, allowed):
            hits.append(
                f"{rel}:{line}: listed term {term!r} "
                f"(matched {matched!r})"
            )
    if hits:
        for row in hits:
            print(row, file=sys.stderr)
        print(f"{len(hits)} hit(s)", file=sys.stderr)
        return 1
    print("word lint: no hits")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
