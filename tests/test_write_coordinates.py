# SPDX-FileCopyrightText: 2026 INDUSTRIA DE DISENO TEXTIL S.A. (INDITEX S.A.)
# SPDX-License-Identifier: Apache-2.0
"""Tests for the staged-coordinates listing of the Maven Central action."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = (
    Path(__file__).resolve().parents[1] / "maven-central" / "scripts" / "write_coordinates.py"
)


def _stage(root: Path, group: str, artifact: str, version: str, *, pom: bool = True) -> None:
    directory = root / group.replace(".", "/") / artifact / version
    directory.mkdir(parents=True)
    (directory / f"{artifact}-{version}.jar").write_text("jar", encoding="utf-8")
    if pom:
        (directory / f"{artifact}-{version}.pom").write_text("<project/>", encoding="utf-8")


def _run(staging: Path, output: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--staging-dir", str(staging), "--output", str(output)],
        check=False,
        capture_output=True,
        text=True,
    )


class WriteCoordinatesTests(unittest.TestCase):
    def test_single_module(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _stage(root / "staging", "com.example", "lib", "1.0.0")
            result = _run(root / "staging", root / "out.txt")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual((root / "out.txt").read_text(), "com.example:lib:1.0.0\n")

    def test_nested_reactor_with_parent_chain_is_sorted(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            staging = root / "staging"
            for artifact in ("zeta", "parent", "grand-parent", "alpha"):
                _stage(staging, "com.example.deep", artifact, "2.1.0")
            result = _run(staging, root / "out.txt")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(
                (root / "out.txt").read_text().splitlines(),
                [
                    "com.example.deep:alpha:2.1.0",
                    "com.example.deep:grand-parent:2.1.0",
                    "com.example.deep:parent:2.1.0",
                    "com.example.deep:zeta:2.1.0",
                ],
            )

    def test_aggregator_without_pom_is_not_listed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            staging = root / "staging"
            _stage(staging, "com.example", "module", "1.0.0")
            _stage(staging, "com.example", "aggregator", "1.0.0", pom=False)
            result = _run(staging, root / "out.txt")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual((root / "out.txt").read_text(), "com.example:module:1.0.0\n")

    def test_empty_or_missing_staging_fails_without_output(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "empty").mkdir()
            for staging in (root / "empty", root / "missing"):
                with self.subTest(staging=staging.name):
                    result = _run(staging, root / "out.txt")
                    self.assertEqual(result.returncode, 1)
                    self.assertFalse((root / "out.txt").exists())


if __name__ == "__main__":
    unittest.main()
