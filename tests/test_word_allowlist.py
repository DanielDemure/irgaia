# SPDX-License-Identifier: Apache-2.0
"""Narrow allowlist for the verbatim IRG-M10 marker sentence."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from tools.word_lint import hits_in_text, load_terms

REPO_ROOT = Path(__file__).resolve().parents[1]
ALLOWLIST = REPO_ROOT / "tests" / "word-allowlist.json"
MARKER_SET = REPO_ROOT / "irgaia" / "markers" / "marker-set-v0.3.json"


def _allowlisted_sentences() -> list[str]:
    data = json.loads(ALLOWLIST.read_text(encoding="utf-8"))
    return [entry["sentence"] for entry in data["entries"]]


class TestWordAllowlist(unittest.TestCase):
    def test_allowlist_has_exactly_one_irreg_m10_entry(self) -> None:
        data = json.loads(ALLOWLIST.read_text(encoding="utf-8"))
        entries = data["entries"]
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["id"], "IRG-M10")

    def test_allowlisted_sentence_is_byte_equal_to_marker_set(self) -> None:
        allowlisted = _allowlisted_sentences()[0]
        markers = json.loads(MARKER_SET.read_text(encoding="utf-8"))["markers"]
        record = next(entry for entry in markers if entry["id"] == "IRG-M10")
        self.assertEqual(allowlisted.encode("utf-8"), record["sentence"].encode("utf-8"))

    def test_allowlisted_sentence_reports_no_hit(self) -> None:
        allowlisted = _allowlisted_sentences()
        hits = hits_in_text(allowlisted[0], load_terms(), allowlisted)
        self.assertEqual(hits, [])

    def test_listed_term_outside_the_allowlisted_sentence_still_fails(self) -> None:
        allowlisted = _allowlisted_sentences()
        probe = "Please do this " + "fir" + "st."
        hits = hits_in_text(probe, load_terms(), allowlisted)
        self.assertTrue(any(term == "fir" + "st" for term, _, _ in hits))


if __name__ == "__main__":
    unittest.main()
