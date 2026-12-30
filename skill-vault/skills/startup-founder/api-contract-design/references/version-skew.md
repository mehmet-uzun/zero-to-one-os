# Version skew: spec diff gate and client-side default patches

Clients that cannot be force-updated (mobile apps, self-hosted servers, CLIs) talk to servers of other versions. Two mechanisms keep that safe: a CI gate that refuses breaking spec changes, and a small defaults table for fields that became required.

## 1. Breaking-change gate in CI

Prefer an installed, pinned spec-diff tool over the bundled `breaking_change_detector.py` when the repo can run one (for example `oasdiff`); it covers enum, `format`, `pattern`, header and `oneOf`/`allOf` changes the script does not.

- Compare the base branch's spec with the PR's spec, never the PR with itself. Fetch the base from the default branch (`git show origin/main:<spec>` or the raw file at that ref).
- Fail on error-level findings only; review warning-level findings by hand and record accepted ones in the PR.
- Trigger the job only when the spec, the generator config or the patch table changes (`paths:` filter), with `permissions: contents: read` and `persist-credentials: false`.
- Pin the action or binary by version or commit SHA, as for any generator (see Contract tooling safety in SKILL.md).

## 2. Newly required response field: default patch + coverage test

Making a response field required is additive for new servers but breaks a new client talking to an older server, whose response lacks the field and fails strict deserialization.

1. Keep a table in the client: schema name to `{field path: default value}` (dotted paths for nested fields; a small set of dynamic defaults such as "now" is fine).
2. Before deserializing into the generated type, add each default only when the key is absent or null (never overwrite a real value).
3. Choose defaults that mean "feature off / unknown", so the client degrades safely.
4. Add a coverage test that diffs base spec vs PR spec: for every schema that exists in both and is actually deserialized by the client, every newly required field must have a table entry; otherwise the test fails with the list `Schema.field` and the two fixes (add a default, or keep the field optional). New schemas are skipped.
5. Run the test only when the spec changes (explicit path or env vars `BASE_SPEC` and `REVISION_SPEC`, skipped when unset), so it does not slow every client PR.
6. Remove table entries once the minimum supported server version includes the field.

Alternatives when a table is not acceptable: keep the field optional in the schema, or ship it behind a new API version.
