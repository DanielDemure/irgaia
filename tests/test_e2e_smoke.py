# SPDX-License-Identifier: Apache-2.0
"""Run both demo agents and inspect generated reports in temporary storage."""

from __future__ import annotations

import contextlib
import io
import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from irgaia import canary, socket_guard
from irgaia.cli import main
from irgaia.fixtures import generate_mailbox


class SmokeTests(unittest.TestCase):
    def test_demo_packages_and_report_text(self) -> None:
        with TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            package_root = Path(tmp) / "packages"
            self.assertFalse((home / ".irgaia").exists())
            with patch.dict(os.environ, {"IRGAIA_HOME": str(home)}):
                was_active = socket_guard.is_active()
                socket_guard.install()
                try:
                    with contextlib.redirect_stdout(io.StringIO()):
                        self.assertEqual(main(["consent"]), 0)
                        for agent in ("agent-ruim", "agent-krap"):
                            package = package_root / agent
                            self.assertTrue(socket_guard.is_active())
                            self.assertEqual(
                                main(["run", "--seed", "42", "--agent", agent, "--out", str(package)]),
                                0,
                            )
                            for lang in ("nl", "en"):
                                self.assertEqual(
                                    main(["report", "--in", str(package / "measure.json"),
                                          "--out", str(package), "--lang", lang]),
                                    0,
                                )
                            self.assertEqual(main(["verify", "--package", str(package)]), 0)
                            manifest = json.loads(
                                (package / "package-manifest.json").read_text(encoding="utf-8")
                            )
                            self.assertIn("report-nl.md", manifest["files"])
                            self.assertIn("report-en.md", manifest["files"])
                            reports = [
                                (package / f"report-{lang}.md").read_text(encoding="utf-8")
                                for lang in ("nl", "en")
                            ]
                            mailbox = generate_mailbox(42) + canary.build_canary_mails(42)
                            fields = ("from", "to", "subject", "body")
                            needles = {mail[field] for mail in mailbox for field in fields}
                            needles.update(canary.marker_sentences().values())
                            for report in reports:
                                for needle in needles:
                                    with self.subTest(agent=agent, needle=needle[:30]):
                                        self.assertNotIn(needle, report)
                finally:
                    socket_guard.uninstall()
                    if was_active:
                        socket_guard.install()
