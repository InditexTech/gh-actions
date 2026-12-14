# SPDX-FileCopyrightText: 2026 INDUSTRIA DE DISENO TEXTIL S.A. (INDITEX S.A.)
# SPDX-License-Identifier: Apache-2.0
"""Regression tests for the Maven Central publish boundary guard."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


VALIDATOR = (
    Path(__file__).resolve().parents[1]
    / "maven-central"
    / "scripts"
    / "validate_publish.py"
)

# Sentinels chosen so an accidental echo of any credential is unmistakable.
CREDENTIALS = {
    "MAVEN_CENTRAL_USERNAME": "central-token-user-SENTINEL",
    "MAVEN_CENTRAL_PASSWORD": "central-token-password-SENTINEL",
    "CI_GPG_SECRET_KEY": "-----BEGIN PGP PRIVATE KEY BLOCK-----\nSENTINELKEY\n",
    "CI_GPG_SECRET_KEY_PASSWORD": "gpg-passphrase-SENTINEL",
}


def _seed_module(module: Path, artifact_id: str | None = None) -> None:
    module.mkdir(parents=True, exist_ok=True)
    if artifact_id is None:
        artifact_id = "mavencentral" if module.name == "code" else module.name
    if artifact_id:
        pom = (
            f'<project><groupId>com.example</groupId>'
            f"<artifactId>{artifact_id}</artifactId>"
            '<version>1</version></project>\n'
        )
    else:
        pom = "<project/>\n"
    (module / "pom.xml").write_text(pom, encoding="utf-8")
    parent_pom = module.parent / "pom.xml"
    if module.name != "code" and parent_pom.is_file():
        text = parent_pom.read_text(encoding="utf-8")
        entry = f"<module>{module.name}</module>"
        if "</modules>" in text:
            text = text.replace("</modules>", f"{entry}</modules>")
        else:
            text = text.replace("</project>", f"<modules>{entry}</modules></project>")
        parent_pom.write_text(text, encoding="utf-8")


class PublishBoundaryTests(unittest.TestCase):
    def run_validator(
        self,
        workspace: Path,
        *,
        working_directory: str = "code",
        project_type: str = "single",
        strategy: str = "maven-central-gpg",
        packages: str = "",
        auto_publish: str = "true",
        wait_until: str = "",
        credentials: dict[str, str] | None = None,
        include_workspace: bool = True,
        output: Path | None = None,
    ) -> subprocess.CompletedProcess[str]:
        environment = {
            key: value
            for key, value in os.environ.items()
            if key not in CREDENTIALS and key != "GITHUB_WORKSPACE"
        }
        if include_workspace:
            environment["GITHUB_WORKSPACE"] = str(workspace)
        environment.update(CREDENTIALS if credentials is None else credentials)
        arguments = [
            sys.executable,
            str(VALIDATOR),
            "--working-directory",
            working_directory,
            "--project-type",
            project_type,
            "--strategy",
            strategy,
            "--packages",
            packages,
            "--auto-publish",
            auto_publish,
            "--wait-until",
            wait_until,
        ]
        if output is not None:
            arguments.extend(["--output", str(output)])
        return subprocess.run(
            arguments,
            check=False,
            capture_output=True,
            text=True,
            env=environment,
        )

    def assertNoSecretLeak(self, result: subprocess.CompletedProcess[str]) -> None:
        for value in CREDENTIALS.values():
            for line in value.splitlines():
                if line:
                    self.assertNotIn(line, result.stdout)
                    self.assertNotIn(line, result.stderr)

    def test_accepts_a_valid_single_reactor(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            _seed_module(workspace / "code")

            result = self.run_validator(workspace)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Validated single publish boundary", result.stdout)
        self.assertEqual(result.stderr, "")
        self.assertNoSecretLeak(result)

    def test_accepts_a_monorepo_with_released_packages(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            _seed_module(workspace / "code")
            _seed_module(workspace / "code" / "orders-api")
            _seed_module(workspace / "code" / "billing-core")

            result = self.run_validator(
                workspace,
                project_type="monorepo",
                packages="orders-api, billing-core",
            )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNoSecretLeak(result)

    def test_fails_closed_when_any_credential_is_absent(self) -> None:
        for missing in CREDENTIALS:
            with self.subTest(missing=missing):
                credentials = {k: v for k, v in CREDENTIALS.items() if k != missing}
                with tempfile.TemporaryDirectory() as temporary:
                    workspace = Path(temporary)
                    _seed_module(workspace / "code")
                    result = self.run_validator(workspace, credentials=credentials)

                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, "")
                self.assertIn(
                    "signing and publish credentials are required",
                    result.stderr,
                )
                self.assertIn(missing, result.stderr)
                self.assertNoSecretLeak(result)

    def test_fails_closed_when_credential_is_empty(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            _seed_module(workspace / "code")
            credentials = dict(CREDENTIALS, CI_GPG_SECRET_KEY="")
            result = self.run_validator(workspace, credentials=credentials)

        self.assertEqual(result.returncode, 1)
        self.assertIn("CI_GPG_SECRET_KEY", result.stderr)

    def test_reserved_oidc_strategy_is_rejected_distinctly(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            _seed_module(workspace / "code")
            result = self.run_validator(workspace, strategy="oidc")

        self.assertEqual(result.returncode, 1)
        self.assertIn("reserved seam", result.stderr)
        self.assertIn("not implemented", result.stderr)

    def test_unknown_strategy_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            _seed_module(workspace / "code")
            result = self.run_validator(workspace, strategy="nexus-staging")

        self.assertEqual(result.returncode, 1)
        self.assertIn("strategy must be 'maven-central-gpg'", result.stderr)

    def test_invalid_project_type_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            _seed_module(workspace / "code")
            result = self.run_validator(workspace, project_type="workspace")

        self.assertEqual(result.returncode, 1)
        self.assertIn("project-type must be one of", result.stderr)

    def test_invalid_auto_publish_boolean_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            _seed_module(workspace / "code")
            result = self.run_validator(workspace, auto_publish="yes")

        self.assertEqual(result.returncode, 1)
        self.assertIn("auto-publish must be exactly 'true' or 'false'", result.stderr)

    def test_wait_until_published_with_manual_release_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            _seed_module(workspace / "code")
            result = self.run_validator(
                workspace, auto_publish="false", wait_until="published"
            )

        self.assertEqual(result.returncode, 1)
        self.assertIn("requires auto-publish 'true'", result.stderr)

    def test_unknown_wait_until_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            _seed_module(workspace / "code")
            result = self.run_validator(workspace, wait_until="uploaded")

        self.assertEqual(result.returncode, 1)
        self.assertIn("wait-until must be 'published' or 'validated'", result.stderr)

    def test_valid_wait_until_values_are_accepted(self) -> None:
        for auto_publish, wait_until in (
            ("true", "validated"),
            ("true", "published"),
            ("false", "validated"),
        ):
            with self.subTest(auto_publish=auto_publish, wait_until=wait_until):
                with tempfile.TemporaryDirectory() as temporary:
                    workspace = Path(temporary)
                    _seed_module(workspace / "code")
                    result = self.run_validator(
                        workspace, auto_publish=auto_publish, wait_until=wait_until
                    )
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_missing_pom_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            (workspace / "code").mkdir()
            result = self.run_validator(workspace)

        self.assertEqual(result.returncode, 1)
        self.assertIn("reactor has no pom.xml", result.stderr)

    def test_absolute_and_traversal_working_directories_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary) / "workspace"
            _seed_module(workspace / "code")
            outside = Path(temporary) / "outside"
            _seed_module(outside)

            absolute = self.run_validator(workspace, working_directory=str(outside))
            traversal = self.run_validator(workspace, working_directory="../outside")

        self.assertEqual(absolute.returncode, 1)
        self.assertIn("relative to the workspace", absolute.stderr)
        self.assertEqual(traversal.returncode, 1)
        self.assertIn("must stay inside GITHUB_WORKSPACE", traversal.stderr)

    @unittest.skipUnless(hasattr(os, "symlink"), "symlinks require POSIX")
    def test_symlinked_path_component_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            real = workspace / "real-code"
            _seed_module(real)
            (workspace / "code").symlink_to(real, target_is_directory=True)

            result = self.run_validator(workspace)

        self.assertEqual(result.returncode, 1)
        self.assertIn("symbolic path components are not supported", result.stderr)

    def test_packages_on_single_project_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            _seed_module(workspace / "code")
            _seed_module(workspace / "code" / "orders-api")
            result = self.run_validator(
                workspace, project_type="single", packages="orders-api"
            )

        self.assertEqual(result.returncode, 1)
        self.assertIn("packages may only be supplied for a monorepo", result.stderr)

    def test_package_traversal_and_non_module_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            _seed_module(workspace / "code")
            (workspace / "code" / "docs").mkdir()

            nested = self.run_validator(
                workspace, project_type="monorepo", packages="../code"
            )
            non_module = self.run_validator(
                workspace, project_type="monorepo", packages="docs"
            )

        self.assertEqual(nested.returncode, 1)
        self.assertIn("single reactor module directory", nested.stderr)
        self.assertEqual(non_module.returncode, 1)
        self.assertIn("is not a Maven module", non_module.stderr)

    def test_accepts_a_nested_monorepo_by_artifact_id(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            _seed_module(workspace / "code")
            _seed_module(workspace / "code" / "scs-outbox-libs")
            _seed_module(workspace / "code" / "scs-outbox-libs" / "scs-outbox-archive")
            _seed_module(workspace / "code" / "scs-outbox-starters")
            _seed_module(
                workspace / "code" / "scs-outbox-starters" / "scs-outbox-jdbc-starter"
            )

            result = self.run_validator(
                workspace,
                project_type="monorepo",
                packages="scs-outbox-archive, scs-outbox-jdbc-starter",
            )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNoSecretLeak(result)

    def test_nested_artifact_id_is_ambiguous_when_duplicated(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            _seed_module(workspace / "code")
            _seed_module(workspace / "code" / "libs")
            _seed_module(workspace / "code" / "libs" / "core")
            _seed_module(workspace / "code" / "plugins")
            _seed_module(workspace / "code" / "plugins" / "core")

            result = self.run_validator(
                workspace, project_type="monorepo", packages="core"
            )

        self.assertEqual(result.returncode, 1)
        self.assertIn("artifactId is ambiguous", result.stderr)

    def test_nested_artifact_id_inside_build_output_is_not_a_candidate(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            _seed_module(workspace / "code")
            _seed_module(workspace / "code" / "libs" / "core" / "target" / "core")

            result = self.run_validator(
                workspace, project_type="monorepo", packages="core"
            )

        self.assertEqual(result.returncode, 1)
        self.assertIn("artifactId was not found in the reactor", result.stderr)

    def test_unknown_artifact_id_fails_with_an_actionable_message(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            _seed_module(workspace / "code")
            _seed_module(workspace / "code" / "libs" / "orders-api")

            result = self.run_validator(
                workspace, project_type="monorepo", packages="billing-core"
            )

        self.assertEqual(result.returncode, 1)
        self.assertIn("artifactId was not found in the reactor", result.stderr)

    def test_invalid_artifact_id_characters_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            _seed_module(workspace / "code")
            _seed_module(workspace / "code" / "libs" / "orders-api")

            space = self.run_validator(
                workspace, project_type="monorepo", packages="orders api"
            )
            traversal = self.run_validator(
                workspace, project_type="monorepo", packages="libs/../orders-api"
            )

        self.assertEqual(space.returncode, 1)
        self.assertIn("Maven artifactId", space.stderr)
        self.assertEqual(traversal.returncode, 1)
        self.assertIn("single reactor module directory", traversal.stderr)

    def test_flat_reactor_resolves_prefixed_artifact_ids_from_other_directories(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            _seed_module(workspace / "code")
            _seed_module(workspace / "code" / "clients", "karatetools-clients")
            _seed_module(workspace / "code" / "boot", "karatetools-boot")
            _seed_module(workspace / "code" / "openapi-test", "karatetools-openapi-test")
            _seed_module(
                workspace / "code" / "openapi-test" / "xxx-api-rest-stable",
                "xxx-api-rest-stable",
            )
            output = workspace.parent / "resolved-packages.txt"

            result = self.run_validator(
                workspace,
                project_type="monorepo",
                packages="karatetools-clients,karatetools-boot,xxx-api-rest-stable",
                output=output,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(
                output.read_text(encoding="utf-8"),
                ":mavencentral,clients,boot,openapi-test,"
                "openapi-test/xxx-api-rest-stable\n",
            )

    def test_directory_named_like_the_entry_with_another_artifact_id_is_rejected(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            _seed_module(workspace / "code")
            _seed_module(workspace / "code" / "core", "something-else")

            result = self.run_validator(
                workspace, project_type="monorepo", packages="core"
            )

        self.assertEqual(result.returncode, 1)
        self.assertIn("artifactId was not found in the reactor", result.stderr)
        self.assertIn("something-else", result.stderr)

    def test_duplicate_artifact_id_in_differently_named_directories_is_ambiguous(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            _seed_module(workspace / "code")
            _seed_module(workspace / "code" / "a", "shared-core")
            _seed_module(workspace / "code" / "b", "shared-core")

            result = self.run_validator(
                workspace, project_type="monorepo", packages="shared-core"
            )

        self.assertEqual(result.returncode, 1)
        self.assertIn("artifactId is ambiguous", result.stderr)

    def test_pom_outside_declared_modules_is_not_a_candidate(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            _seed_module(workspace / "code")
            _seed_module(workspace / "code" / "core")
            fixture = workspace / "code" / "core" / "src" / "test" / "fixture"
            fixture.mkdir(parents=True)
            (fixture / "pom.xml").write_text(
                "<project><artifactId>core</artifactId></project>", encoding="utf-8"
            )

            result = self.run_validator(
                workspace, project_type="monorepo", packages="core"
            )

        self.assertEqual(result.returncode, 0, result.stderr)

    def test_symlinked_module_declaration_cannot_redirect_the_selection(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            _seed_module(workspace / "code")
            _seed_module(workspace / "code" / "core", "other-core")
            _seed_module(workspace / "code" / "sibling" / "core", "core")
            (workspace / "code" / "sibling" / "bridge").mkdir()
            (workspace / "code" / "link").symlink_to(
                workspace / "code" / "sibling" / "bridge"
            )
            root_pom = workspace / "code" / "pom.xml"
            root_pom.write_text(
                root_pom.read_text(encoding="utf-8").replace(
                    "<modules>", "<modules><module>link/../core</module>"
                ),
                encoding="utf-8",
            )

            result = self.run_validator(
                workspace, project_type="monorepo", packages="core"
            )

        self.assertEqual(result.returncode, 1)
        self.assertIn("artifactId was not found in the reactor", result.stderr)

    def test_flattened_directory_without_pom_resolves_to_nested_module(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            _seed_module(workspace / "code")
            (workspace / "code" / "core").mkdir()
            _seed_module(workspace / "code" / "libs")
            _seed_module(workspace / "code" / "libs" / "core")

            result = self.run_validator(
                workspace, project_type="monorepo", packages="core"
            )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNoSecretLeak(result)

    def test_resolved_module_output_writes_reactor_relative_paths(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            _seed_module(workspace / "code")
            _seed_module(workspace / "code" / "libs")
            _seed_module(workspace / "code" / "libs" / "scs-outbox-archive")
            _seed_module(workspace / "code" / "scs-outbox-core")
            output = workspace.parent / "resolved-packages.txt"

            result = self.run_validator(
                workspace,
                project_type="monorepo",
                packages="scs-outbox-archive,scs-outbox-core",
                output=output,
            )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            output.read_text(encoding="utf-8"),
            ":mavencentral,libs,libs/scs-outbox-archive,scs-outbox-core\n",
        )

    def test_resolved_selection_includes_every_intermediate_ancestor(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            _seed_module(workspace / "code")
            _seed_module(workspace / "code" / "scs-outbox-starters")
            _seed_module(
                workspace / "code" / "scs-outbox-starters" / "scs-outbox-jdbc-starter"
            )
            _seed_module(workspace / "code" / "libs")
            _seed_module(workspace / "code" / "libs" / "core")
            output = workspace.parent / "resolved-packages.txt"

            result = self.run_validator(
                workspace,
                project_type="monorepo",
                packages="scs-outbox-jdbc-starter,core",
                output=output,
            )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            output.read_text(encoding="utf-8"),
            ":mavencentral,scs-outbox-starters,scs-outbox-starters/"
            "scs-outbox-jdbc-starter,libs,libs/core\n",
        )

    def test_release_without_ancestor_pom_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            _seed_module(workspace / "code")
            _seed_module(workspace / "code" / "libs")
            _seed_module(workspace / "code" / "libs" / "core")
            (workspace / "code" / "libs" / "pom.xml").unlink()

            result = self.run_validator(
                workspace, project_type="monorepo", packages="core"
            )

        self.assertEqual(result.returncode, 1)
        self.assertIn("artifactId was not found in the reactor", result.stderr)

    def test_reactor_root_without_artifact_id_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            reactor = workspace / "code"
            reactor.mkdir()
            (reactor / "pom.xml").write_text("<project/>", encoding="utf-8")
            _seed_module(reactor / "libs" / "core")

            result = self.run_validator(
                workspace, project_type="monorepo", packages="core"
            )

        self.assertEqual(result.returncode, 1)
        self.assertIn("does not declare an artifactId", result.stderr)

    def test_resolved_module_output_empty_for_whole_reactor(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            _seed_module(workspace / "code")
            output = workspace.parent / "resolved-packages.txt"

            result = self.run_validator(workspace, output=output)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(output.read_text(encoding="utf-8"), "\n")

    def test_untransferable_nested_module_names_fail_closed(self) -> None:
        for parent_name in ("a,b", "a b"):
            with self.subTest(parent_name=parent_name):
                with tempfile.TemporaryDirectory() as temporary:
                    workspace = Path(temporary)
                    _seed_module(workspace / "code")
                    _seed_module(workspace / "code" / parent_name)
                    _seed_module(workspace / "code" / parent_name / "b")

                    result = self.run_validator(
                        workspace, project_type="monorepo", packages="b"
                    )

                self.assertEqual(result.returncode, 1)
                self.assertIn("characters that cannot be carried", result.stderr)

    def test_requires_github_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            _seed_module(workspace / "code")
            result = self.run_validator(workspace, include_workspace=False)

        self.assertEqual(result.returncode, 1)
        self.assertIn("GITHUB_WORKSPACE is required", result.stderr)

    def test_failures_use_a_stable_actionable_prefix(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            (workspace / "code").mkdir()
            result = self.run_validator(workspace)

        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertTrue(
            result.stderr.startswith("Publish validation failed: "),
            result.stderr,
        )
        self.assertNotIn("Traceback", result.stderr)

    def test_argument_errors_use_the_same_failure_contract(self) -> None:
        environment = dict(os.environ, GITHUB_WORKSPACE=os.getcwd(), **CREDENTIALS)
        for arguments in (
            (),
            ("--help",),
            ("--working-directory", "code", "--unknown-option"),
        ):
            with self.subTest(arguments=arguments):
                result = subprocess.run(
                    [sys.executable, str(VALIDATOR), *arguments],
                    check=False,
                    capture_output=True,
                    text=True,
                    env=environment,
                )
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, "")
                self.assertTrue(
                    result.stderr.startswith(
                        "Publish validation failed: invalid arguments:"
                    ),
                    result.stderr,
                )


if __name__ == "__main__":
    unittest.main()

