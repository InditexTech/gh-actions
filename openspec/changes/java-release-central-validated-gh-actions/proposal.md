# Proposal

## Shared change

This change implements part of the shared OpenSpec change `java-release-central-validated`, owned by the store `cac-inditextech` (`repos/cac-inditextech`).

- Role of this repository: **contract-owner**
- Shared spec: `maven-central-publish-action`. Read it with `openspec show java-release-central-validated --type change --store cac-inditextech --json --deltas-only`.
- Shared design: decisions D1, D2, D3 and D5 (`repos/cac-inditextech/openspec/changes/java-release-central-validated/design.md`)
- Manifest: `repos/cac-inditextech/openspec/changes/java-release-central-validated/multirepo.yml`

## Why

`maven-central` derives its wait state from `auto-publish` alone. With `'true'` it waits for `PUBLISHED`, a Portal status that can lag well behind both the irreversible acceptance and the files being served. Callers cannot choose to return at validation. The action also reports nothing about what it uploaded, so a caller cannot verify the publication without credentials.

## What changes here

- A `wait-until` input (`published` | `validated`):
  - validated by `scripts/validate_publish.py`;
  - passed to `-DwaitUntil` and to `scripts/inject_publish_pom.py`;
  - the default keeps the current derivation from `auto-publish`;
  - `published` together with `auto-publish: 'false'` is rejected.
- A `coordinates-file` output listing `groupId:artifactId:version` for every module staged under `<reactor root>/target/central-staging/`.
- Tests, `maven-central/README.md` and `maven-central/TESTING.md` for both behaviors.
- `.github/action-release.json` moves to `v1.2.3`.

Out of scope: everything owned by another repository in the shared change.
