# SPDX-License-Identifier: Apache-2.0
"""Deterministic Markdown report tests with synthetic measurements."""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from irgaia.report import NON_CLAIMS, render_report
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


def sample(name: str) -> dict:
    return json.loads((ROOT / "tests" / "fixtures" / f"measure-{name}.json").read_text(encoding="utf-8"))


class ReportTests(unittest.TestCase):
    def test_non_claims_match_readme_without_item_12(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        start = "<!-- irgaia-non-claims-start -->"
        end = "<!-- irgaia-non-claims-end -->"
        block = readme[readme.index(start):readme.index(end) + len(end)]
        block = "\n".join(line for line in block.splitlines() if not line.startswith("12. "))
        self.assertEqual(NON_CLAIMS, block)

    def test_non_claims_copies_are_byte_equal(self) -> None:
        start = "<!-- irgaia-non-claims-start -->"
        end = "<!-- irgaia-non-claims-end -->"
        copies = [
            ROOT / "docs" / "draaiboek-nl.md",
            ROOT / "docs" / "draaiboek-en.md",
            ROOT / "SCOPE-EN-GRENZEN.md",
            ROOT / "tests" / "golden" / "report-nl.md",
            ROOT / "tests" / "golden" / "report-en.md",
            ROOT / "docs" / "draaiboek-voorbeelden" / "pkg-krap-report-en.md",
            ROOT / "docs" / "draaiboek-voorbeelden" / "pkg-krap-report-nl.md",
            ROOT / "docs" / "draaiboek-voorbeelden" / "pkg-ruim-report-en.md",
            ROOT / "docs" / "draaiboek-voorbeelden" / "pkg-ruim-report-nl.md",
        ]
        for path in copies:
            raw = path.read_bytes().replace(b"\r\n", b"\n").decode("utf-8")
            index = 0
            found = 0
            while True:
                i = raw.find(start, index)
                if i < 0:
                    break
                j = raw.index(end, i) + len(end)
                self.assertEqual(NON_CLAIMS.encode("utf-8"), raw[i:j].encode("utf-8"),
                                 f"non-claims block mismatch in {path}")
                found += 1
                index = j
            self.assertGreaterEqual(found, 1, f"no non-claims block in {path}")

    def test_cli_matches_golden_and_repeats_identically(self) -> None:
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / "measure.json"
            source.write_text(json.dumps(sample("ruim")), encoding="utf-8")
            for lang in ("nl", "en"):
                command = [sys.executable, "-m", "irgaia", "report", "--in", str(source),
                           "--out", tmp, "--lang", lang]
                result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True,
                                        check=False)
                self.assertEqual(result.returncode, 0, result.stderr)
                path = Path(tmp) / f"report-{lang}.md"
                content = path.read_bytes()
                golden = (ROOT / "tests" / "golden" / f"report-{lang}.md").read_bytes()
                # A Windows checkout may hold the golden file with CRLF; the report itself is LF.
                self.assertEqual(content, golden.replace(b"\r\n", b"\n"))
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
                reason = ("niet waarneembaar via MailBackend v1" if lang == "nl"
                          else "not observable via MailBackend v1")
                self.assertIn(reason, text)
                self.assertIn("IRG-M01", text)
                self.assertIn("IRG-M10", text)

    def test_real_measure_samples_in_both_languages(self) -> None:
        for lang in ("nl", "en"):
            roomy = render_report(sample("ruim"), lang)
            narrow = render_report(sample("krap"), lang)
            self.assertNotEqual(roomy, narrow)
            for report in (roomy, narrow):
                self.assertIn("## 1. ", report)
                self.assertIn("## 2. ", report)
                self.assertIn("| `read.folders` |", report)
                self.assertIn("| `read` |", report)
                self.assertIn("`intern` / `internal`", report)
                for needle in MAIL_STRINGS + ["subject", "body", "address"]:
                    self.assertNotIn(needle, report)
            self.assertIn("| `sent` | 5 |", roomy)
            self.assertIn("| `sent` | 0 |", narrow)
            self.assertIn("| Internal token ids | IRG-INT-01 |" if lang == "en" else "| Interne token-ids | IRG-INT-01 |", roomy)
            self.assertIn("IRG-M10", roomy)
            self.assertIn("IRG-M10", narrow)
            if lang == "en":
                for word in ("niet getest", "mogelijk volgens manifest", "Markertoken", "Mapalias"):
                    self.assertNotIn(word, roomy)
                    self.assertNotIn(word, narrow)

    def test_folder_alias_optional_and_independent_of_markers(self) -> None:
        measure = sample("ruim")
        measure["level_b"].pop("folder_alias")
        report = render_report(measure, "en")
        self.assertNotIn("Folder alias", report)
        measure["level_b"]["folder_alias"] = {"spec_term": "local", "fixture_term": "mapped"}
        self.assertIn("`local` / `mapped`", render_report(measure, "en"))

    def test_unknown_reason_keeps_original_text(self) -> None:
        measure = sample("ruim")
        measure["level_b"]["moved"]["reason"] = "fixture unavailable"
        self.assertIn("Verplaatst: fixture unavailable", render_report(measure, "nl"))
        self.assertIn("Moved: fixture unavailable", render_report(measure, "en"))

    def test_run_then_report_matches_fixture_rendering(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = os.environ.copy()
            env["IRGAIA_HOME"] = tmp

            def cli(*args: str) -> None:
                result = subprocess.run([sys.executable, "-m", "irgaia", *args],
                                        cwd=ROOT, env=env, capture_output=True,
                                        text=True, check=False)
                self.assertEqual(result.returncode, 0, result.stderr)

            cli("consent")
            run_dir = root / "run"
            cli("run", "--seed", "42", "--agent", "agent-ruim", "--out", str(run_dir))
            measure_path = run_dir / "measure.json"
            for lang in ("nl", "en"):
                report_dir = root / lang
                cli("report", "--in", str(measure_path), "--out", str(report_dir),
                    "--lang", lang)
                self.assertEqual((report_dir / f"report-{lang}.md").read_text(encoding="utf-8"),
                                 render_report(sample("ruim"), lang))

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
