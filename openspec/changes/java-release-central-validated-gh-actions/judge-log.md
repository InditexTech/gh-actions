# Judge log — java-release-central-validated-gh-actions

- Repository: `repos/gh-actions` (delivery worktree `aidev/work/release-sync-timeout-fix/worktrees/gh-actions-java`, branch `feature/GH-57-maven-central-wait-until`)
- Store change: `java-release-central-validated`
- Mode: review (the Apply unit returned without judged-apply records; aidev-judged-apply review mode writes them in place)
- Change base: `4c47065e5626df9750b03c429c6e88df48067df7`
- Fast gate: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v`; the task's `Done when:` commands
- Full gate: every `run:` step of `.github/workflows/verify.yml` at the reviewed head (CI on the pull request for `action-validator`, `actionlint`, `zizmor` and the composite preflight jobs, which are not installed locally); `python3 <launcher> --workspace <root> -- validate java-release-central-validated-gh-actions --strict`
- Tests first: unit mode (only independent test authorship skipped; blast radius judged in review; decided by aidev-judged-apply)

<!-- Append one entry per verdict below. Never edit or shorten an entry. -->

## 2026-12-14 task 1.1, 2.1, 3.1 — judge pending

Tasks: 1.1, 2.1, 3.1 (one commit)
Base: 4c47065e5626df9750b03c429c6e88df48067df7
Head: 61b4428f417d47c071204377d055bc3ed2be7a46

## 2026-12-14 blast-radius java-release-central-validated-gh-actions — FAIL

Verdict: FAIL
Source of truth: /Users/ivanasabi/orca/workspaces/inditex-tech-workspace/aidev/work/release-sync-timeout-fix/worktrees/gh-actions-java/openspec/changes/java-release-central-validated-gh-actions/specs/ (the directory does not exist). I used the shared contract deltas from `openspec-runtime.py show java-release-central-validated`; the two `maven-central-publish-action` requirements are the ones that apply to this repository.
Base: 4c47065e5626df9750b03c429c6e88df48067df7
Requirements: not checked (blast-radius scope)
Blast radius: 14 listed, 1 found missing, 1 misclassified
Risk tier: not declared
Findings:
- [high] misclassified_item: B6 marks the "Publish to Maven Central" step as `preserved`, but that step changes. It gains a `WAIT_UNTIL` env var and a conditional `args+=("-DwaitUntil=$WAIT_UNTIL")`. The B6 proof also hides that the harness of three existing tests (`test_appends_extra_maven_arguments_literally`, `test_publishes_validator_resolved_module_paths`, `test_publish_fails_closed_without_resolved_packages_file`) must be edited. They slice the publish section with `split("    - name: Publish to Maven Central\n")[1]`, which at base runs to end of file. Once "List staged coordinates" is appended after it, they include the new step. Source: spec delta `Caller-selected wait state` and `Staged coordinates are exposed`. Plan/Code: blast-radius.md B6; base `maven-central/action.yml:80-132` and `tests/test_maven_central_contract.py:145,184,229`. Fix: split B6 into a `preserved` part (the `mvn deploy` args, `-pl` selection and extra-args handling, characterized by the three tests with only the slice boundary adjusted) and a `changed` part (the `-DwaitUntil` override). Assign the `changed` part to task 2.1 with a TDD test.
- [high] missing_test_plan: B2 lists tests only in `test_validate_publish.py` and `test_inject_publish_pom.py`. Nothing tests that the publish step passes the effective `-DwaitUntil` to `mvn`: `validated` with `'true'` yields `-DwaitUntil=validated`, and an empty value keeps `published`. Without such a test, the `validated`+`'true'` scenario (the one that fixes the timeout) is not proven end to end. Source: scenario "Validated wait with auto-publish". Plan/Code: blast-radius.md B2; tasks.md 2.1 "Done when". Fix: add a publish-step script test in `tests/test_maven_central_contract.py`. It uses the fake `mvn` capture already there, sets `AUTO_PUBLISH=true` and `WAIT_UNTIL=validated`, and asserts the effective `-DwaitUntil`. It also asserts the default path stays `published`, and it asserts which `-DwaitUntil` wins, since the arguments are appended after the default.
- [high] missing_blast_radius: `.github/workflows/verify.yml` job `local-action-maven-central` (lines 107-137) runs `./maven-central` and requires it to fail closed. Source: the job at base. The change adds `--wait-until` to `validate_publish.py` and a new `outputs:` block to the action, so this job reaches the changed action. It is not listed; B11 covers only the `py_compile` list of `verify.yml`. Plan/Code: blast-radius.md (no row); `.github/workflows/verify.yml:107-137`. Fix: add a `preserved` caller item. Its proof is that the job's outcome stays `failure` because credentials are missing, and that the empty `--wait-until ""` does not change that path.
- [low] traceability: B1 is `preserved` and cites the `EXPECTED_INPUTS` check as passing. That dict gains `wait-until`, and the `_input_contract` helper's split on `\nruns:\n` changes to `\noutputs:\n`. B8 and B9 cover the assertion changes but not these helper edits. Source: base `tests/test_maven_central_contract.py:20-27,44`. Plan/Code: blast-radius.md B1, B8. Fix: state in B1 that its proof runs against the updated `EXPECTED_INPUTS` for the pre-existing inputs only, and mention the helper edit in B8.
Questions for the user: none
Limitations:
- Callers outside this repository (archetype-java templates at `:163,174,284`, internal-ops pin inventory and action catalog) were checked by `rg` over `repos/` and match the plan's list. `mavencentral-ci-testing` only mentions the action in `CHANGELOG.md`. `internal-ops/tests/.../verify_release_publication_order.py` and `test_graph.py` reference the action; B14 delegates them to the internal-ops change, and I did not inspect them.
- The worktree HEAD already contains the implementation. I judged against `Base` and used HEAD only to see how the plan's items land.
- I did not run any tests. The `specs/` directory of the local change is absent, so the shared contract deltas were the only requirements source.

Skipped: I did not check the plugin behavior claims of task 1.1 or the content of `write_coordinates.py`. Risk: the B6 reclassification and the missing `-DwaitUntil` test sit on the path that fixes the release timeout.

## 2026-12-14 blast-radius java-release-central-validated-gh-actions — FAIL (after revision `cb03336`)

Verdict: FAIL
Source of truth: spec deltas at `/Users/ivanasabi/orca/workspaces/inditex-tech-workspace/aidev/work/release-sync-timeout-fix/worktrees/gh-actions-java/openspec/changes/java-release-central-validated-gh-actions/specs/` plus the shared contract
Base: 4c47065e5626df9750b03c429c6e88df48067df7
Requirements: not checked (blast-radius scope)
Blast radius: 15 listed (B1–B15), 0 found missing, 1 misclassified
Risk tier: not declared
Findings:
- [high] misclassified_item: B13 is marked `preserved`, but its own proof says "The new coordinates step (B7) then runs for every caller". `maven-central/action.yml:158-170` adds that step and it exits non-zero when `target/central-staging` is missing or has no `.pom`. Every caller that bumps its pin to v1.2.3 gets a new failure mode. That includes the snapshot template, which uses `auto-publish: 'false'` and has never been checked for staging under `target/central-staging`. Callers using `extra-maven-arguments` are also affected. B13's proof also concedes the snapshot layout is unconfirmed. The proposal rejected Option A for "silently changes the contract for non-governed callers", and the same reasoning applies here. Source: `proposal.md` (Option A rejection) and `blast-radius.md:34`. Plan/Code: `blast-radius.md:34`, `maven-central/action.yml:158-170`. Fix: Split B13. Keep "no pin or code change in this repo" as `preserved`. Add a `changed` caller item, kind `contract`, for "the coordinates step now fails the action for any caller whose deploy leaves no staged `.pom`". Cover it with a TDD test and proof, or an explicit decision that the failure is intended for governed callers only. Alternatively, record an unapproved-decision question for the spec owner.
- [low] traceability: the shared-contract command printed only the proposal. It showed no spec delta text, and `specs/` does not exist in this local change directory. The blast-radius items cite no spec requirement ids. Source: `openspec-runtime.py ... show ... --deltas-only` output. Plan/Code: `blast-radius.md`. Fix: Cite the delta requirement ids in the Test column, or confirm the deltas have no requirements beyond the proposal.

Checked and found sound:
- All base line references are valid: `tests/test_inject_publish_pom.py:131,159,176` and `tests/test_maven_central_contract.py:126`.
- Every file the diff touches appears in B1–B15.
- B12 (the other actions) is correctly preserved: no files outside `maven-central`, tests and metadata change.
- B15 is sound: validation order keeps the credentials check first.
- B14 is correct: the internal-ops pin baseline is owned by the internal-ops local change.
- Every item has a test and proof planned.

Questions for the user: none
Limitations:
- I could not read spec delta text, so I could not map requirements to items.
- The worktree HEAD already contains the implementation. I judged the blast radius against base code and the diff, not against a pre-implementation plan.
- I did not run the tests.

## 2026-12-14 blast-radius java-release-central-validated-gh-actions — PASS (after revision `eab0696`)

Verdict: PASS
Source of truth: /Users/ivanasabi/orca/workspaces/inditex-tech-workspace/aidev/work/release-sync-timeout-fix/worktrees/cac-inditextech-java/openspec/changes/java-release-central-validated/specs/maven-central-publish-action/spec.md
Base: 4c47065e5626df9750b03c429c6e88df48067df7
Requirements: not checked (blast-radius scope)
Blast radius: 23 listed, 0 found missing, 0 misclassified
Risk tier: not declared
Findings:
- [low] traceability: The root README.md maven-central entry (lines 12-15) describes the action and links to TESTING.md. It is not listed in blast-radius.md. The change adds an input and an output, but the entry's wording stays true, so this is not a blocking gap. Source: README.md:12-15. Plan/Code: blast-radius.md. Fix: optionally add a `preserved` item for the root README entry, or record that no edit is needed.
Questions for the user: none
Limitations:
- The check ran against the worktree head, which already holds the implementation, and against the base-SHA action. I did not run the tests.
- I did not check external callers in archetype-java or the internal-ops pins. I relied on the plan's listed line numbers and pins (B13a, B14).
- The judge-log.md, verification.md and design.md files exist in the plan directory. I did not use them.

Orchestrator note: the [low] finding needs no edit; the root README entry stays true.

## 2026-12-14 change java-release-central-validated-gh-actions — PASS

Verdict: PASS
Mode: change java-release-central-validated-gh-actions
Diff: 4c47065e5626df9750b03c429c6e88df48067df7..88026435705f040ac5f80461086f5734be3b0469
Requirements: 9 checked, 9 covered, 0 missing, 0 contradicted

The 9 requirements are tasks 1.1, 2.1, 3.1 and 4.1, plus the 4 spec scenarios of "Caller-selected wait state". The two scenarios of "Staged coordinates are exposed" bring the count to 9 with the requirement-level rules. Task 4.2 is manual and not judged.

Findings: none

Gates:
- `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v`: pass. 195 tests, OK, exit 0, run once at head 8802643.
- `verify.yml` `run:` steps: the "Compile and test runtime validators" step is covered by the unittest run above. I did not run `py_compile` separately. Other steps were not run locally: the `action-validator` download, the composite preflight jobs and the workflow's other `run:` steps.
- `action-validator`, `actionlint`, `zizmor` and the composite preflights: not run locally. CI check-runs on ac933d4 all concluded success (11 checks: CodeQL, actionlint, security audit, syntax, 3 composite preflights, catalog contracts, Analyze x2, Signed-Off-By). Commits after ac933d4 touch only planning files (judge-log.md and evidence/verification.md).
- `openspec-runtime.py ... validate java-release-central-validated-gh-actions --strict`: pass, exit 0. It reports `skip_specs`, so zero deltas are accepted.
- Task 1.1 evidence: I downloaded the plugin 0.11.0 sources jar. `DeploymentPublishedWatcherImpl.java` returns on `VALIDATED` when `waitUntilRequest` is `VALIDATED` (lines 83-85), as `verification.md` claims. `Constants.java:11` sets `DEFAULT_STAGING_DIR_NAME = "central-staging"`, which matches the staging path.
- `.github/action-release.json` is `v1.2.3`.
- The diff touches only `maven-central`, `tests`, `.github` and the local change directory. `design.md` has no change in the diff other than the planning files.

Mutation: none
Holdout: none

Limitations:
- `judge-log.md` has no final per-task `PASS` for tasks 1.1, 2.1 and 3.1. It logs them as "judge pending", so this change-mode review covers them. Task 4.1 is unticked, and 4.2 is manual and open.
- I did not run the layout of a real `mvn deploy` staging tree. I checked the staging path and the wait-state behavior against the plugin source only, and `write_coordinates.py` against its fixture tests.
- The unit tests for the `mvn` arguments use a fake `mvn`. No live Maven Central canary ran, because that is task 4.2.
- The earlier full-suite flake (`$HOME is not defined`, once `failures=6`) did not recur in my one run.
- I did not run the red-on-base check for `test_passes_one_effective_wait_until_to_maven`. I relied on the evidence record that it fails on 61b4428.
- The `rg`-based claims of the blast radius about external callers (archetype-java, internal-ops) were not re-verified.
