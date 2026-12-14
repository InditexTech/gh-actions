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

`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v`: 193 tests, all passing after updating `tests/test_action_contract.py` (script catalog) and `tests/test_maven_central_contract.py` (new input and output, publish-step slice). New tests: `test_inject_publish_pom.py` (validated with `'true'`, default `'true'` stays `published`, default `'false'` is `validated`, existing plugin overridden, invalid combinations rejected), `test_validate_publish.py` (published with `'false'`, unknown value, valid combinations), `test_write_coordinates.py` (single module, nested reactor with parent chain, aggregator without pom, empty or missing staging). The assertions at the former `test_inject_publish_pom.py:131,159,176` and `test_maven_central_contract.py:126` pass unchanged. The action keeps the default `-DwaitUntil` block untouched and appends `-DwaitUntil=$WAIT_UNTIL` only when the input is set; the injected POM configuration is what the plugin reads.

## 4.1 Release metadata and gate (not ticked)

`.github/action-release.json` is set to `v1.2.3`; the unittest suite (including release-policy tests) passes and `py_compile` of the three maven-central scripts passes (`write_coordinates.py` added to the `verify.yml` compile list).
Not run locally (tools and network not available in this checkout): `action-validator` (downloaded binary), `actionlint`, `zizmor`, and the three `local-action*` composite preflight jobs. CI `verify.yml` runs them on the pull request; task 4.1 stays open until they are green.

## 4.2 [manual]

Open: maintainers publish `v1.2.3` after merge and record the release and canary run URLs here.
