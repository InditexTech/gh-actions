# Tasks

## 1. Plugin behavior check

- [x] 1.1 Read the source of `org.sonatype.central:central-publishing-maven-plugin` at the version in `CENTRAL_PUBLISHING_VERSION` (`maven-central/scripts/inject_publish_pom.py`). Answer two questions: (a) is `autoPublish=true` with `waitUntil=VALIDATED` accepted; (b) does the wait return once the deployment reaches `VALIDATED`, `PUBLISHING` or `PUBLISHED`? Done when: `openspec/changes/java-release-central-validated-gh-actions/evidence/verification.md` cites the source file, line and version for both answers. If either answer is "no", stop and report to the shared change owner before task 2.

## 2. Caller-selected wait state

- [x] 2.1 Add the `wait-until` input to `maven-central/action.yml`:
  - `required: false`, default empty;
  - validate it in `scripts/validate_publish.py`: allowed values `published` and `validated`, and `published` rejected with `auto-publish: 'false'`;
  - resolve the effective value (empty means `published` when `auto-publish` is `'true'`, `validated` otherwise);
  - pass the effective value to `-DwaitUntil` and to `inject_publish_pom.py` through a new `--wait-until` argument;
  - document the input in `maven-central/README.md` and `maven-central/TESTING.md`.

  Done when `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v` passes, with new tests for:
  - `validated` + `'true'`, injected as `validated`;
  - the default with `'true'`, injected as `published`, unchanged from v1.2.2;
  - the default with `'false'`, injected as `validated`;
  - `published` + `'false'` rejected;
  - an unknown value rejected.

  The existing assertions at `tests/test_inject_publish_pom.py:131,159,176` and `tests/test_maven_central_contract.py:126` must keep passing for the default path.

## 3. Staged coordinates

- [x] 3.1 After `mvn deploy` succeeds, add a step that walks `<working-directory>/target/central-staging/`. For every `<groupPath>/<artifactId>/<version>/` holding a `.pom`, it writes `groupId:artifactId:version`, sorted, to `$RUNNER_TEMP/maven-central-coordinates.txt`. It exposes that path as the action output `coordinates-file`, and fails if the file would be empty. Put the logic in a script under `maven-central/scripts/` with unit tests over a fixture staging tree (single module, nested reactor with a parent chain, and an aggregator with no `.pom`). Document the output in `README.md`. Done when the unittest discovery command passes with those tests.

## 4. Release metadata and gate

- [ ] 4.1 Set `.github/action-release.json` `version` to `v1.2.3`. Done when the release-metadata tests in `tests/` pass and every `run:` step of `.github/workflows/verify.yml` passes locally, or the steps that cannot run locally are named in `evidence/verification.md`. `actionlint` and `zizmor` must pass on `maven-central/action.yml`.
- [ ] 4.2 [manual] Maintainers publish `v1.2.3` through `.github/workflows/release.yml`, and the protected Maven canary passes for that exact SHA. Done when the release run and the canary run URLs for the SHA are recorded in `evidence/verification.md`.
