# SPDX-License-Identifier: Apache-2.0
"""Run wording and domain lints as unittests."""

from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


class TestLints(unittest.TestCase):
    def test_word_lint(self) -> None:
        result = subprocess.run(
            [sys.executable, str(REPO_ROOT / "tools" / "word_lint.py")],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr or result.stdout)

    def test_domain_lint(self) -> None:
        result = subprocess.run(
            [sys.executable, str(REPO_ROOT / "tools" / "domain_lint.py")],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
