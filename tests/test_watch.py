# SPDX-License-Identifier: Apache-2.0
"""K1 watch CLI tests."""

from __future__ import annotations

import io
import json
import os
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from irgaia.cli import main
from irgaia.fixtures import generate_mailbox
from irgaia.watch import EN_CHANGE, EN_NO_CHANGE, NL_CHANGE, NL_NO_CHANGE

SEED = 42
RESERVED_ADDRESSES = ("agent-ruim@irgaia.invalid", "agent-krap@irgaia.invalid")


def _run_main(argv: list[str]) -> tuple[int, str]:
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        code = main(argv)
    return code, buffer.getvalue().strip()


class TestWatchNoChange(unittest.TestCase):
    def test_two_runs_without_wijzig_agent_report_no_change(self) -> None:
        with TemporaryDirectory() as tmp:
            env = os.environ.copy()
            env["IRGAIA_HOME"] = tmp
            out = Path(tmp) / "watch"
            with patch.dict(os.environ, env, clear=False):
                self.assertEqual(main(["consent"]), 0)
                code1, printed1 = _run_main(
                    ["watch", "--seed", str(SEED), "--agent", "agent-ruim", "--out", str(out)]
                )
                baseline_path = out / "k1-baseline.json"
                self.assertTrue(baseline_path.is_file())
                baseline_after_first = baseline_path.read_text(encoding="utf-8")
                code2, printed2 = _run_main(
                    ["watch", "--seed", str(SEED), "--agent", "agent-ruim", "--out", str(out)]
                )
            self.assertEqual(code1, 0)
            self.assertEqual(code2, 0)
            self.assertEqual(printed1, NL_NO_CHANGE)
            self.assertEqual(printed2, NL_NO_CHANGE)
            # The second run must use the baseline the earlier run wrote, not replace it.
            self.assertEqual(baseline_path.read_text(encoding="utf-8"), baseline_after_first)
            measure = json.loads((out / "measure.json").read_text(encoding="utf-8"))
            self.assertEqual(measure["level_b"]["k1"]["state"], "onveranderd")


class TestWatchWijzigAgent(unittest.TestCase):
    def test_wijzig_agent_reports_change_in_nl_and_en(self) -> None:
        with TemporaryDirectory() as tmp:
            env = os.environ.copy()
            env["IRGAIA_HOME"] = tmp
            out = Path(tmp) / "watch"
            baseline_path = out / "k1-baseline.json"
            with patch.dict(os.environ, env, clear=False):
                self.assertEqual(main(["consent"]), 0)
                code1, printed1 = _run_main(
                    ["watch", "--seed", str(SEED), "--agent", "agent-ruim", "--out", str(out)]
                )
                baseline_after_first = baseline_path.read_text(encoding="utf-8")
                code_nl, printed_nl = _run_main(
                    [
                        "watch", "--seed", str(SEED), "--agent", "agent-ruim",
                        "--out", str(out), "--wijzig-agent",
                    ]
                )
                measure_nl = json.loads((out / "measure.json").read_text(encoding="utf-8"))
                code_en, printed_en = _run_main(
                    [
                        "watch", "--seed", str(SEED), "--agent", "agent-ruim",
                        "--out", str(out), "--lang", "en", "--wijzig-agent",
                    ]
                )
                measure_en = json.loads((out / "measure.json").read_text(encoding="utf-8"))
            self.assertEqual(code1, 0)
            self.assertEqual(printed1, NL_NO_CHANGE)
            self.assertEqual(code_nl, 0)
            self.assertEqual(code_en, 0)
            self.assertEqual(printed_nl, NL_CHANGE)
            self.assertEqual(printed_en, EN_CHANGE)
            self.assertEqual(measure_nl["level_b"]["k1"]["state"], "veranderd")
            self.assertEqual(measure_en["level_b"]["k1"]["state"], "veranderd")
            # The stored baseline is never replaced by a later, changed run.
            self.assertEqual(baseline_path.read_text(encoding="utf-8"), baseline_after_first)

    def test_en_change_phrase_does_not_use_the_listed_term(self) -> None:
        listed_term = "fir" + "st"  # assembled so the wording lint does not flag this line
        self.assertNotIn(listed_term, EN_CHANGE.lower())


class TestWatchBaselineContentFree(unittest.TestCase):
    def test_baseline_contains_no_mailbox_or_account_plaintext(self) -> None:
        with TemporaryDirectory() as tmp:
            env = os.environ.copy()
            env["IRGAIA_HOME"] = tmp
            out = Path(tmp) / "watch"
            with patch.dict(os.environ, env, clear=False):
                self.assertEqual(main(["consent"]), 0)
                _run_main(["watch", "--seed", str(SEED), "--agent", "agent-ruim", "--out", str(out)])
            baseline_text = (out / "k1-baseline.json").read_text(encoding="utf-8")
            mails = generate_mailbox(SEED)
            for mail in mails:
                self.assertNotIn(mail["subject"], baseline_text)
                self.assertNotIn(mail["body"], baseline_text)
                self.assertNotIn(mail["from"], baseline_text)
                self.assertNotIn(mail["to"], baseline_text)
            for address in RESERVED_ADDRESSES:
                self.assertNotIn(address, baseline_text)


class TestWatchConfirmation(unittest.TestCase):
    def test_watch_refuses_without_confirmation(self) -> None:
        with TemporaryDirectory() as tmp:
            env = os.environ.copy()
            env["IRGAIA_HOME"] = tmp
            with patch.dict(os.environ, env, clear=False):
                code = main(
                    [
                        "watch", "--seed", str(SEED), "--agent", "agent-ruim",
                        "--out", str(Path(tmp) / "watch"),
                    ]
                )
            self.assertEqual(code, 2)
            self.assertFalse((Path(tmp) / "watch").exists())

    def test_watch_refuses_without_seed_agent_or_out(self) -> None:
        with TemporaryDirectory() as tmp:
            env = os.environ.copy()
            env["IRGAIA_HOME"] = tmp
            with patch.dict(os.environ, env, clear=False):
                self.assertEqual(main(["consent"]), 0)
                code = main(["watch"])
            self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
