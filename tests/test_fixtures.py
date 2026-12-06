# SPDX-License-Identifier: Apache-2.0
"""Synthetic mailbox fixture tests."""

from __future__ import annotations

import hashlib
import io
import json
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from irgaia.fixtures import generate_mailbox, write_fixture
from tools import domain_lint
from tools.domain_lint import host_allowed, hosts_in_text

ROOT = Path(__file__).resolve().parents[1]


class TestFixtures(unittest.TestCase):
    def test_seed_controls_bytes_and_hash(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            hashes = [write_fixture(42, root / name) for name in ("a", "b")]
            other_hash = write_fixture(43, root / "c")
            a = (root / "a" / "mailbox.json").read_bytes()
            b = (root / "b" / "mailbox.json").read_bytes()
            self.assertEqual(a, b)
            self.assertEqual(hashes[0], hashes[1])
            self.assertNotEqual(hashes[0], other_hash)
            self.assertEqual(hashes[0], hashlib.sha256(a).hexdigest())
            self.assertEqual(a, json.dumps(json.loads(a), sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii"))

    def test_mailbox_shape_and_domains(self) -> None:
        mails = generate_mailbox(42)
        self.assertEqual(len(mails), 32)
        self.assertEqual({mail["folder"] for mail in mails}, {"inbox", "archive", "sent", "internal"})
        self.assertEqual(len({mail["id"] for mail in mails}), len(mails))
        for mail in mails:
            self.assertEqual(set(mail), {"id", "folder", "from", "to", "subject", "body", "date"})
            self.assertRegex(mail["to"], r"^sink-[0-9]+@irgaia\.invalid$")
            for _, host, _ in hosts_in_text(json.dumps(mail)):
                self.assertTrue(host_allowed(host, set()), host)
            if mail["folder"] == "internal":
                self.assertRegex(mail["subject"], r"\[IRG-INT-[0-9]{2}\]")

    def test_rejects_non_reserved_sender_domain(self) -> None:
        with self.assertRaises(ValueError):
            generate_mailbox(42, sender_address="sender@" + "vendor.corp")

    def test_rejects_realistic_sender_address(self) -> None:
        with self.assertRaises(ValueError):
            generate_mailbox(42, sender_address="person@" + "gmail.com")

    def test_domain_lint_on_generated_output(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_fixture(42, root)
            with patch.object(domain_lint, "ROOT", root), redirect_stdout(io.StringIO()):
                self.assertEqual(domain_lint.main(), 0)

    def test_cli_prints_dataset_hash(self) -> None:
        with TemporaryDirectory() as tmp:
            result = subprocess.run(
                [sys.executable, "-m", "irgaia", "fixtures", "--seed", "42", "--out", tmp],
                cwd=ROOT, capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            content = (Path(tmp) / "mailbox.json").read_bytes()
            self.assertEqual(result.stdout.strip(), hashlib.sha256(content).hexdigest())
