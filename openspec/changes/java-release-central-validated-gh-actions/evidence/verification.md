# Verification

## 1.1 Plugin behavior

Source: `org.sonatype.central:central-publishing-maven-plugin` 0.11.0 (the value of `CENTRAL_PUBLISHING_VERSION` in `maven-central/scripts/inject_publish_pom.py`), sources jar from Maven Central
(`https://repo1.maven.org/maven2/org/sonatype/central/central-publishing-maven-plugin/0.11.0/central-publishing-maven-plugin-0.11.0-sources.jar`).

(a) `autoPublish=true` with `waitUntil=VALIDATED` is accepted: yes.
- `org/sonatype/central/publisher/plugin/PublishMojo.java:260-268` accepts any `WaitUntilRequest` name (`UPLOADED`, `VALIDATED`, `PUBLISHED`) and sets the publishing type to `AUTOMATIC` from `autoPublish` independently of `waitUntil`.
- The only combination rewritten is `PUBLISHED` with `autoPublish=false`, downgraded to `VALIDATED` with a warning (`PublishMojo.java:284-294`). `VALIDATED` with `autoPublish=true` is left untouched.

(b) The wait returns once the deployment reaches `VALIDATED`, `PUBLISHING` or `PUBLISHED`: yes.
- `org/sonatype/central/publisher/plugin/watcher/DeploymentPublishedWatcherImpl.java:83-90`: `case VALIDATED: case PUBLISHING:` returns when `waitUntilRequest` is `UPLOADED` or `VALIDATED`.
- `DeploymentPublishedWatcherImpl.java:91-93`: `case PUBLISHED:` returns for any wait target.
- `DeploymentPublishedWatcherImpl.java:94-96`: `case FAILED:` calls `outputError` and returns (the failure path is unchanged by `wait-until`).

## 2.1 and 3.1

State described: the head after `212e155` (unit commit `61b4428`, the review-mode fix `a5df0e1`, and the coordinates-step order test).

`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests`: 195 tests, `OK`, exit 0, in four consecutive full runs on the described head.

- Unit tests: `test_inject_publish_pom.py` (validated with `'true'`, default `'true'` stays `published`, default `'false'` is `validated`, existing plugin overridden, invalid combinations rejected), `test_validate_publish.py` (published with `'false'`, unknown value, valid combinations), `test_write_coordinates.py` (single module, nested reactor with parent chain, aggregator without pom, empty or missing staging).
- Review-mode fix (`a5df0e1`): the unit appended `-DwaitUntil=$WAIT_UNTIL` after the default `-DwaitUntil=$wait_until`, so `mvn` received two values. New test `test_maven_central_contract.py::test_passes_one_effective_wait_until_to_maven` runs the publish-step script with a fake `mvn` and asserts exactly one `-DwaitUntil`. On `61b4428` it fails (`['-DwaitUntil=published', '-DwaitUntil=validated'] != ['-DwaitUntil=validated']`); on `a5df0e1` it passes. The publish step now replaces the default element when `wait-until` is set.
- An earlier full run on `61b4428` failed twice with `error loading config: $HOME is not defined` in two publish-step script tests; the same tests passed alone and the full suite passed on both `61b4428` and the base in the next runs. On the described head, one earlier full run reported `FAILED (failures=6)`; its detail was not captured, and four full runs after it passed. Recorded as the same environment flake, not reproduced.

## Blast radius

| Item | Proof on the described head |
| --- | --- |
| B1 | `test_public_input_contract_is_exact_and_documented` passes; `EXPECTED_INPUTS` adds only `wait-until` |
| B2 | `test_validate_publish.py` and `test_inject_publish_pom.py` wait-until tests pass; `test_passes_one_effective_wait_until_to_maven` passes |
| B6a | `test_appends_extra_maven_arguments_literally`, `test_publishes_validator_resolved_module_paths`, `test_publish_fails_closed_without_resolved_packages_file` pass |
| B6b | `test_passes_one_effective_wait_until_to_maven` passes (red on `61b4428`) |
| B7 | `tests/test_write_coordinates.py` passes (4 tests); `test_lists_coordinates_only_after_a_successful_publish` passes: the step follows the publish step with no `if:` |
| B8 | `test_public_input_contract_is_exact_and_documented` checks the `coordinates-file` output in `action.yml` and `README.md` |
| B13b | `test_empty_or_missing_staging_fails_without_output` passes: the script exits non-zero and writes no file when staging is empty or missing |
| B15 | CI job "Local Maven Central composite preflight": success on `61b4428` and on `ac933d4` (https://github.com/InditexTech/gh-actions/actions/runs/49281630486/job/151625666132) |

## 4.1 Release metadata and gate (not ticked)

`.github/action-release.json` is set to `v1.2.3`; the unittest suite (including release-policy tests) passes and `py_compile` of the three maven-central scripts passes (`write_coordinates.py` added to the `verify.yml` compile list).
Not run locally (tools and network not available in this checkout): `action-validator` (downloaded binary), `actionlint`, `zizmor`, and the `local-action*` composite preflight jobs.
CI on pull request #58 at `61b4428`: every check passed (actionlint, GitHub Actions syntax, GitHub Actions security audit, Local action catalog contracts, Local composite preflight, Local npm composite preflight, Local Maven Central composite preflight, Analyze (actions), Analyze (python), CodeQL, Check Signed-Off-By). CI on pull request #58 at `ac933d4` (the pushed head with the review-mode fixes): the same 11 checks concluded `success` (verify run https://github.com/InditexTech/gh-actions/actions/runs/49281630486, CodeQL run https://github.com/InditexTech/gh-actions/actions/runs/49281624598, sign-off run https://github.com/InditexTech/gh-actions/actions/runs/49281626451). Commits after `ac933d4` touch only `judge-log.md` and this record.

## 4.2 [manual]

Open: maintainers publish `v1.2.3` after merge and record the release and canary run URLs here.
