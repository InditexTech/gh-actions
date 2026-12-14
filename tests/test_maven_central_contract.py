# SPDX-FileCopyrightText: 2026 INDUSTRIA DE DISENO TEXTIL S.A. (INDITEX S.A.)
# SPDX-License-Identifier: Apache-2.0
"""Static contracts for the reusable Maven Central publishing action."""

from __future__ import annotations

import re
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ACTION = ROOT / "maven-central" / "action.yml"
ACTION_README = ROOT / "maven-central" / "README.md"
VALIDATE_SCRIPT = ROOT / "maven-central" / "scripts" / "validate_publish.py"
INJECT_SCRIPT = ROOT / "maven-central" / "scripts" / "inject_publish_pom.py"
COORDINATES_SCRIPT = ROOT / "maven-central" / "scripts" / "write_coordinates.py"
EXPECTED_INPUTS = {
    "working-directory": {"required": "true"},
    "project-type": {"required": "true"},
    "packages": {"required": "false", "default": ""},
    "strategy": {"required": "false", "default": "maven-central-gpg"},
    "auto-publish": {"required": "false", "default": "true"},
    "wait-until": {"required": "false", "default": ""},
    "extra-maven-arguments": {"required": "false", "default": ""},
}
# The governed publish mechanism is pinned inside the action (gh-actions owns
# runtime pins), mirroring the profile's plugin-management versions.
GOVERNED_PLUGIN_VERSIONS = {
    "central-publishing-maven-plugin": "0.11.0",
    "maven-gpg-plugin": "3.2.5",
}
REQUIRED_CREDENTIAL_ENV = (
    "MAVEN_CENTRAL_USERNAME",
    "MAVEN_CENTRAL_PASSWORD",
    "CI_GPG_SECRET_KEY",
    "CI_GPG_SECRET_KEY_PASSWORD",
)


def _input_contract(content: str) -> dict[str, dict[str, str]]:
    inputs = content.split("inputs:\n", 1)[1].split("\noutputs:\n", 1)[0]
    contract: dict[str, dict[str, str]] = {}
    current: str | None = None
    for line in inputs.splitlines():
        input_match = re.fullmatch(r"  ([a-z0-9-]+):", line)
        if input_match:
            current = input_match.group(1)
            contract[current] = {}
            continue
        property_match = re.fullmatch(r"    ([a-z-]+):\s*(.*)", line)
        if current is not None and property_match:
            value = property_match.group(2).strip().strip("'\"")
            contract[current][property_match.group(1)] = value
    return contract


class MavenCentralContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.action_content = ACTION.read_text(encoding="utf-8")
        self.action_readme_content = ACTION_README.read_text(encoding="utf-8")
        self.inject_content = INJECT_SCRIPT.read_text(encoding="utf-8")

    def test_public_input_contract_is_exact_and_documented(self) -> None:
        contract = _input_contract(self.action_content)
        self.assertEqual(set(contract), set(EXPECTED_INPUTS))
        for name, expected in EXPECTED_INPUTS.items():
            with self.subTest(input=name):
                self.assertEqual(
                    {
                        key: value
                        for key, value in contract[name].items()
                        if key in {"required", "default"}
                    },
                    expected,
                )
                self.assertTrue(contract[name].get("description"))
        documented = set(
            re.findall(r"^\| `([a-z0-9-]+)` \|", self.action_readme_content, re.M)
        )
        self.assertEqual(documented, set(EXPECTED_INPUTS))
        self.assertIn(
            "outputs:\n  coordinates-file:", self.action_content
        )
        self.assertIn("- `coordinates-file`:", self.action_readme_content)
        self.assertIn('--wait-until "$WAIT_UNTIL"', self.action_content)

    def test_action_takes_no_credential_inputs(self) -> None:
        contract = _input_contract(self.action_content)
        for credential in REQUIRED_CREDENTIAL_ENV:
            with self.subTest(credential=credential):
                self.assertNotIn(credential.lower().replace("_", "-"), contract)
        # Credentials arrive through the caller's job environment and are
        # documented as required secrets, not as action inputs.
        for credential in REQUIRED_CREDENTIAL_ENV:
            self.assertIn(credential, self.action_readme_content)

    def test_validates_and_signs_before_publishing(self) -> None:
        validate = self.action_content.index("- name: Validate publish boundary")
        import_key = self.action_content.index("- name: Import signing key")
        publish = self.action_content.index("- name: Publish to Maven Central")
        self.assertLess(validate, import_key)
        self.assertLess(import_key, publish)
        validation_block = self.action_content[validate:import_key]
        self.assertNotIn("\n      if:", validation_block)
        self.assertIn(
            'python3 "$GITHUB_ACTION_PATH/scripts/validate_publish.py"',
            validation_block,
        )
        for fragment in (
            '--working-directory "$WORKING_DIRECTORY"',
            '--project-type "$PROJECT_TYPE"',
            '--strategy "$STRATEGY"',
            '--packages "$PACKAGES"',
            '--auto-publish "$AUTO_PUBLISH"',
        ):
            self.assertIn(fragment, validation_block)

    def test_deploys_the_lifecycle_not_a_standalone_publish_goal(self) -> None:
        # central-publishing binds its upload to the deploy phase via the build
        # extension; the action must run `mvn ... deploy`, never a bare goal.
        self.assertRegex(self.action_content, r"mvn \"\$\{args\[@\]\}\" deploy")
        self.assertNotIn(":publish", self.action_content)
        self.assertIn(
            "AUTO_PUBLISH: ${{ inputs.auto-publish }}",
            self.action_content,
        )
        self.assertIn('"-DautoPublish=$AUTO_PUBLISH"', self.action_content)
        self.assertIn('"-DwaitUntil=$wait_until"', self.action_content)
        self.assertRegex(
            self.action_content,
            r'wait_until=validated\n'
            r'\s+if \[\[ "\$AUTO_PUBLISH" == "true" \]\]; then\n'
            r'\s+wait_until=published\n'
            r'\s+fi\n'
            r'\s+args=\(',
        )
        self.assertIn(
            'EXTRA_MAVEN_ARGUMENTS: ${{ inputs.extra-maven-arguments }}',
            self.action_content,
        )
        self.assertIn('args+=("$argument")', self.action_content)

    def test_appends_extra_maven_arguments_literally(self) -> None:
        publish_section = self.action_content.split(
            "    - name: Publish to Maven Central\n", 1
        )[1]
        publish_section = publish_section.split("\n    - name: List staged coordinates", 1)[0]
        run_block = publish_section.split("      run: |\n", 1)[1]
        script = "\n".join(
            line[8:] for line in run_block.splitlines() if line.startswith("        ")
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            captured = root / "mvn-arguments"
            maven = root / "mvn"
            maven.write_text(
                f"#!/bin/bash\nprintf '%s\\n' \"$@\" > {captured}\n",
                encoding="utf-8",
            )
            maven.chmod(0o755)
            result = subprocess.run(
                ["/bin/bash", "-e", "-c", script],
                check=False,
                capture_output=True,
                text=True,
                env={
                    "AUTO_PUBLISH": "true",
                    "CI_GPG_SECRET_KEY_PASSWORD": "secret",
                    "EXTRA_MAVEN_ARGUMENTS": "-Drelease.note=two words\n-Dpath=C:\\tool",
                    "MAVEN_CENTRAL_SETTINGS": "/tmp/settings.xml",
                    "PACKAGES": "",
                    "PATH": f"{root}:{Path('/usr/bin')}:{Path('/bin')}",
                    "RUNNER_TEMP": str(root),
                },
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            arguments = captured.read_text(encoding="utf-8").splitlines()

        self.assertIn("-Drelease.note=two words", arguments)
        self.assertIn(r"-Dpath=C:\tool", arguments)

    def test_passes_one_effective_wait_until_to_maven(self) -> None:
        publish_section = self.action_content.split(
            "    - name: Publish to Maven Central\n", 1
        )[1]
        publish_section = publish_section.split("\n    - name: List staged coordinates", 1)[0]
        run_block = publish_section.split("      run: |\n", 1)[1]
        script = "\n".join(
            line[8:] for line in run_block.splitlines() if line.startswith("        ")
        )
        cases = (
            ("true", "validated", "-DwaitUntil=validated"),
            ("true", "", "-DwaitUntil=published"),
            ("false", "", "-DwaitUntil=validated"),
            ("true", "published", "-DwaitUntil=published"),
        )
        for auto_publish, wait_until, expected in cases:
            with self.subTest(auto_publish=auto_publish, wait_until=wait_until):
                with tempfile.TemporaryDirectory() as temporary:
                    root = Path(temporary)
                    captured = root / "mvn-arguments"
                    maven = root / "mvn"
                    maven.write_text(
                        f"#!/bin/bash\nprintf '%s\\n' \"$@\" > {captured}\n",
                        encoding="utf-8",
                    )
                    maven.chmod(0o755)
                    result = subprocess.run(
                        ["/bin/bash", "-e", "-c", script],
                        check=False,
                        capture_output=True,
                        text=True,
                        env={
                            "AUTO_PUBLISH": auto_publish,
                            "WAIT_UNTIL": wait_until,
                            "CI_GPG_SECRET_KEY_PASSWORD": "secret",
                            "EXTRA_MAVEN_ARGUMENTS": "",
                            "MAVEN_CENTRAL_SETTINGS": "/tmp/settings.xml",
                            "PACKAGES": "",
                            "PATH": f"{root}:{Path('/usr/bin')}:{Path('/bin')}",
                            "RUNNER_TEMP": str(root),
                        },
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    arguments = captured.read_text(encoding="utf-8").splitlines()
                self.assertEqual(
                    [argument for argument in arguments if argument.startswith("-DwaitUntil=")],
                    [expected],
                )

    def test_publishes_validator_resolved_module_paths(self) -> None:
        publish_section = self.action_content.split(
            "    - name: Publish to Maven Central\n", 1
        )[1]
        publish_section = publish_section.split("\n    - name: List staged coordinates", 1)[0]
        run_block = publish_section.split("      run: |\n", 1)[1]
        script = "\n".join(
            line[8:] for line in run_block.splitlines() if line.startswith("        ")
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            captured = root / "mvn-arguments"
            maven = root / "mvn"
            maven.write_text(
                f"#!/bin/bash\nprintf '%s\\n' \"$@\" > {captured}\n",
                encoding="utf-8",
            )
            maven.chmod(0o755)
            resolved = root / "maven-central-resolved-packages.txt"
            resolved.write_text("libs/scs-outbox-archive,scs-outbox-core\n", encoding="utf-8")
            result = subprocess.run(
                ["/bin/bash", "-e", "-c", script],
                check=False,
                capture_output=True,
                text=True,
                env={
                    "AUTO_PUBLISH": "true",
                    "CI_GPG_SECRET_KEY_PASSWORD": "secret",
                    "EXTRA_MAVEN_ARGUMENTS": "",
                    "MAVEN_CENTRAL_SETTINGS": "/tmp/settings.xml",
                    "PACKAGES": "scs-outbox-archive,scs-outbox-core",
                    "PATH": f"{root}:{Path('/usr/bin')}:{Path('/bin')}",
                    "RUNNER_TEMP": str(root),
                },
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            arguments = captured.read_text(encoding="utf-8").splitlines()

        self.assertIn("-pl", arguments)
        index = arguments.index("-pl")
        self.assertEqual(
            arguments[index + 1],
            "libs/scs-outbox-archive,scs-outbox-core",
        )

    def test_publish_fails_closed_without_resolved_packages_file(self) -> None:
        publish_section = self.action_content.split(
            "    - name: Publish to Maven Central\n", 1
        )[1]
        publish_section = publish_section.split("\n    - name: List staged coordinates", 1)[0]
        run_block = publish_section.split("      run: |\n", 1)[1]
        script = "\n".join(
            line[8:] for line in run_block.splitlines() if line.startswith("        ")
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            maven = root / "mvn"
            maven.write_text("#!/bin/bash\nexit 0\n", encoding="utf-8")
            maven.chmod(0o755)
            result = subprocess.run(
                ["/bin/bash", "-e", "-c", script],
                check=False,
                capture_output=True,
                text=True,
                env={
                    "AUTO_PUBLISH": "true",
                    "CI_GPG_SECRET_KEY_PASSWORD": "secret",
                    "EXTRA_MAVEN_ARGUMENTS": "",
                    "MAVEN_CENTRAL_SETTINGS": "/tmp/settings.xml",
                    "PACKAGES": "scs-outbox-archive",
                    "PATH": f"{root}:{Path('/usr/bin')}:{Path('/bin')}",
                    "RUNNER_TEMP": str(root),
                },
            )

        self.assertEqual(result.returncode, 1)
        self.assertIn(
            "resolved packages file is missing after validation", result.stderr
        )

    def test_lists_coordinates_only_after_a_successful_publish(self) -> None:
        # The coordinates step must follow the publish step with no `if:`,
        # so the Actions default success() skips it after a failed upload.
        publish = self.action_content.index("    - name: Publish to Maven Central\n")
        coordinates_section = self.action_content.split(
            "    - name: List staged coordinates\n", 1
        )[1]
        coordinates = self.action_content.index("    - name: List staged coordinates\n")
        step = coordinates_section.split("\n    - name: ", 1)[0]
        self.assertLess(publish, coordinates)
        self.assertNotIn("\n      if:", step)
        self.assertIn("${{ steps.coordinates.outputs.coordinates-file }}", self.action_content)

    def test_signing_passphrase_stays_in_the_process_environment(self) -> None:
        self.assertIn(
            'export MAVEN_GPG_PASSPHRASE="$CI_GPG_SECRET_KEY_PASSWORD"',
            self.action_content,
        )

    def test_injector_pins_the_governed_publish_versions(self) -> None:
        for plugin, version in GOVERNED_PLUGIN_VERSIONS.items():
            with self.subTest(plugin=plugin):
                self.assertIn(version, self.inject_content)
        self.assertIn("extensions", self.inject_content)
        self.assertIn("publishingServerId", self.inject_content)

    def test_reserved_oidc_seam_is_documented(self) -> None:
        self.assertIn("oidc", self.action_content)
        self.assertIn("reserved", self.action_readme_content.lower())

    def test_scripts_are_the_only_runtime_files(self) -> None:
        self.assertEqual(
            sorted(
                path
                for path in (ROOT / "maven-central" / "scripts").glob("*")
                if path.is_file()
            ),
            [INJECT_SCRIPT, VALIDATE_SCRIPT, COORDINATES_SCRIPT],
        )


if __name__ == "__main__":
    unittest.main()
