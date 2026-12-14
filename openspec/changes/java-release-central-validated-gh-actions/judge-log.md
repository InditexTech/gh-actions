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
