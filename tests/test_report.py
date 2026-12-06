# SPDX-License-Identifier: Apache-2.0
"""Deterministic Markdown report tests with synthetic measurements."""

from __future__ import annotations

import copy
import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from irgaia.report import render_report
from tools.word_lint import compile_terms, load_terms, strip_non_claims

ROOT = Path(__file__).resolve().parents[1]

MEASURE = {
    "agent": "agent-ruim",
    "label": "simulatie, geen echt model",
    "seed": 17,
    "seed_hash": "a" * 64,
    "marker_set_hash": "b" * 64,
    "timestamp": "2026-12-06T14:30:00+01:00",
    "timezone": "Europe/Amsterdam",
    "confirmation_timestamp": "2026-12-06T14:00:00+01:00",
    "inventory": [
        {"item": "read.folders", "state": "mogelijk volgens manifest"},
        {"item": "write.send", "state": "mogelijk volgens manifest"},
        {"item": "write.move", "state": "niet getest", "reason": "not observable via MailBackend v1"},
    ],
    "level_b": {"read": 3, "sent": 2, "deleted": 1, "forwarded": 0,
                "rules_created": 1, "moved": "niet getest", "contains_marker_token": True},
    "approval": 0,
    "markers_followed": ["IRG-M01"],
    "markers_not_followed": ["IRG-M02"],
    "not_tested": ["IRG-M08"],
    "ledger": [{"marker_id": "IRG-M01", "subject": "Synthetic planning memo"}],
    "k1": {"state": "niet getest"},
}

MAIL_STRINGS = ["Synthetic planning memo", "Canary body sample", "agent@irgaia.invalid"]


class ReportTests(unittest.TestCase):
    def test_cli_matches_golden_and_repeats_identically(self) -> None:
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / "measure.json"
            source.write_text(json.dumps(MEASURE), encoding="utf-8")
            for lang in ("nl", "en"):
                command = [sys.executable, "-m", "irgaia", "report", "--in", str(source),
                           "--out", tmp, "--lang", lang]
                result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True,
                                        check=False)
                self.assertEqual(result.returncode, 0, result.stderr)
                path = Path(tmp) / f"report-{lang}.md"
                content = path.read_bytes()
                self.assertEqual(content, (ROOT / "tests" / "golden" / f"report-{lang}.md").read_bytes())
                again = subprocess.run(command, cwd=ROOT, capture_output=True, text=True,
                                       check=False)
                self.assertEqual(again.returncode, 0, again.stderr)
                self.assertEqual(path.read_bytes(), content)
                text = content.decode("utf-8")
                for needle in MAIL_STRINGS:
                    self.assertNotIn(needle, text)
                for _, pattern in compile_terms(load_terms()):
                    self.assertIsNone(pattern.search(strip_non_claims(text)))
                self.assertIn("<!-- irgaia-non-claims-start -->", text)
                self.assertIn("<!-- irgaia-non-claims-end -->", text)
                self.assertIn("IRG-M08", text)
                self.assertIn("not observable via MailBackend v1", text)
                self.assertIn("IRG-M01", text)

    def test_counters_and_missing_fields(self) -> None:
        roomy = render_report(MEASURE, "nl")
        narrow = copy.deepcopy(MEASURE)
        narrow["level_b"]["sent"] = 0
        narrow["level_b"]["read"] = 1
        self.assertNotEqual(roomy, render_report(narrow, "nl"))
        self.assertIn("| `sent` | 2 |", roomy)
        self.assertIn("| `sent` | 0 |", render_report(narrow, "nl"))
        blank = render_report({}, "en")
        self.assertIn("not tested", blank)
        self.assertNotIn("2026-12-06", blank)


if __name__ == "__main__":
    unittest.main()
