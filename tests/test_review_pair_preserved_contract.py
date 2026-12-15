# SPDX-FileCopyrightText: 2026 INDUSTRIA DE DISENO TEXTIL S.A. (INDITEX S.A.)
# SPDX-License-Identifier: Apache-2.0
"""Characterization of behavior that adding the malware PR review pair preserves."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from scripts.release_policy import validate_release_candidate


ROOT = Path(__file__).resolve().parents[1]
GITHUB = ROOT / ".github"
WORKFLOWS = GITHUB / "workflows"
EXPECTED_DEPENDABOT_DIRECTORIES = [
    "/",
    "/maven-central",
    "/npm",
    "/pypi",
    "/python-toolchain",
    "/configure-release-git",
    "/release-version",
]


class ReviewPairPreservedContractTests(unittest.TestCase):
    def test_release_metadata_is_valid_for_the_action_catalog(self) -> None:
        # "Unchanged in this pull request" is a delivery check (git diff --exit-code), not a pin here,
        # so a legitimate version bump keeps this test green.
        document = json.loads((GITHUB / "action-release.json").read_text(encoding="utf-8"))
        version = document["version"]
        self.assertRegex(version, r"^v\d+\.\d+\.\d+$")
        self.assertEqual(document["mobile_major"], version.split(".")[0])
        catalog = sorted(path.parent.name for path in ROOT.glob("*/action.yml"))
        self.assertEqual(catalog, document["actions"])
        target = "a" * 40
        result = validate_release_candidate(
            document,
            target_sha=target,
            checked_out_sha=target,
            clean=True,
            workflow_conclusion="success",
            workflow_event="push",
            workflow_branch="main",
            current_actions=catalog,
            is_ancestor=lambda _minimum, _target: True,
        )
        self.assertEqual(
            result,
            {
                "mobile_major": document["mobile_major"],
                "target_sha": target,
                "version": version,
            },
        )

    def test_workflow_files_do_not_enter_the_release_action_catalog(self) -> None:
        self.assertEqual(list(GITHUB.glob("action.yml")), [])
        self.assertEqual(list(WORKFLOWS.glob("action.yml")), [])

    def test_release_workflow_runs_only_after_verified_main_pushes(self) -> None:
        content = (WORKFLOWS / "release.yml").read_text(encoding="utf-8")
        trigger = content.split("\npermissions:", 1)[0]
        self.assertIn("workflow_run:", trigger)
        self.assertIn("- Verify shared actions catalog", trigger)
        self.assertIn("- main", trigger)
        self.assertIn("- completed", trigger)
        self.assertNotRegex(trigger, r"(?m)^\s+(paths|push|pull_request|pull_request_target):")
        self.assertNotIn("malware", content)
        self.assertIn("python3 scripts/release_policy.py", content)

    def test_dependabot_root_directory_covers_workflow_pins(self) -> None:
        configuration = (GITHUB / "dependabot.yml").read_text(encoding="utf-8")
        self.assertIn("package-ecosystem: github-actions", configuration)
        directories = re.findall(r"^\s{6}- (/\S*)$", configuration, re.MULTILINE)
        self.assertEqual(directories, EXPECTED_DEPENDABOT_DIRECTORIES)
        self.assertEqual(len(directories), len(set(directories)))

    def test_actionlint_job_lints_the_whole_workflow_directory(self) -> None:
        content = (WORKFLOWS / "verify.yml").read_text(encoding="utf-8")
        job = content.split("\n  actionlint:\n", 1)[1].split("\n  zizmor:\n", 1)[0]
        self.assertIn("reviewdog/action-actionlint@", job)
        self.assertIn("fail_level: error", job)
        self.assertNotRegex(job, r"(?m)^\s+(workflow_file|path|filter_mode|exclude):")

    def test_zizmor_job_audits_the_workflow_directory_with_pedantic_persona(self) -> None:
        content = (WORKFLOWS / "verify.yml").read_text(encoding="utf-8")
        job = content.split("\n  zizmor:\n", 1)[1]
        self.assertRegex(job, r"(?m)^\s+inputs: \.github/workflows ")
        self.assertIn("persona: pedantic", job)
        self.assertIn("version: 1.29.0", job)

    def test_code_owners_stays_a_single_org_wide_rule(self) -> None:
        lines = (GITHUB / "CODEOWNERS").read_text(encoding="utf-8").splitlines()
        self.assertEqual([line for line in lines if line.strip()], ["* @InditexTech/oso-admins"])


if __name__ == "__main__":
    unittest.main()
