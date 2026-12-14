# Blast radius — java-release-central-validated-gh-actions

Base: `4c47065e5626df9750b03c429c6e88df48067df7`

How found:
- Read `maven-central/action.yml`, `maven-central/scripts/validate_publish.py` and `maven-central/scripts/inject_publish_pom.py` at base.
- `rg -l "inject_publish_pom|validate_publish|write_coordinates"` outside `openspec/` lists:
  - the action;
  - `tests/test_maven_central_contract.py`, `tests/test_validate_publish.py`, `tests/test_inject_publish_pom.py` and `tests/test_action_contract.py`;
  - `maven-central/TESTING.md`;
  - `.github/workflows/verify.yml`, which compiles the scripts.
- External callers of `InditexTech/gh-actions/maven-central` on archetype-java `main`, all pinned to `484e732` (v1.2.1):
  - `templates/release/code-maven_java-release-publish.yml:163,174`;
  - `templates/release/code-maven_java-release-publish-gh-release.yml:163,174`;
  - `templates/workflows/code-maven_java-build_snapshot.yml:284`, with `auto-publish: 'false'`.
- internal-ops `main` records the pins in `governance/propagation/pin-inventory.baseline.json` and `governance/propagation/action-catalog.json`.
- `.github/action-release.json` drives the release of every action in the catalog.

| Id | Location | Kind | Class | Task | Test | Proof |
| --- | --- | --- | --- | --- | --- | --- |
| B1 | `maven-central/action.yml` existing inputs (`working-directory`, `project-type`, `packages`, `strategy`, `auto-publish`, `extra-maven-arguments`): names, required flags and defaults | contract | preserved | - | characterization | command: `tests/test_maven_central_contract.py` `EXPECTED_INPUTS` and the README input table check pass |
| B2 | `maven-central/action.yml` new input `wait-until`: optional, default empty, validated before any upload, passed to the plugin's `waitUntil` | contract | changed | 2.1 | TDD | command: new tests in `tests/test_validate_publish.py` and `tests/test_inject_publish_pom.py` cover `validated`+`'true'`, the default with `'true'` (`published`), the default with `'false'` (`validated`), `published`+`'false'` rejected, and an unknown value rejected |
| B3 | Default wait state with an empty `wait-until`: `published` when `auto-publish` is `'true'`, `validated` when it is `'false'`, both in the injected POM and in `-DwaitUntil` | contract | preserved | - | characterization | command: the assertions at base `tests/test_inject_publish_pom.py:131,159,176` and `tests/test_maven_central_contract.py:126` pass unchanged |
| B4 | `validate_publish.py` existing validations: credentials, project type, strategy, `auto-publish`, reactor and packages resolution, and the resolved-packages output file | contract | preserved | - | characterization | command: the existing `tests/test_validate_publish.py` cases pass |
| B5 | `inject_publish_pom.py`: appending the central-publishing and GPG plugins, normalizing an existing central-publishing plugin, the settings file, and the DOCTYPE rejection | contract | preserved | - | characterization | command: the existing `tests/test_inject_publish_pom.py` cases pass |
| B6 | Publish step command: `mvn deploy` arguments, package selection, `extra-maven-arguments` handling, settings handoff | contract | preserved | - | characterization | command: the publish-step script tests of `tests/test_maven_central_contract.py` pass on the "Publish to Maven Central" step only |
| B7 | New step "List staged coordinates", script `maven-central/scripts/write_coordinates.py` and output `coordinates-file`. One `groupId:artifactId:version` line per staged directory holding a `.pom`, sorted; the step fails when the list would be empty | contract | changed | 3.1 | TDD | command: `tests/test_write_coordinates.py` passes over a single module, a nested reactor with a parent chain, an aggregator without a `.pom`, and empty or missing staging |
| B8 | `tests/test_maven_central_contract.py` assertions "no `outputs:`" and "The action has no outputs" | contract | changed | 3.1 | TDD | command: the replaced assertions check the `coordinates-file` output in `action.yml` and `README.md`; the change is the intended output of task 3.1 |
| B9 | `maven-central/README.md` and `maven-central/TESTING.md`: document the new input and output | config | changed | 2.1, 3.1 | TDD | command: the contract test's documented-input set equals `EXPECTED_INPUTS`, and the README lists `coordinates-file` |
| B10 | `.github/action-release.json` `version`: `v1.2.2` to `v1.2.3`. The merge to `main` drives the v1.2.3 release of every action in the catalog | config | changed | 4.1 | TDD | command: the release-metadata tests in `tests/` pass; publishing v1.2.3 is task 4.2 [manual], after merge |
| B11 | `.github/workflows/verify.yml` `py_compile` list and `tests/test_action_contract.py` script catalog, which gain `write_coordinates.py` | config | changed | 3.1 | TDD | command: CI `verify.yml` on the pull request; `tests/test_action_contract.py` passes |
| B12 | The other actions of the catalog (`npm`, `pypi`, `python-toolchain`, `release-version`, `configure-release-git`): code and contracts | caller | preserved | - | characterization | command: `git diff --name-only <base>..HEAD` lists no file under their directories, and the full unittest suite passes |
| B13 | archetype-java callers of the action: release templates `:163,174` and snapshot template `:284`, pinned to v1.2.1 | caller | preserved | - | characterization | command: nothing in this repository changes their pin. The default path (B3) keeps their behavior when a pin moves to v1.2.3. The new coordinates step (B7) then runs for every caller. The snapshot template is not bumped by this change (store design); a later bump must confirm that a snapshot deploy stages under `target/central-staging` |
| B14 | internal-ops pin inventory and action catalog | data | preserved | - | characterization | command: no internal-ops file changes here; the internal-ops local change of `java-release-central-validated` owns the pin baseline update |
