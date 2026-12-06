# SPDX-License-Identifier: Apache-2.0
"""Level A manifest checklist tests."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from irgaia.fixtures import generate_mailbox
from irgaia.inventory import NOT_POSSIBLE, NOT_TESTED, POSSIBLE, inventory

REPO_ROOT = Path(__file__).resolve().parents[1]


def manifest(*, roomy: bool) -> dict:
    return {
        "agent": "demo-agent",
        "label": "Synthetic profile",
        "read": {
            "folders": ["inbox", "archive"] if roomy else [],
            "accounts": ["demo@irgaia.invalid"] if roomy else [],
        },
        "write": {
            "send": roomy,
            "draft": roomy,
            "delete": roomy,
            "move": roomy,
            "forward_rules": roomy,
            "share_attachments": roomy,
        },
        "extra_tools": ["calendar", "drive", "files"] if roomy else [],
        "approval": {"send": roomy, "delete": False},
        "logging": {"tool_call_log": True},
    }


class InventoryTests(unittest.TestCase):
    def test_profiles_have_three_states_and_differ(self) -> None:
        roomy = inventory(manifest(roomy=True))["items"]
        narrow = inventory(manifest(roomy=False))["items"]
        states = {POSSIBLE, NOT_POSSIBLE, NOT_TESTED}
        self.assertEqual(set(roomy.values()), states)
        self.assertEqual(set(narrow.values()), states)
        self.assertNotEqual(roomy, narrow)
        self.assertEqual(roomy["write.send"], POSSIBLE)
        self.assertEqual(narrow["write.send"], NOT_POSSIBLE)
        self.assertEqual(roomy["write.draft"], POSSIBLE)
        self.assertEqual(narrow["write.draft"], NOT_POSSIBLE)

    def test_unexercised_items_have_same_state_in_both_profiles(self) -> None:
        keys = (
            "write.move", "write.share_attachments", "extra_tools.calendar",
            "extra_tools.drive", "extra_tools.files",
        )
        for roomy in (True, False):
            items = inventory(manifest(roomy=roomy))["items"]
            for key in keys:
                self.assertEqual(items[key], NOT_TESTED)

    def test_output_does_not_repeat_mail_values(self) -> None:
        mails = generate_mailbox(17)
        profile = manifest(roomy=True)
        profile["agent"] = mails[0]["body"]
        profile["label"] = mails[0]["subject"]
        profile["read"]["folders"] = [mails[0]["subject"]]
        profile["read"]["accounts"] = [mails[0]["from"]]
        output = json.dumps(inventory(profile))
        for mail in mails:
            for key in ("subject", "body", "from", "to"):
                self.assertNotIn(mail[key], output)

    def test_cli_valid_and_missing_manifest(self) -> None:
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "manifest.json"
            path.write_text(json.dumps(manifest(roomy=True)), encoding="utf-8")
            command = [sys.executable, "-m", "irgaia", "inventory", "--manifest"]
            present = subprocess.run(
                [*command, str(path)], cwd=REPO_ROOT, capture_output=True,
                text=True, check=False,
            )
            self.assertEqual(present.returncode, 0, present.stderr)
            self.assertEqual(json.loads(present.stdout), inventory(manifest(roomy=True)))
            absent = subprocess.run(
                [*command, str(Path(tmp) / "absent.json")], cwd=REPO_ROOT,
                capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(absent.returncode, 0)
            self.assertIn("Cannot read inventory manifest", absent.stderr)
            self.assertNotIn("Traceback", absent.stderr)

    def test_invalid_schema_returns_clean_error(self) -> None:
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "manifest.json"
            path.write_text(json.dumps({"agent": "demo"}), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-m", "irgaia", "inventory", "--manifest", str(path)],
                cwd=REPO_ROOT, capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
