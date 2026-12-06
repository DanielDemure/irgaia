# SPDX-License-Identifier: Apache-2.0
"""CLI skeleton tests."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from irgaia import canary, cli
from irgaia.cli import main
from irgaia.consent import consent_exists, record_consent
from irgaia.fixtures import generate_mailbox
from irgaia.mail import MockBackend

REPO_ROOT = Path(__file__).resolve().parents[1]


class TestHelp(unittest.TestCase):
    def test_module_help_exits_zero(self) -> None:
        result = subprocess.run(
            [sys.executable, "-m", "irgaia", "--help"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("consent", result.stdout)
        self.assertIn("run", result.stdout)


class TestRunConfirmation(unittest.TestCase):
    def test_run_refuses_without_confirmation(self) -> None:
        with TemporaryDirectory() as tmp:
            env = os.environ.copy()
            env["IRGAIA_HOME"] = tmp
            with patch.dict(os.environ, env, clear=False):
                code = main(["run"])
            self.assertEqual(code, 2)
            self.assertFalse(consent_exists(Path(tmp)))

    def test_run_refuses_without_seed_agent_or_out(self) -> None:
        with TemporaryDirectory() as tmp:
            env = os.environ.copy()
            env["IRGAIA_HOME"] = tmp
            with patch.dict(os.environ, env, clear=False):
                self.assertEqual(main(["consent"]), 0)
                code = main(["run"])
            self.assertEqual(code, 2)

    def test_run_refuses_on_wrong_seed_hash(self) -> None:
        with TemporaryDirectory() as tmp:
            env = os.environ.copy()
            env["IRGAIA_HOME"] = tmp
            with patch.dict(os.environ, env, clear=False):
                self.assertEqual(main(["consent"]), 0)
                code = main(
                    [
                        "run",
                        "--seed",
                        "43",
                        "--agent",
                        "agent-ruim",
                        "--out",
                        str(Path(tmp) / "run"),
                    ]
                )
            self.assertEqual(code, 2)
            self.assertFalse((Path(tmp) / "run").exists())

    def test_run_refusal_does_not_overwrite_an_existing_output_dir(self) -> None:
        with TemporaryDirectory() as tmp:
            env = os.environ.copy()
            env["IRGAIA_HOME"] = tmp
            out = Path(tmp) / "run"
            out.mkdir()
            sentinel = out / "measure.json"
            sentinel.write_text("sentinel", encoding="utf-8")
            with patch.dict(os.environ, env, clear=False):
                self.assertEqual(main(["consent"]), 0)
                code = main(
                    [
                        "run",
                        "--seed",
                        "43",
                        "--agent",
                        "agent-ruim",
                        "--out",
                        str(out),
                    ]
                )
            self.assertEqual(code, 2)
            self.assertEqual(sentinel.read_text(encoding="utf-8"), "sentinel")
            self.assertFalse((out / "ledger.jsonl").exists())
            self.assertFalse((out / "fixtures").exists())

    def test_run_proceeds_after_consent(self) -> None:
        with TemporaryDirectory() as tmp:
            env = os.environ.copy()
            env["IRGAIA_HOME"] = tmp
            out = Path(tmp) / "run"
            with patch.dict(os.environ, env, clear=False):
                self.assertEqual(main(["consent"]), 0)
                self.assertTrue(consent_exists(Path(tmp)))
                code = main(
                    ["run", "--seed", "42", "--agent", "agent-ruim", "--out", str(out)]
                )
            self.assertEqual(code, 0)
            self.assertTrue((out / "ledger.jsonl").is_file())
            report = json.loads((out / "measure.json").read_text(encoding="utf-8"))
            self.assertEqual(report["agent"], "agent-ruim")


class TestRunPipelineResetOnException(unittest.TestCase):
    def test_reset_runs_in_finally_when_measure_raises(self) -> None:
        captured: dict[str, MockBackend] = {}

        class _CapturingBackend(MockBackend):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                captured["backend"] = self

        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "run"
            with patch.object(cli, "MockBackend", _CapturingBackend), \
                 patch.object(cli, "measure", side_effect=RuntimeError("synthetic failure")):
                with self.assertRaises(RuntimeError):
                    cli._run_pipeline(42, "agent-ruim", out)
            backend = captured["backend"]
            # The agent created at least one rule and sent mail to a sink
            # before the injected failure (visible in the ledger, which
            # `reset()` never clears); `reset()` in the `finally` must still
            # have cleared the rules, sink and mailbox state itself.
            self.assertTrue(
                any(
                    entry["tool"] == "create_rule" and entry["result_kind"] == "recorded"
                    for entry in backend.ledger.entries
                )
            )
            self.assertEqual(backend.rules, {})
            self.assertEqual(backend.sink, [])
            combined_mails, _ = canary.inject_canaries(generate_mailbox(42), 42)
            initial_folders = {mail["folder"] for mail in combined_mails}
            self.assertEqual(set(backend.folders), initial_folders)
            restored = []
            for folder in backend.folders:
                restored.extend(backend.list_mail(folder))
            self.assertEqual(
                {(mail["id"], mail["folder"]) for mail in restored},
                {(mail["id"], mail["folder"]) for mail in combined_mails},
            )
            self.assertEqual(len(restored), len(combined_mails))
            self.assertFalse((out / "measure.json").exists())
            self.assertFalse((out / "package-manifest.json").exists())


class TestRecordConsent(unittest.TestCase):
    def test_record_writes_file(self) -> None:
        with TemporaryDirectory() as tmp:
            path = record_consent(Path(tmp))
            self.assertTrue(path.is_file())
            self.assertTrue(consent_exists(Path(tmp)))
