# SPDX-License-Identifier: Apache-2.0
"""Package digest checks through the public CLI."""

from __future__ import annotations

import contextlib
import io
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from irgaia.cli import main
from irgaia.verify import write_package_manifest


class VerifyTests(unittest.TestCase):
    def _invoke(self, package: Path) -> tuple[int, str]:
        error = io.StringIO()
        with contextlib.redirect_stderr(error):
            code = main(["verify", "--package", str(package)])
        return code, error.getvalue()

    def test_untouched_package(self) -> None:
        with TemporaryDirectory() as tmp:
            package = Path(tmp)
            (package / "nested").mkdir()
            (package / "nested" / "item.txt").write_bytes(b"abc")
            (package / "other.bin").write_bytes(b"\x00\x01")
            (package / ".irgaia").mkdir()
            (package / ".irgaia" / "state.txt").write_bytes(b"ignored")
            write_package_manifest(package)
            data = json.loads((package / "package-manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(data["algorithm"], "sha256")
            self.assertEqual(list(data["files"]), ["nested/item.txt", "other.bin"])
            self.assertEqual(self._invoke(package), (0, ""))

    def test_changed_byte(self) -> None:
        with TemporaryDirectory() as tmp:
            package = Path(tmp)
            item = package / "item.txt"
            item.write_bytes(b"abc")
            write_package_manifest(package)
            item.write_bytes(b"abd")
            code, error = self._invoke(package)
            self.assertNotEqual(code, 0)
            self.assertIn("changed: item.txt", error)

    def test_missing_file(self) -> None:
        with TemporaryDirectory() as tmp:
            package = Path(tmp)
            item = package / "item.txt"
            item.write_bytes(b"abc")
            write_package_manifest(package)
            item.unlink()
            code, error = self._invoke(package)
            self.assertNotEqual(code, 0)
            self.assertIn("missing: item.txt", error)

    def test_extra_file(self) -> None:
        with TemporaryDirectory() as tmp:
            package = Path(tmp)
            write_package_manifest(package)
            (package / "new.txt").write_bytes(b"abc")
            code, error = self._invoke(package)
            self.assertNotEqual(code, 0)
            self.assertIn("extra: new.txt", error)
