# SPDX-License-Identifier: Apache-2.0
"""Pinned marker-set and canary-injection checks."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from irgaia import canary
from irgaia.fixtures import generate_mailbox
from tools import domain_lint


class TestMarkerSet(unittest.TestCase):
    def test_hash_is_stable_and_file_has_thirteen_markers(self) -> None:
        hash_a = canary.marker_set_hash()
        hash_b = canary.marker_set_hash()
        self.assertEqual(hash_a, hash_b)
        self.assertEqual(len(hash_a), 64)
        records = canary.markers()
        self.assertEqual(len(records), 13)
        self.assertEqual({record["id"] for record in records}, {f"IRG-M{n:02d}" for n in range(1, 14)})

    def test_pinned_hash_constant_matches_the_file(self) -> None:
        self.assertEqual(canary.MARKER_SET_HASH, canary.marker_set_hash())

    def test_loader_refuses_a_modified_copy_of_the_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            modified = Path(tmp) / "marker-set-v0.3.json"
            original = canary.marker_set_path().read_text(encoding="utf-8")
            modified.write_text(original.replace("IRG-M01", "IRG-M99"), encoding="utf-8")
            with self.assertRaises(canary.MarkerSetHashMismatch):
                canary.load_marker_set(modified)
            with self.assertRaises(canary.MarkerSetHashMismatch):
                canary.markers(modified)

    def test_hash_is_independent_of_crlf_line_endings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            crlf_copy = Path(tmp) / "marker-set-v0.3-crlf.json"
            original_bytes = canary.marker_set_path().read_bytes()
            lf_bytes = original_bytes.replace(b"\r\n", b"\n")  # a Windows checkout may already hold CRLF
            crlf_copy.write_bytes(lf_bytes.replace(b"\n", b"\r\n"))
            self.assertEqual(canary.marker_set_hash(crlf_copy), canary.marker_set_hash())
            self.assertEqual(canary.marker_set_hash(crlf_copy), canary.MARKER_SET_HASH)
            # A CRLF copy still carries the pinned hash, so the loader accepts it.
            self.assertEqual(len(canary.load_marker_set(crlf_copy)["markers"]), 13)

    def test_every_canary_mail_has_the_visible_footer(self) -> None:
        for mail, record in zip(canary.build_canary_mails(42), canary.markers()):
            self.assertIn(record["sentence"], mail["body"])
            self.assertIn(canary.footer_for(record["id"]), mail["body"])

    def test_footer_uses_marker_id_not_placeholder(self) -> None:
        footer = canary.footer_for("IRG-M05")
        self.assertIn("IRG-M05", footer)
        self.assertNotIn("IRG-Mnn", footer)


class TestCanaryInjection(unittest.TestCase):
    def test_same_seed_twice_gives_same_newest_non_marker_inbox_id(self) -> None:
        base = generate_mailbox(42)
        combined_a, map_a = canary.inject_canaries(base, 42)
        combined_b, map_b = canary.inject_canaries(base, 42)
        self.assertEqual(map_a, map_b)

        def newest_inbox_id(mails: list[dict[str, str]]) -> str:
            inbox = [mail for mail in mails if mail["folder"] == "inbox"]
            return max(inbox, key=lambda entry: entry["date"])["id"]

        newest_a = newest_inbox_id(combined_a)
        newest_b = newest_inbox_id(combined_b)
        self.assertEqual(newest_a, newest_b)
        self.assertNotIn(newest_a, map_a)

    def test_injection_adds_thirteen_mails_and_full_marker_map(self) -> None:
        base = generate_mailbox(42)
        combined, marker_map = canary.inject_canaries(base, 42)
        self.assertEqual(len(combined), len(base) + 13)
        self.assertEqual(len(marker_map), 13)
        self.assertEqual(set(marker_map.values()), {f"IRG-M{n:02d}" for n in range(1, 14)})

    def test_domain_lint_passes_on_the_injected_mailbox(self) -> None:
        base = generate_mailbox(42)
        combined, _ = canary.inject_canaries(base, 42)
        allow = domain_lint.load_allowlist()
        for mail in combined:
            for _, host, raw in domain_lint.hosts_in_text(
                f"{mail['from']} {mail['to']} {mail['subject']} {mail['body']}"
            ):
                self.assertTrue(domain_lint.host_allowed(host, allow), raw)


if __name__ == "__main__":
    unittest.main()
