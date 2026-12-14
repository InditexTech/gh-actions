# Harness learning candidates — java-release-central-validated-gh-actions

Collected during judged Apply. Candidates are hypotheses: `aidev-harness-learning` presents them at the change close,
the user decides, and only their owners apply approved ones (`aidev-session-review` for repository and workspace governance, an upstream proposal
for a package's skill, agent or template).

## HL-001 Mark a blast-radius item `changed` when its code or its callers' failure modes change, even if the default path is kept

- Status: proposed
- Applies when: writing `blast-radius.md` for a change that adds an option or a step to an existing entry point (action, script, CLI), especially in `review` mode after a unit has already implemented it.
- Do: split the item into a `preserved` part (the default path, pinned by unchanged tests) and a `changed` part (the edited code, a new argument, a new step that can fail), each with its own test; name every caller that gains a new failure mode.
- Don't: mark a step `preserved` because its default output is unchanged while its script text or its argument list changes, or because a new step "only runs after" it.
- Evidence: repeated judge finding type `misclassified_item` in `judge-log.md`, twice in a row: B6 (publish step marked preserved; it gained a second `-DwaitUntil`, a real bug fixed in `a5df0e1`) and B13 (callers marked preserved; the new coordinates step fails them when nothing is staged).
- Destination: upstream `aidev-judged-apply` → `references/workflow.md` "Tests first" (blast-radius template guidance; update existing)
- Invalidate when: the blast-radius template gains explicit classification rules, or `AIDevPlanJudge` stops treating text changes in a preserved item as misclassification.
- Conflicts: none
