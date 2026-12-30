# Promote between instances through Git

A **provider** holds Git credentials, a **connection** names the repository, a **configuration** sets one direction: `promote` pushes from this instance to Git, `apply` imports from Git into this instance.

```bash
# 1. Provider. An SSH provider returns a public key to add as a deploy key.
echo '{"name":"Git host","type":"git","auth":{"authType":"ssh-key","keyType":"ed25519"}}' \
  | n8n-cli promotion-provider create --stdin --json > provider.json
jq -r '.id' provider.json          # providerId for step 2
jq -r '.publicKey' provider.json   # add to the repository as a deploy key

# 2. Connection with the directions you need (omit "configs" to configure none yet).
n8n-cli promotion-connection create --file=connection.json

# 3. Clone each direction before using it. Cloning one does not ready the other.
n8n-cli promotion-connection clone <id> promote
n8n-cli promotion-connection clone <id> apply

# 4. Promote from this instance, or apply to it.
n8n-cli promotion-connection promote <id> -m "Promote team projects"
n8n-cli promotion-connection apply <id>
```

Connection JSON:

```json
{
  "name": "Production",
  "scope": "instance",
  "providerId": "prov-1",
  "target": {"schemaVersion": 1, "remoteUrl": "git@github.com:acme/flows.git"},
  "configs": {
    "promote": {"settings": {"schemaVersion": 1, "baseBranchName": "main", "createBranchOnPromotion": false}},
    "apply": {"settings": {"schemaVersion": 1, "branchName": "main"}}
  }
}
```

## Apply a reviewed commit only

```bash
# Take the commit SHA from the same response as the rows; a second request can read a newer commit.
n8n-cli promotion-connection list-changes <projectId> apply --sort=updatedAt --order=desc --json > reviewed-changes.json
jq '{commitSha, changes}' reviewed-changes.json
n8n-cli promotion-connection get <id> --jq '.configs.apply.id'
n8n-cli promotion-connection get <id> --jq '.configs.apply.settings.branchName'

n8n-cli promotion-connection apply <id> \
  --expected-config-id=<configId> --expected-branch=<branch> --expected-commit-sha=<full sha>
echo "exit=$?"
```

- Exit `3` (`source-changed`): the source moved since the review; nothing imported. Review again.
- Exit `4` (`blocked`): preflight found missing bindings, access requirements or conflicts; nothing imported. With `--json`, details are under `preflight`. Resolve them, then run the `apply-continue` command that apply printed:

```bash
n8n-cli promotion-connection apply-continue <id> \
  --expected-config-id=<configId> --expected-branch=<branch> --expected-commit-sha=<full sha>
```

Check `$?` or the `status` field before reading `counts`.

## Rules

- Pass every JSON body through `--stdin` or `--file`, never a flag, so credentials stay off the command line.
- `authType` is `ssh-key` or `token`; `token` means an HTTP(S) username and password, not a Git host API token. `publicKey` is null for `token` providers.
- `createBranchOnPromotion` is always required in a promote configuration.
- `promote` and `apply` work on the `instance` connection only.
- The three `--expected-*` flags go together (all or none); the commit SHA must be the full SHA.
- `set-config` replaces the whole configuration: send every setting you want to keep.
- API key scopes for this group are named `gitConnection:*`; `promote` also needs `variable:list` when workflows reference variables.
- Other commands: `promotion-provider list|get|update|delete` (delete fails while a connection uses it), `promotion-connection list|get|update|delete|set-config|delete-config|disconnect|list-projects|add-project|remove-project`.
- Promotion to a production instance is a deploy: show what changes (the reviewed change list and commit SHA), get explicit approval, apply, then verify with a live run and report the result. Rollback is applying the previous known-good commit.
